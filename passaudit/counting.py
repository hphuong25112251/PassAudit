"""F1/T1: exact count of strings that contain >=1 char of every class (inclusion-exclusion)."""
from __future__ import annotations
from itertools import combinations, product
from math import log2
import re

# Real character classes (ASCII printable): 26+26+10+33 = 95 chars.
LOWER = "abcdefghijklmnopqrstuvwxyz"
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGIT = "0123456789"
SYMBOL = "".join(chr(c) for c in range(33, 127) if not chr(c).isalnum())  # 32 symbols
SPACE = " "
CLASSES = {"lower": LOWER, "upper": UPPER, "digit": DIGIT, "symbol": SYMBOL}


def count_length(sizes: list[int], required: list[int], l: int) -> int:
    """N(l): strings of length l over alphabet = disjoint union of classes with the given
    `sizes`, containing >=1 char from each class whose index is in `required`.
    N(l) = sum_{J subset R} (-1)^|J| (|S| - sum_{j in J}|C_j|)^l   (T1).
    Subsets are grouped by (|J|, sum) so cost is polynomial for repeated sizes; here
    m<=~8 so plain 2^m enumeration is exact and fast."""
    total = sum(sizes)
    res = 0
    r = len(required)
    for k in range(r + 1):
        for J in combinations(required, k):
            res += (-1) ** k * (total - sum(sizes[j] for j in J)) ** l
    return res


def count_policy(sizes, required, lmin, lmax) -> int:
    return sum(count_length(sizes, required, l) for l in range(lmin, lmax + 1))


def entropy_bits(n: int) -> float:
    """log2 of the number of valid passwords (uniform choice). Exact for big ints."""
    if n <= 0:
        return float("-inf")
    # log2 of a huge int without float overflow
    b = n.bit_length()
    if b <= 1000:
        return log2(n)
    shift = b - 60
    return shift + log2(n >> shift)


def brute_count(classes: list[str], required: list[int], lmin: int, lmax: int) -> int:
    """Brute-force oracle for tiny alphabets."""
    alpha = "".join(classes)
    cls_of = {}
    for i, c in enumerate(classes):
        for ch in c:
            cls_of[ch] = i
    need = set(required)
    cnt = 0
    for l in range(lmin, lmax + 1):
        for t in product(alpha, repeat=l):
            if need <= {cls_of[ch] for ch in t}:
                cnt += 1
    return cnt


# ---------- F2: compare + brute-force time ----------
_UNITS = [("năm", 365.25 * 86400), ("ngày", 86400), ("giờ", 3600), ("phút", 60), ("giây", 1)]


def human_time(seconds) -> str:
    if seconds < 1:
        return f"{float(seconds):.3g} giây"
    for name, s in _UNITS:
        if seconds >= s:
            v = seconds / s
            if name == "năm" and v >= 1e6:
                return f"{float(v):.3e} năm"
            return f"{float(v):.3g} {name}"
    return f"{float(seconds):.3g} giây"


def exhaustive_time_seconds(n: int, rate: float, average: bool = False) -> float:
    """Time to try all n candidates at `rate` guesses/s (worst case; /2 on average)."""
    t = n / rate
    return t / 2 if average else t


def compare_policies(a: dict, b: dict, rate: float) -> dict:
    """Each policy: {sizes, required, lmin, lmax}. Returns counts, entropy, times, ratio."""
    out: dict = {}
    for name, p in (("A", a), ("B", b)):
        n = count_policy(p["sizes"], p["required"], p["lmin"], p["lmax"])
        out[name] = {"count": n, "entropy_bits": entropy_bits(n),
                     "time_s": exhaustive_time_seconds(n, rate)}
        out[name]["time_h"] = human_time(out[name]["time_s"])
    out["ratio_A_over_B"] = out["A"]["count"] / out["B"]["count"] if out["B"]["count"] < 10**300 else None
    out["entropy_diff_bits"] = out["A"]["entropy_bits"] - out["B"]["entropy_bits"]
    return out
