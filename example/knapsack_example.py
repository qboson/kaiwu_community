# -*- coding: utf-8 -*-
"""
模块: example.knapsack_example

功能: 用 QUBO 建模求解 0-1 背包问题

演示内容:
    * 把"最大化总价值"写成取负的最小化目标
    * 用不等式约束表达容量上限, 由框架自动生成松弛变量
    * 从解字典中过滤掉框架生成的松弛变量, 还原被选中的物品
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
    """构建并求解背包模型."""
    # 物品重量、价值与背包容量
    weights = np.array([2, 3, 4, 5])
    values = np.array([3, 4, 5, 6])
    capacity = 7
    n = len(weights)

    # 决策变量: x[i] 表示是否选择第 i 件物品
    x = [kw.core.Binary(f"x{i}") for i in range(n)]

    model = kw.core.QuboModel()

    # 目标函数: 最大化总价值, 等价于最小化总价值的相反数
    model.set_objective(
        -kw.core.quicksum([values[i] * x[i] for i in range(n)])
    )

    # 约束: 总重量不超过容量。框架会把不等式转成 "差值 + 松弛变量 == 0"
    # 的平方惩罚项, 松弛变量自动生成, 不需要手工展开
    model.add_constraint(
        kw.core.quicksum([weights[i] * x[i] for i in range(n)]) <= capacity,
        "capacity",
        penalty=10,
    )

    solver = BruteForceOptimizer()
    sol_dict, qubo_val = solver.solve_qubo(model)
    print(f"qubo energy: {qubo_val}")

    unsatisfied_count, _ = model.verify_constraint(sol_dict)
    print("unsatisfied constraint:", unsatisfied_count)

    # 解字典里还包含框架生成的松弛变量 (键名形如 _slack_capacity[0]),
    # 这里只保留我们自己的决策变量
    picked = [i for i in range(n) if sol_dict[f"x{i}"] > 0.5]
    print("picked items:", picked)
    print(f"total weight: {sum(weights[i] for i in picked)} / {capacity}")
    print(f"total value: {sum(values[i] for i in picked)}")


if __name__ == "__main__":
    main()
