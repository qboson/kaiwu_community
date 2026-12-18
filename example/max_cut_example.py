# -*- coding: utf-8 -*-
"""
模块: example.max_cut_example

功能: 用 QUBO 建模求解加权最大割问题

演示内容:
    * 用 0/1 决策变量表示顶点划分到哪一侧
    * 边 (i, j) 被割开当且仅当两端分属不同侧, 指示量写作
      x[i] + x[j] - 2 * x[i] * x[j]
    * 最大化割值等价于最小化割值的相反数
    * 用一个独立的枚举结果校验求解器给出的解
"""

# 各示例都保持独立可运行, 共享的穷举求解器在几个文件里重复出现
# pylint: disable=duplicate-code

import itertools

import numpy as np

import kaiwu as kw


class BruteForceOptimizer(kw.core.IsingSolver, kw.core.QuboSolver):
    """穷举求解器.

    Args:
        max_vars (int): 允许穷举的最大自旋数, 超过则抛错, 默认 20。
    """

    def __init__(self, max_vars=20):
        super().__init__()
        self.max_vars = max_vars

    def _solve(self, ising_matrix=None):
        """遍历全部自旋配置, 返回哈密顿量最低的一个.

        Args:
            ising_matrix (np.ndarray): Ising 矩阵。

        Returns:
            np.ndarray: 形状为 (1, n) 的自旋配置。
        """
        n = ising_matrix.shape[0]
        if n > self.max_vars:
            raise ValueError(f"{n} spins exceed max_vars={self.max_vars}")
        index = np.arange(2**n)[:, None]
        bits = (index >> np.arange(n)[None, :]) & 1
        configs = np.where(bits == 0, 1.0, -1.0)
        energies = kw.common.hamiltonian(ising_matrix, configs)
        return configs[int(np.argmin(energies))].reshape(1, -1)


def cut_value(edges, assignment):
    """按给定的顶点划分计算割值.

    Args:
        edges (list): 三元组 (i, j, w) 组成的边列表。

        assignment (list): assignment[i] 为 0 或 1, 表示顶点 i 所在的侧。

    Returns:
        int: 被割开的边的权重之和。
    """
    return sum(w for i, j, w in edges if assignment[i] != assignment[j])


def main():
    """构建并求解最大割模型."""
    # 加权无向图
    edges = [(0, 1, 1), (0, 2, 2), (1, 2, 3), (2, 3, 4), (3, 4, 5), (1, 4, 2)]
    n = 5

    # 决策变量: x[i] 表示顶点 i 是否属于第一组
    x = kw.core.ndarray((n,), "x", kw.core.Binary)

    model = kw.core.QuboModel()

    # 边 (i, j) 被割开的指示量为 x[i] + x[j] - 2 * x[i] * x[j],
    # 目标是最大化割值, 因此最小化其相反数
    model.set_objective(
        -kw.core.quicksum(
            [w * (x[i] + x[j] - 2 * x[i] * x[j]) for i, j, w in edges]
        )
    )

    solver = BruteForceOptimizer()
    sol_dict, qubo_val = solver.solve_qubo(model)
    print(f"qubo energy: {qubo_val}")

    x_val = kw.core.get_val(x, sol_dict)
    assignment = [int(bit) for bit in x_val]
    print("assignment:", assignment)
    print("cut value:", cut_value(edges, assignment))

    # 独立枚举全部划分, 作为正确性校验
    best = max(cut_value(edges, list(bits)) for bits in itertools.product((0, 1), repeat=n))
    print("best cut by enumeration:", best)


if __name__ == "__main__":
    main()
