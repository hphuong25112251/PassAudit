import random, itertools, math, pytest
from passaudit.counting import *
from passaudit.counting import entropy_bits, human_time, exhaustive_time_seconds, compare_policies, count_policy

SMALL = ["ab", "AB", "01"]  # |Sigma|=6, 3 classes


def test_book_example_3_1():            # Giáo trình Ví dụ 3.1: 8 chars over 26+26+10+10 = 72
    assert 72**8 == 722_204_136_308_736


@pytest.mark.parametrize("req", [[], [0], [0, 1], [0, 1, 2]])
def test_inclusion_exclusion_vs_bruteforce(req):
    sizes = [len(c) for c in SMALL]
    for l in range(1, 7):
        assert count_length(sizes, req, l) == brute_count(SMALL, req, l, l)


def test_random_small_alphabets_property():
    rng = random.Random(1)
    for _ in range(40):
        m = rng.randint(1, 4); sizes = [rng.randint(1, 2) for _ in range(m)]
        classes = ["".join(chr(97 + 10 * i + j) for j in range(s)) for i, s in enumerate(sizes)]
        if sum(sizes) > 6: continue
        req = [i for i in range(m) if rng.random() < .6]
        lo = rng.randint(1, 3); hi = min(7, lo + rng.randint(0, 3))
        assert count_policy(sizes, req, lo, hi) == brute_count(classes, req, lo, hi)


def test_required_classes_reduce_count():     # T1 claim
    sizes = [26, 26, 10, 32]
    for l in range(4, 20):
        assert count_length(sizes, [0, 1, 2, 3], l) < sum(sizes) ** l


def test_time_estimate_known_space():
    r = compare_policies(dict(sizes=[10], required=[], lmin=4, lmax=4),
                         dict(sizes=[10], required=[], lmin=6, lmax=6), rate=1e4)
    assert r["A"]["count"] == 10**4 and r["A"]["time_s"] == 1.0 and r["B"]["time_s"] == 100.0


def test_entropy_bits_edges():
    assert entropy_bits(0) == float("-inf") and entropy_bits(-5) == float("-inf")
    assert entropy_bits(1) == 0.0 and entropy_bits(2) == 1.0 and entropy_bits(3) == math.log2(3)
    for e in (999, 1000, 1001, 1500, 4000):
        assert abs(entropy_bits(3 * 2 ** e) - (e + math.log2(3))) < 1e-9
    assert abs(entropy_bits(2 ** 1000 - 1) - 1000) < 1e-9


def test_human_time_all_units():
    assert human_time(0.5) == "0.5 giây" and human_time(1) == "1 giây" and human_time(59) == "59 giây"
    assert human_time(60) == "1 phút" and human_time(3600) == "1 giờ" and human_time(86400) == "1 ngày"
    assert human_time(365.25 * 86400) == "1 năm" and human_time(120) == "2 phút"
    assert human_time(365.25 * 86400 * 2e6) == "2.000e+06 năm"
    assert human_time(365.25 * 86400 * 5e5) == "5e+05 năm"


def test_exhaustive_and_compare():
    assert exhaustive_time_seconds(100, 10) == 10 and exhaustive_time_seconds(100, 10, True) == 5
    a = dict(sizes=[26], required=[], lmin=2, lmax=2); b = dict(sizes=[10], required=[], lmin=2, lmax=2)
    r = compare_policies(a, b, 10)
    assert r["A"]["count"] == 676 and r["B"]["count"] == 100 and r["A"]["time_s"] == 67.6
    assert r["ratio_A_over_B"] == 6.76 and abs(r["entropy_diff_bits"] - (math.log2(676) - math.log2(100))) < 1e-12
    assert r["A"]["time_h"] == human_time(67.6)



def _partitions(n, maxp=None):
    maxp = maxp or n
    if n == 0: yield (); return
    for p in range(min(n, maxp), 0, -1):
        for rest in _partitions(n - p, p): yield (p,) + rest


def test_N1_exhaustive_all_policies_sigma_le_6_len_le_7():
    """N1: mọi chính sách (mọi phân hoạch Σ thành các lớp, mọi tập lớp bắt buộc, mọi ℓ ≤ 7), |Σ| ≤ 6."""
    checked = 0
    for n in range(1, 7):
        for sizes in _partitions(n):
            lab = [i for i, s in enumerate(sizes) for _ in range(s)]    # lớp của từng ký tự
            m = len(sizes)
            for l in range(1, 8):
                hist = {}
                for w in itertools.product(lab, repeat=l):
                    mk = 0
                    for c in w: mk |= 1 << c
                    hist[mk] = hist.get(mk, 0) + 1
                for req in range(1 << m):
                    brute = sum(c for mk, c in hist.items() if mk & req == req)
                    reqs = [j for j in range(m) if req >> j & 1]
                    assert count_length(list(sizes), reqs, l) == brute, (sizes, reqs, l)
                    checked += 1
    assert checked == sum(7 * 2 ** len(p) for k in range(1, 7) for p in _partitions(k)) == 2072
