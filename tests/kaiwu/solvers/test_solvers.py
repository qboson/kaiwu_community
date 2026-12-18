"""Tests for the classical (CPU) Ising solvers in kaiwu.solvers."""

import math
import os

import numpy as np
import pytest

import kaiwu as kw
from kaiwu.common import OptimizerLoopController, hamiltonian
from kaiwu.core import IsingSolver, qubo_matrix_to_ising_matrix
from kaiwu.core._error import KaiwuError
from kaiwu.solvers import Exhaustive, SimulatedAnnealing


def _random_matrix(n, seed=0):
    """A symmetric Ising matrix with zero diagonal, like a converted model."""
    rng = np.random.default_rng(seed)
    raw = rng.normal(size=(n, n))
    matrix = (raw + raw.T) / 2
    np.fill_diagonal(matrix, 0.0)
    return matrix


def _brute_force_min(matrix):
    """Independent ground-state energy by explicit enumeration."""
    n = matrix.shape[0]
    best = math.inf
    for bits in np.ndindex(*([2] * n)):
        s = np.where(np.asarray(bits, dtype=float) == 0, 1.0, -1.0)
        best = min(best, float(hamiltonian(matrix, s[None, :])[0]))
    return best


class TestExhaustive:
    def test_returns_shape_one_row(self):
        matrix = _random_matrix(3)
        solutions = Exhaustive().solve(matrix)
        assert solutions.shape == (1, 3)
        np.testing.assert_array_equal(np.abs(solutions), 1.0)

    def test_matches_independent_brute_force(self):
        for n in (2, 3, 4, 5):
            matrix = _random_matrix(n, seed=n)
            solutions = Exhaustive().solve(matrix)
            energy = float(hamiltonian(matrix, solutions)[0])
            assert energy == pytest.approx(_brute_force_min(matrix))

    def test_finds_exact_optimum_on_known_instance(self):
        # E = (sum s)^2 - n; with n=3 the minimum is 1^2 - 3 = -2.
        j = np.ones((3, 3)) - np.eye(3)
        matrix = -j
        solutions = Exhaustive().solve(matrix)
        assert float(hamiltonian(matrix, solutions)[0]) == pytest.approx(-2.0)

    def test_requires_matrix_like_all_ising_solvers(self):
        with pytest.raises(ValueError, match="Ising matrix must be set"):
            Exhaustive().solve()

    def test_raises_when_spin_count_exceeds_limit(self):
        matrix = _random_matrix(3)
        with pytest.raises(KaiwuError, match="exceeds max_vars=2"):
            Exhaustive(max_vars=2).solve(matrix)

    def test_rejects_invalid_max_vars(self):
        with pytest.raises(ValueError, match="max_vars"):
            Exhaustive(max_vars=0)
        with pytest.raises(ValueError, match="max_vars"):
            Exhaustive(max_vars=-3)


