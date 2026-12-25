"""Mô hình chính sách mật khẩu: bảng chữ cái Σ = C1 ⊔ … ⊔ Cm và các ràng buộc.

Đặc tả toán học (M1)
--------------------
* Σ là hợp *rời nhau* của m lớp ký tự C_1..C_m (mỗi lớp khác rỗng, không trùng ký tự).
* Một chính sách P gồm:
    - khoảng độ dài [l_min, l_max],
    - tập R ⊆ {1..m} các lớp *bắt buộc* (mật khẩu phải chứa ≥ 1 ký tự của mỗi lớp trong R),
    - tuỳ chọn ``max_run`` = r: không có quá r ký tự *giống hệt nhau* liên tiếp,
    - tuỳ chọn ``forbidden``: danh sách xâu con bị cấm (vd. tên đăng nhập),
      ``casefold`` = True nếu việc so khớp xâu con không phân biệt hoa/thường.
* Tập mật khẩu hợp lệ L(P) = { w ∈ Σ* : |w| ∈ [l_min, l_max] ∧ các ràng buộc trên }.

``Policy.is_valid`` là *vị từ gốc* (oracle) cài đặt trực tiếp định nghĩa trên, độc lập
với mọi thuật toán đếm; vét cạn và ô-tô-mát đều được đối chứng với nó.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

LOWER = "abcdefghijklmnopqrstuvwxyz"
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGITS = "0123456789"
SYMBOLS = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"  # 32 ký tự ASCII đặc biệt


class PolicyError(ValueError):
    """Chính sách / dữ liệu vào không hợp lệ (API trả về HTTP 422, không làm sập dịch vụ)."""


class ComplexityError(PolicyError):
    """Chính sách quá phức tạp để xử lý trong giới hạn tài nguyên đã đặt."""


@dataclass(frozen=True)
class CharClass:
    """Một lớp ký tự C_j."""

    name: str
    chars: str
    required: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise PolicyError("Tên lớp ký tự không được để trống.")
        if not isinstance(self.chars, str) or len(self.chars) == 0:
            raise PolicyError(f"Lớp '{self.name}' phải có ít nhất một ký tự.")
        if len(set(self.chars)) != len(self.chars):
            dup = sorted({c for c in self.chars if self.chars.count(c) > 1})
            raise PolicyError(f"Lớp '{self.name}' có ký tự lặp: {''.join(dup)!r}.")


def _fold_char(ch: str) -> str:
    low = ch.lower()
    return low if len(low) == 1 else ch


@dataclass(frozen=True)
class Policy:
    """Chính sách mật khẩu (bất biến, băm được)."""

    classes: tuple[CharClass, ...]
    min_length: int
    max_length: int
    max_run: int | None = None
    forbidden: tuple[str, ...] = ()
    casefold: bool = False
    name: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "classes", tuple(self.classes))
        object.__setattr__(self, "forbidden", tuple(self.forbidden))
        if not self.classes:
            raise PolicyError("Chính sách cần ít nhất một lớp ký tự.")
        for n, v in (("min_length", self.min_length), ("max_length", self.max_length)):
            if not isinstance(v, int) or isinstance(v, bool):
                raise PolicyError(f"{n} phải là số nguyên.")
        if self.min_length < 0:
            raise PolicyError("Độ dài tối thiểu phải ≥ 0.")
        if self.max_length < self.min_length:
            raise PolicyError("Độ dài tối đa phải ≥ độ dài tối thiểu.")
        if self.max_run is not None and (
            not isinstance(self.max_run, int) or isinstance(self.max_run, bool) or self.max_run < 1
        ):
            raise PolicyError("max_run (số ký tự giống nhau liên tiếp tối đa) phải là số nguyên ≥ 1.")
        seen: dict[str, str] = {}
        for cc in self.classes:
            for ch in cc.chars:
                if ch in seen:
                    raise PolicyError(
                        f"Ký tự {ch!r} thuộc cả hai lớp '{seen[ch]}' và '{cc.name}': "
                        "các lớp phải rời nhau (Σ = C1 ⊔ … ⊔ Cm)."
                    )
                seen[ch] = cc.name
        names = [c.name for c in self.classes]
        if len(set(names)) != len(names):
            raise PolicyError("Tên các lớp ký tự phải khác nhau.")
        for p in self.forbidden:
            if not isinstance(p, str) or p == "":
                raise PolicyError("Xâu con cấm không được rỗng.")

    # ---- thuộc tính dẫn xuất -------------------------------------------------
    @property
    def alphabet(self) -> str:
        return "".join(c.chars for c in self.classes)

    @property
    def size(self) -> int:
        """|Σ|"""
        return sum(len(c.chars) for c in self.classes)

    @property
    def class_sizes(self) -> tuple[int, ...]:
        return tuple(len(c.chars) for c in self.classes)

    @property
    def required_indices(self) -> tuple[int, ...]:
        return tuple(i for i, c in enumerate(self.classes) if c.required)

    @property
    def has_extra_constraints(self) -> bool:
        """True nếu có ràng buộc ngoài (độ dài, lớp bắt buộc) — cần ô-tô-mát."""
        return self.max_run is not None or len(self.forbidden) > 0

    def fold(self, ch: str) -> str:
        return _fold_char(ch) if self.casefold else ch

    def fold_str(self, s: str) -> str:
        return "".join(self.fold(c) for c in s) if self.casefold else s

    def class_index_map(self) -> dict[str, int]:
        return {ch: i for i, c in enumerate(self.classes) for ch in c.chars}

    def class_only(self) -> "Policy":
        """Bản chỉ giữ ràng buộc (độ dài, lớp bắt buộc) — dùng cho công thức bù trừ (T1)."""
        return Policy(self.classes, self.min_length, self.max_length, None, (), False, self.name)

    def length_only(self) -> "Policy":
        """Bản chỉ quy định độ dài: không lớp nào bắt buộc (đường cơ sở của T1)."""
        cl = tuple(CharClass(c.name, c.chars, False) for c in self.classes)
        return Policy(cl, self.min_length, self.max_length, None, (), False, self.name)

    # ---- vị từ gốc -------------------------------------------------------------
    def is_valid(self, s: str) -> bool:
        """Kiểm tra trực tiếp theo định nghĩa (oracle độc lập với thuật toán đếm)."""
        n = len(s)
        if n < self.min_length or n > self.max_length:
            return False
        cmap = self.class_index_map()
        seen: set[int] = set()
        for ch in s:
            ci = cmap.get(ch)
            if ci is None:
                return False
            seen.add(ci)
        if any(i not in seen for i in self.required_indices):
            return False
        if self.max_run is not None:
            run = 0
            prev = ""
            for ch in s:
                run = run + 1 if ch == prev else 1
                prev = ch
                if run > self.max_run:
                    return False
        if self.forbidden:
            folded = self.fold_str(s)
            for p in self.forbidden:
                if self.fold_str(p) in folded:
                    return False
        return True

    # ---- (de)serialize ---------------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "classes": [
                {"name": c.name, "chars": c.chars, "required": c.required} for c in self.classes
            ],
            "min_length": self.min_length,
            "max_length": self.max_length,
            "max_run": self.max_run,
            "forbidden": list(self.forbidden),
            "casefold": self.casefold,
        }

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "Policy":
        try:
            classes = tuple(
                CharClass(str(c["name"]), str(c["chars"]), bool(c.get("required", True)))
                for c in d["classes"]
            )
            return cls(
                classes=classes,
                min_length=d["min_length"],
                max_length=d["max_length"],
                max_run=d.get("max_run"),
                forbidden=tuple(d.get("forbidden", ())),
                casefold=bool(d.get("casefold", False)),
                name=str(d.get("name", "")),
            )
        except (KeyError, TypeError) as e:
            raise PolicyError(f"Chính sách thiếu hoặc sai trường dữ liệu: {e}") from e


def standard_classes(required: bool = True) -> tuple[CharClass, ...]:
    """Bốn lớp ASCII quen thuộc (|Σ| = 26 + 26 + 10 + 32 = 94)."""
    return (
        CharClass("chữ thường", LOWER, required),
        CharClass("chữ hoa", UPPER, required),
        CharClass("chữ số", DIGITS, required),
        CharClass("ký tự đặc biệt", SYMBOLS, required),
    )


def presets() -> dict[str, Policy]:
    """Một số chính sách mẫu cho giao diện (có thể so sánh với nhau)."""
    return {
        "length8_only": Policy(standard_classes(False), 8, 8, name="Chỉ quy định độ dài = 8"),
        "classes4_len8": Policy(standard_classes(True), 8, 8, name="Độ dài 8, đủ 4 loại ký tự"),
        "classes4_len8_16": Policy(
            standard_classes(True), 8, 16, name="Độ dài 8–16, đủ 4 loại ký tự"
        ),
        "classes3_len10": Policy(
            (
                CharClass("chữ thường", LOWER, True),
                CharClass("chữ hoa", UPPER, True),
                CharClass("chữ số", DIGITS, True),
            ),
            10,
            10,
            name="Độ dài 10, chữ thường + hoa + số",
        ),
        "classes4_norun_len12": Policy(
            standard_classes(True), 12, 12, max_run=2, name="Độ dài 12, đủ 4 loại, ≤ 2 ký tự giống liền nhau"
        ),
        "classes4_user_len10": Policy(
            standard_classes(True),
            10,
            10,
            forbidden=("admin", "password"),
            casefold=True,
            name="Độ dài 10, đủ 4 loại, cấm 'admin' và 'password'",
        ),
    }
