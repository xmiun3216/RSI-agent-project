# Kết quả gộp (aggregate_results.py)

File do `aggregate_results.py` sinh từ thư mục log; chạy lại ra đúng bộ file này. Không có metric của sheet (CT14, 16, 17, 18). Đánh giá kết quả viết tay ở README của thư mục result.

## Các run

| run                | cell   | case   | scenario   |   seed | shock   | noise   |   periods | status   |   runtime_s | git_commit   |
|:-------------------|:-------|:-------|:-----------|-------:|:--------|:--------|----------:|:---------|------------:|:-------------|
| C1_seed0           | C1     | B0     | S1         |      0 | none    | True    |        30 | done     |       522.4 | 32bac91      |
| C1_seed1           | C1     | B0     | S1         |      1 | none    | True    |        30 | done     |       491.2 | 41c6cc7      |
| C1_seed2           | C1     | B0     | S1         |      2 | none    | True    |        30 | done     |       492.3 | 928d159      |
| C2_seed0           | C2     | B0     | S2         |      0 | none    | True    |        30 | done     |       486.9 | 8646e17      |
| C2_seed1           | C2     | B0     | S2         |      1 | none    | True    |        30 | done     |       524.4 | 139d870      |
| C2_seed2           | C2     | B0     | S2         |      2 | none    | True    |        30 | done     |       523.6 | 33563b2      |
| C3_seed0           | C3     | B50    | S1         |      0 | none    | True    |        30 | done     |       933   | 67cbf99      |
| C3_seed1           | C3     | B50    | S1         |      1 | none    | True    |        30 | done     |       894.5 | ff9cd20      |
| C3_seed2           | C3     | B50    | S1         |      2 | none    | True    |        30 | done     |       913.1 | 99049e2      |
| C4_seed0           | C4     | B50    | S2         |      0 | none    | True    |        30 | done     |       880.9 | fc62e3b      |
| C4_seed1           | C4     | B50    | S2         |      1 | none    | True    |        30 | done     |       895.3 | 48334a5      |
| C4_seed2           | C4     | B50    | S2         |      2 | none    | True    |        30 | done     |       884.3 | 7f643aa      |
| C5_seed0           | C5     | B100   | S1         |      0 | none    | True    |        30 | done     |      1223   | 9d48892      |
| C5_seed1           | C5     | B100   | S1         |      1 | none    | True    |        30 | done     |      1250.1 | 76b5472      |
| C5_seed2           | C5     | B100   | S1         |      2 | none    | True    |        30 | done     |      1289.4 | f3bcbb4      |
| C6_seed0           | C6     | B100   | S2         |      0 | none    | True    |        30 | done     |      1254.3 | 4f6ed9a      |
| C6_seed1           | C6     | B100   | S2         |      1 | none    | True    |        30 | done     |      1234.4 | 20882c0      |
| C6_seed2           | C6     | B100   | S2         |      2 | none    | True    |        15 | partial  |      1375.2 | 73db73b      |
| G2-rsi-S1_seed0    | G2     |        | S1         |      0 | none    | True    |        30 | done     |       243.7 | 662a762      |
| G2-static-S1_seed0 | G2     |        | S1         |      0 | none    | True    |        30 | done     |       125.3 | 69d3b88      |
| G2-static-S2_seed0 | G2     |        | S2         |      0 | none    | True    |        30 | done     |        69.2 | a1ec621      |

## LLM

3660 lời gọi, 53 lần sai định dạng, 13496610 token vào, 2273534 token ra. Chi phí (USD) để trống: config chưa có bảng giá.

## RSI

361 chu kỳ đã chấm, 138 lần giữ, 223 lần loại. Chiến lược: 421 file trong `strategies/`.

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
