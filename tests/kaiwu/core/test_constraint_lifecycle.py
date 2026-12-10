"""验证硬约束和软约束在编译、赋值与更新后的行为。"""

import pytest

from kaiwu.core import Binary, QuboModel
from kaiwu.core._error import KaiwuError
from kaiwu.core._penalty_method_constraint import PenaltyMethodConstraint


def test_choose_one_task():
    """编译二选一模型后，唯一最低成本解应只选择便宜的任务。"""
    x, y = Binary("x"), Binary("y")
    model = QuboModel(3 * x + y)
    model.add_constraint(x + y == 1, "choose_one", penalty=5)
    matrix = model.get_matrix()
    energies = {}
    for bits in ((0, 0), (1, 0), (0, 1), (1, 1)):
        assignment = dict(zip(("x", "y"), bits))
        vector = [0, 0]
        for name, index in model.get_variables().items():
            vector[index] = assignment[name]
        assert model.verify_constraint(assignment)[0] == int(sum(bits) != 1)
        energies[bits] = vector @ matrix @ vector
    # 矩阵不含常数项，通过能量差逐项验证罚项和成本。
    for (a, b), energy in energies.items():
        assert energy - energies[0, 0] == 3*a + b + 5*(a+b-1)**2 - 5
    assert min(energies, key=energies.get) == (0, 1)


def test_adjust_penalty_changes_compiled_energy():
    """调整硬约束权重后，重新生成的目标应反映新的违约代价。"""
    x = Binary("x")
    model = QuboModel(3 * x)
    model.add_constraint(x == 1, "fixed")
    model.add_constraint(x, "cost", constr_type="soft")
    model.add_constraint(x <= 1, "limit", slack_var_expr=1 - x)
    model.compile_constraints()
    model.initialize_penalties()
    for value in (0, 1):
        assignment = {"x": value}
        assert model.verify_constraint(assignment)[0] == 1 - value
        assert model.verify_constraint(assignment, "soft")[0] == value
    constraint = model.hard_constraints_made["fixed"]
    constraint.set_penalty(None)
    baseline = model.get_matrix().copy()
    constraint.penalize_more()
    assert model.get_matrix()[0, 0] == baseline[0, 0] - 1
    constraint.penalize_less()
    assert model.get_matrix()[0, 0] == baseline[0, 0] - 0.5
    assert model.get_sol_dict([1]) == {"x": 1}
    assert "fixed" in model.hard_constraints
    assert "soft constraints" in str(model)


def test_constraint_configuration_errors():
    """校验约束类型、松弛变量数量和缺失的编译器。"""
    x = Binary("x")
    model = QuboModel(x)
    with pytest.raises(KaiwuError, match="No such type"):
        model.add_constraint(x, constr_type="unknown")
    with pytest.raises(KaiwuError, match="No such type"):
        model.verify_constraint({}, "unknown")
    with pytest.raises(KaiwuError, match="Slack variable"):
        model.add_constraint([x <= 1], slack_var_expr=[])
    model.set_constraint_handler(None)
    with pytest.raises(KaiwuError, match="constraint handler"):
        model.compile_constraints()
    model.set_constraint_handler(PenaltyMethodConstraint)
    model.add_constraint(x, "same")
    model.add_constraint(x - 1, "same")
    assert model.verify_constraint({"x": 1}) == (0, {"same": 0})
