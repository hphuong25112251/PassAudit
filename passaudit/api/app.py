"""Ứng dụng FastAPI độc lập cho phần chính sách (chạy demo bằng một lệnh: ``python -m passaudit.api``).

Khi ghép với API chung của nhóm, chỉ cần::

    from passaudit.api.policy_routes import router as policy_router
    app.include_router(policy_router)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

__version__: str
try:
    from .. import __version__ as __version__
except ImportError:
    __version__ = "0.0.0-dev"

else:
    __version__ = _pkg_version

from .policy_routes import install_error_handlers, router as policy_router

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


def create_app() -> FastAPI:
    app = FastAPI(
        title="PassAudit — API chính sách mật khẩu",
        version=__version__,
        description="Đếm chính xác, so sánh và sinh đều mật khẩu theo chính sách (Đề tài 15).",
    )
    app.include_router(policy_router)
    install_error_handlers(app)

    @app.get("/api/health", tags=["meta"])
    def health() -> dict[str, Any]:
        return {"status": "ok", "version": __version__}

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        return RedirectResponse("/policy/")

    if WEB_DIR.is_dir():
        app.mount("/policy", StaticFiles(directory=WEB_DIR, html=True), name="web")

    return app


app = create_app()
