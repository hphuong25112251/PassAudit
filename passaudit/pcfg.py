"""Hướng mở rộng: PCFG cho mật khẩu (Weir, Aggarwal, de Medeiros, Glodek 2009).
Mật khẩu = cấu trúc (dãy đoạn L/D/S kèm độ dài, ví dụ L8 D3 S1) + terminal cho từng đoạn.
P(pw) = P(cấu trúc) * prod P(terminal | loại, độ dài). Không làm trơn: terminal chưa gặp có xác suất 0."""
from __future__ import annotations
import bisect, heapq, itertools, random
from collections import Counter, defaultdict
from math import prod
from .markov import rank_from_prob


def seg_type(ch: str) -> str:
    return "L" if ch.isalpha() else "D" if ch.isdigit() else "S"


def parse(pw: str):
    """Maximal runs -> [(type, text)]; structure = tuple of (type, length)."""
    out = []
    for k, g in itertools.groupby(pw, key=seg_type):
        out.append((k, "".join(g)))
    return out


class PCFG:
    def __init__(self):
        self.struct: dict[tuple, float] = {}
        self.terms: dict[tuple, list[tuple[str, float]]] = {}
        self._tp: dict[tuple, dict[str, float]] = {}
        self.n = 0

    def train(self, passwords):
        sc = Counter(); tc = defaultdict(Counter)
        for pw in passwords:
            if not pw:
                continue
            segs = parse(pw)
            sc[tuple((k, len(t)) for k, t in segs)] += 1
            for k, t in segs:
                tc[(k, len(t))][t] += 1
            self.n += 1
        self.struct = {s: c / self.n for s, c in sc.items()}
        for sym, cnt in tc.items():
            tot = sum(cnt.values())
            lst = sorted(((t, c / tot) for t, c in cnt.items()), key=lambda x: (-x[1], x[0]))
            self.terms[sym] = lst; self._tp[sym] = dict(lst)
        self._struct_list = sorted(self.struct.items(), key=lambda x: (-x[1], x[0]))
        self._struct_cum = list(itertools.accumulate(p for _, p in self._struct_list))
        self._term_cum = {s: list(itertools.accumulate(p for _, p in l)) for s, l in self.terms.items()}
        return self

    def prob(self, pw: str) -> float:
        if not pw:
            return 0.0
        segs = parse(pw); st = tuple((k, len(t)) for k, t in segs)
        p = self.struct.get(st, 0.0)
        for (k, t), sym in zip(segs, st):
            p *= self._tp[sym].get(t, 0.0) if sym in self._tp else 0.0
        return p

    def sample(self, rng: random.Random) -> str:
        i = min(bisect.bisect_right(self._struct_cum, rng.random() * self._struct_cum[-1]), len(self._struct_list) - 1)
        st = self._struct_list[i][0]; out = []
        for sym in st:
            cum = self._term_cum[sym]
            j = min(bisect.bisect_right(cum, rng.random() * cum[-1]), len(cum) - 1)
            out.append(self.terms[sym][j][0])
        return "".join(out)

    def guesses(self, limit: int | None = None):
        """Yield (password, prob) in non-increasing probability (Weir's pivot / priority-queue method).
        Each string is produced once because its parse (hence structure) is unique."""
        heap: list = []; cnt = itertools.count()

        def p_of(st, ps, idx):
            return ps * prod(self.terms[s][i][1] for s, i in zip(st, idx))
        for st, ps in self.struct.items():
            idx = (0,) * len(st)
            heapq.heappush(heap, (-p_of(st, ps, idx), next(cnt), st, ps, idx, 0))
        n = 0
        while heap and (limit is None or n < limit):
            negp, _, st, ps, idx, pivot = heapq.heappop(heap)
            yield "".join(self.terms[s][i][0] for s, i in zip(st, idx)), -negp
            n += 1
            for j in range(pivot, len(st)):
                if idx[j] + 1 < len(self.terms[st[j]]):
                    nidx = idx[:j] + (idx[j] + 1,) + idx[j + 1:]
                    heapq.heappush(heap, (-p_of(st, ps, nidx), next(cnt), st, ps, nidx, j))

    def exact_rank(self, pw: str, limit: int = 10**7):
        """#strings with probability strictly greater than P(pw) by enumeration; None if P(pw)=0
        or the limit is reached first (oracle for small models)."""
        p = self.prob(pw)
        if p == 0.0:
            return None
        thr = p * (1 + 1e-12); c = 0
        for _, q in self.guesses(limit):
            if q > thr:
                c += 1
            else:
                return c
        return None

    def sample_probs(self, m: int, seed: int = 2026):
        rng = random.Random(seed)
        return [self.prob(self.sample(rng)) for _ in range(m)]

    def estimate_rank(self, pw: str, sample_p: list[float]):
        p = self.prob(pw)
        return None if p == 0.0 else rank_from_prob(p, sample_p)
