"""T2: DFA cụ thể trên bảng chữ cái thật + tối thiểu hoá Hopcroft O(|Q||Σ| log |Q|).
`concrete_dfa(PolicyAutomaton)` mở rộng trạng thái (mask, AC, ký tự cuối, độ dài chuỗi lặp) trên từng ký tự;
`hopcroft` gộp các trạng thái tương đương; `count_dfa` đếm số xâu độ dài ℓ = e_q0^T A^ℓ f bằng DP trên DFA."""
from __future__ import annotations
from collections import deque


def concrete_dfa(pa):
    """Return (alphabet, delta, start, accepting) with a complete transition table (explicit sink)."""
    chars = [c for _, g in pa.groups for c in g]; cls = {c: ci for ci, g in pa.groups for c in g}
    SINK = "sink"; start = (0, 0, None, 0)
    idx = {start: 0}; order = [start]; delta: list[list[int]] = []; acc = []
    i = 0
    while i < len(order):
        mask, ac, last, run = order[i]; row = []
        for c in chars:
            nac = pa.ac.step(ac, c)
            if pa.ac.out[nac]:
                row.append(-1); continue
            nrun = (run + 1 if c == last else 1) if pa.max_run else 0   # run only matters when bounded
            if pa.max_run and nrun > pa.max_run:
                row.append(-1); continue
            t = (mask | (1 << cls[c]), nac, c if pa.max_run else None, nrun)
            if t not in idx:
                idx[t] = len(order); order.append(t)
            row.append(idx[t])
        delta.append(row); acc.append((mask & pa.full) == pa.full); i += 1
    n = len(order)
    sink = n
    delta = [[sink if x < 0 else x for x in r] for r in delta] + [[sink] * len(chars)]
    acc.append(False)
    return chars, delta, 0, acc


def hopcroft(delta, start, acc):
    """Hopcroft's partition refinement. Returns (new_delta, new_start, new_acc, block_of_state)."""
    n, k = len(delta), len(delta[0])
    inv = [[[] for _ in range(n)] for _ in range(k)]
    for s in range(n):
        for a in range(k):
            inv[a][delta[s][a]].append(s)
    F = {s for s in range(n) if acc[s]}; NF = set(range(n)) - F
    P = [B for B in (F, NF) if B]
    W = deque([0 if len(P[0]) <= len(P[1]) else 1]) if len(P) == 2 else deque()  # smaller block
    block = {}
    for bi, B in enumerate(P):
        for s in B: block[s] = bi
    while W:
        A = set(P[W.popleft()])
        for a in range(k):
            X = set()
            for q in A:
                X.update(inv[a][q])
            if not X: continue
            touched = {block[s] for s in X}
            for bi in touched:
                Y = P[bi]; inter = Y & X
                if not inter or len(inter) == len(Y): continue
                diff = Y - X
                P[bi] = inter; P.append(diff); nb = len(P) - 1
                for s in diff: block[s] = nb
                # worklist: if bi pending keep both, else add the smaller
                if bi in W: W.append(nb)
                else: W.append(bi if len(inter) <= len(diff) else nb)
    # build quotient (only blocks reachable from start)
    rep = {bi: next(iter(B)) for bi, B in enumerate(P)}
    order = [block[start]]; seen = {block[start]: 0}; nd = []; na = []
    i = 0
    while i < len(order):
        r = rep[order[i]]; row = []
        for a in range(k):
            tb = block[delta[r][a]]
            if tb not in seen: seen[tb] = len(order); order.append(tb)
            row.append(seen[tb])
        nd.append(row); na.append(acc[r]); i += 1
    return nd, 0, na, block


def count_dfa(delta, start, acc, lmax):
    """a[l] = #accepted strings of length l = e_q0^T A^l f (DP, exact big ints)."""
    cur = {start: 1}; res = [sum(c for s, c in cur.items() if acc[s])]
    for _ in range(lmax):
        nxt: dict = {}
        for s, c in cur.items():
            for t in delta[s]:
                nxt[t] = nxt.get(t, 0) + c
        cur = nxt; res.append(sum(c for s, c in cur.items() if acc[s]))
    return res


def moore_minimize_size(delta, start, acc):
    """Naive Moore refinement (independent oracle): number of reachable classes."""
    n = len(delta); reach = {start}; st = [start]
    while st:
        s = st.pop()
        for t in delta[s]:
            if t not in reach: reach.add(t); st.append(t)
    cls = {s: int(acc[s]) for s in reach}
    while True:
        sig = {s: (cls[s], tuple(cls[t] for t in delta[s])) for s in reach}
        ids = {}; new = {}
        for s in reach: new[s] = ids.setdefault(sig[s], len(ids))
        if len(ids) == len(set(cls.values())): return len(ids)
        cls = new
