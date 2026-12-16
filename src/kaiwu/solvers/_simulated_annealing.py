# -*- coding: utf-8 -*-
"""
模块: solvers._simulated_annealing

功能: 模拟退火 Ising 求解器
"""

import math

import numpy as np

from kaiwu.common import OptimizerLoopController, hamiltonian
from kaiwu.core import IsingSolver
from kaiwu.core._error import KaiwuError


class SimulatedAnnealing(IsingSolver):
    """模拟退火 Ising 求解器.

    以 Metropolis 判据逐次翻转自旋, 按几何温度调度逐步降温, 用
    ``OptimizerLoopController`` 控制迭代次数与收敛判定. 翻转的能量变化由局部场
    增量计算, 单步复杂度为 O(n).

    Args:
        loop_controller (OptimizerLoopController): 控制迭代与早停. 默认
            ``OptimizerLoopController(max_repeat_step=20000)``.

        initial_temperature (float): 初始温度, 需为正数.

        cooling_rate (float): 每步温度衰减系数, 取值 (0, 1).

        seed (int or None): 随机种子. 指定后结果可复现; 默认 None.

        initial_solution (np.ndarray or None): 初始自旋配置, 形状为 (n,)
            且取值为 +/-1. 默认随机初始化.

    Examples:
        >>> import numpy as np
        >>> from kaiwu.common import hamiltonian
        >>> from kaiwu.solvers import SimulatedAnnealing
        >>> matrix = -np.array([[0., 1., 1.], [1., 0., 1.], [1., 1., 0.]])
        >>> solutions = SimulatedAnnealing(seed=0).solve(matrix)
        >>> float(hamiltonian(matrix, solutions).min())
        -2.0
    """

    def __init__(
        self,
        loop_controller=None,
        initial_temperature=1.0,
        cooling_rate=0.995,
        seed=None,
        initial_solution=None,
    ):
        super().__init__()
        if loop_controller is None:
            loop_controller = OptimizerLoopController(max_repeat_step=20000)
        if initial_temperature <= 0:
            raise ValueError("initial_temperature must be positive")
        if not 0 < cooling_rate < 1:
            raise ValueError("cooling_rate must be in (0, 1)")
        self.loop_controller = loop_controller
        self.initial_temperature = initial_temperature
        self.cooling_rate = cooling_rate
        self.seed = seed
        self.initial_solution = initial_solution

    def _solve(self, ising_matrix=None):
        """执行模拟退火并返回最优自旋配置.

        Args:
            ising_matrix (np.ndarray): Ising 矩阵.

        Returns:
            np.ndarray: 形状为 (1, n) 的自旋配置.
        """
        n = ising_matrix.shape[0]
        rng = np.random.default_rng(self.seed)
        spins = self._initial_spins(n, rng)
        best_spins, best_energy = spins.copy(), float(
            hamiltonian(ising_matrix, spins[None, :])[0]
        )

        local = ising_matrix @ spins - np.diag(ising_matrix) * spins
        controller = self.loop_controller
        controller.restart()
        temperature = self.initial_temperature
        energy = best_energy

        while not controller.is_finished():
            index = int(rng.integers(n))
            delta = 4.0 * spins[index] * local[index]
            if delta < 0.0 or rng.random() < math.exp(-delta / temperature):
                flip = -2.0 * spins[index]
                unchanged = local[index]
                local += flip * ising_matrix[:, index]
                local[index] = unchanged
                spins[index] += flip
                # 重新计算而非累加, 避免长期浮点误差累积影响最优解判定
                energy = float(hamiltonian(ising_matrix, spins[None, :])[0])
                if energy < best_energy:
                    best_energy, best_spins = energy, spins.copy()
            # 无论是否接受本次翻转都要推进控制器: 低温下若长期无改进,
            # 被拒绝的步数也必须计入, 否则会一直循环下去.
            controller.update_status(energy)
            temperature *= self.cooling_rate

        return best_spins.reshape(1, -1)

    def _initial_spins(self, n, rng):
        """返回初始自旋配置.

        Args:
            n (int): 自旋数.

            rng (np.random.Generator): 随机数生成器.

        Returns:
            np.ndarray: 形状为 (n,) 的自旋配置.
        """
        if self.initial_solution is None:
            return rng.choice([-1.0, 1.0], size=n)
        spins = np.asarray(self.initial_solution, dtype=float).reshape(-1)
        if spins.size != n:
            raise KaiwuError(f"initial_solution has {spins.size} spins, expected {n}")
        if not np.all((spins == 1.0) | (spins == -1.0)):
            raise KaiwuError("initial_solution entries must be +1 or -1")
        return spins


if __name__ == "__main__":
    import doctest

    doctest.testmod()
