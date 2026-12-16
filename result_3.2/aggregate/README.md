# Kết quả gộp (aggregate_results.py)

File do `aggregate_results.py` sinh từ thư mục log; chạy lại ra đúng bộ file này. Không có metric của sheet (CT14, 16, 17, 18). Đánh giá kết quả viết tay ở README của thư mục result.

## Các run

| run      | cell   | case   | scenario   |   seed | shock   | noise   |   periods | status   | runtime_s   | git_commit   |
|:---------|:-------|:-------|:-----------|-------:|:--------|:--------|----------:|:---------|:------------|:-------------|
| C1_seed0 | C1     | B0     | S1         |      0 | none    | True    |        20 | done     |             | d634f01      |
| C2_seed0 | C2     | B0     | S2         |      0 | none    | True    |        20 | done     |             | 0e4dc67      |
| C3_seed0 | C3     | B50    | S1         |      0 | none    | True    |        20 | done     |             | 5ca5955      |
| C4_seed0 | C4     | B50    | S2         |      0 | none    | True    |        20 | done     |             | accfa18      |
| C5_seed0 | C5     | B100   | S1         |      0 | none    | True    |        20 | done     |             | 2d21357      |
| C6_seed0 | C6     | B100   | S2         |      0 | none    | True    |        20 | done     |             | 86f822d      |

## LLM

772 lời gọi, 13 lần sai định dạng, 2370519 token vào, 391947 token ra. Chi phí (USD) để trống: config chưa có bảng giá.

## RSI

90 chu kỳ đã chấm, 60 lần giữ, 30 lần loại. Chiến lược: 69 file trong `strategies/`.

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
