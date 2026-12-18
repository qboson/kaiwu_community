# -*- coding: utf-8 -*-
"""
模块: example.tsp_example

功能: 用 QUBO 建模求解旅行商问题 (TSP)

演示内容:
    * 由距离矩阵构建 TSP 的 QUBO 目标函数
    * 添加两类硬约束: 每个节点恰好访问一次、每个位置恰好有一个节点
    * 用穷举求解器求最优解, 并校验解的有效性与路径长度

说明:
    穷举求解器的开销是 2**自旋数, 因此示例使用 4 个城市 (16 个决策变量,
    转成 Ising 矩阵后为 17 个自旋)。城市数量更多时应改用启发式求解器。

    本示例假设任意两个城市之间都有通路 (完全图)。若存在不可通行的城市对,
    需要额外引入辅助变量把"两城市相邻"约束降为二次项, 代价是不再能用
    穷举求解器。
"""

# 各示例都保持独立可运行, 共享的穷举求解器在几个文件里重复出现
# pylint: disable=duplicate-code

import numpy as np

import kaiwu as kw


class BruteForceOptimizer(kw.core.IsingSolver, kw.core.QuboSolver):
    """穷举求解器.

    同时继承 ``IsingSolver`` 与 ``QuboSolver``: 前者提供 ``_solve`` 扩展点,
    后者负责把 QUBO 模型转换成 Ising 矩阵, 并把自旋配置还原成变量取值字典。

    Args:
        max_vars (int): 允许穷举的最大自旋数, 超过则抛错, 默认 20
            (2**20 约等于 100 万个配置)。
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
            raise ValueError(
                f"{n} spins exceed max_vars={self.max_vars}; "
                "use a heuristic solver for larger problems."
            )
        index = np.arange(2**n)[:, None]
        bits = (index >> np.arange(n)[None, :]) & 1
        configs = np.where(bits == 0, 1.0, -1.0)
        energies = kw.common.hamiltonian(ising_matrix, configs)
        return configs[int(np.argmin(energies))].reshape(1, -1)


def is_edge_used(x: np.ndarray, u: int, v: int):
    """判断边 (u, v) 是否被路径使用.

    Args:
        x (ndarray): 决策变量矩阵, x[i][j] 表示第 i 个节点在第 j 个位置。

        u (int): 起点节点。

        v (int): 终点节点。

    Returns:
        ndarray: 边 (u, v) 对应的决策变量表达式。
    """
    return kw.core.quicksum([x[u, j] * x[v, j + 1] for j in range(-1, x.shape[0] - 1)])


def main():
    """构建并求解 TSP 模型."""
    # 城市间距离矩阵
    distance_matrix = np.array(
        [
            [0, 13, 11, 16],
            [13, 0, 7, 14],
            [11, 7, 0, 10],
            [16, 14, 10, 0],
        ]
    )

    n = distance_matrix.shape[0]

    # 决策变量: x[i][j] 表示第 i 个节点是否在第 j 个位置被访问
    path_matrix = kw.core.ndarray((n, n), "x", kw.core.Binary)

    edges = [(u, v) for u in range(n) for v in range(n) if distance_matrix[u, v] != 0]

    qubo_model = kw.core.QuboModel()

    # 目标函数: 路径总长度
    qubo_model.set_objective(
        kw.core.quicksum(
            [distance_matrix[u, v] * is_edge_used(path_matrix, u, v) for u, v in edges]
        )
    )

    # 约束一: 每个节点恰好出现在一个位置
    # 注意: 等式约束由框架内部平方成惩罚项, 这里不能再手工平方, 否则会得到四次项
    qubo_model.add_constraint(
        path_matrix.sum(axis=0) - 1 == 0, "node_cons", penalty=20
    )

    # 约束二: 每个位置恰好有一个节点
    qubo_model.add_constraint(
        path_matrix.sum(axis=1) - 1 == 0, "sequence_cons", penalty=20
    )

    # 求解
    solver = BruteForceOptimizer()
    sol_dict, qubo_val = solver.solve_qubo(qubo_model)
    print(f"qubo energy: {qubo_val}")

    # 校验硬约束
    unsatisfied_count, _ = qubo_model.verify_constraint(sol_dict)
    print("unsatisfied constraint:", unsatisfied_count)

    # 还原决策变量的取值矩阵, 并取出每个位置对应的节点编号
    x_val = kw.core.get_val(path_matrix, sol_dict)
    route = np.nonzero(x_val.T)[1]
    print("route:", route)

    # 路径长度
    path_cost = kw.core.get_val(qubo_model.objective, sol_dict)
    print(f"path_cost: {path_cost}")


if __name__ == "__main__":
    main()
