import random, itertools, math, pytest
from passaudit.pins import pattern_counts, pattern_counts_brute, SKIP, pin_count



def test_android_patterns_389112():
    c = pattern_counts(9)
    assert sum(c[l] for l in range(4, 10)) == 389112
    assert c[1] == 9 and c[2] == 56 and c[9] == 140704
    assert sum(c.values()) == 9 + 56 + 320 + 389112
    assert pattern_counts_brute(9) == c


def test_skip_table():
    assert SKIP[0][2] == 1 and SKIP[0][8] == 4 and SKIP[0][1] == -1 and SKIP[1][7] == 4


def test_pins_exact():
    assert pin_count(4) == 10000 and pin_count(6) == 10 ** 6 and pin_count(3, 2) == 8
    pts = {(a, b): m for a, b, m in [(0, 2, 1), (3, 5, 4), (6, 8, 7), (0, 6, 3), (1, 7, 4), (2, 8, 5), (0, 8, 4), (2, 6, 4)]}
    for a in range(9):
        for b in range(9):
            exp = pts.get((a, b), pts.get((b, a), -1))
            assert SKIP[a][b] == exp, (a, b)
    assert pattern_counts(3) == {1: 9, 2: 56, 3: 320}

