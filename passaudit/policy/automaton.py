"""Ô-tô-mát tích của chính sách và đếm bằng ma trận chuyển (T2).

Biên dịch chính sách P thành DFA tích của ba thành phần
  (1) *lớp bắt buộc*: mặt nạ m_R bit — lớp nào trong R đã xuất hiện;
  (2) *giới hạn lặp* r: (ký tự cuối, độ dài dãy lặp hiện tại ≤ r);
  (3) *xâu con cấm*: nút của ô-tô-mát Aho–Corasick (các nút "xấu" bị loại).
Trạng thái chấp nhận: mặt nạ đầy đủ. Số xâu độ dài ℓ được chấp nhận = e₀ᵀ Aˡ f
với A_pq = số ký tự đưa p tới q (định nghĩa của đề bài).

Gộp ký tự theo "nguyên tử" (lumping)
------------------------------------
Hai ký tự cùng lớp và không xuất hiện trong xâu cấm nào là *đối xứng* với mọi ràng buộc nên được
gộp thành một nguyên tử trọng số = số ký tự. Ký tự xuất hiện trong xâu cấm là nguyên tử riêng
(trọng số 1). Với giới hạn lặp, cung "cùng ký tự cuối" (trọng số 1) tách khỏi cung "ký tự khác
trong cùng nguyên tử" (trọng số |nguyên tử|−1). Đây là một phân hoạch cân bằng (equitable
partition) của DFA đầy đủ nên số đếm không đổi (docs/proofs.md §2.3). Nhờ vậy số trạng thái
không phụ thuộc |Σ| mà chỉ phụ thuộc số lớp và độ dài các xâu cấm.

Việc tối thiểu hoá Hopcroft/Aho–Corasick đầy đủ thuộc mô-đun automata của Đỗ Hoài Phương; mô-đun
này chỉ cần AC tối giản (``_AhoCorasick``) để sinh tích. Giao diện bàn giao: ``PolicyDFA``
(`adj`, `accepting`, `start`) và ``ExplicitDFA`` (bảng chuyển trên ký tự cụ thể).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from .matrix import vec_times_power
from .schema import ComplexityError, Policy

# Chế độ chọn ký tự trong một cung (phục vụ bộ lấy mẫu)
ANY, SAME, OTHER = 0, 1, 2


@dataclass(frozen=True)
class Atom:
    """Nhóm ký tự đối xứng: ``chars`` thuộc cùng lớp ``cls``."""

    chars: str
    cls: int
    special: bool  # True: ký tự đơn xuất hiện trong xâu cấm


@dataclass
class PolicyDFA:
    """DFA tích đã gộp nguyên tử; state 0 là trạng thái đầu."""

    atoms: list[Atom]
    accepting: list[bool]
    # edges[q] = [(đích, trọng số, chỉ số nguyên tử, chế độ)]
    edges: list[list[tuple[int, int, int, int]]]
    # adj[q] = [(đích, tổng trọng số)] — hàng thưa của ma trận chuyển A
    adj: list[list[tuple[int, int]]] = field(default_factory=list)
    start: int = 0

    @property
    def n_states(self) -> int:
        return len(self.accepting)

    @property
    def n_edges(self) -> int:
        return sum(len(a) for a in self.adj)

    def dense_matrix(self) -> list[list[int]]:
        n = self.n_states
        a = [[0] * n for _ in range(n)]
        for p, row in enumerate(self.adj):
            for q, w in row:
                a[p][q] += w
        return a


class _AhoCorasick:
    """Aho–Corasick tối giản trên bảng chữ cái đã gập (fold) — chỉ giữ cờ "xấu"."""

    def __init__(self, patterns: list[str]) -> None:
        self.goto: list[dict[str, int]] = [{}]
        self.bad: list[bool] = [False]
        for p in patterns:
            node = 0
            for ch in p:
                nxt = self.goto[node].get(ch)
                if nxt is None:
                    self.goto.append({})
                    self.bad.append(False)
                    nxt = len(self.goto) - 1
                    self.goto[node][ch] = nxt
                node = nxt
            self.bad[node] = True
        self.alphabet: set[str] = {ch for p in patterns for ch in p}
        self.fail = [0] * len(self.goto)
        # delta[node][ch] đầy đủ cho ch ∈ alphabet (BFS theo độ sâu)
        self.delta: list[dict[str, int]] = [dict() for _ in self.goto]
        q: deque[int] = deque()
        for ch in self.alphabet:
            self.delta[0][ch] = self.goto[0].get(ch, 0)
        for child in self.goto[0].values():
            self.fail[child] = 0
            q.append(child)
        while q:
            u = q.popleft()
            self.bad[u] = self.bad[u] or self.bad[self.fail[u]]
            for ch in self.alphabet:
                nxt = self.goto[u].get(ch)
                if nxt is not None:
                    self.fail[nxt] = self.delta[self.fail[u]][ch]
                    self.delta[u][ch] = nxt
                    q.append(nxt)
                else:
                    self.delta[u][ch] = self.delta[self.fail[u]][ch]

    def step(self, node: int, ch: str) -> int:
        return self.delta[node][ch]


def _build_ac(policy: Policy) -> _AhoCorasick | None:
    folded_sigma = {policy.fold(c) for c in policy.alphabet}
    pats = []
    for p in policy.forbidden:
        fp = policy.fold_str(p)
        if all(c in folded_sigma for c in fp):  # xâu chứa ký tự ngoài Σ không bao giờ khớp
            pats.append(fp)
    pats = sorted(set(pats))
    return _AhoCorasick(pats) if pats else None


def build_atoms(policy: Policy, ac: _AhoCorasick | None) -> list[Atom]:
    special = ac.alphabet if ac is not None else set()
    atoms: list[Atom] = []
    for ci, cc in enumerate(policy.classes):
        group = []
        for ch in cc.chars:
            if policy.fold(ch) in special:
                atoms.append(Atom(ch, ci, True))
            else:
                group.append(ch)
        if group:
            atoms.append(Atom("".join(group), ci, False))
    return atoms


def compile_policy(policy: Policy, *, max_states: int = 200_000) -> PolicyDFA:
    """Biên dịch chính sách thành DFA tích đã gộp nguyên tử."""
    ac = _build_ac(policy)
    atoms = build_atoms(policy, ac)
    req = policy.required_indices
    req_bit = {ci: 1 << k for k, ci in enumerate(req)}
    full = (1 << len(req)) - 1
    r = policy.max_run

    start = (0, 0, -1, 0)  # (nút AC, mặt nạ lớp, nguyên tử cuối, độ dài dãy lặp)
    ids: dict[tuple[int, int, int, int], int] = {start: 0}
    states = [start]
    edges: list[list[tuple[int, int, int, int]]] = []

    def target(key: tuple[int, int, int, int]) -> int:
        j = ids.get(key)
        if j is None:
            j = len(states)
            if j >= max_states:
                raise ComplexityError(
                    f"Ô-tô-mát vượt {max_states} trạng thái (bùng nổ trạng thái); "
                    "hãy giảm số lớp bắt buộc, độ dài xâu cấm hoặc max_run."
                )
            ids[key] = j
            states.append(key)
        return j

    i = 0
    while i < len(states):
        node, mask, last, run = states[i]
        es: list[tuple[int, int, int, int]] = []
        for a, atom in enumerate(atoms):
            if ac is not None and atom.special:
                nn = ac.step(node, policy.fold(atom.chars))
                if ac.bad[nn]:
                    continue  # chạm xâu cấm: loại cung này
            else:
                nn = 0
            nmask = mask | req_bit.get(atom.cls, 0)
            w = len(atom.chars)
            if r is None:
                es.append((target((nn, nmask, -1, 0)), w, a, ANY))
            elif last != a:
                es.append((target((nn, nmask, a, 1)), w, a, ANY))
            else:
                if run + 1 <= r:
                    es.append((target((nn, nmask, a, run + 1)), 1, a, SAME))
                if w > 1:
                    es.append((target((nn, nmask, a, 1)), w - 1, a, OTHER))
        edges.append(es)
        i += 1

    accepting = [s[1] == full for s in states]
    adj: list[list[tuple[int, int]]] = []
    for es in edges:
        merged: dict[int, int] = {}
        for t, w, _a, _m in es:
            merged[t] = merged.get(t, 0) + w
        adj.append(list(merged.items()))
    return PolicyDFA(atoms=atoms, accepting=accepting, edges=edges, adj=adj)


# ------------------------------------------------------------------------- đếm
def forward_counts(dfa: PolicyDFA, max_len: int, *, merged: bool = True) -> list[int]:
    """[N(0), …, N(max_len)] bằng cách duyệt vectơ v ← v·A (O(max_len·|E|)).

    ``merged=False`` dùng các cung chưa gộp trọng số (chậm hơn; chỉ để benchmark trước/sau tối ưu).
    """
    n = dfa.n_states
    acc = [q for q in range(n) if dfa.accepting[q]]
    v = [0] * n
    v[dfa.start] = 1
    out: list[int] = []
    for l in range(max_len + 1):
        out.append(sum(v[q] for q in acc))
        if l == max_len:
            break
        nv = [0] * n
        if merged:
            for s, x in enumerate(v):
                if x:
                    for t, w in dfa.adj[s]:
                        nv[t] += x * w
        else:
            for s, x in enumerate(v):
                if x:
                    for t, w, _a, _m in dfa.edges[s]:
                        nv[t] += x * w
        v = nv
    return out


def count_matpow(dfa: PolicyDFA, length: int) -> int:
    """N(ℓ) = e₀ᵀ Aˡ f bằng lũy thừa nhanh ma trận: O(|Q|³ log ℓ) phép toán số nguyên lớn."""
    a = dfa.dense_matrix()
    e0 = [0] * dfa.n_states
    e0[dfa.start] = 1
    v = vec_times_power(e0, a, length)
    return sum(x for x, ok in zip(v, dfa.accepting) if ok)


def count_range_matpow(dfa: PolicyDFA, lo: int, hi: int) -> int:
    """Σ_{ℓ=lo}^{hi} e₀ᵀ Aˡ f chỉ với *một* lũy thừa nhanh nhờ ma trận mở rộng.

    B = [[A, f], [0, 1]] ⇒ Bᵏ = [[Aᵏ, (Σ_{i<k} Aⁱ) f], [0, 1]], nên
    (e₀ᵀAˡᵒ, 0)·B^{hi−lo+1} có thành phần cuối = Σ_{ℓ=lo}^{hi} e₀ᵀAˡ f.
    """
    n = dfa.n_states
    a = dfa.dense_matrix()
    e0 = [0] * n
    e0[dfa.start] = 1
    v = vec_times_power(e0, a, lo)
    b = [row + [1 if dfa.accepting[i] else 0] for i, row in enumerate(a)]
    b.append([0] * n + [1])
    out = vec_times_power(v + [0], b, hi - lo + 1)
    return out[n]


# --------------------------------------------------------- DFA tường minh (đối chứng)
@dataclass
class ExplicitDFA:
    """DFA tích *không gộp* trên ký tự cụ thể (cho đối chứng và bàn giao cho Hopcroft).

    ``delta[q]`` là dict ký tự → trạng thái; thiếu khoá = chuyển vào trạng thái chết (bị loại).
    """

    alphabet: str
    delta: list[dict[str, int]]
    accepting: list[bool]
    start: int = 0

    @property
    def n_states(self) -> int:
        return len(self.accepting)

    def accepts(self, s: str) -> bool:
        q = self.start
        for ch in s:
            nq = self.delta[q].get(ch)
            if nq is None:
                return False
            q = nq
        return self.accepting[q]

    def dense_matrix(self) -> list[list[int]]:
        n = self.n_states
        a = [[0] * n for _ in range(n)]
        for p, d in enumerate(self.delta):
            for _ch, q in d.items():
                a[p][q] += 1
        return a

    def count_matpow(self, length: int) -> int:
        e0 = [0] * self.n_states
        e0[self.start] = 1
        v = vec_times_power(e0, self.dense_matrix(), length)
        return sum(x for x, ok in zip(v, self.accepting) if ok)


def compile_explicit(policy: Policy, *, max_states: int = 5_000) -> ExplicitDFA:
    """DFA tích đầy đủ trên ký tự cụ thể: trạng thái (nút AC, mặt nạ, ký tự cuối, dãy lặp)."""
    ac = _build_ac(policy)
    cmap = policy.class_index_map()
    req = policy.required_indices
    req_bit = {ci: 1 << k for k, ci in enumerate(req)}
    full = (1 << len(req)) - 1
    r = policy.max_run
    start = (0, 0, "", 0)
    ids = {start: 0}
    states = [start]
    delta: list[dict[str, int]] = []
    i = 0
    while i < len(states):
        node, mask, last, run = states[i]
        d: dict[str, int] = {}
        for ch in policy.alphabet:
            nn = 0
            if ac is not None:
                fc = policy.fold(ch)
                nn = ac.step(node, fc) if fc in ac.alphabet else 0
                if ac.bad[nn]:
                    continue
            nrun = (run + 1) if ch == last else 1
            if r is not None and nrun > r:
                continue
            key = (nn, mask | req_bit.get(cmap[ch], 0), ch if r is not None else "", nrun if r is not None else 0)
            j = ids.get(key)
            if j is None:
                j = len(states)
                if j >= max_states:
                    raise ComplexityError(f"DFA tường minh vượt {max_states} trạng thái.")
                ids[key] = j
                states.append(key)
            d[ch] = j
        delta.append(d)
        i += 1
    return ExplicitDFA(policy.alphabet, delta, [s[1] == full for s in states])
