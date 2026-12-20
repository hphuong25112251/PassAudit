import re
from typing import Any

LEET_MAP = str.maketrans({
    "@": "a", "4": "a",
    "3": "e",
    "1": "i", "!": "i",
    "0": "o",
    "5": "s", "$": "s",
    "7": "t",
})
KEYBOARD_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm", "0123456789"]
DATE_RE = re.compile(r"(?:\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b(?:19|20)\d{2}\b|\d{8})")

DEFAULT_DICT = {"password", "admin", "letmein", "qwerty", "xinchao", "iloveyou"}


def normalize_leet(text: str) -> str:
    return text.lower().translate(LEET_MAP)


def has_keyboard_run(text: str, min_len: int = 4) -> bool:
    lowered = text.lower()
    for row in KEYBOARD_ROWS:
        rev = row[::-1]
        for i in range(len(row) - min_len + 1):
            seg = row[i:i + min_len]
            rseg = rev[i:i + min_len]
            if seg in lowered or rseg in lowered:
                return True
    return False


def audit_password(password: Any, extra_words: set[str] | None = None) -> dict[str, Any]:
    if not isinstance(password, str) or not password.strip():
        return {"length": 0, "matches": [], "risk": "invalid_or_empty"}

    words = DEFAULT_DICT | (extra_words or set())
    lowered = password.lower()
    leet_norm = normalize_leet(password)
    matches: list[str] = []

    dict_hit = any(w in lowered or w in leet_norm for w in words)
    if dict_hit:
        matches.append("dictionary")
    if has_keyboard_run(password):
        matches.append("keyboard")
    if DATE_RE.search(password):
        matches.append("date")
    if leet_norm != lowered and dict_hit:
        matches.append("leetspeak")

    matches = list(dict.fromkeys(matches))
    risk = "high" if len(matches) >= 2 else ("medium" if matches else "low")
    return {"length": len(password), "matches": matches, "risk": risk}

