# Kết quả gộp (aggregate_results.py)

File do `aggregate_results.py` sinh từ thư mục log; chạy lại ra đúng bộ file này. Không có metric của sheet (CT14, 16, 17, 18). Đánh giá kết quả viết tay ở README của thư mục result.

## Các run

| run      | cell   | case   | scenario   |   seed | shock   | noise   |   periods | status   | runtime_s   | git_commit   |
|:---------|:-------|:-------|:-----------|-------:|:--------|:--------|----------:|:---------|:------------|:-------------|
| C1_seed0 | C1     | B0     | S1         |      0 | none    | True    |        20 | done     |             | 82da568      |
| C2_seed0 | C2     | B0     | S2         |      0 | none    | True    |        16 | partial  |             | 82da568      |

## LLM

218 lời gọi, 2 lần sai định dạng, 640396 token vào, 96283 token ra. Chi phí (USD) để trống: config chưa có bảng giá.

## File

| File | Nội dung |
|---|---|
| `run_index.csv` | mỗi run 1 dòng: trạng thái (done / partial / failed), số kỳ, thời gian, commit |
| `master_periods.csv` | mọi dòng periods.csv, thêm cột run, cell, case, scenario, seed, shock, noise |
| `llm_summary.csv` | mỗi (run, DN chính): số lời gọi, gọi lại, sai định dạng, token |
| `rsi_summary.csv` | mỗi (run, DN RSI, chu kỳ): bản chạy, grade, giữ/loại |
| `descriptive_by_cell.csv` | theo (ô, kỳ): TB / min / max qua seed của giá, lợi nhuận từng DN chính, giá TB DN nhỏ, P̄, Q, thị phần, số DN đã rời |
| `strategies/` | văn bản chiến lược RSI `{ô}_seed{n}_{DN}_v{k}.txt` |
| `plots/{ô}.png` | giá 6 DN chính, giá TB DN nhỏ và P̄ theo kỳ |
