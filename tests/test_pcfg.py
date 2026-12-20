import random, itertools, math, pytest
from passaudit.pcfg import PCFG, parse

def _pcfg():
    corpus = ["pass12", "pass12", "pass1", "love1", "love12!", "love12!", "abc12", "abc1!", "Pass12", "x9", "pass12", "love1"]
    return PCFG().train(corpus)


def test_pcfg_parse():
    assert parse("Pass12!!") == [("L", "Pass"), ("D", "12"), ("S", "!!")]


def test_pcfg_enumeration_total_prob_one_unique_nonincreasing():
    G = _pcfg(); lst = list(G.guesses())
    assert abs(sum(q for _, q in lst) - 1) < 1e-12
    assert len({w for w, _ in lst}) == len(lst)
    assert all(lst[i][1] >= lst[i + 1][1] * (1 - 1e-12) for i in range(len(lst) - 1))
    assert all(abs(G.prob(w) - q) < 1e-15 for w, q in lst)


def test_pcfg_mc_rank_unbiased_vs_exact():
    G = _pcfg(); sp = G.sample_probs(200000, seed=5)
    for pw in ["pass12", "love12!", "abc1!", "x9", "Pass12"]:
        est, se = G.estimate_rank(pw, sp); ex = G.exact_rank(pw)
        assert abs(est - ex) <= 4 * se + 1e-9, (pw, est, se, ex)
    assert G.estimate_rank("zzz", sp) is None and G.exact_rank("zzz") is None


def test_pcfg_sampler_matches_probabilities():
    G = _pcfg(); rng = random.Random(1); N = 60000; cnt = {}
    for _ in range(N):
        s = G.sample(rng); cnt[s] = cnt.get(s, 0) + 1
    for w, q in G.guesses():
        assert abs(cnt.get(w, 0) / N - q) < 4 * (q * (1 - q) / N) ** .5 + 1e-4

