import random, itertools, math, pytest
from passaudit.counting import *
from passaudit.automaton import PolicyAutomaton

SMALL = ["ab", "AB", "01"]  # |Sigma|=6, 3 classes


def test_automaton_equals_formula_and_brute():
    classes = SMALL
    A = PolicyAutomaton(classes, required=[0, 1, 2])
    sizes = [2, 2, 2]
    for l in range(1, 8):
        assert A.count_lengths(7)[l] == count_length(sizes, [0, 1, 2], l)


def test_automaton_run_and_forbidden_vs_brute():
    classes = ["ab", "AB", "01"]
    A = PolicyAutomaton(classes, required=[0, 2], max_run=2, forbidden=["ab", "B0"])
    alpha = "".join(classes)
    for l in range(1, 7):
        bf = sum(1 for t in itertools.product(alpha, repeat=l) if A.valid("".join(t)))
        assert A.count_lengths(6)[l] == bf


def test_matrix_power_equals_dp():
    A = PolicyAutomaton(["abc", "XYZ", "09"], required=[0, 1, 2], max_run=2, forbidden=["abc"])
    for l in (1, 5, 12): assert A.count_matrix_power(l) == A.count_lengths(12)[l]


def test_sampler_uniform_chi2():
    A = PolicyAutomaton(["ab", "AB", "0"], required=[0, 1], max_run=2, forbidden=["aA"])
    l = 4; alpha = "".join(A.classes)
    valid = ["".join(t) for t in itertools.product(alpha, repeat=l) if A.valid("".join(t))]
    assert len(valid) == A.count_lengths(l)[l]
    rng = random.Random(7); N = 40 * len(valid); cnt = dict.fromkeys(valid, 0)
    comp = A._suffix(l)
    for _ in range(N):
        s = A.sample(l, rng, comp); assert s in cnt; cnt[s] += 1
    e = N / len(valid); chi2 = sum((c - e) ** 2 / e for c in cnt.values()); df = len(valid) - 1
    # Wilson-Hilferty 99.9% critical value
    crit = df * (1 - 2 / (9 * df) + 3.09 * math.sqrt(2 / (9 * df))) ** 3
    assert chi2 < crit, (chi2, crit)



def test_empty_forbidden_pattern_rejected():
    with pytest.raises(ValueError):
        PolicyAutomaton(["ab"], [], None, [""])
    assert PolicyAutomaton(["ab"], [], None, []).count_lengths(2) == [1, 2, 4]
