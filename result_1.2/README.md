# Kết quả GĐ1 — lần chạy 2 (15/12/2026)

**Kết luận:** vẫn đạt cả 6 tiêu chí qua cửa.
- So với lần 1: lợi nhuận và tồn kho DN nhỏ giờ khớp số liệu 2025, 44 DN nhỏ có quy mô khác nhau, có mốc Nash theo
  từng kỳ. Đánh đổi: khi có nhiễu, DN nhỏ thiếu hàng nhiều hơn.
- Bản này (sửa 15/12/2026) tính σ và trần quy mô 44 DN từ 6 DN chính (σ = 0,6608, trần = trung vị 6 DN chính),
  thay cho σ = 1 và trần = HT1. Không còn DN nhỏ nào to bằng HT1; kết quả gộp của thị trường gần như không đổi.

So sánh với lần 2 cũ ở `GD1_result.md`. Lần 2 cũ và phần so sánh với lần 1 ở commit `b62bbc7` của nhánh `publish`.

## Số liệu

| File | Nội dung |
|---|---|
| `GD1_result.md` | σ và trần mới, 6 tiêu chí, so sánh với lần 2 cũ, điểm còn mở |
| `logs/G1_seed0/` | Run có nhiễu (σ_ξ = 0,10), seed 0: `periods.csv` (20 kỳ × 50 hãng), `config_used.json` |
| `logs/G1_seed0_nonoise/` | Run tắt nhiễu, dùng để kiểm tra khớp số liệu 2025 |
| `master_periods.csv` | Gộp 2 run trên, cột `noise` để lọc |
| `run_index.csv` | Mỗi run 1 dòng |
| `calibrated.json` | Tham số sau hiệu chỉnh (μ, M, A_ref, tham số từng hãng, giá Nash kỳ 0) |
| `firms_2025_quarter.csv` | Bảng 50 hãng theo quý, đầu vào của hiệu chỉnh |

Cột của `periods.csv` giống lần 1, thêm 2 cột:
- `share`: thị phần mô hình (CT3).
- `p_nash`: giá Nash tham chiếu của kỳ đó (CT13).

Cột `kind` giờ là `dummy` cho 6 DN chính, `rule` cho 44 DN nhỏ. DN nhỏ có mã S01–S44 (S01 lớn nhất), sinh từ
`data/44DN.csv`; thông số lần sinh (σ, trần, phương án trần, seed) ở `data/44DN_meta.json`.

## Chạy lại

Từ gốc nhánh `publish`:
```
python make_small_firms.py
python run_experiment.py --stage 1 --cell G1 --seed 0
python run_experiment.py --stage 1 --cell G1 --seed 0 --no-noise
python aggregate_results.py
python check_gd1.py
```
Cùng seed thì `periods.csv` giống hệt bản ở đây.
