"""T2/T3: policy automaton (required classes x max-run x forbidden substrings via Aho-Corasick),
exact counting by DP / matrix power, uniform sampling by completion counts."""
from __future__ import annotations
import random
from collections import deque


class AhoCorasick:
    def __init__(self, patterns: list[str]):
        self.goto: list = [dict()]; self.fail = [0]; self.out = [False]
        for p in patterns:
            s = 0
            for ch in p:
                if ch not in self.goto[s]:
                    self.goto.append(dict()); self.fail.append(0); self.out.append(False)
                    self.goto[s][ch] = len(self.goto) - 1
                s = self.goto[s][ch]
            self.out[s] = True
        q = deque(self.goto[0].values())
        while q:
            s = q.popleft()
            for ch, t in self.goto[s].items():
                f = self.fail[s]
                while f and ch not in self.goto[f]:
                    f = self.fail[f]
                self.fail[t] = self.goto[f].get(ch, 0) if self.goto[f].get(ch, 0) != t else 0
                self.out[t] = self.out[t] or self.out[self.fail[t]]
                q.append(t)

    def step(self, s: int, ch: str) -> int:
        while s and ch not in self.goto[s]:
            s = self.fail[s]
        return self.goto[s].get(ch, 0)

    @property
    def n(self): return len(self.goto)


class PolicyAutomaton:
    """classes: list of strings (disjoint). required: class indices. max_run: r (None = off).
    forbidden: substrings that must not occur (case-sensitive).
    State = (mask, ac, lastgroup, run). Alphabet is compressed into groups: every char that
    occurs in a forbidden pattern is its own group; the other chars of one class form one group
    (they behave identically) -> counting is exact with multiplicities."""

    def __init__(self, classes, required=(), max_run=None, forbidden=()):
        self.classes = classes; self.required = tuple(required)
        self.max_run = max_run; self.forbidden = list(forbidden)
        if any(f == "" for f in self.forbidden):
            raise ValueError("chuỗi cấm rỗng: mọi xâu đều chứa xâu rỗng nên sẽ cấm tất cả; hãy bỏ mục rỗng")
        self.ac = AhoCorasick(self.forbidden)
        rel = set("".join(self.forbidden))
        self.groups = []  # (class_idx, chars list)
        for ci, cs in enumerate(classes):
            others = [c for c in cs if c not in rel]
            for c in cs:
                if c in rel:
                    self.groups.append((ci, [c]))
            if others:
                self.groups.append((ci, others))
        self.full = 0
        for c in self.required:
            self.full |= 1 << c
        self.start = (0, 0, -1, 0)

    def _trans(self, st):
        mask, ac, lg, run = st
        for gi, (ci, chars) in enumerate(self.groups):
            nm = mask | (1 << ci)
            nac = self.ac.step(ac, chars[0])
            if self.ac.out[nac]:
                continue
            if gi == lg:
                if run + 1 <= (self.max_run or 10**9):
                    yield (nm, nac, gi, run + 1), 1, "same"
                if len(chars) > 1:
                    yield (nm, nac, gi, 1), len(chars) - 1, "diff"
            else:
                yield (nm, nac, gi, 1), len(chars), "new"

    def accepting(self, st) -> bool:
        return (st[0] & self.full) == self.full

    def count_lengths(self, lmax: int) -> list[int]:
        """Return a[l] = #accepted strings of length l, l=0..lmax (DP over reachable states)."""
        cur = {self.start: 1}; res = [1 if self.accepting(self.start) else 0]
        cache: dict = {}
        for _ in range(lmax):
            nxt: dict = {}
            for st, c in cur.items():
                tr = cache.get(st)
                if tr is None:
                    tr = cache[st] = [(t, m) for t, m, _ in self._trans(st)]
                for t, m in tr:
                    nxt[t] = nxt.get(t, 0) + c * m
            cur = nxt
            res.append(sum(c for st, c in cur.items() if self.accepting(st)))
        return res

    def count_range(self, lmin, lmax) -> int:
        a = self.count_lengths(lmax)
        return sum(a[lmin:lmax + 1])

    # ---- matrix form  e_q0^T A^l f  (T2) ----
    def matrix_form(self):
        idx = {self.start: 0}; order = [self.start]; edges = []
        i = 0
        while i < len(order):
            st = order[i]
            for t, m, _ in self._trans(st):
                if t not in idx:
                    idx[t] = len(order); order.append(t)
                edges.append((idx[st], idx[t], m))
            i += 1
        n = len(order)
        A = [[0] * n for _ in range(n)]
        for u, v, m in edges:
            A[u][v] += m
        f = [1 if self.accepting(s) else 0 for s in order]
        return A, f

    def count_matrix_power(self, l: int) -> int:
        A, f = self.matrix_form(); n = len(A)

        def mul(X, Y):
            Yt = list(zip(*Y))
            return [[sum(a * b for a, b in zip(r, c) if a and b) for c in Yt] for r in X]
        R = [[int(i == j) for j in range(n)] for i in range(n)]
        P = A; e = l
        while e:  # fast exponentiation, O(|Q|^3 log l) big-int ops
            if e & 1: R = mul(R, P)
            e >>= 1
            if e: P = mul(P, P)
        return sum(R[0][j] * f[j] for j in range(n))

    # ---- T3: uniform sampling ----
    def _suffix(self, l: int):
        """comp[k][state]: number of accepted completions with exactly k more chars."""
        from functools import lru_cache
        @lru_cache(maxsize=None)
        def comp(k, st):
            if k == 0:
                return 1 if self.accepting(st) else 0
            return sum(m * comp(k - 1, t) for t, m, _ in self._trans(st))
        return comp

    def sample(self, l: int, rng: random.Random, _comp=None) -> str | None:
        comp = _comp or self._suffix(l)
        st = self.start; last = None; out: list = []
        if comp(l, st) == 0:
            return None
        for k in range(l, 0, -1):
            tr = list(self._trans(st))
            w = [m * comp(k - 1, t) for t, m, _ in tr]
            pick = rng.randrange(sum(w)); acc = 0
            for (t, m, kind), wi in zip(tr, w):
                acc += wi
                if pick < acc:
                    break
            chars = self.groups[t[2]][1]
            if kind == "same":
                ch = last
            elif kind == "diff":
                ch = rng.choice([c for c in chars if c != last])
            else:
                ch = rng.choice(chars)
            out.append(ch); st = t; last = ch
        return "".join(out)

    def rejection_sample(self, l: int, rng: random.Random, limit=10**7):
        """Baseline: draw uniform strings over the full alphabet until valid; returns (s, tries)."""
        alpha = "".join(self.classes)
        for tries in range(1, limit + 1):
            s = "".join(rng.choice(alpha) for _ in range(l))
            if self.valid(s):
                return s, tries
        return None, limit

    def valid(self, s: str) -> bool:
        cls = {}
        for i, c in enumerate(self.classes):
            for ch in c: cls[ch] = i
        mask = 0; ac = 0; run = 0; prev = None
        for ch in s:
            if ch not in cls: return False
            mask |= 1 << cls[ch]
            ac = self.ac.step(ac, ch)
            if self.ac.out[ac]: return False
            run = run + 1 if ch == prev else 1
            if self.max_run and run > self.max_run: return False
            prev = ch
        return (mask & self.full) == self.full

    def expected_retries(self, l: int) -> float:
        total = sum(len(c) for c in self.classes) ** l
        good = self.count_lengths(l)[l]
        return total / good if good else float("inf")
