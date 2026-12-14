# GĐ1 — 0 LLM (lưu trữ)

Mọi thứ chỉ thuộc lần chạy thử GĐ1 (14/12/2026). Các giai đoạn sau không đọc thư mục này.

| Đường dẫn | Nội dung |
|---|---|
| `GD1_result.md` | **Đọc trước:** tình trạng GĐ1 và 15 điểm cần nhóm quyết định |
| `GD1_report.md` | Báo cáo kiểm tra GĐ1 ban đầu (kết quả từng tiêu chí, vấn đề mở) |
| `logs/G1_seed0/` | Run có nhiễu (σ_ξ = 0,10): `periods.csv` (20 kỳ × 50 hãng), `config_used.json` |
| `logs/G1_seed0_nonoise/` | Run tắt nhiễu, dùng để kiểm tra khớp số liệu 2025 |
| `results/master_periods.csv` | Gộp 2 run trên, có cột `noise` để lọc |
| `results/run_index.csv` | Mỗi run 1 dòng |
| `check_gd1.py` | Script kiểm tra chỉ đọc: data.xlsx so với CSV, log so với tiêu chí qua cửa. Chạy: `python GD1/check_gd1.py` |
| `code_toi_gian/` | **Bản sao** 5 file code tối giản lúc qua GĐ1 (`data_loader`, `calibration`, `run_experiment`, `env_shocks`, `aggregate_results`). Chỉ để tham chiếu, không chạy từ đây |

Code dùng tiếp ở GĐ2–3 vẫn nằm ở gốc repo. 5 file tối giản ở gốc sẽ được Tâm, Quân viết tiếp; bản trong
`code_toi_gian/` giữ nguyên trạng thái lúc qua GĐ1.

Chạy lại GĐ1 từ gốc repo: `python run_experiment.py --stage 1 --cell G1 --seed 0 [--no-noise]`.
Log mới sẽ ghi vào `logs/` ở gốc, không ghi đè thư mục này.
