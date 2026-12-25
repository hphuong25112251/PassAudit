"""Oracle vét cạn (đối chứng cho N1/T1).

Hai dạng:
* ``count_by_length`` — liệt kê *mọi* xâu Σ^ℓ và gọi ``Policy.is_valid`` (đúng nghĩa vét cạn,
  áp dụng cho mọi ràng buộc, chỉ dùng được khi |Σ|^ℓ nhỏ);
* ``class_presence_histogram`` — vẫn liệt kê mọi xâu độ dài ℓ nhưng chỉ ghi lại *tập lớp* xuất
  hiện, cho phép kiểm tra mọi tập lớp bắt buộc R ⊆ {1..m} từ một lần liệt kê.
"""

from __future__ import annotations

from collections import Counter
from itertools import product
from typing import Iterator, Sequence

from .schema import ComplexityError, Policy

DEFAULT_CAP = 3_000_000


def _space(policy: Policy) -> int:
    return sum(policy.size**l for l in range(policy.min_length, policy.max_length + 1))


def enumerate_valid(policy: Policy, cap: int = DEFAULT_CAP) -> Iterator[str]:
    """Sinh mọi mật khẩu hợp lệ (theo thứ tự độ dài rồi từ điển theo Σ)."""
    if _space(policy) > cap:
        raise ComplexityError(f"Không gian tìm kiếm {_space(policy)} vượt ngưỡng vét cạn {cap}.")
    alphabet = policy.alphabet
    for l in range(policy.min_length, policy.max_length + 1):
        for tup in product(alphabet, repeat=l):
            s = "".join(tup)
            if policy.is_valid(s):
                yield s


def count_by_length(policy: Policy, cap: int = DEFAULT_CAP) -> dict[int, int]:
    """Số mật khẩu hợp lệ theo từng độ dài, bằng vét cạn."""
    if _space(policy) > cap:
        raise ComplexityError(f"Không gian tìm kiếm {_space(policy)} vượt ngưỡng vét cạn {cap}.")
    alphabet = policy.alphabet
    out: dict[int, int] = {}
    for l in range(policy.min_length, policy.max_length + 1):
        out[l] = sum(1 for tup in product(alphabet, repeat=l) if policy.is_valid("".join(tup)))
    return out


def class_presence_histograms(class_of_char: Sequence[int], m: int, max_len: int) -> list[dict[int, int]]:
    """[hist_0, …, hist_max_len]; hist_ℓ[mask] = số xâu độ dài ℓ mà tập lớp xuất hiện đúng = mask.

    ``class_of_char[i]`` là chỉ số lớp của ký tự thứ i trong Σ. Liệt kê toàn bộ |Σ|^ℓ xâu
    (dưới dạng mặt nạ lớp), mở rộng từng ký tự một và dùng lại kết quả của độ dài trước.
    """
    if any(c < 0 or c >= m for c in class_of_char):
        raise ValueError("chỉ số lớp ngoài [0, m)")
    bits = [1 << c for c in class_of_char]
    masks = [0]
    out = [dict(Counter(masks))]
    for _ in range(max_len):
        masks = [mk | b for mk in masks for b in bits]
        out.append(dict(Counter(masks)))
    return out


def class_presence_histogram(class_of_char: Sequence[int], m: int, length: int) -> dict[int, int]:
    """hist_ℓ cho một độ dài ℓ (xem ``class_presence_histograms``)."""
    return class_presence_histograms(class_of_char, m, length)[length]


def count_required_from_histogram(hist: dict[int, int], required_mask: int) -> int:
    """N_R(ℓ) = Σ_{mask ⊇ R} hist[mask]."""
    return sum(c for mk, c in hist.items() if mk & required_mask == required_mask)


def set_partitions(n: int) -> Iterator[tuple[list[int], int]]:
    """Mọi phân hoạch của tập {0..n−1} dưới dạng (``assign``, k): ``assign[i]`` = lớp của phần tử i.

    Dùng chuỗi tăng bị chặn (restricted growth string) nên mỗi phân hoạch xuất hiện đúng một lần;
    tổng số là số Bell B(n) (1, 2, 5, 15, 52, 203 cho n = 1..6).
    """

    def rec(i: int, assign: list[int], k: int) -> Iterator[tuple[list[int], int]]:
        if i == n:
            yield list(assign), k
            return
        for c in range(k + 1):
            assign.append(c)
            yield from rec(i + 1, assign, max(k, c + 1))
            assign.pop()

    yield from rec(0, [], 0)
