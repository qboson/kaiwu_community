# -*- coding: utf-8 -*-
"""
模块: solvers

功能: 经典 (CPU) Ising 求解器集合. 这些求解器实现 ``IsingSolver`` 接口,
可以直接传给 ``QuboSolver`` 使用.

说明: 模块名不使用 ``classical``. ``kaiwu.classical`` 是 Enterprise 版已有的
扩展模块 (见 ``kaiwu/__init__.py`` 中的 ``_EXT_MODULES``), 仓库内出现同名目录
会覆盖它, 导致安装 Enterprise 后 ``kw.classical.BruteForceOptimizer`` 等类消失.
"""

from kaiwu.solvers._exhaustive import Exhaustive
from kaiwu.solvers._simulated_annealing import SimulatedAnnealing

__all__ = ["Exhaustive", "SimulatedAnnealing"]
