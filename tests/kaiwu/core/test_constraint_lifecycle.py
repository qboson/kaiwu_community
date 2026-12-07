"""验证硬约束和软约束在编译、赋值与更新后的行为。"""

import pytest

from kaiwu.core import Binary, QuboModel
from kaiwu.core._error import KaiwuError
from kaiwu.core._penalty_method_constraint import PenaltyMethodConstraint


def test_mixed_constraints():
    """同一组赋值应分别报告硬约束和软约束的违反数量。"""
    x = Binary("x")
    model = QuboModel(3 * x)
    model.add_constraint(x == 1, "fixed")
    model.add_constraint(x, "cost", constr_type="soft")
    model.add_constraint(x <= 1, "limit", slack_var_expr=1 - x)
    assert "hard constraints" in str(model)
    assert "soft constraints" in str(model)
    model.compile_constraints()
    model.initialize_penalties()
    assert len(model.get_constraints_expr_list()) == 3
    for value in (0, 1):
        solution = {"x": value}
        assert model.verify_constraint(solution)[0] == 1 - value
        assert model.verify_constraint(solution, "soft") == (value, {"cost": value})
    assert model.get_sol_dict([-1]) == {"x": 0}
    assert model.get_sol_dict([1]) == {"x": 1}
    constraint = model.hard_constraints_made["fixed"]
    assert constraint.is_satisfied({"x": 1})
    assert not constraint.is_satisfied({"x": 0})
    constraint.set_penalty(None)
    constraint.penalize_more()
    assert constraint.penalty == 2
    constraint.penalize_less()
    assert constraint.penalty == 1.5
    assert "penalty=1.5" in str(constraint)
    assert not model.made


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
