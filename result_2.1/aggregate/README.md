# Kết quả gộp (aggregate_results.py)

File do `aggregate_results.py` sinh từ thư mục log; chạy lại ra đúng bộ file này. Không có metric của sheet (CT14, 16, 17, 18). Đánh giá kết quả viết tay ở README của thư mục result.

## Các run

| run                | cell   | case   | scenario   |   seed | shock   | noise   |   periods | status   | runtime_s   | git_commit   |
|:-------------------|:-------|:-------|:-----------|-------:|:--------|:--------|----------:|:---------|:------------|:-------------|
| G2-rsi-S1_seed0    | G2     |        | S1         |      0 | none    | True    |        20 | done     |             | 82da568      |
| G2-static-S1_seed0 | G2     |        | S1         |      0 | none    | True    |        20 | done     |             | 82da568      |
| G2-static-S2_seed0 | G2     |        | S2         |      0 | none    | True    |        20 | done     |             | 82da568      |

## LLM

63 lời gọi, 0 lần sai định dạng, 191654 token vào, 28137 token ra. Chi phí (USD) để trống: config chưa có bảng giá.

## RSI

5 chu kỳ đã chấm, 3 lần giữ, 2 lần loại. Chiến lược: 4 file trong `strategies/`.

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
