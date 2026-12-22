import math
import json
import random
from collections import Counter, defaultdict
from pathlib import Path


def load_samples(path: str = "data.json") -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


class MarkovPasswordModel:
    def __init__(self, order: int = 2) -> None:
        if order < 1:
            raise ValueError("order must be >= 1")
        self.order = order
        self.transitions: dict[tuple[str, ...], Counter[str]] = defaultdict(Counter)
        self.start_counts: Counter[tuple[str, ...]] = Counter()

    def fit(self, passwords: list[str]) -> None:
        self.transitions.clear()
        self.start_counts.clear()
        for pw in passwords:
            if not isinstance(pw, str) or len(pw) <= self.order:
                continue
            state = tuple(pw[: self.order])
            self.start_counts[state] += 1
            for ch in pw[self.order :]:
                self.transitions[state][ch] += 1
                state = state[1:] + (ch,)

    def _weighted_choice(self, counts: Counter[str], rng: random.Random) -> str:
        total = sum(counts.values())
        pick = rng.randrange(total)
        upto = 0
        for token, weight in counts.items():
            upto += weight
            if pick < upto:
                return token
        return next(iter(counts))

    def sample(self, length: int = 8, rng: random.Random | None = None) -> str:
        if not self.start_counts or length <= 0:
            return ""
        rng = rng or random.Random()
        state = self._weighted_choice(self.start_counts, rng)
        chars = list(state[:length])
        while len(chars) < length:
            nxt_counts = self.transitions.get(tuple(chars[-self.order :]))
            if not nxt_counts:
                break
            chars.append(self._weighted_choice(nxt_counts, rng))
        return "".join(chars)


def monte_carlo_collision_rate(
    corpus: list[str],
    trials: int = 1000,
    length: int = 8,
    order: int = 2,
    seed: int = 42,
) -> dict[str, float | int | list[float]]:
    model = MarkovPasswordModel(order=order)
    model.fit(corpus)
    rng = random.Random(seed)
    corpus_set = {p for p in corpus if isinstance(p, str)}
    generated = [model.sample(length=length, rng=rng) for _ in range(trials)]
    unique_count = len(set(generated))
    corpus_hits = sum(1 for g in generated if g in corpus_set)
    denom = max(trials, 1)
    unique_ratio = unique_count / denom
    p_hit = corpus_hits / denom
    hit_var = (p_hit * (1.0 - p_hit)) / denom
    hit_margin = 1.96 * math.sqrt(hit_var)

    return {
        "order": order,
        "trials": trials,
        "seed": seed,
        "unique_ratio": round(unique_ratio, 4),
        "corpus_hit_rate": round(p_hit, 4),
        "corpus_hit_var": round(hit_var, 6),
        "corpus_hit_ci95": [
            round(max(0.0, p_hit - hit_margin), 4),
            round(min(1.0, p_hit + hit_margin), 4),
        ],
    }