class TestSimulatedAnnealing:
    def test_local_field_delta_matches_brute_force(self):
        """The O(n) flip delta must agree with an explicit energy difference."""
        matrix = _random_matrix(4, seed=1)
        spins = np.array([1.0, -1.0, 1.0, 1.0])
        local = matrix @ spins - np.diag(matrix) * spins
        for index in range(matrix.shape[0]):
            delta = 4.0 * spins[index] * local[index]
            flipped = spins.copy()
            flipped[index] *= -1
            expected = float(
                hamiltonian(matrix, flipped[None, :])[0]
                - hamiltonian(matrix, spins[None, :])[0]
            )
            assert delta == pytest.approx(expected)

    def test_improves_over_random_start(self):
        matrix = _random_matrix(6, seed=2)
        rng = np.random.default_rng(7)
        random_energy = float(
            hamiltonian(matrix, rng.choice([-1.0, 1.0], size=6)[None, :])[0]
        )
        solutions = SimulatedAnnealing(seed=3).solve(matrix)
        assert float(hamiltonian(matrix, solutions)[0]) < random_energy

    def test_reaches_ground_state_on_small_instance(self):
        matrix = _random_matrix(5, seed=4)
        solutions = SimulatedAnnealing(
            seed=5, loop_controller=OptimizerLoopController(max_repeat_step=5000)
        ).solve(matrix)
        assert float(hamiltonian(matrix, solutions)[0]) == pytest.approx(
            _brute_force_min(matrix)
        )

    def test_is_reproducible_given_seed(self):
        matrix = _random_matrix(5, seed=6)
        first = SimulatedAnnealing(seed=42).solve(matrix)
        second = SimulatedAnnealing(seed=42).solve(matrix)
        np.testing.assert_array_equal(first, second)

    def test_seed_changes_the_random_draw(self):
        """Distinct seeds must reach distinct states.

        A zero matrix makes every configuration equally good, so after a
        single step the result is just the seeded initial draw (with one spin
        flipped). If the seed were ignored, every run would return the same
        configuration. Seeds are fixed, so this check is deterministic.
        """
        matrix = np.zeros((10, 10))
        results = {
            tuple(
                SimulatedAnnealing(
                    seed=seed,
                    loop_controller=OptimizerLoopController(max_repeat_step=1),
                )
                .solve(matrix)
                .ravel()
            )
            for seed in range(6)
        }
        assert len(results) > 1

    def test_honours_loop_controller_step_limit(self):
        matrix = _random_matrix(4, seed=9)
        controller = OptimizerLoopController(max_repeat_step=5)
        solver = SimulatedAnnealing(loop_controller=controller)
        solver.solve(matrix)
        assert controller.repeat_step == 5

    def test_terminates_when_moves_are_rejected(self):
        """Regression: rejected moves must still advance the loop controller.

        At near-zero temperature the Metropolis rule rejects almost every
        proposed flip, so only improving moves are accepted. Previously the
        controller was updated solely inside the acceptance branch, so once
        the search stalled ``repeat_step`` froze and the loop never ended.
        """
        matrix = _random_matrix(4, seed=12)
        controller = OptimizerLoopController(max_repeat_step=10)
        solver = SimulatedAnnealing(
            seed=0,
            initial_temperature=1e-9,
            cooling_rate=0.5,
            loop_controller=controller,
        )

        solver.solve(matrix)

        assert controller.repeat_step == 10

    def test_uses_provided_initial_solution(self):
        matrix = _random_matrix(3, seed=10)
        start = np.array([-1.0, 1.0, -1.0])
        solver = SimulatedAnnealing(
            seed=0,
            initial_solution=start,
            loop_controller=OptimizerLoopController(max_repeat_step=3),
        )
        solutions = solver.solve(matrix)
        assert solutions.shape == (1, 3)

    def test_rejects_malformed_initial_solution(self):
        matrix = _random_matrix(3, seed=11)
        with pytest.raises(KaiwuError, match="expected 3"):
            SimulatedAnnealing(initial_solution=[1.0, 1.0]).solve(matrix)
        with pytest.raises(KaiwuError, match="must be"):
            SimulatedAnnealing(
                initial_solution=np.array([1.0, 0.5, -1.0])
            ).solve(matrix)

    def test_rejects_invalid_schedule(self):
        with pytest.raises(ValueError, match="initial_temperature"):
            SimulatedAnnealing(initial_temperature=0.0)
        with pytest.raises(ValueError, match="cooling_rate"):
            SimulatedAnnealing(cooling_rate=1.0)
        with pytest.raises(ValueError, match="cooling_rate"):
            SimulatedAnnealing(cooling_rate=-0.1)


class TestIntegration:
    def test_implements_the_ising_solver_interface(self):
        """Both solvers can stand in for a user-written IsingSolver."""
        assert isinstance(Exhaustive(), IsingSolver)
        assert isinstance(SimulatedAnnealing(), IsingSolver)

    def test_solves_a_matrix_produced_by_the_qubo_pipeline(self):
        """The real conversion appends a negtail column; solvers must accept it."""
        qubo_mat = np.array([[1.0, 0.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 3.0]])
        ising_mat, _ = qubo_matrix_to_ising_matrix(qubo_mat)
        assert ising_mat.shape == (4, 4)

        for solver in (Exhaustive(), SimulatedAnnealing(seed=0)):
            solutions = solver.solve(ising_mat)
            # solve() keeps the negtail column; QuboSolver strips it itself.
            assert solutions.shape == (1, ising_mat.shape[0])
            np.testing.assert_array_equal(np.abs(solutions), 1.0)

    def test_available_via_top_level_namespace(self):
        """The solvers module is listed in kaiwu.__init__'s _EXT_MODULES."""
        assert hasattr(kw, "solvers")
        assert kw.solvers.Exhaustive is Exhaustive
        assert kw.solvers.SimulatedAnnealing is SimulatedAnnealing
        assert kw.Exhaustive is Exhaustive

    def test_does_not_shadow_the_enterprise_classical_module(self):
        """kaiwu.classical belongs to the Enterprise SDK.

        A kaiwu/classical directory inside this repo would shadow it and
        silently remove kw.classical.BruteForceOptimizer for SDK users, which
        is why the community solvers live in kaiwu.solvers.
        """
        classical = getattr(kw, "classical", None)
        if classical is None:
            pytest.skip("Enterprise SDK is not installed")
        repo_root = os.path.dirname(os.path.dirname(kw.core.__file__))
        assert not os.path.abspath(classical.__file__).startswith(repo_root)
