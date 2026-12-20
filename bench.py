"""Reproducible measurements for the design doc. seed fixed. Run: python3 bench.py"""
import time, random, json, statistics as st
from passaudit.counting import *
from passaudit.automaton import PolicyAutomaton
from passaudit.pins import pattern_counts
from passaudit.bloom import *
R = {}
S = [26, 26, 10, 32]; ALL = [0, 1, 2, 3]
# 1. policies (|Sigma|=94 printable non-space)
pol = {"8, chỉ độ dài": (S, [], 8, 8), "8, đủ 4 lớp": (S, ALL, 8, 8),
       "12, chỉ độ dài": (S, [], 12, 12), "12, đủ 4 lớp": (S, ALL, 12, 12),
       "8–16, đủ 4 lớp": (S, ALL, 8, 16), "16, chỉ độ dài": (S, [], 16, 16)}
R["policy"] = {}
for k, (s, r, a, b) in pol.items():
    n = count_policy(s, r, a, b)
    R["policy"][k] = dict(count=str(n), bits=round(entropy_bits(n), 3),
                          t_1e10=human_time(n / 1e10), t_1e5=human_time(n / 1e5))
n_len = count_policy(S, [], 8, 8); n_cls = count_policy(S, ALL, 8, 8)
R["reduction_8"] = dict(removed=str(n_len - n_cls), frac=float((n_len - n_cls) / n_len), bits_lost=entropy_bits(n_len) - entropy_bits(n_cls))
# book example 3.1
R["book31"] = dict(count=72**8, t_1e11_h=72**8 / 1e11 / 3600, c12=72**12, t12_years=72**12 / 1e11 / 3.156e7)
# 2. time l<=128
t0 = time.perf_counter(); N = count_policy(S, ALL, 1, 128); R["l128_s"] = time.perf_counter() - t0
R["l128_bits"] = entropy_bits(N)
t = []; 
for _ in range(21):
    t0 = time.perf_counter(); count_policy(S, ALL, 8, 128); t.append(time.perf_counter() - t0)
R["l128_median_ms"] = st.median(t) * 1e3
# 3. automaton: 8-16, 4 classes, run<=2, forbid username "nguyen"
cl = [LOWER, UPPER, DIGIT, SYMBOL]
A = PolicyAutomaton(cl, ALL, max_run=2, forbidden=["nguyen"])
t0 = time.perf_counter(); a = A.count_lengths(16); R["auto_16_s"] = time.perf_counter() - t0
R["auto_8_16"] = str(sum(a[8:17])); R["auto_8"] = str(a[8]); R["plain_8"] = str(n_cls)
R["auto_states"] = len(A.matrix_form()[1])
A2 = PolicyAutomaton(cl, ALL, max_run=2, forbidden=["nguyen"])
assert A2.count_matrix_power(8) == a[8]
# sampler vs rejection (8 chars)
rng = random.Random(2026); comp = A._suffix(8)
t0 = time.perf_counter(); [A.sample(8, rng, comp) for _ in range(2000)]; R["sample_us"] = (time.perf_counter() - t0) / 2000 * 1e6
R["E_retries_8_4cls"] = A.expected_retries(8)
A3 = PolicyAutomaton(cl, ALL); R["E_retries_8_plain"] = A3.expected_retries(8)
R["E_retries_12_plain"] = A3.expected_retries(12)
# 4. patterns / PIN
c = pattern_counts(9); R["patterns"] = c; R["patterns_4_9"] = sum(c[l] for l in range(4, 10))
R["pin"] = {l: 10**l for l in (4, 6, 8)}
# 5. Bloom sizing
n = 10**7; m = 20 * 10**6 * 8  # 20 MB (decimal) bits
for MB, mb in (("20MB", 20 * 10**6 * 8), ("20MiB", 20 * 2**20 * 8)):
    ks = {k: theoretical_fpr(n, mb, k) for k in range(8, 16)}
    kopt = min(ks, key=ks.get)
    R["bloom_" + MB] = dict(m=mb, bits_per_item=mb / n, k_opt_real=mb / n * log(2), k_best_int=kopt, fpr=ks[kopt], fpr_exact_model=exact_fpr_model(n, mb, kopt))
# measured scaled: 10^6 items, 16 bits/item, k=11
n6 = 10**6; m6 = 16 * n6; b = Bloom(m6, 11)
t0 = time.perf_counter()
for i in range(n6): b.add(f"leak{i}")
R["bloom_build_s_1e6"] = time.perf_counter() - t0
fn = sum(f"leak{i}" not in b for i in range(0, n6, 10))
Q = 300000; t0 = time.perf_counter(); fp = sum(f"clean{i}" in b for i in range(Q)); dt = time.perf_counter() - t0
R["bloom_meas"] = dict(n=n6, bits_per_item=16, k=11, false_neg=fn, fp=fp, Q=Q, fpr=fp / Q, theory=theoretical_fpr(n6, m6, 11), query_us=dt / Q * 1e6, bytes=b.size_bytes())
import platform, os
R["machine"] = dict(os=platform.platform(), python=platform.python_version(), cpus=os.cpu_count(), seed=2026)
print(json.dumps(R, indent=1, default=str, ensure_ascii=False))
json.dump(R, open("results.json", "w"), indent=1, default=str, ensure_ascii=False)
