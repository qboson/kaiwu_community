"""验证高精度矩阵转换的能量关系。"""

from itertools import product

import numpy as np

from kaiwu.core import ising_matrix_to_qubo_matrix, qubo_matrix_to_ising_matrix


def test_decimal_conversion_preserves_energy():
    """枚举所有赋值，验证两种表示之间的常数偏移。"""
    qubo = np.array([[0.7, -1.2], [0.0, 0.3]])
    ising, offset = qubo_matrix_to_ising_matrix(qubo, decimal=True)
    for bits in product((0, 1), repeat=2):
        spins = np.append(2 * np.array(bits) - 1, 1)
        np.testing.assert_allclose(bits @ qubo @ bits, -spins @ ising @ spins + offset,
                                   atol=1e-12)
    full_qubo, bias = ising_matrix_to_qubo_matrix(ising, remove_linear_bit=False, decimal=True)
    for bits in product((0, 1), repeat=3):
        spins = 2 * np.array(bits) - 1
        np.testing.assert_allclose(bits @ full_qubo @ bits + bias, -spins @ ising @ spins,
                                   atol=1e-12)
