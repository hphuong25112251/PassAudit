"""REST API cho mô-đun chính sách (R2: lớp dịch vụ tách khỏi lõi và giao diện).

Quy ước hợp đồng (docs/API_policy.md):
* Số nguyên lớn luôn là *chuỗi thập phân* trong JSON (JS không biểu diễn chính xác > 2^53).
* Dữ liệu sai → HTTP 422 với ``detail = {"code", "message"}`` (không bao giờ 500 vì input lỗi).
* Máy chủ chỉ nhận *chính sách*, không nhận mật khẩu người dùng (R6). Mật khẩu do endpoint
  ``/sample`` sinh ra là ngẫu nhiên mới, không lưu và không ghi log.
"""

from __future__ import annotations

import functools
import random
import time
from typing import Any, Callable, TypeVar

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ..policy import (
    CharClass,
    ComplexityError,
    EmptyPolicyError,
    Policy,
    PolicyError,
    UniformSampler,
    compare_policies,
    count_policy,
    estimate_bruteforce_time,
    expected_rejection_trials,
    ie_explain,
    presets,
    reduction_report,
)
from ..policy import bruteforce
from ..policy.compare import TimeEstimate, sci
from ..policy.counting import CountResult, entropy_bits

MAX_LENGTH = 256
MAX_CLASSES = 16
MAX_ALPHABET = 2048
MAX_FORBIDDEN = 20
MAX_PATTERN_LEN = 64
MAX_SAMPLES = 50
VERIFY_CAP = 2_000_000
API_MAX_STATES = 50_000
API_MAX_WORK = 30_000_000

router = APIRouter(prefix="/api/policy", tags=["policy"])

F = TypeVar("F", bound=Callable[..., Any])


# ---------------------------------------------------------------- schema yêu cầu
class CharClassIn(BaseModel):
    name: str = Field(min_length=1, max_length=40, examples=["chữ thường"])
    chars: str = Field(min_length=1, max_length=MAX_ALPHABET, examples=["abcdefghijklmnopqrstuvwxyz"])
    required: bool = True


class PolicyIn(BaseModel):
    name: str = Field(default="", max_length=80)
    classes: list[CharClassIn] = Field(min_length=1, max_length=MAX_CLASSES)
    min_length: int = Field(ge=0, le=MAX_LENGTH)
    max_length: int = Field(ge=0, le=MAX_LENGTH)
    max_run: int | None = Field(default=None, ge=1, le=MAX_LENGTH)
    forbidden: list[str] = Field(default_factory=list, max_length=MAX_FORBIDDEN)
    casefold: bool = False

    def to_policy(self) -> Policy:
        for pat in self.forbidden:
            if len(pat) > MAX_PATTERN_LEN:
                raise PolicyError(f"Xâu cấm dài quá {MAX_PATTERN_LEN} ký tự.")
        policy = Policy(
            classes=tuple(CharClass(c.name, c.chars, c.required) for c in self.classes),
            min_length=self.min_length,
            max_length=self.max_length,
            max_run=self.max_run,
            forbidden=tuple(self.forbidden),
            casefold=self.casefold,
            name=self.name,
        )
        if policy.size > MAX_ALPHABET:
            raise PolicyError(f"|Σ| = {policy.size} vượt giới hạn {MAX_ALPHABET}.")
        return policy


class CountRequest(BaseModel):
    policy: PolicyIn
    explain_length: int | None = Field(default=None, ge=0, le=MAX_LENGTH)
    guesses_per_second: float | None = Field(default=None, gt=0, allow_inf_nan=False)


class RateRequest(BaseModel):
    policy: PolicyIn
    guesses_per_second: float = Field(gt=0, allow_inf_nan=False)


class CompareRequest(BaseModel):
    a: PolicyIn
    b: PolicyIn
    guesses_per_second: float = Field(gt=0, allow_inf_nan=False)


class SampleRequest(BaseModel):
    policy: PolicyIn
    count: int = Field(default=5, ge=1, le=MAX_SAMPLES)
    seed: int | None = Field(default=None, description="Chỉ để tái lập thử nghiệm; bỏ trống khi sinh mật khẩu thật.")


