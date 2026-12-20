import random, itertools, math, hashlib, pytest
from passaudit.bloom import Bloom, optimal_params, theoretical_fpr, exact_fpr_model



def test_bloom_no_false_negative_and_fpr():
    n = 20000; m, k = optimal_params(n, 0.01); b = Bloom(m, k)
    for i in range(n): b.add(f"in{i}")
    assert all(f"in{i}" in b for i in range(n))
    fp = sum(f"out{i}" in b for i in range(50000)) / 50000
    assert abs(fp - theoretical_fpr(n, m, k)) < 0.004


def test_bloom_numbers_and_layout():
    assert optimal_params(10**7, 4.587e-4)[1] == 11 and optimal_params(1000, 0.01) == (9586, 7)
    assert abs(theoretical_fpr(10**7, 160_000_000, 11) - 4.587e-4) < 1e-6
    assert abs(theoretical_fpr(1, 2, 1) - (1 - math.exp(-0.5))) < 1e-15
    assert exact_fpr_model(1, 2, 1) == 0.5 and exact_fpr_model(2, 4, 2) == (1 - (3 / 4) ** 4) ** 2
    b = Bloom(100, 3); assert b.size_bytes() == 13 and Bloom(104, 3).size_bytes() == 13 and Bloom(105, 3).size_bytes() == 14
    b.add("abc"); assert b.n == 1 and "abc" in b
    d = hashlib.sha256(b"abc").digest(); h1 = int.from_bytes(d[:8], "little"); h2 = int.from_bytes(d[8:16], "little") | 1
    idx = {(h1 + i * h2) % 100 for i in range(3)}
    assert {i for i in range(100) if b.bits[i >> 3] >> (i & 7) & 1} == idx

