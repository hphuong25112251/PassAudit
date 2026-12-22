# Data Manifest & Threat Model – PassAudit (Đỗ Hoài Phương)

## 1. Nguồn dữ liệu (R5)
- Ngày truy cập: 2026-12-20
- Từ điển / từ cấm: danh sách từ tổng hợp nội bộ cho kiểm thử (không dùng thông tin cá nhân).
- Corpus Markov bậc n: bổ sung tập mật khẩu nghiên cứu công khai có giấy phép hợp lệ trước khi chạy N2; ghi rõ độ lệch phân phối.
- Baseline đối chứng: zxcvbn (ghi rõ phiên bản và ngôn ngữ khi đo).
- Ngày kiểm tra: 2026-12-22
- Seed: `42` (`monte_carlo_collision_rate`), `2026` (`results.json`)
- Trạng thái `zxcvbn` / Spearman: đã qua unit test mẫu (`1.0`); bổ sung bảng điểm thật & ca lệch lớn khi chạy benchmark quy mô lớn


## 2. Threat Model Local-Only (F3, R6)
- Mật khẩu chỉ xử lý trong bộ nhớ cục bộ.
- Không gửi mật khẩu thô qua REST API, log console, localStorage hoặc telemetry.
- Kiểm chứng khi demo: DevTools -> Network -> gõ thử mật khẩu -> 0 request chứa mật khẩu.

## 3. Baseline sampler & Markov Monte Carlo Baseline
- **Contract invariant**: `audit_password()` luôn trả đúng 3 khóa `{"length": int, "matches": list, "risk": str}` (hoặc `{"length": 0, "matches": [], "risk": "invalid_or_empty"}` cho input rỗng/không hợp lệ) và **không bao giờ** chứa `raw_password`.
- **Input boundary (`AhoCorasick`)**: `search("", ...)` và `search(None, ...)` trả `[]`; tìm kiếm không phân biệt hoa/thường và bắt được các từ khóa chồng lấn/lồng nhau.
- **Monte Carlo run (local-only)**: `order=2`, `trials=200`, `length=8`, `seed=42` trên tập mẫu `data.json` hiện tại (đã xác nhận chạy không lộ mật khẩu thô; độ lặp cao do kích thước tập mẫu nhỏ, chưa dùng làm kết luận thống kê cuối).
- **Test gate**: `python -m pytest -v` đạt **11/11 PASSED** trên nhánh `feat/phuong-audit-markov`.
## Baseline sampler (trước đây: T5 Proofs)
- Đây là bộ sinh mẫu Markov cơ sở cho test/demo, chưa phải ước lượng hạng không chệch kèm phương sai như yêu cầu đầy đủ của T5.
- `corpus_hit_rate` hiện đo độ trùng/nhớ lại trên chính tập huấn luyện; cần tách tập train và tập test riêng khi đánh giá thống kê.
- Tham số: giữ `seed=42` cố định để tái lập; phân biệt rõ mức chạy nhanh cho test/demo (`trials=200`, `order=2`) với cấu hình mặc định/báo cáo lớn hơn (`trials=1000` hoặc mức riêng của nhóm).
- Hạn chế mô hình: chưa có ký hiệu kết thúc (`END`) và làm trơn nên chưa tính xác suất chuỗi đầy đủ; `sample(length=8)` có thể trả chuỗi ngắn hơn khi gặp nhánh cụt.
- Hàm `markov_audit.py`: giữ `load_samples` vì `test_audit.py` đang import và gọi; các hàm cũ không còn dùng (`run_audit`, `normalize_expected`) đã được loại bỏ.
- Nguồn dữ liệu: ghi đúng dữ liệu nội bộ đang dùng và ngày truy cập thực tế.

## 4. Benchmark & Kiểm chứng mốc 23/12 (F3, F5, N2, R6)
- Nhánh: `phuong/ext-bench-23-12`
- Môi trường: Windows 11, Python 3.15.2, 8 CPUs, `seed: 2026`
- Kết quả Bloom (`bench.py`):
  - `n = 1000000`, `Q = 300000`, `bits_per_item = 16`, `k = 11`
  - `false_neg = 0`, `fp = 136`, `fpr ≈ 0.000453` (lý thuyết `0.000459`)
  - `query_us ≈ 2.81`, `bytes = 2000000`
- Phạm vi `F3`: repo hiện chưa có thư mục extension riêng; logic audit local nằm tại `passaudit/`. Chờ xác nhận repo/nhánh extension của nhóm.
  - Đối chứng `bench_zxcvbn.py` / Spearman (`100000` mẫu tổng hợp, `seed: 2026`): `same = 1.0`, `rev ≈ 0.004138` (không phải `-1.0` do đảo dãy ngẫu nhiên), `noise ≈ 0.763906`; vẫn chờ corpus `N2` & baseline `zxcvbn` thật để tính bảng điểm và ca lệch lớn.
- Kiểm chứng mạng `R6`: chờ chụp ảnh DevTools → Network (`0` request chứa mật khẩu thô).
