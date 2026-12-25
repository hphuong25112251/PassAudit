"""Sinh ngẫu nhiên *đều* trong tập mật khẩu hợp lệ theo số đếm trên ô-tô-mát (F4, T3).

Thuật toán (docs/proofs.md §3)
  1. Tiền xử lý B[k][q] = số xâu độ dài k được chấp nhận khi xuất phát từ trạng thái q
     (B[0][q] = [q ∈ F], B[k][q] = Σ_{(q',w)} w·B[k−1][q']). Khi đó N(ℓ) = B[ℓ][q₀].
  2. Chọn độ dài ℓ với xác suất N(ℓ) / Σ_ℓ' N(ℓ').
  3. Từ q (còn k ký tự), chọn cung (q→q', trọng số w) với xác suất w·B[k−1][q'] / B[k][q],
     rồi chọn đều một trong w ký tự của cung.
Xác suất sinh một xâu hợp lệ x bằng tích các tỉ số B[k−1][q']/B[k][q] (các w triệt tiêu) —
tích thu gọn thành B[0][q_cuối]/B[ℓ][q₀] = 1/N(ℓ), nhân với N(ℓ)/ΣN ⇒ 1/ΣN với mọi x.

Bộ lấy mẫu loại bỏ (rejection) để so sánh: lấy đều từ ⊔_ℓ Σ^ℓ rồi kiểm tra hợp lệ;
số lần thử kỳ vọng = |⊔Σ^ℓ| / |L(P)|.
"""

from __future__ import annotations

import random
import secrets
from fractions import Fraction

from .automaton import ANY, OTHER, SAME, PolicyDFA, compile_policy
from .counting import count_policy
from .schema import ComplexityError, Policy, PolicyError


class EmptyPolicyError(PolicyError):
    """Không có mật khẩu nào thoả chính sách."""


class UniformSampler:
    """Lấy mẫu đều từ L(P). ``rng`` mặc định là ``secrets.SystemRandom`` (dùng thật);
    truyền ``random.Random(seed)`` để tái lập (R4) — không dùng mật khẩu sinh từ seed cố định ngoài thử nghiệm."""

    def __init__(
        self,
        policy: Policy,
        rng: random.Random | None = None,
        *,
        max_states: int = 50_000,
        max_cells: int = 8_000_000,
    ) -> None:
        self.policy = policy
        self.rng: random.Random = rng if rng is not None else secrets.SystemRandom()
        self.dfa: PolicyDFA = compile_policy(policy, max_states=max_states)
        hi = policy.max_length
        if self.dfa.n_states * (hi + 1) > max_cells:
            raise ComplexityError("Bảng đếm lùi quá lớn cho bộ sinh (giảm độ dài hoặc số trạng thái).")
        n = self.dfa.n_states
        back: list[list[int]] = [[1 if ok else 0 for ok in self.dfa.accepting]]
        for _k in range(1, hi + 1):
            prev = back[-1]
            cur = [0] * n
            for q in range(n):
                cur[q] = sum(w * prev[t] for t, w, _a, _m in self.dfa.edges[q])
            back.append(cur)
        self.back = back
        self.lengths = list(range(policy.min_length, hi + 1))
        self.length_counts = [back[l][self.dfa.start] for l in self.lengths]
        self.total = sum(self.length_counts)
        if self.total == 0:
            raise EmptyPolicyError("Không có mật khẩu nào thoả chính sách này.")

    def sample(self) -> str:
        rng = self.rng
        r = rng.randrange(self.total)
        l = self.lengths[-1]
        for length, c in zip(self.lengths, self.length_counts):
            if r < c:
                l = length
                break
            r -= c
        q = self.dfa.start
        out: list[str] = []
        last = ""
        for k in range(l, 0, -1):
            r = rng.randrange(self.back[k][q])
            chosen = None
            for t, w, a, mode in self.dfa.edges[q]:
                c = w * self.back[k - 1][t]
                if r < c:
                    chosen = (t, w, a, mode)
                    break
                r -= c
            assert chosen is not None  # tổng các c = back[k][q] > 0
            t, w, a, mode = chosen
            chars = self.dfa.atoms[a].chars
            if mode == ANY:
                ch = chars[rng.randrange(len(chars))]
            elif mode == SAME:
                ch = last
            else:  # OTHER: đều trong chars \ {last}
                j = chars.index(last)
                i = rng.randrange(len(chars) - 1)
                ch = chars[i + 1] if i >= j else chars[i]
            out.append(ch)
            last = ch
            q = t
        return "".join(out)

    def sample_many(self, n: int) -> list[str]:
        return [self.sample() for _ in range(n)]


class RejectionSampler:
    """Lấy mẫu loại bỏ: sinh đều từ ⊔_ℓ Σ^ℓ, giữ lại nếu hợp lệ."""

    def __init__(self, policy: Policy, rng: random.Random | None = None, *, max_trials: int = 2_000_000) -> None:
        self.policy = policy
        self.rng: random.Random = rng if rng is not None else secrets.SystemRandom()
        self.max_trials = max_trials
        self.lengths = list(range(policy.min_length, policy.max_length + 1))
        self.weights = [policy.size**l for l in self.lengths]
        self.universe = sum(self.weights)
        self.last_trials = 0

    def propose(self) -> str:
        r = self.rng.randrange(self.universe)
        l = self.lengths[-1]
        for length, w in zip(self.lengths, self.weights):
            if r < w:
                l = length
                break
            r -= w
        alphabet = self.policy.alphabet
        return "".join(alphabet[self.rng.randrange(len(alphabet))] for _ in range(l))

    def sample(self) -> str:
        for t in range(1, self.max_trials + 1):
            s = self.propose()
            if self.policy.is_valid(s):
                self.last_trials = t
                return s
        raise ComplexityError(f"Quá {self.max_trials} lần thử mà chưa gặp mật khẩu hợp lệ.")


def expected_rejection_trials(policy: Policy, total: int | None = None) -> Fraction | None:
    """E[số lần thử] = |⊔_ℓ Σ^ℓ| / |L(P)| (phân phối hình học); None nếu L(P) rỗng.

    ``total`` = |L(P)| nếu đã biết (tránh đếm lại)."""
    if total is None:
        total = count_policy(policy).total
    if total == 0:
        return None
    universe = sum(policy.size**l for l in range(policy.min_length, policy.max_length + 1))
    return Fraction(universe, total)
