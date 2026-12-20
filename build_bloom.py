"""Build leaked.bloom from a text file (one password per line). Usage:
   python3 build_bloom.py danh_sach.txt [m_bits=160000000] [k=11]
Record source, licence and access date of the list in the report (R5)."""
import sys, time
from passaudit.bloom import Bloom, theoretical_fpr
path = sys.argv[1]
m = int(sys.argv[2]) if len(sys.argv) > 2 else 160_000_000   # 20 MB
k = int(sys.argv[3]) if len(sys.argv) > 3 else 11
b, n, t0 = Bloom(m, k), 0, time.time()
for line in open(path, encoding="utf8", errors="ignore"):
    pw = line.rstrip("\n")
    if pw:
        b.add(pw); n += 1
open("leaked.bloom", "wb").write(bytes(b.bits))
print(f"muc={n} m={m} k={k} bytes={b.size_bytes()} FPR_ly_thuyet={theoretical_fpr(n, m, k):.3e} giay={time.time()-t0:.0f}")
