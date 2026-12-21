from aho_corasick import AhoCorasick as RootAhoCorasick
from passaudit.automaton import AhoCorasick as AutomatonAhoCorasick


def test_root_aho_corasick_overlapping_and_case_insensitive():
    ac = RootAhoCorasick(["ab", "bc", "abcd"])
    hits = ac.search("AbCd")
    assert (0, "ab") in hits
    assert (1, "bc") in hits
    assert (0, "abcd") in hits


def test_root_aho_corasick_empty_and_invalid_inputs():
    ac = RootAhoCorasick(["", "abc"])
    assert ac.search("") == []
    assert ac.search(None) == []  # type: ignore[arg-type]


def test_automaton_aho_corasick_case_sensitive():
    ac = AutomatonAhoCorasick(["ab"])
    s_upper = ac.step(0, "A")
    s_upper = ac.step(s_upper, "b")
    assert ac.out[s_upper] is False

    s_lower = ac.step(0, "a")
    s_lower = ac.step(s_lower, "b")
    assert ac.out[s_lower] is True
