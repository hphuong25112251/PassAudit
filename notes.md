# Data Manifest & Threat Model – PassAudit (Đỗ Hoài Phương)

## 1. Nguồn dữ liệu (R5)
- Ngày truy cập: 2026-12-19
- Từ điển / từ cấm: danh sách từ tổng hợp nội bộ cho kiểm thử (không dùng thông tin cá nhân).
- Corpus Markov bậc n: bổ sung tập mật khẩu nghiên cứu công khai có giấy phép hợp lệ trước khi chạy N2; ghi rõ độ lệch phân phối.
- Baseline đối chứng: zxcvbn (ghi rõ phiên bản và ngôn ngữ khi đo).

## 2. Threat Model Local-Only (F3, R6)
- Mật khẩu chỉ xử lý trong bộ nhớ cục bộ.
- Không gửi mật khẩu thô qua REST API, log console, localStorage hoặc telemetry.
- Kiểm chứng khi demo: DevTools -> Network -> gõ thử mật khẩu -> 0 request chứa mật khẩu.