class PolicyOnly(BaseModel):
    policy: PolicyIn


# ---------------------------------------------------------------- xử lý lỗi
def _http(e: PolicyError) -> HTTPException:
    code = "too_complex" if isinstance(e, ComplexityError) else "empty_policy" if isinstance(e, EmptyPolicyError) else "policy_error"
    return HTTPException(status_code=422, detail={"code": code, "message": str(e)})


def install_error_handlers(app: FastAPI) -> None:
    """Lỗi kiểm tra dữ liệu → 422 gọn (vị trí, thông báo, loại), KHÔNG chép lại giá trị đầu vào.

    Handler mặc định chép nguyên ``input`` vào phản hồi: với ``NaN`` trong JSON việc tuần tự hoá
    thất bại ⇒ lỗi 500 (vi phạm R6). Cần gọi hàm này trên ``app`` khi dùng riêng ``router``.
    """

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(_req: Request, exc: RequestValidationError) -> JSONResponse:
        errs = [
            {"loc": [str(x) for x in e.get("loc", ())], "msg": str(e.get("msg", "")), "type": str(e.get("type", ""))}
            for e in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": errs})


def guarded(fn: F) -> F:
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except PolicyError as e:
            raise _http(e) from e

    return wrapper  # type: ignore[return-value]


# ---------------------------------------------------------------- chuyển đổi kết quả
def _count_json(c: CountResult) -> dict[str, Any]:
    return {
        "total": str(c.total),
        "total_sci": sci(c.total),
        "entropy_bits": c.entropy_bits,
        "method": c.method,
        "n_states": c.n_states,
        "n_edges": c.n_edges,
        "by_length": [
            {
                "length": l,
                "count": str(n),
                "count_sci": sci(n),
                "entropy_bits": entropy_bits(n),
            }
            for l, n in sorted(c.by_length.items())
        ],
    }


def _time_json(t: TimeEstimate) -> dict[str, Any]:
    return {
        "guesses": str(t.guesses),
        "guesses_per_second": float(t.rate),
        "worst_seconds_sci": t.worst_sci_seconds,
        "expected_seconds_sci": t.expected_sci_seconds,
        "worst_human": t.worst_human,
        "expected_human": t.expected_human,
    }


def _explain_json(policy: Policy, length: int) -> dict[str, Any]:
    e = ie_explain(policy.class_only(), length)
    return {
        "length": e["length"],
        "alphabet_size": e["alphabet_size"],
        "grouped": e["grouped"],
        "applies_exactly": not policy.has_extra_constraints,
        "unconstrained": str(e["unconstrained"]),
        "result": str(e["result"]),
        "terms": [
            {
                "subset": t["subset"],
                "sign": t["sign"],
                "removed": t["removed"],
                "base": t["base"],
                "value": str(t["value"]),
            }
            for t in e["terms"]
        ],
    }


def _count(policy: Policy) -> CountResult:
    return count_policy(policy, max_states=API_MAX_STATES, max_work=API_MAX_WORK)


# ---------------------------------------------------------------- endpoint
@router.get("/presets")
def get_presets() -> dict[str, Any]:
    """Các chính sách mẫu cho giao diện."""
    return {k: p.to_dict() for k, p in presets().items()}


@router.post("/validate")
@guarded
def validate(req: PolicyOnly) -> dict[str, Any]:
    p = req.policy.to_policy()
    warnings: list[str] = []
    folded = {p.fold(c) for c in p.alphabet}
    for pat in p.forbidden:
        if any(p.fold(c) not in folded for c in pat):
            warnings.append(f"Xâu cấm {pat!r} chứa ký tự ngoài Σ nên không bao giờ xuất hiện (không ảnh hưởng số đếm).")
    if p.max_length > 0 and len(p.required_indices) > p.max_length:
        warnings.append("Số lớp bắt buộc lớn hơn độ dài tối đa: không có mật khẩu hợp lệ.")
    return {"ok": True, "policy": p.to_dict(), "alphabet_size": p.size, "warnings": warnings}


@router.post("/count")
@guarded
def count(req: CountRequest) -> dict[str, Any]:
    """F1: số mật khẩu hợp lệ (chính xác), entropy, theo từng độ dài; kèm giải thích bù trừ."""
    p = req.policy.to_policy()
    t0 = time.perf_counter()
    c = _count(p)
    out = _count_json(c)
    out["elapsed_ms"] = (time.perf_counter() - t0) * 1000
    out["policy"] = p.to_dict()
    L = req.explain_length if req.explain_length is not None else p.max_length
    if L < p.min_length or L > p.max_length:
        raise PolicyError("explain_length phải nằm trong [min_length, max_length].")
    out["explanation"] = _explain_json(p, L)
    if req.guesses_per_second is not None:
        out["bruteforce"] = _time_json(estimate_bruteforce_time(c.total, req.guesses_per_second))
    return out


@router.post("/bruteforce-time")
@guarded
def bruteforce_time(req: RateRequest) -> dict[str, Any]:
    """F2: thời gian dò vét cạn theo tốc độ thử do người dùng nhập."""
    p = req.policy.to_policy()
    c = _count(p)
    return {"total": str(c.total), "total_sci": sci(c.total), **_time_json(estimate_bruteforce_time(c.total, req.guesses_per_second))}


@router.post("/compare")
@guarded
def compare(req: CompareRequest) -> dict[str, Any]:
    """F2: so sánh hai chính sách (số mật khẩu, entropy, thời gian dò)."""
    a, b = req.a.to_policy(), req.b.to_policy()
    cmp = compare_policies(a, b, req.guesses_per_second, max_states=API_MAX_STATES, max_work=API_MAX_WORK)
    return {
        "a": {**_count_json(cmp.a), "time": _time_json(cmp.time_a), "policy": a.to_dict()},
        "b": {**_count_json(cmp.b), "time": _time_json(cmp.time_b), "policy": b.to_dict()},
        "stronger": cmp.stronger,
        "delta_bits": cmp.delta_bits,
        "log2_ratio": cmp.log2_ratio,
        "ratio_sci": cmp.ratio_sci,
        "rows": [{"length": r.length, "a": str(r.count_a), "b": str(r.count_b)} for r in cmp.rows],
    }


@router.post("/reduction")
@guarded
def reduction(req: PolicyOnly) -> dict[str, Any]:
    """T1: mức giảm số mật khẩu do bắt buộc đủ lớp ký tự so với chỉ quy định độ dài."""
    p = req.policy.to_policy()
    rows = reduction_report(p)
    return {
        "required_classes": [p.classes[i].name for i in p.required_indices],
        "rows": [
            {
                "length": r.length,
                "baseline": str(r.baseline),
                "count": str(r.count),
                "lost": str(r.lost),
                "lost_fraction": float(r.lost_fraction),
                "bits_lost": r.bits_lost,
                "lower_bound": float(r.lower_bound),
                "upper_bound": float(r.upper_bound),
            }
            for r in rows
        ],
    }


@router.post("/sample")
@guarded
def sample(req: SampleRequest) -> dict[str, Any]:
    """F4/T3: sinh mật khẩu ngẫu nhiên *đều* trong tập hợp lệ."""
    p = req.policy.to_policy()
    rng = random.Random(req.seed) if req.seed is not None else None
    smp = UniformSampler(p, rng, max_states=API_MAX_STATES)
    exp = expected_rejection_trials(p, smp.total)
    return {
        "samples": smp.sample_many(req.count),
        "seeded": req.seed is not None,
        "space_size": str(smp.total),
        "expected_rejection_trials": None if exp is None else sci(exp),
    }


@router.post("/verify")
@guarded
def verify(req: PolicyOnly) -> dict[str, Any]:
    """Đối chứng: so công thức/ô-tô-mát với vét cạn (chỉ khi không gian ≤ 2 000 000 xâu)."""
    p = req.policy.to_policy()
    bf = bruteforce.count_by_length(p, cap=VERIFY_CAP)
    c = _count(p)
    rows = [
        {"length": l, "formula": str(c.by_length[l]), "bruteforce": str(bf[l]), "match": c.by_length[l] == bf[l]}
        for l in sorted(bf)
    ]
    return {"method": c.method, "all_match": all(r["match"] for r in rows), "rows": rows}
