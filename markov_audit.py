import json
from pathlib import Path

from aho_corasick import AhoCorasick
from patterns import audit_password


def load_samples(path: str = "data.json") -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def normalize_expected(expected) -> set[str]:
    if not expected:
        return set()
    if isinstance(expected, str):
        return {expected.lower()}
    return {str(x).lower() for x in expected if str(x).lower() != "empty"}


def run_audit(samples: list[dict], keywords: list[str] | None = None) -> None:
    if keywords is None:
        keywords = ["admin", "pass", "password", "root", "qwerty", "123456"]

    ac = AhoCorasick(keywords)
    matched_count = 0
    mismatches = []

    print(f"Đã tải {len(samples)} mẫu test từ data.json")

    for i, s in enumerate(samples, 1):
        pwd = s.get("password", "")
        expected_set = normalize_expected(s.get("expected_types"))

        result = audit_password(pwd)
        raw_matches = result.get("matches") or result.get("types") or []
        predicted_set = {str(m).lower() for m in raw_matches}

        hits = ac.search(pwd)
        hit_words = [pat for _, pat in hits]

        if pwd == "" and not expected_set and not predicted_set:
            is_match = True
        else:
            is_match = predicted_set == expected_set

        if is_match:
            matched_count += 1
            status = "OK"
        else:
            status = "MISMATCH"
            mismatches.append((i, pwd, sorted(expected_set), sorted(predicted_set), hit_words))

        print(
            f"{i}. len={len(pwd)} | status={status} | "
            f"expected={sorted(expected_set)} | predicted={sorted(predicted_set)} | "
            f"aho_hits={hit_words} | risk={result.get('risk')}"
        )

    total = len(samples)
    match_rate = (matched_count / total * 100) if total else 0.0
    print("\n--- TỔNG KẾT ---")
    print(f"Match rate: {matched_count}/{total} ({match_rate:.1f}%)")
    print(f"Số mẫu lệch (mismatch): {len(mismatches)}")

    for idx, pwd, exp, pred, hits in mismatches:
        print(f"  - Mẫu #{idx} (len={len(pwd)}): expected={exp} vs predicted={pred} | aho_hits={hits}")


if __name__ == "__main__":
    samples = load_samples()
    run_audit(samples)
