"""Lớp dịch vụ thuần (không phụ thuộc web) cho API. Không nhận mật khẩu người dùng: chỉ nhận tham số chính sách."""
from .counting import CLASSES, count_policy, entropy_bits, human_time, exhaustive_time_seconds

MAX_LEN = 256

def policy_report(classes, required, lmin, lmax, rate):
    unknown = [c for c in list(classes) + list(required) if c not in CLASSES]
    if unknown: raise ValueError(f"lớp không hợp lệ: {unknown}")
    if not classes: raise ValueError("cần ít nhất một lớp ký tự")
    if not (1 <= lmin <= lmax <= MAX_LEN): raise ValueError(f"cần 1 <= lmin <= lmax <= {MAX_LEN}")
    if rate <= 0: raise ValueError("rate phải > 0")
    names = list(dict.fromkeys(classes)); sizes = [len(CLASSES[c]) for c in names]
    req = sorted({names.index(c) for c in required if c in names})
    if len(req) != len(set(required)): raise ValueError("lớp bắt buộc phải nằm trong classes")
    n = count_policy(sizes, req, lmin, lmax)
    t = exhaustive_time_seconds(n, rate)
    return dict(count=str(n), bits=entropy_bits(n) if n else 0.0, seconds_exhaustive=t, human=human_time(t))
