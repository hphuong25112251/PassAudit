"""F5/T5: order-n character Markov model + Monte Carlo guess-number estimator
(Dell'Amico & Filippone 2015). Model is defined on strings of length 0..lmax:
at length lmax the END symbol has probability 1, so probabilities and sampling agree."""
from __future__ import annotations
import math, random
from collections import defaultdict

END = "\x00"


class MarkovModel:
    def __init__(self, alphabet: str, order: int = 2, lmax: int = 32, delta: float = 0.01):
        self.alpha = list(alphabet) + [END]; self.n = order; self.lmax = lmax; self.delta = delta
        self.counts: dict = defaultdict(lambda: defaultdict(int)); self.tot: dict = defaultdict(int)

    def _ctx(self, s: str) -> str:
        return ("^" * self.n + s)[-self.n:] if self.n else ""

    def train(self, passwords):
        for pw in passwords:
            pw = pw[: self.lmax]
            if any(c not in self.alpha for c in pw):
                continue
            seq = pw + END if len(pw) < self.lmax else pw
            for i, ch in enumerate(seq):
                c = self._ctx(pw[:i]); self.counts[c][ch] += 1; self.tot[c] += 1
        return self

    def _p(self, ctx: str, ch: str) -> float:  # additive smoothing -> every string has p > 0
        return (self.counts[ctx][ch] + self.delta) / (self.tot[ctx] + self.delta * len(self.alpha)) if ctx in self.counts or True else 0

    def prob(self, pw: str) -> float:
        if len(pw) > self.lmax or any(c not in self.alpha for c in pw):
            return 0.0
        p = 1.0
        for i, ch in enumerate(pw):
            p *= self._p(self._ctx(pw[:i]), ch)
        if len(pw) < self.lmax:
            p *= self._p(self._ctx(pw), END)
        return p

    def log2prob(self, pw: str) -> float:
        p = self.prob(pw)
        return math.log2(p) if p > 0 else float("-inf")

    def sample(self, rng: random.Random) -> str:
        s = ""
        while len(s) < self.lmax:
            ctx = self._ctx(s); r = rng.random(); acc = 0.0
            den = self.tot[ctx] + self.delta * len(self.alpha)
            for ch in self.alpha:
                acc += (self.counts[ctx][ch] + self.delta) / den
                if r < acc:
                    break
            if ch == END:
                break
            s += ch
        return s


def sample_probs(model: MarkovModel, m: int, seed: int = 2026):
    rng = random.Random(seed)
    return [model.prob(model.sample(rng)) for _ in range(m)]


def rank_from_prob(p: float, sample_p: list[float]):
    """Unbiased estimate of #{x : P(x) > P(pw)} from samples theta_j ~ P (T5):
    mean_j [p_j > p]/p_j, with standard error. A relative tolerance 1e-12 treats float ties as ties."""
    m = len(sample_p); thr = p * (1 + 1e-12)
    if m <= 1:
        return 0.0, 0.0
    xs = [(1.0 / q if q > thr else 0.0) for q in sample_p]
    mean = sum(xs) / m
    var = sum((x - mean) ** 2 for x in xs) / (m - 1)
    return mean, math.sqrt(var / m)


def estimate_rank(model: MarkovModel, pw: str, sample_p: list[float]):
    return rank_from_prob(model.prob(pw), sample_p)


def exact_rank(model: MarkovModel, pw: str, alphabet: str, lmax: int) -> int:
    """Brute-force oracle for tiny models."""
    import itertools
    p = model.prob(pw); c = 0
    for l in range(lmax + 1):
        for t in itertools.product(alphabet, repeat=l):
            if model.prob("".join(t)) > p:
                c += 1
    return c
