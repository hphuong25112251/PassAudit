# PassAudit – lõi đếm (bản thiết kế cơ bản, Đề tài 15)
Python thuần (không phụ thuộc), chạy: `python3 -m pytest -q` (15 test) và `python3 bench.py` (sinh results.json, seed cố định).
- counting.py: bù trừ N(l), entropy, so sánh chính sách, thời gian vét cạn (F1, F2, T1)
- automaton.py: Aho–Corasick, ô-tô-mát tích, đếm DP và e^T A^l f, sinh đều (T2, T3, F4)
- pins.py: đếm mẫu mở khóa 3x3 và PIN (F7, T6)
- bloom.py: bộ lọc Bloom và công thức kích thước/FPR (F6, T4)
Chưa làm: tiện ích trình duyệt (F3), Markov/Monte Carlo (F5), Hopcroft, Lean 4, API, CI, mutation test, dữ liệu mật khẩu lộ thật.

## Cập nhật
- markov.py: Markov bậc n + ước lượng Monte Carlo số lần đoán (F5, T5), test không chệch so với xếp hạng vét cạn.
- web/index.html: ứng dụng web một tệp (F1–F4, F6, F7), chạy hoàn toàn trên trình duyệt; xcheck/run.js đối chiếu lõi JS với Python.
- build_bloom.py: tạo leaked.bloom từ danh sách mật khẩu công khai (nhóm tự tải và ghi nguồn, giấy phép).
- Bloom dùng SHA-256 + double hashing, định dạng tệp dùng chung giữa Python và web.

## Hướng mở rộng: PCFG (pcfg.py, compare_models.py)
- `passaudit/pcfg.py`: huấn luyện cấu trúc (L/D/S + độ dài) và terminal, `prob`, `sample`, `guesses` (liệt kê theo xác suất không tăng), `exact_rank` (đối chứng), `estimate_rank` (Monte Carlo cùng bộ ước lượng với Markov). Không làm trơn: terminal chưa gặp có xác suất 0 nên "không đoán được".
- `compare_models.py train.txt test.txt [--order 3] [--samples 200000]`: xuất `curves.json` (+ PNG nếu có matplotlib): tỉ lệ mật khẩu test bị bẻ theo số lần đoán, cho Markov và PCFG.
- `--synthetic` chỉ kiểm tra đường ống trên dữ liệu tự sinh, KHÔNG phải bằng chứng. Đường cong thật cần tập mật khẩu công khai (ghi nguồn, giấy phép, ngày truy cập – R5), chia train/test không trùng.
- Test: 26 test (có 4 test PCFG) đều qua.

## Hạ tầng và kiểm chứng (cập nhật 20/12)
- `passaudit/service.py` + `api.py`: API FastAPI (`POST /policy`, `GET /health`), chỉ nhận tham số chính sách, không nhận mật khẩu. Lớp `service.py` có test; `api.py` CHƯA chạy thử (môi trường tạo gói không có FastAPI).
- `.github/workflows/ci.yml`: mypy, coverage nhánh (`--fail-under=85`), mutation, Lean. CHƯA chạy trên GitHub.
- `cov.py`: độ phủ DÒNG bằng thư viện chuẩn: 93,9% (428/456) trước khi thêm test mới. Độ phủ NHÁNH chưa đo (cần coverage.py).
- `mutate.py`: kiểm thử đột biến tự viết (AST) trên counting/pins/bloom: 129/149 = 86,6%; còn một phần là đột biến tương đương. Không phải mutmut.
- `bench_zxcvbn.py`: N2 (Spearman + CI bootstrap vs zxcvbn); cần `pip install zxcvbn` và >=1e5 mật khẩu test; CHƯA có kết quả.
- `lean/PassAudit.lean`: phát biểu T1, còn `sorry`, chưa biên dịch. Chưa có `lakefile`/`lean-toolchain`.

## Cập nhật cuối 20/12
- `passaudit/dfa.py`: DFA cụ thể + tối thiểu hoá Hopcroft (T2), đối chứng với Moore (`tests/test_dfa.py`).
- N1: `tests/test_counting.py::test_N1_exhaustive...` vét cạn 2072 chính sách (|Σ|≤6, ℓ≤7).
- Web: đã chạy trong Chrome headless (3690 lần gõ: trung vị 0,1 ms, p99 0,5 ms); phát hiện và bỏ yêu cầu tới Google Fonts; thêm CSP `connect-src 'none'`.
- `results.json` ghi cấu hình máy (R8). Máy: Linux x86_64, Xeon 2,1 GHz, 2 CPU, Python 3.13.
- VẪN CHƯA CÓ: dữ liệu rò rỉ thật ≥10^7 (N3), so sánh zxcvbn ≥10^5 (N2), Lean 4 biên dịch được, wordlist tiếng Việt ≥7776 từ có giấy phép, manifest tiện ích trình duyệt, báo cáo/video/slide.
