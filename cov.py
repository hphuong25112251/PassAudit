"""Độ phủ DÒNG bằng thư viện chuẩn (trace). Không đo nhánh (cần coverage.py; CI dùng coverage.py --branch).
Chạy: python3 cov.py"""
import sys, trace, os, pytest, ast
pkg = os.path.abspath("passaudit")
t = trace.Trace(count=1, trace=0, ignoredirs=[sys.prefix, sys.exec_prefix])
t.runfunc(pytest.main, ["-q", "-x", "tests", "-p", "no:cacheprovider"])
hit = {}
for (f, ln), c in t.results().counts.items():
    if f.startswith(pkg): hit.setdefault(f, set()).add(ln)
T = H = 0
for f in sorted(os.listdir(pkg)):
    if not f.endswith(".py"): continue
    path = os.path.join(pkg, f); ex = {x for x in trace._find_executable_linenos(path) if x}
    h = hit.get(path, set()) & ex; T += len(ex); H += len(h)
    miss = sorted(ex - h)
    print(f"{f:14s} {len(h):4d}/{len(ex):4d} {100*len(h)/max(1,len(ex)):5.1f}%  thiếu: {miss[:12]}")
print(f"TỔNG dòng: {H}/{T} = {100*H/T:.1f}%")
