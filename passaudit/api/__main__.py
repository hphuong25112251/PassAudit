"""``python -m passaudit.api [--host H] [--port P]`` — chạy máy chủ demo (R7)."""

from __future__ import annotations

import argparse

import uvicorn


def main() -> None:
    ap = argparse.ArgumentParser(description="Chạy PassAudit (API + giao diện chính sách).")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    uvicorn.run("passaudit.api.app:app", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
