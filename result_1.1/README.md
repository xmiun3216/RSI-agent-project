# Kết quả GĐ1 — lần chạy 1 (14/12/2026)

**Kết luận:** GĐ1 đạt cả 6 tiêu chí qua cửa. Còn 15 điểm cần nhóm quyết định, liệt kê trong `GD1_result.md`.

## Đọc theo thứ tự

1. `GD1_giai_thich.md`: GĐ1 đã chạy những gì, chạy thế nào, đã kiểm tra môi trường ra sao (không cần đọc code).
2. `GD1_result.md`: tình trạng GĐ1 và 15 điểm cần nhóm quyết định.
3. `GD1_report.md`: báo cáo kiểm tra ban đầu, kết quả từng tiêu chí.

## Số liệu

| File | Nội dung |
|---|---|
| `logs/G1_seed0/` | Run có nhiễu (σ_ξ = 0,10), seed 0: `periods.csv` (20 kỳ × 50 hãng), `config_used.json` |
| `logs/G1_seed0_nonoise/` | Run tắt nhiễu, dùng để kiểm tra khớp số liệu 2025 |
| `master_periods.csv` | Gộp 2 run trên, cột `noise` để lọc |
| `run_index.csv` | Mỗi run 1 dòng |
| `calibrated.json` | Tham số sau hiệu chỉnh (μ, M, A_ref, tham số từng hãng) |
| `firms_2025_quarter.csv` | Bảng 50 hãng theo quý, đầu vào của hiệu chỉnh |

Cột của `periods.csv`: `t` (kỳ), `firm_id`, `kind`, `price`, `quantity` (sản lượng), `marketing`, `D` (cầu),
`B` (lượng bán), `I` (tồn kho cuối kỳ), `profit`, `equity`, `active`, `P_bar` (chỉ số giá chung),
`P_tilde` (chỉ số giá agent thấy ở S2), `Q` (tổng lượng bán), `CS` (thặng dư người mua).

## Tóm tắt kết quả

- Tắt nhiễu: thị phần kỳ 1 khớp 2025, tổng lượng bán đúng 0,95·M mỗi kỳ, lợi nhuận kỳ 1 của 6 DN chính
  bằng lợi nhuận 2025 / 4.
- Giá của cả 50 hãng và P̄ đứng ở 100 suốt 20 kỳ, vì chưa hãng nào đổi chiến lược.
- Run có nhiễu: lượng bán và lợi nhuận dao động chỉ do nhiễu cầu. Không hãng nào rời thị trường.
- Tồn kho DN nhỏ tăng đều qua 20 kỳ vì luật CT19 sản xuất dư 5% mỗi kỳ (điểm 12 trong `GD1_result.md`).
- Cột `kind` ghi `rule` cho cả 50 hãng, kể cả 6 DN chính. Muốn tách 6 DN chính thì lọc theo `firm_id`.

## Ghi chú về code

Log ở đây được tạo bằng code lúc qua GĐ1 lần 1 (DN nhỏ F01–F44 chia đều, K theo hệ số 1,2). Code ở gốc nhánh
đã được sửa hậu GĐ1, nên chạy lại bây giờ sẽ ra kết quả của lần 2 (`../result_1.2/`), không ra lại bản này.
Muốn tái tạo đúng lần 1 thì lấy code ở commit `cc39b4f` của nhánh `publish`.
