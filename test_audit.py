import pytest

from aho_corasick import AhoCorasick
from markov_audit import load_samples
from patterns import audit_password, has_keyboard_run


@pytest.mark.parametrize("bad_input", ["", "   ", None, 12345, ["admin"]])
def test_audit_password_invalid_or_empty(bad_input):
    res = audit_password(bad_input)
    assert res == {"length": 0, "matches": [], "risk": "invalid_or_empty"}
    assert "raw_password" not in res


def test_audit_password_dictionary_and_leetspeak():
    res = audit_password("P@ssw0rd!")
    assert res["length"] == len("P@ssw0rd!")
    assert "dictionary" in res["matches"]
    assert "leetspeak" in res["matches"]
    assert res["risk"] in {"medium", "high"}


def test_keyboard_run_forward_and_reverse():
    assert has_keyboard_run("abcqwertyxyz") is True
    assert has_keyboard_run("9876abc") is True
    assert has_keyboard_run("x7#m9!q2") is False


def test_date_pattern_detection():
    res = audit_password("Secret_15062007")
    assert "date" in res["matches"]


def test_aho_corasick_overlapping_and_case_insensitive():
    ac = AhoCorasick(["admin", "min", "pass", "password"])
    hits = ac.search("MyADMIN_Password123")
    matched_words = {pat for _, pat in hits}
    assert {"admin", "min", "pass", "password"}.issubset(matched_words)


def test_aho_corasick_empty_and_non_string():
    ac = AhoCorasick(["admin"])
    assert ac.search("") == []
    assert ac.search(None) == []  # type: ignore[arg-type]

def test_samples_contract_no_raw_password():
    samples = load_samples("data.json")
    assert len(samples) >= 1
    for item in samples:
        pw = item["password"]
        res = audit_password(pw)
        assert set(res.keys()) == {"length", "matches", "risk"}
        if isinstance(pw, str) and pw:
            assert pw not in str(res)
