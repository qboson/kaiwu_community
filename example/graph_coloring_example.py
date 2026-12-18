# -*- coding: utf-8 -*-
"""
模块: example.graph_coloring_example

功能: 用 QUBO 建模求解图的顶点着色问题

演示内容:
    * 用二维决策变量 x[v][c] 表示"顶点 v 是否染成颜色 c"
    * 用等式约束保证每个顶点恰好一种颜色
    * 用软约束 x[u][c] * x[v][c] == 0 保证相邻顶点不同色
    * 分别校验硬约束与软约束的满足情况

说明:
    相邻顶点不同色写成 "x[u][c] * x[v][c] == 0" 而不是
    "x[u][c] + x[v][c] <= 1": 前者是二次项, 可以直接进入 QUBO;
    后者是不等式, 框架需要引入松弛变量, 变量数会明显增加。
"""

# 各示例都保持独立可运行, 共享的穷举求解器在几个文件里重复出现
# pylint: disable=duplicate-code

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


def main():
    """构建并求解图着色模型."""
    # 4 个顶点、3 种颜色; 0-1-2 构成三角形, 因此至少需要 3 种颜色
    edges = [(0, 1), (1, 2), (2, 0), (2, 3)]
    n_vertices = 4
    n_colors = 3

    # 决策变量: x[v][c] 表示顶点 v 是否染成颜色 c
    x = kw.core.ndarray((n_vertices, n_colors), "x", kw.core.Binary)

    model = kw.core.QuboModel()

    # 这是一个可行性问题, 目标函数取 0, 完全由约束驱动
    model.set_objective(0)

    # 硬约束: 每个顶点恰好一种颜色
    model.add_constraint(x.sum(axis=1) - 1 == 0, "one_color", penalty=20)

    # 软约束: 相邻顶点不能同色。x[u][c] * x[v][c] 为 1 表示二者都染成 c,
    # 把它作为惩罚项加入即可 (二次项, 无需松弛变量)
    model.add_constraint(
        [x[u, c] * x[v, c] for u, v in edges for c in range(n_colors)],
        name="edge_cons",
        constr_type="soft",
        penalty=10,
    )

    solver = BruteForceOptimizer()
    sol_dict, qubo_val = solver.solve_qubo(model)
    print(f"qubo energy: {qubo_val}")

    # 校验两类约束
    hard_unsatisfied, _ = model.verify_constraint(sol_dict)
    soft_unsatisfied, _ = model.verify_constraint(sol_dict, constr_type="soft")
    print("unsatisfied hard constraint:", hard_unsatisfied)
    print("unsatisfied soft constraint:", soft_unsatisfied)

    # 还原每个顶点的颜色
    colors = [int(np.argmax(kw.core.get_val(x[v], sol_dict))) for v in range(n_vertices)]
    print("colors:", colors)

    conflict = [(u, v) for u, v in edges if colors[u] == colors[v]]
    print("conflicting edges:", conflict)


if __name__ == "__main__":
    main()
