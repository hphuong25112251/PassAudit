"""So sánh chính sách, ước lượng thời gian dò vét cạn (F2) và lượng hoá tác dụng của
quy tắc "bắt buộc đủ lớp ký tự" (T1)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction

from .counting import CountResult, count_by_length_ie, count_policy, entropy_bits
from .schema import Policy, PolicyError

SECONDS_PER_YEAR = Fraction(31_557_600)  # 365,25 ngày
UNIVERSE_AGE_YEARS = Decimal("1.38e10")  # ≈ 13,8 tỷ năm


# ------------------------------------------------------------------ định dạng số lớn
def to_decimal(x: Fraction | int) -> Decimal:
    f = Fraction(x)
    with localcontext() as ctx:
        ctx.prec = 40
        return Decimal(f.numerator) / Decimal(f.denominator)


def sci(x: Fraction | int, digits: int = 4) -> str:
    """Ký pháp khoa học 'a.bcd×10^k' cho số nguyên/phân số lớn tuỳ ý."""
    if x == 0:
        return "0"
    with localcontext() as ctx:
        ctx.prec = 40
        s = format(to_decimal(x), f".{digits}e")
    mant, exp = s.split("e")
    return f"{mant}×10^{int(exp)}"


def _num(x: float) -> str:
    """3 chữ số có nghĩa; từ 1000 trở lên thì làm tròn nguyên và nhóm nghìn (không dùng 1e+05)."""
    return f"{x:,.0f}".replace(",", "\u202f") if x >= 1000 else f"{x:.3g}"


def format_duration(seconds: Fraction) -> str:
    """Thời gian dạng dễ đọc (tiếng Việt)."""
    if seconds < 0:
        raise ValueError("thời gian âm")
    if seconds == 0:
        return "0 giây"
    if seconds < Fraction(1, 1000):
        return f"{float(seconds * 1_000_000):.3g} µs"
    if seconds < 1:
        return f"{float(seconds * 1000):.3g} ms"
    if seconds < 60:
        return f"{float(seconds):.3g} giây"
    if seconds < 3600:
        return f"{float(seconds / 60):.3g} phút"
    if seconds < 86_400:
        return f"{float(seconds / 3600):.3g} giờ"
    if seconds < SECONDS_PER_YEAR:
        return f"{float(seconds / 86_400):.3g} ngày"
    years = seconds / SECONDS_PER_YEAR
    if years < 1_000_000:
        return f"{_num(float(years))} năm"
    txt = f"{sci(years, 3)} năm"
    ratio = to_decimal(years) / UNIVERSE_AGE_YEARS
    if ratio >= 1:
        txt += f" (≈ {sci(Fraction(ratio), 2)} lần tuổi vũ trụ)"
    return txt


@dataclass(frozen=True)
class TimeEstimate:
    guesses: int
    rate: Fraction  # số lần thử mỗi giây
    worst_seconds: Fraction  # dò hết không gian: N / v
    expected_seconds: Fraction  # mục tiêu chọn đều: (N + 1) / (2v)
    worst_human: str
    expected_human: str
    worst_sci_seconds: str
    expected_sci_seconds: str


def estimate_bruteforce_time(space_size: int, guesses_per_second: float | int | Fraction) -> TimeEstimate:
    """Ước lượng thời gian dò vét cạn không gian ``space_size`` với tốc độ v lần thử/giây.

    * Trường hợp xấu nhất: duyệt hết = N/v.
    * Kỳ vọng (mật khẩu đích chọn đều trong N khả năng, duyệt không lặp): (N+1)/(2v).
    Dùng số hữu tỉ chính xác để tránh tràn dấu phẩy động với N cỡ 10^250.
    """
    if space_size < 0:
        raise PolicyError("Không gian tìm kiếm phải ≥ 0.")
    try:
        rate = Fraction(guesses_per_second)
    except (TypeError, ValueError, OverflowError) as e:
        raise PolicyError("Tốc độ thử phải là một số hữu hạn.") from e
    if rate <= 0:
        raise PolicyError("Tốc độ thử (lần/giây) phải > 0.")
    worst = Fraction(space_size) / rate
    expected = Fraction(space_size + 1, 2) / rate if space_size > 0 else Fraction(0)
    return TimeEstimate(
        guesses=space_size,
        rate=rate,
        worst_seconds=worst,
        expected_seconds=expected,
        worst_human=format_duration(worst),
        expected_human=format_duration(expected),
        worst_sci_seconds=sci(worst),
        expected_sci_seconds=sci(expected),
    )


# ------------------------------------------------------------------ so sánh hai chính sách
@dataclass(frozen=True)
class LengthRow:
    length: int
    count_a: int
    count_b: int


@dataclass(frozen=True)
class Comparison:
    a: CountResult
    b: CountResult
    time_a: TimeEstimate
    time_b: TimeEstimate
    stronger: str  # "A" | "B" | "equal"
    delta_bits: float | None  # H_A − H_B (bit); None nếu một bên rỗng
    log2_ratio: float | None  # log₂(N_A / N_B)
    ratio_sci: str | None  # N_A / N_B, ký pháp khoa học
    rows: tuple[LengthRow, ...]


def compare_policies(
    a: Policy,
    b: Policy,
    guesses_per_second: float | int | Fraction,
    *,
    max_states: int = 200_000,
    max_work: int = 60_000_000,
) -> Comparison:
    """So sánh số mật khẩu, entropy và thời gian dò vét cạn của hai chính sách."""
    ca = count_policy(a, max_states=max_states, max_work=max_work)
    cb = count_policy(b, max_states=max_states, max_work=max_work)
    ta = estimate_bruteforce_time(ca.total, guesses_per_second)
    tb = estimate_bruteforce_time(cb.total, guesses_per_second)
    stronger = "A" if ca.total > cb.total else "B" if cb.total > ca.total else "equal"
    delta = ratio_log = ratio_s = None
    if ca.total > 0 and cb.total > 0:
        ha, hb = entropy_bits(ca.total), entropy_bits(cb.total)
        assert ha is not None and hb is not None
        delta = ha - hb
        ratio_log = math.log2(ca.total) - math.log2(cb.total)
        ratio_s = sci(Fraction(ca.total, cb.total))
    lengths = sorted(set(ca.by_length) | set(cb.by_length))
    rows = tuple(LengthRow(l, ca.by_length.get(l, 0), cb.by_length.get(l, 0)) for l in lengths)
    return Comparison(ca, cb, ta, tb, stronger, delta, ratio_log, ratio_s, rows)


# ------------------------------------------------------------------ T1: mức giảm do bắt buộc lớp
@dataclass(frozen=True)
class ReductionRow:
    length: int
    baseline: int  # |Σ|^ℓ (chỉ quy định độ dài)
    count: int  # N_R(ℓ)
    lost: int  # baseline − count
    lost_fraction: Fraction  # lost / baseline
    bits_lost: float | None  # log₂(baseline / count)
    lower_bound: Fraction  # max_j (1 − p_j)^ℓ ≤ lost_fraction
    upper_bound: Fraction  # min(1, Σ_j (1 − p_j)^ℓ) ≥ lost_fraction


def reduction_report(policy: Policy) -> list[ReductionRow]:
    """Với mỗi ℓ: số mật khẩu mất đi so với chính sách chỉ quy định độ dài.

    Cận (docs/proofs.md §1.3), p_j = |C_j|/|Σ|, j ∈ R:
        max_j (1−p_j)^ℓ  ≤  1 − N_R(ℓ)/|Σ|^ℓ  ≤  min(1, Σ_j (1−p_j)^ℓ).
    Chỉ xét ràng buộc độ dài + lớp bắt buộc (bỏ max_run/xâu cấm).
    """
    base_policy = policy.class_only()
    by = count_by_length_ie(base_policy)
    total = policy.size
    req = policy.required_indices
    rows: list[ReductionRow] = []
    for l in sorted(by):
        baseline = total**l
        n = by[l]
        lost = baseline - n
        ps = [Fraction(total - policy.class_sizes[j], total) for j in req]  # 1 − p_j
        lower = max((q**l for q in ps), default=Fraction(0))
        upper = min(Fraction(1), sum((q**l for q in ps), Fraction(0)))
        bits = None if n == 0 else math.log2(baseline) - math.log2(n)
        rows.append(ReductionRow(l, baseline, n, lost, Fraction(lost, baseline), bits, lower, upper))
    return rows
