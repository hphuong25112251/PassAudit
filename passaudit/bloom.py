"""F6/T4: Bloom filter (no false negatives) + sizing and theoretical FPR."""
from __future__ import annotations
from math import ceil, exp, log
import hashlib


def optimal_params(n: int, p: float):
    m = ceil(-n * log(p) / (log(2) ** 2)); k = max(1, round(m / n * log(2)))
    return m, k


def theoretical_fpr(n: int, m: int, k: int) -> float:
    """Approximation (1 - e^{-kn/m})^k (exact value is slightly larger: T4)."""
    return (1 - exp(-k * n / m)) ** k


def exact_fpr_model(n: int, m: int, k: int) -> float:
    """Same with the exact zero-bit probability (1-1/m)^{kn}."""
    return (1 - (1 - 1 / m) ** (k * n)) ** k


class Bloom:
    def __init__(self, m_bits: int, k: int):
        self.m, self.k = m_bits, k
        self.bits = bytearray((m_bits + 7) // 8)
        self.n = 0

    def _idx(self, item: str):
        d = hashlib.sha256(item.encode("utf8")).digest()  # same scheme in web/JS
        h1 = int.from_bytes(d[:8], "little"); h2 = int.from_bytes(d[8:16], "little") | 1
        return ((h1 + i * h2) % self.m for i in range(self.k))  # Kirsch-Mitzenmacher

    def add(self, item: str):
        for i in self._idx(item): self.bits[i >> 3] |= 1 << (i & 7)
        self.n += 1

    def __contains__(self, item: str) -> bool:
        return all(self.bits[i >> 3] >> (i & 7) & 1 for i in self._idx(item))

    def size_bytes(self): return len(self.bits)
