"""Đếm chính xác số mật khẩu hợp lệ bằng nguyên lý bù trừ (F1, T1).

Công thức (đề bài, mục 2): với Σ = C_1 ⊔ … ⊔ C_m và tập lớp bắt buộc R ⊆ {1..m},

    N_R(ℓ) = Σ_{J ⊆ R} (−1)^{|J|} · (|Σ| − Σ_{j∈J} |C_j|)^ℓ ,

(quy ước 0⁰ = 1: xâu rỗng "né" mọi lớp). Khi R = {1..m} đây đúng là N(ℓ) của đề bài.
Chứng minh: docs/proofs.md §1; hình thức hoá Lean 4: lean/PassAudit/InclusionExclusion.lean.

Tối ưu (so với duyệt 2^|R| tập con): nhóm các tập J theo tổng kích thước s = Σ_{j∈J}|C_j|;
hệ số có dấu c(s) = Σ_{J: tổng=s} (−1)^{|J|} tính bằng quy hoạch động trên các tổng,
nên N_R(ℓ) = Σ_s c(s)·(|Σ|−s)^ℓ chỉ còn (số tổng phân biệt) số hạng.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import combinations
from typing import Any, Sequence

from .schema import ComplexityError, Policy, PolicyError


@dataclass(frozen=True)
class CountResult:
    """Kết quả đếm cho một chính sách."""

    by_length: dict[int, int]
    total: int
    entropy_bits: float | None
    method: str
    n_states: int | None = None
    n_edges: int | None = None

    @property
    def lengths(self) -> list[int]:
        return sorted(self.by_length)


def entropy_bits(n: int) -> float | None:
    """H = log₂ n (bit) khi mật khẩu chọn đều trong n khả năng; None nếu n = 0."""
    if n < 0:
        raise ValueError("số đếm không âm")
    if n == 0:
        return None
    return math.log2(n)


# --------------------------------------------------------------------------- IE
def subset_sum_coefficients(sizes: Sequence[int]) -> dict[int, int]:
    """c(s) = Σ_{J: Σ_{j∈J} sizes[j] = s} (−1)^{|J|}  (bỏ các hệ số bằng 0).

    Quy hoạch động: thêm lần lượt từng lớp, c'(s) = c(s) − c(s − size).
    """
    coef: dict[int, int] = {0: 1}
    for sz in sizes:
        new = dict(coef)
        for s, c in coef.items():
            new[s + sz] = new.get(s + sz, 0) - c
        coef = {s: c for s, c in new.items() if c != 0}
    return coef


def count_ie_length(total: int, required_sizes: Sequence[int], length: int) -> int:
    """N_R(ℓ) bằng công thức bù trừ đã nhóm theo tổng kích thước."""
    if length < 0:
        raise PolicyError("Độ dài phải ≥ 0.")
    coef = subset_sum_coefficients(required_sizes)
    return sum(c * (total - s) ** length for s, c in coef.items())


def count_ie_naive(total: int, required_sizes: Sequence[int], length: int) -> int:
    """Phiên bản "trước tối ưu": duyệt đủ 2^|R| tập con (dùng để đối chứng và benchmark)."""
    r = len(required_sizes)
    acc = 0
    for k in range(r + 1):
        for J in combinations(range(r), k):
            acc += (-1) ** k * (total - sum(required_sizes[j] for j in J)) ** length
    return acc


def _powers_table(base: int, lo: int, hi: int) -> list[int]:
    """[base^lo, …, base^hi] bằng nhân dần."""
    cur = base**lo
    out = [cur]
    for _ in range(lo, hi):
        cur *= base
        out.append(cur)
    return out


def count_by_length_ie(policy: Policy) -> dict[int, int]:
    """N(ℓ) với ℓ ∈ [l_min, l_max] — chỉ xét ràng buộc độ dài + lớp bắt buộc."""
    total = policy.size
    req_sizes = [policy.class_sizes[i] for i in policy.required_indices]
    coef = subset_sum_coefficients(req_sizes)
    lo, hi = policy.min_length, policy.max_length
    acc = [0] * (hi - lo + 1)
    for s, c in coef.items():
        for k, pw in enumerate(_powers_table(total - s, lo, hi)):
            acc[k] += c * pw
    return {lo + k: v for k, v in enumerate(acc)}


def ie_explain(policy: Policy, length: int, max_subset_terms: int = 64) -> dict[str, Any]:
    """Các số hạng bù trừ cho một độ dài ℓ (phục vụ giải thích trên giao diện, R6).

    Nếu 2^|R| ≤ max_subset_terms: liệt kê từng tập J; ngược lại liệt kê theo tổng kích thước.
    Tổng đại số của các ``value`` luôn bằng N_R(ℓ).
    """
    req = policy.required_indices
    sizes = policy.class_sizes
    total = policy.size
    terms: list[dict[str, Any]] = []
    grouped = 2 ** len(req) > max_subset_terms
    if not grouped:
        for k in range(len(req) + 1):
            for J in combinations(req, k):
                s = sum(sizes[j] for j in J)
                terms.append(
                    {
                        "subset": [policy.classes[j].name for j in J],
                        "sign": (-1) ** k,
                        "removed": s,
                        "base": total - s,
                        "value": (-1) ** k * (total - s) ** length,
                    }
                )
    else:
        for s, c in sorted(subset_sum_coefficients([sizes[j] for j in req]).items()):
            terms.append(
                {
                    "subset": None,
                    "sign": c,
                    "removed": s,
                    "base": total - s,
                    "value": c * (total - s) ** length,
                }
            )
    return {
        "length": length,
        "alphabet_size": total,
        "grouped": grouped,
        "terms": terms,
        "result": sum(t["value"] for t in terms),
        "unconstrained": total**length,
    }


# ----------------------------------------------------------------------- API chung
def count_policy(
    policy: Policy,
    *,
    method: str = "auto",
    max_states: int = 200_000,
    max_work: int = 60_000_000,
) -> CountResult:
    """Đếm số mật khẩu hợp lệ của chính sách theo từng độ dài và tổng.

    method:
      * ``"ie"``     — công thức bù trừ (chỉ khi không có max_run/forbidden);
      * ``"dfa"``    — ô-tô-mát tích, duyệt vectơ (O(ℓ·|E|));
      * ``"matpow"`` — ô-tô-mát tích + lũy thừa nhanh ma trận (O(|Q|³ log ℓ) mỗi độ dài);
      * ``"auto"``   — ``ie`` nếu được, ngược lại ``dfa``.
    """
    from . import automaton  # tránh vòng import

    if method not in ("auto", "ie", "dfa", "matpow"):
        raise PolicyError(f"Phương pháp đếm không hợp lệ: {method!r}")
    if method == "auto":
        method = "dfa" if policy.has_extra_constraints else "ie"
    if method == "ie":
        if policy.has_extra_constraints:
            raise PolicyError(
                "Công thức bù trừ thuần chỉ áp dụng khi không có max_run/xâu cấm; dùng method='dfa'."
            )
        by = count_by_length_ie(policy)
        return CountResult(by, sum(by.values()), entropy_bits(sum(by.values())), "ie")
    dfa = automaton.compile_policy(policy, max_states=max_states)
    lo, hi = policy.min_length, policy.max_length
    if method == "dfa":
        if dfa.n_edges * (hi + 1) > max_work:
            raise ComplexityError(
                f"Ô-tô-mát có {dfa.n_states} trạng thái, {dfa.n_edges} cung; "
                f"với ℓ ≤ {hi} vượt ngân sách tính toán ({max_work} bước)."
            )
        counts = automaton.forward_counts(dfa, hi)
        by = {l: counts[l] for l in range(lo, hi + 1)}
    else:
        by = {l: automaton.count_matpow(dfa, l) for l in range(lo, hi + 1)}
    tot = sum(by.values())
    return CountResult(by, tot, entropy_bits(tot), method, dfa.n_states, dfa.n_edges)
