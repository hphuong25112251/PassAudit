"""F7/T6: PIN counts and Android 3x3 unlock patterns by DP over (visited-mask, last)."""
from functools import lru_cache

# skip[a][b] = the point lying strictly between a and b on a 3x3 grid (points 0..8), else -1
def _skip():
    s = [[-1] * 9 for _ in range(9)]
    for a in range(9):
        for b in range(9):
            if a == b: continue
            ra, ca, rb, cb = a // 3, a % 3, b // 3, b % 3
            if (ra + rb) % 2 == 0 and (ca + cb) % 2 == 0:
                mr, mc = (ra + rb) // 2, (ca + cb) // 2
                m = mr * 3 + mc
                if m != a and m != b:
                    s[a][b] = m
    return s
SKIP = _skip()


def pattern_counts(max_len: int = 9) -> dict[int, int]:
    """Number of valid patterns of each length 1..max_len (no jump over an unused point)."""
    @lru_cache(maxsize=None)
    def go(mask, last, rem):
        if rem == 0: return 1
        t = 0
        for nx in range(9):
            if mask >> nx & 1: continue
            m = SKIP[last][nx]
            if m != -1 and not (mask >> m & 1): continue
            t += go(mask | 1 << nx, nx, rem - 1)
        return t
    return {l: sum(go(1 << s, s, l - 1) for s in range(9)) for l in range(1, max_len + 1)}


def pattern_counts_brute(max_len: int = 9) -> dict[int, int]:
    """Independent DFS oracle (no memoisation, different code path)."""
    res = {l: 0 for l in range(1, max_len + 1)}
    def dfs(path, used):
        res[len(path)] += 1
        if len(path) == max_len: return
        for nx in range(9):
            if nx in used: continue
            m = SKIP[path[-1]][nx]
            if m != -1 and m not in used: continue
            used.add(nx); path.append(nx); dfs(path, used); path.pop(); used.discard(nx)
    for s in range(9): dfs([s], {s})
    return res


def pin_count(length: int, digits: int = 10) -> int:
    return digits ** length
