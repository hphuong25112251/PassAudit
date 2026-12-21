import random, itertools, math, pytest
from passaudit.markov import MarkovModel, sample_probs, estimate_rank, exact_rank, rank_from_prob

def _tiny():
    corpus = ["aab", "abb", "ba", "bbb", "a", "ab", "aa", "aab", "ba", "b"]
    return MarkovModel("ab", order=1, lmax=4, delta=0.05).train(corpus)


def test_markov_probabilities_sum_to_one():
    import itertools
    M = _tiny()
    tot = sum(M.prob("".join(t)) for l in range(5) for t in itertools.product("ab", repeat=l))
    assert abs(tot - 1) < 1e-12


def test_monte_carlo_rank_unbiased_vs_exact():
    M = _tiny(); sp = sample_probs(M, 200000, seed=11)
    for pw in ["aab", "ba", "bbab", "abab", ""]:
        est, se = estimate_rank(M, pw, sp)
        ex = exact_rank(M, pw, "ab", 4)
        assert abs(est - ex) <= 4 * se + 1e-9, (pw, est, se, ex)


def test_rank_monotone_in_probability():
    M = _tiny(); sp = sample_probs(M, 50000, seed=3)
    r1, _ = estimate_rank(M, "aab", sp); r2, _ = estimate_rank(M, "babab", sp)
    assert M.prob("aab") > M.prob("babab") and r1 < r2


def test_markov_order_n_probabilities_sum_to_one():
    import itertools

    corpus = ["aab", "abb", "ba", "bbb", "a", "ab", "aa", "ba", "b"]
    for order in (1, 2, 3):
        model = MarkovModel("ab", order=order, lmax=4, delta=0.05).train(corpus)
        total = sum(
            model.prob("".join(t))
            for length in range(5)
            for t in itertools.product("ab", repeat=length)
        )
        assert abs(total - 1.0) < 1e-12


def test_rank_from_prob_edge_cases():
    mean, se = rank_from_prob(0.5, [0.5])
    assert mean == 0.0
    assert se == 0.0

