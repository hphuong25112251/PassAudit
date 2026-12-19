import json
from pathlib import Path

def load_samples(path: str = "data.json") -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))

if __name__ == "__main__":
    samples = load_samples()
    print(f"Đã tải {len(samples)} mẫu test từ data.json")
    for i, s in enumerate(samples, 1):
        print(f"{i}. len={len(s['password'])} | expected={s.get('expected_types', ['empty'])}")
