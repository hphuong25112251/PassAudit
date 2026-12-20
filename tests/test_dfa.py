import itertools, random, pytest
from passaudit.automaton import PolicyAutomaton
from passaudit.dfa import concrete_dfa, hopcroft, count_dfa, moore_minimize_size

CASES = [
    (["ab", "AB", "01"], [0, 1, 2], 2, []),
    (["abc", "01"], [0], None, ["ba"]),
    (["abcd", "AB", "012"], [0, 1], 1, ["ab", "A0"]),
    (["abcdefgh", "ABCD"], [], 3, ["abc"]),
]

@pytest.mark.parametrize("cls,req,run,forb", CASES)
def test_hopcroft_preserves_language_and_is_minimal(cls, req, run, forb):
    pa = PolicyAutomaton(cls, req, run, forb)
    chars, d, s, acc = concrete_dfa(pa)
    nd, ns, na, _ = hopcroft(d, s, acc)
    assert len(nd) <= len(d)
    assert count_dfa(nd, ns, na, 7) == count_dfa(d, s, acc, 7) == pa.count_lengths(7)
    assert len(nd) == moore_minimize_size(d, s, acc)          # independent oracle: same minimal size
    assert len(nd) == moore_minimize_size(nd, ns, na)          # already minimal
    # language equality on every string up to length 4
    def run_dfa(D, S, A, w):
        q = S
        for c in w: q = D[q][chars.index(c)]
        return A[q]
    for l in range(5):
        for w in itertools.product(chars, repeat=l):
            assert run_dfa(nd, ns, na, w) == run_dfa(d, s, acc, w)

def test_hopcroft_actually_merges_states():
    pa = PolicyAutomaton(["ab", "01"], [], None, [])      # no constraint: everything accepted -> 1 state
    chars, d, s, acc = concrete_dfa(pa)
    nd, ns, na, _ = hopcroft(d, s, acc)
    assert len(nd) == 1 and na == [True]
