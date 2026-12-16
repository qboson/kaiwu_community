"""验证表达式运算及矩阵归约的数值语义。"""

import logging

import numpy as np
import pytest

from kaiwu import common, core
from kaiwu.core._expression import Expression
from kaiwu.core._constraint import MIN_DELTA_METHODS
from kaiwu.core._error import KaiwuError


def test_expression_arithmetic():
    """二值变量的平方应与变量本身相等。"""
    x = Expression({("x",): 1})
    expressions = [2 - x, x - 2, -x, x ** 2, (x + 1) * (1 - x)]
    for value in (0, 1):
        expected = [2 - value, value - 2, -value, value, 1 - value]
        assert [core.get_val(expr, {"x": value}) for expr in expressions] == expected
    binary = core.Binary("v")
    binary.clear()
    assert binary.name == "" and core.get_val(binary, {}) == 0
    with pytest.raises(KaiwuError):
        core.quicksum([object()])
    assert core.get_val(7, {}) == 7


@pytest.mark.parametrize("method", MIN_DELTA_METHODS.values())
def test_flip_deltas(method):
    """相互抵消的二次项以及独立线性项应保留最小非零变化。"""
    assert method({"x": [-4, 2, 3], "y": [-1, 1]}, {"x": 2, "z": 4}) == {
        "x": 1, "y": 1, "z": 4,
    }


def test_matrix_output_buffers():
    """验证负轴和预分配输出的赋值语义。"""
    x = core.ndarray((2, 2), "x", core.Binary)
    values = dict(zip(x.sum().get_variables(), [1, 0, 0, 1]))
    np.testing.assert_array_equal(x.get_val(values), np.eye(2))
    out = core.zeros((2,))
    assert x.sum(axis=-1, out=out) is out
    np.testing.assert_array_equal(out.get_val(values), [1, 1])
    assert x.dot(np.array([2, 3]), out=out) is out
    np.testing.assert_array_equal(out.get_val(values), [2, 3])


def test_log_configuration(tmp_path, monkeypatch):
    """文件输出应遵守字符串和整数形式的日志级别。"""
    logger = logging.getLogger("kaiwu")
    monkeypatch.setattr(logger, "handlers", [])
    monkeypatch.setattr(logger, "level", logger.level)
    path = tmp_path / "sdk.log"
    common.set_log_path(path)
    try:
        common.set_log_level("warning")
        logger.info("hidden")
        common.set_log_level(logging.INFO)
        logger.info("visible")
        content = path.read_text()
        assert "visible" in content and "hidden" not in content
    finally:
        logger.handlers[0].close()
