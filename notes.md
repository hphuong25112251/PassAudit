# Data Manifest & Threat Model – PassAudit (Đỗ Hoài Phương)

## 1. Nguồn dữ liệu (R5)
- Ngày truy cập: 2026-12-20
- Từ điển / từ cấm: danh sách từ tổng hợp nội bộ cho kiểm thử (không dùng thông tin cá nhân).
- Corpus Markov bậc n: bổ sung tập mật khẩu nghiên cứu công khai có giấy phép hợp lệ trước khi chạy N2; ghi rõ độ lệch phân phối.
- Baseline đối chứng: zxcvbn (ghi rõ phiên bản và ngôn ngữ khi đo).

## 2. Threat Model Local-Only (F3, R6)
- Mật khẩu chỉ xử lý trong bộ nhớ cục bộ.
- Không gửi mật khẩu thô qua REST API, log console, localStorage hoặc telemetry.
- Kiểm chứng khi demo: DevTools -> Network -> gõ thử mật khẩu -> 0 request chứa mật khẩu.

## 3. T5 Proofs & Markov Monte Carlo Baseline
- **Contract invariant**: `audit_password()` luôn trả đúng 3 khóa `{"length": int, "matches": list, "risk": str}` (hoặc `{"length": 0, "matches": [], "risk": "invalid_or_empty"}` cho input rỗng/không hợp lệ) và **không bao giờ** chứa `raw_password`.
- **Input boundary (`AhoCorasick`)**: `search("", ...)` và `search(None, ...)` trả `[]`; tìm kiếm không phân biệt hoa/thường và bắt được các từ khóa chồng lấn/lồng nhau.
- **Monte Carlo run (local-only)**: `order=2`, `trials=200`, `length=8`, `seed=42` trên tập mẫu `data.json` hiện tại (đã xác nhận chạy không lộ mật khẩu thô; độ lặp cao do kích thước tập mẫu nhỏ, chưa dùng làm kết luận thống kê cuối).
- **Test gate**: `python -m pytest -v` đạt **11/11 PASSED** trên nhánh `feat/phuong-audit-markov`.
