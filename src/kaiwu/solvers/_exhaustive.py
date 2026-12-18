# -*- coding: utf-8 -*-
"""
模块: solvers._exhaustive

功能: 穷举 Ising 求解器
"""

import numpy as np

from kaiwu.common import hamiltonian
from kaiwu.core import IsingSolver
from kaiwu.core._error import KaiwuError


class Exhaustive(IsingSolver):
    """穷举 Ising 求解器.

    遍历全部 2**n 个自旋配置, 返回哈密顿量最低的解. 时间复杂度为 O(2**n),
    仅适用于小规模问题; 也常被用作检验其它启发式求解器正确性的基准.

    Args:
        max_vars (int): 允许穷举的最大自旋数, 超过则抛错. 默认 20
            (2**20 约等于 100 万个配置).

    Examples:
        >>> import numpy as np
        >>> from kaiwu.common import hamiltonian
        >>> from kaiwu.solvers import Exhaustive
        >>> matrix = np.array([[0., 1.], [1., 0.]])
        >>> solutions = Exhaustive().solve(matrix, sort_solutions=True)
        >>> float(hamiltonian(matrix, solutions).min())
        -2.0
    """

    def __init__(self, max_vars=20):
        super().__init__()
        if not isinstance(max_vars, int) or max_vars < 1:
            raise ValueError("max_vars must be a positive integer")
        self.max_vars = max_vars

    def _solve(self, ising_matrix=None):
        """穷举全部配置并返回最优解.

        Args:
            ising_matrix (np.ndarray): Ising 矩阵.

        Returns:
            np.ndarray: 形状为 (1, n) 的最优自旋配置.

        Raises:
            KaiwuError: 自旋数超过 max_vars.
        """
        n = ising_matrix.shape[0]
        if n > self.max_vars:
            raise KaiwuError(
                f"Exhaustive search over {n} spins exceeds max_vars={self.max_vars} "
                f"(2**{n} configurations); raise max_vars or use a heuristic solver."
            )
        configs = _all_spin_configs(n)
        energies = hamiltonian(ising_matrix, configs)
        best = int(np.argmin(energies))
        return configs[best].reshape(1, -1)


def _all_spin_configs(n):
    """生成全部 2**n 个 {-1, 1} 自旋配置.

    Args:
        n (int): 自旋数.

    Returns:
        np.ndarray: 形状为 (2**n, n) 的自旋配置矩阵.
    """
    index = np.arange(2**n)[:, None]
    bits = (index >> np.arange(n)[None, :]) & 1
    return np.where(bits == 0, 1.0, -1.0)


if __name__ == "__main__":
    import doctest

    doctest.testmod()
