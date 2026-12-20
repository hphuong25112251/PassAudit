import Mathlib

/-!
# T1 (hình thức hoá): đếm xâu chứa đủ các lớp ký tự bắt buộc bằng bao hàm–loại trừ.

CHƯA BIÊN DỊCH/KIỂM CHỨNG: tệp này viết trong môi trường không có Lean 4 và Mathlib.
Phát biểu định lý là bản nháp; chứng minh còn `sorry`. Hằng (M6) cần chạy `lake build`,
sửa lỗi cú pháp/tên bổ đề, và thay `sorry` bằng chứng minh hoàn chỉnh trước khi nộp.
Đề bài yêu cầu Lean 4 phải biên dịch được; chưa có điều đó thì tiêu chí toán bị giới hạn 6,0.

Phác thảo chứng minh: với mỗi j, gọi A_j = {w | ∀ i, w i ∉ S j}. Xâu hợp lệ = phần bù của ⋃ A_j.
|⋂_{j∈J} A_j| = (|α| - |⋃_{j∈J} S j|)^ℓ, rồi áp dụng nguyên lý bao hàm–loại trừ
(Mathlib: `Finset.inclusion_exclusion_card_biUnion`/`Finset.card_biUnion_le`... cần tra tên đúng).
-/

open Finset

variable {α : Type*} [Fintype α] [DecidableEq α] {r : ℕ}

/-- Số xâu độ dài ℓ trên α có, với mọi lớp j, ít nhất một ký tự thuộc S j. -/
theorem count_required (S : Fin r → Finset α) (ℓ : ℕ) :
    ((Finset.univ : Finset (Fin ℓ → α)).filter (fun w => ∀ j, ∃ i, w i ∈ S j)).card
      = ∑ J : Finset (Fin r), (-1 : ℤ) ^ J.card * ((Fintype.card α - (J.biUnion S).card : ℕ) : ℤ) ^ ℓ := by
  sorry
