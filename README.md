# RSI market sim — Giai đoạn 1 (0 LLM)

Nhánh này chứa đủ code, dữ liệu và kết quả để **đọc và chạy lại GĐ1**. Code đang phát triển cho GĐ2–3
nằm ở nhánh `main`.

GĐ1 chạy thị trường 50 hãng trong 20 kỳ (1 kỳ = 1 quý), chưa có agent LLM: 6 DN chính giữ nguyên giá 100,
marketing và sản lượng như năm 2025; 44 DN nhỏ chạy theo luật CT19. Mục đích là kiểm tra môi trường thị
trường đã hiệu chỉnh đúng theo số liệu 2025 hay chưa.

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `config.py` | Tham số, hằng số, kiểu dữ liệu dùng chung |
| `market.py` | Môi trường thị trường: cầu, phân bổ, tồn kho, chi phí, lợi nhuận, mốc Nash động, chỉ số giá (CT1–11, CT13, CT20, CT23, CT24) |
| `rule_agents.py` | Quyết định của hãng: luật 44 DN nhỏ (CT19) và bản giả 6 DN chính |
| `make_small_firms.py` | Sinh BCTC 2025 giả lập cho 44 DN nhỏ (S01–S44) → `data/44DN.csv` |
| `data_loader.py` | Đọc `data/6DN.csv` và `data/44DN.csv`, tạo bảng 50 hãng theo quý *(bản tối giản)* |
| `calibration.py` | Hiệu chỉnh tham số thị trường từ số liệu 2025 *(bản tối giản)* |
| `env_shocks.py` | Lịch biến động thị trường; GĐ1 dùng `none` *(bản tối giản)* |
| `run_experiment.py` | Vòng chạy 20 kỳ và ghi log *(bản tối giản, chỉ có `--stage 1`)* |
| `aggregate_results.py` | Gộp log thành bảng kết quả *(bản tối giản)* |
| `check_gd1.py` | Kiểm tra chỉ đọc: dữ liệu và log so với tiêu chí qua cửa GĐ1 |
| `data/` | Dữ liệu đầu vào: `raw/data.xlsx` (bản gốc), `6DN.csv`, `nganh.csv`, `44DN.csv`, `44DN_meta.json` (σ, trần, seed của lần sinh 44 DN) |
| `docs/PLAN.md` | Kế hoạch chạy model và phân công |
| `docs/cong_thuc.tsv` | Sheet công thức; số "CT n" trong code là STT trong sheet này |
| `result_1.1/` | Kết quả lần chạy GĐ1 thứ nhất (14/12/2026). Đọc `GD1_giai_thich.md` trước nếu chưa quen code |
| `result_1.2/` | Kết quả lần chạy GĐ1 thứ hai, sau khi sửa hậu GĐ1 (15/12/2026), so sánh với lần 1 |

## Chạy lại GĐ1

Cần Python 3.11 trở lên. Mở terminal ở gốc repo:

```
pip install -r requirements.txt
python make_small_firms.py                                          # 0. Sinh data/44DN.csv (đã có sẵn; chạy lại ra file giống hệt)
python run_experiment.py --stage 1 --cell G1 --seed 0              # 1. Run có nhiễu (σ_ξ = 0,10)
python run_experiment.py --stage 1 --cell G1 --seed 0 --no-noise   # 2. Run tắt nhiễu, để so với số liệu 2025
python aggregate_results.py                                         # 3. Gộp log
python check_gd1.py                                                 # 4. Kiểm tra kết quả
```

- Bước 1–2 ghi log vào `logs/G1_seed0/` và `logs/G1_seed0_nonoise/` (`periods.csv`, `config_used.json`).
  Mỗi bước in ra đường dẫn log.
- Bước 3 ghi `results/master_periods.csv` và `results/run_index.csv`.
- Chạy cũng tạo lại các file trung gian trong `data/` (`firms_2025_quarter.csv`, `seasonality.csv`,
  `calibrated.json`).
- `logs/`, `results/` và các file trung gian không được đưa lên git (xem `.gitignore`), nên chạy lại không làm
  thay đổi repo.
- Cùng seed thì `periods.csv` phải giống hệt bản trong `result_1.2/logs/` (code hiện tại là code của lần 2).
- Muốn kiểm tra log đã lưu thay vì log vừa chạy: `python check_gd1.py result_1.2/logs`.
- Muốn chạy lại đúng lần 1: lấy code ở commit `cc39b4f` của nhánh này.
