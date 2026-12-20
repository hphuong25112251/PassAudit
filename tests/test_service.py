import random, itertools, math, pytest
from passaudit.service import policy_report



def test_service_matches_book_and_validates():
    r = policy_report(["lower", "upper", "digit", "symbol"], [], 8, 8, 1e10)
    assert r["count"] == "6095689385410816"
    r2 = policy_report(["lower", "upper", "digit", "symbol"], ["lower", "upper", "digit", "symbol"], 8, 8, 1e10)
    assert r2["count"] == "2807657387458560"
    for bad in [dict(classes=["x"], required=[], lmin=8, lmax=8, rate=1),
                dict(classes=[], required=[], lmin=8, lmax=8, rate=1),
                dict(classes=["lower"], required=[], lmin=9, lmax=8, rate=1),
                dict(classes=["lower"], required=[], lmin=1, lmax=999, rate=1),
                dict(classes=["lower"], required=[], lmin=1, lmax=2, rate=0),
                dict(classes=["lower"], required=["digit"], lmin=1, lmax=2, rate=1)]:
        with pytest.raises(ValueError): policy_report(**bad)

