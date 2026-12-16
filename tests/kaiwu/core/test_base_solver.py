"""Tests for solver base classes and their common orchestration logic."""

import numpy as np
import pytest

import kaiwu as kw
from kaiwu.core import _base_solver
from kaiwu.core import Binary, IsingSolver, KaiwuError, QuboSolver


class RecordingIsingSolver(IsingSolver):
    """Small deterministic solver used to exercise IsingSolver.solve."""

    def __init__(self, solutions):
        super().__init__()
        self.solutions = np.asarray(solutions)
        self.matrix_change_count = 0
        self.solved_matrix = None

    def on_matrix_change(self):
        self.matrix_change_count += 1

    def _solve(self, ising_matrix=None):
        self.solved_matrix = ising_matrix
        return self.solutions


class RecordingQuboSolver(RecordingIsingSolver, QuboSolver):
    """Combines the fake Ising backend with QuboSolver's conversion path."""

    pass


def test_ising_solver_sorts_solutions_and_stores_hamiltonian():
    matrix = np.array([[0.0, 1.0], [1.0, 0.0]])
    solver = RecordingIsingSolver([[1, -1], [1, 1]])

    solutions = solver.solve(matrix, negtail_flip=True, sort_solutions=True)

    # The lower-energy solution is moved first, then negtail_flip normalizes it.
    np.testing.assert_array_equal(solutions, np.array([[1, 1], [-1, 1]]))
    np.testing.assert_array_equal(solver.get_hamiltonian(), np.array([-2.0, 2.0]))
    np.testing.assert_array_equal(solver.solved_matrix, matrix)
    assert solver.matrix_change_count == 1


def test_ising_solver_requires_matrix_before_solving():
    solver = RecordingIsingSolver([[1]])

    with pytest.raises(ValueError, match="Ising matrix must be set"):
        solver.solve()


def test_qubo_solver_returns_best_solution_and_energy():
    x = Binary("x")
    qubo_model = kw.core.QuboModel(x)
    solver = RecordingQuboSolver([[-1, 1], [1, 1]])

    solution, hamiltonian = solver.solve_qubo(qubo_model)

    # QUBO x is minimized by x=0, and the converted Ising bias shifts energy to 0.
    assert solution == {"x": 0.0}
    assert hamiltonian == 0.0
    assert solver.matrix_change_count == 1


def test_qubo_solver_logs_warning_when_no_solution(monkeypatch):
    class EmptyQuboSolver(QuboSolver):
        def solve_qubo(self, qubo_model, sort_solutions=False):
            return None, None

    warnings = []
    # Patch the module logger directly because the project logger has custom handlers.
    monkeypatch.setattr(_base_solver.logger, "warning", warnings.append)

    assert EmptyQuboSolver().solve_qubo(None) == (None, None)

    assert warnings == ["No solution found!"]


class ExhaustiveIsingSolver(IsingSolver):
    """Exhaustive Ising solver: keeps the lowest-energy spin configuration."""

    def __init__(self):
        super().__init__()
        self.seen_matrices = []

    def _solve(self, ising_matrix=None):
        self.seen_matrices.append(ising_matrix.copy())
        n = ising_matrix.shape[0]
        best, best_energy = None, np.inf
        for bits in np.ndindex(*([2] * n)):
            s = np.where(np.asarray(bits, dtype=float) == 0, 1.0, -1.0)
            energy = -s @ ising_matrix @ s
            if energy < best_energy:
                best, best_energy = s, energy
        return best.reshape(1, -1)


def test_qubo_solver_delegates_to_injected_optimizer():
    """The documented QuboSolver(optimizer) form must be usable as-is.

    Previously solve_qubo raised NotImplementedError because it tested
    isinstance(self, IsingSolver), which is False for a plain QuboSolver.
    """
    a, b = Binary("a"), Binary("b")
    qubo_model = kw.core.QuboModel(a + 2 * b + 3 * a * b)
    optimizer = ExhaustiveIsingSolver()

    solution, hamiltonian = QuboSolver(optimizer).solve_qubo(qubo_model)

    assert solution == {"a": 0.0, "b": 0.0}
    assert hamiltonian == 0.0
    assert len(optimizer.seen_matrices) == 1


def test_qubo_solver_passes_converted_ising_matrix_to_optimizer():
    x = Binary("x")
    qubo_model = kw.core.QuboModel(x)
    optimizer = ExhaustiveIsingSolver()

    QuboSolver(optimizer).solve_qubo(qubo_model)

    # A single-variable QUBO converts to a 2-column Ising matrix
    # (the variable plus its negtail spin).
    np.testing.assert_array_equal(optimizer.seen_matrices[0].shape, (2, 2))


def test_qubo_solver_requires_an_ising_solver():
    x = Binary("x")
    qubo_model = kw.core.QuboModel(x)

    with pytest.raises(KaiwuError, match="no IsingSolver to delegate to"):
        QuboSolver().solve_qubo(qubo_model)


def test_qubo_solver_honours_sort_solutions_flag():
    a, b = Binary("a"), Binary("b")
    qubo_model = kw.core.QuboModel(a + 2 * b + 3 * a * b)

    solution, hamiltonian = QuboSolver(
        ExhaustiveIsingSolver()
    ).solve_qubo(qubo_model, sort_solutions=False)

    assert solution == {"a": 0.0, "b": 0.0}
    assert hamiltonian == 0.0


def test_qubo_solver_returns_none_when_optimizer_finds_nothing():
    class EmptyIsingSolver(IsingSolver):
        def _solve(self, ising_matrix=None):
            return None

    x = Binary("x")
    qubo_model = kw.core.QuboModel(x)

    assert QuboSolver(EmptyIsingSolver()).solve_qubo(qubo_model) == (None, None)


def test_qubo_solver_optimizer_default_is_class_attribute():
    # Guard against a subclass __init__ that never calls super().__init__():
    # the fallback lookup must not raise AttributeError on a missing instance
    # attribute.
    assert QuboSolver().optimizer is None
    assert QuboSolver(object()).optimizer is not None
