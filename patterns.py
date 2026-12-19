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

# Bắt ngày dd/mm/yyyy, năm 19xx/20xx, hoặc chuỗi 8 số liền nhau (kể cả dính chữ/gạch dưới)
DATE_RE = re.compile(
    r"(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(?<!\d)(?:19|20)\d{2}(?!\d)|(?<!\d)\d{8}(?!\d))"
)

# Tách từ điển thuần khỏi chuỗi phím để tránh đè nhãn 'keyboard'
DEFAULT_DICT = {"password", "admin", "letmein", "xinchao", "iloveyou"}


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


def has_leet_word_match(password: str, words: set[str]) -> bool:
    lowered = password.lower()
    leet_norm = normalize_leet(password)
    if leet_norm == lowered:
        return False
    return any(w in leet_norm and w not in lowered for w in words)


def audit_password(password: Any, extra_words: set[str] | None = None) -> dict[str, Any]:
    if not isinstance(password, str) or not password.strip():
        return {"length": 0, "matches": [], "risk": "invalid_or_empty"}

    words = DEFAULT_DICT | (extra_words or set())
    lowered = password.lower()
    leet_norm = normalize_leet(password)
    matches: list[str] = []

    if any(w in lowered for w in words):
        matches.append("dictionary")
    if has_keyboard_run(password):
        matches.append("keyboard")
    if DATE_RE.search(password):
        matches.append("date")
    if has_leet_word_match(password, words):
        matches.append("leetspeak")

    matches = list(dict.fromkeys(matches))
    risk = "high" if len(matches) >= 2 else ("medium" if matches else "low")
    return {"length": len(password), "matches": matches, "risk": risk}
