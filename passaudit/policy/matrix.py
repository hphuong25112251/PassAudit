"""Ma trận số nguyên lớn và lũy thừa nhanh (T2).

Tất cả đều thuần Python với số nguyên chính xác bất kỳ (``int``), không dùng thư viện đại số.
Chi phí: một phép nhân ma trận n×n là O(n³) phép toán số nguyên lớn; tính v·Aᵉ cần
⌈log₂ e⌉ phép bình phương ⇒ O(n³ log e) (khớp yêu cầu T2); phần nhân vectơ chỉ tốn thêm O(n² log e).
"""

from __future__ import annotations

from operator import mul
from typing import Sequence

Matrix = list[list[int]]
Vector = list[int]


def identity(n: int) -> Matrix:
    return [[1 if i == j else 0 for j in range(n)] for i in range(n)]


def mat_mul(a: Sequence[Sequence[int]], b: Sequence[Sequence[int]]) -> Matrix:
    """Tích hai ma trận (a: p×q, b: q×r)."""
    cols = list(zip(*b))
    return [[sum(map(mul, row, col)) for col in cols] for row in a]


def vec_mat(v: Sequence[int], a: Sequence[Sequence[int]]) -> Vector:
    """Tích vectơ hàng với ma trận: v·A."""
    return [sum(map(mul, v, col)) for col in zip(*a)]


def vec_times_power(v: Sequence[int], a: Sequence[Sequence[int]], e: int) -> Vector:
    """v·Aᵉ bằng lũy thừa nhanh (e ≥ 0), dùng ⌈log₂ e⌉ phép bình phương ma trận.

    Bất biến vòng lặp: kết quả = v₀·A^(phần e đã xử lý), p = A^(2^k).
    """
    if e < 0:
        raise ValueError("số mũ phải ≥ 0")
    res = list(v)
    p: Matrix | None = [list(r) for r in a]
    while e > 0:
        assert p is not None
        if e & 1:
            res = vec_mat(res, p)
        e >>= 1
        if e:
            p = mat_mul(p, p)
    return res


def mat_power(a: Sequence[Sequence[int]], e: int) -> Matrix:
    """Aᵉ (chỉ dùng cho kiểm thử/đối chứng nhỏ)."""
    n = len(a)
    result = identity(n)
    base = [list(r) for r in a]
    while e > 0:
        if e & 1:
            result = mat_mul(result, base)
        e >>= 1
        if e:
            base = mat_mul(base, base)
    return result
