from collections import deque


class AhoCorasick:
    def __init__(self, patterns: list[str]) -> None:
        self.trie: list[dict[str, int]] = [{}]
        self.fail: list[int] = [0]
        self.output: list[list[str]] = [[]]
        for pat in patterns:
            if pat:
                self._insert(pat.lower())
        self._build()

    def _insert(self, pat: str) -> None:
        node = 0
        for ch in pat:
            if ch not in self.trie[node]:
                self.trie[node][ch] = len(self.trie)
                self.trie.append({})
                self.fail.append(0)
                self.output.append([])
            node = self.trie[node][ch]
        self.output[node].append(pat)

    def _build(self) -> None:
        q: deque[int] = deque()
        for nxt in self.trie[0].values():
            q.append(nxt)
        while q:
            cur = q.popleft()
            for ch, nxt in self.trie[cur].items():
                f = self.fail[cur]
                while f and ch not in self.trie[f]:
                    f = self.fail[f]
                self.fail[nxt] = self.trie[f].get(ch, 0)
                self.output[nxt].extend(self.output[self.fail[nxt]])
                q.append(nxt)

    def search(self, text: str) -> list[tuple[int, str]]:
        if not isinstance(text, str) or not text:
            return []
        node = 0
        hits: list[tuple[int, str]] = []
        for i, ch in enumerate(text.lower()):
            while node and ch not in self.trie[node]:
                node = self.fail[node]
            node = self.trie[node].get(ch, 0)
            for pat in self.output[node]:
                hits.append((i - len(pat) + 1, pat))
        return hits
