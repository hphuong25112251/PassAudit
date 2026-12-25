"""Kiểm định χ² cho tính đều của bộ sinh (N1), tự cài đặt hàm phân phối χ².

Q(a, x) = Γ(a, x)/Γ(a) (hàm gamma không đầy đủ chính quy phần trên) tính bằng chuỗi (x < a+1)
hoặc phân số liên tục Lentz (x ≥ a+1); p-value của χ² với k bậc tự do là Q(k/2, χ²/2).
Chỉ dùng scipy trong kiểm thử để đối chứng (R1).
"""

from __future__ import annotations

import math
import random
from collections import Counter
from dataclasses import dataclass
from typing import Callable, Iterable

from .bruteforce import enumerate_valid
from .sampler import UniformSampler
from .schema import Policy, PolicyError


def _gamma_q_series(a: float, x: float) -> float:
    # P(a, x) bằng chuỗi; Q = 1 − P
    term = 1.0 / a
    total = term
    ap = a
    for _ in range(100_000):
        ap += 1.0
        term *= x / ap
        total += term
        if abs(term) < abs(total) * 1e-16:
            break
    p = total * math.exp(-x + a * math.log(x) - math.lgamma(a))
    return max(0.0, 1.0 - p)


def _gamma_q_cf(a: float, x: float) -> float:
    tiny = 1e-300
    b = x + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, 100_000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-16:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def chi2_sf(x: float, df: int) -> float:
    """P(χ²_df ≥ x)."""
    if df <= 0:
        raise ValueError("bậc tự do phải > 0")
    if x <= 0:
        return 1.0
    a, half = df / 2.0, x / 2.0
    return _gamma_q_series(a, half) if half < a + 1.0 else _gamma_q_cf(a, half)


@dataclass(frozen=True)
class ChiSquareResult:
    n_valid: int
    n_samples: int
    statistic: float
    df: int
    p_value: float
    min_expected: float
    invalid_samples: int


def chi_square_from_samples(universe: Iterable[str], samples: Iterable[str]) -> ChiSquareResult:
    """χ² = Σ (O_i − E)²/E trên *toàn bộ* tập mật khẩu hợp lệ (E = n/|S|)."""
    uni = list(universe)
    if len(uni) < 2:
        raise PolicyError("Cần ít nhất 2 mật khẩu hợp lệ để kiểm định χ².")
    cnt = Counter(samples)
    idx = set(uni)
    invalid = sum(c for s, c in cnt.items() if s not in idx)
    n = sum(cnt.values())
    e = n / len(uni)
    stat = sum((cnt.get(s, 0) - e) ** 2 / e for s in uni)
    # Có mẫu nằm ngoài L(P) nghĩa là bộ sinh sai hẳn: bác bỏ giả thuyết tính đều (p = 0).
    p = 0.0 if invalid else chi2_sf(stat, len(uni) - 1)
    return ChiSquareResult(len(uni), n, stat, len(uni) - 1, p, e, invalid)


def chi_square_uniformity(
    policy: Policy,
    *,
    seed: int = 20261225,
    expected_per_cell: int = 20,
    max_valid: int = 10_000,
    sampler_factory: Callable[[Policy, random.Random], object] | None = None,
) -> ChiSquareResult:
    """Kiểm định χ² tính đều của ``UniformSampler`` trên chính sách có ≤ ``max_valid`` mật khẩu."""
    universe = list(enumerate_valid(policy))
    if len(universe) > max_valid:
        raise PolicyError(f"Chính sách có {len(universe)} > {max_valid} mật khẩu; không kiểm định χ² đầy đủ.")
    rng = random.Random(seed)
    sampler = sampler_factory(policy, rng) if sampler_factory else UniformSampler(policy, rng)
    n = expected_per_cell * len(universe)
    samples = [sampler.sample() for _ in range(n)]  # type: ignore[attr-defined]
    return chi_square_from_samples(universe, samples)
