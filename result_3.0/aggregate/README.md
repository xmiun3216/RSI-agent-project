# Kết quả gộp (aggregate_results.py)

File do `aggregate_results.py` sinh từ thư mục log; chạy lại ra đúng bộ file này. Ngoài Δ (CT50), không có metric của sheet (CT14, 16, 17, 18). Đánh giá kết quả viết tay ở README của thư mục result.

## Các run

| run                         | cell   | case   | scenario   |   seed | shock   | noise   |   periods | status   |   runtime_s |   git_commit | arm   | preset     | b50_set   | deviate   |   T | rewrite_model      | server_models   | started_at                |   replay_calls |
|:----------------------------|:-------|:-------|:-----------|-------:|:--------|:--------|----------:|:---------|------------:|-------------:|:------|:-----------|:----------|:----------|----:|:-------------------|:----------------|:--------------------------|---------------:|
| C1-cost_up-qwen_fixed_seed0 | C1     | B0     | S1         |      0 | cost_up | True    |        30 | done     |       187.3 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-21T05:27:25+07:00 |              0 |
| C1-cost_up-qwen_fixed_seed1 | C1     | B0     | S1         |      1 | cost_up | True    |        30 | done     |       173.5 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-21T05:30:32+07:00 |              0 |
| C1-cost_up-qwen_fixed_seed2 | C1     | B0     | S1         |      2 | cost_up | True    |        30 | done     |       169.2 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-21T05:33:26+07:00 |              0 |
| C1-cost_up-qwen_fixed_seed3 | C1     | B0     | S1         |      3 | cost_up | True    |        30 | done     |       175.1 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-21T05:36:16+07:00 |              0 |
| C1-cost_up-qwen_fixed_seed4 | C1     | B0     | S1         |      4 | cost_up | True    |        30 | done     |       178.5 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-21T05:39:11+07:00 |              0 |
| C1-qwen_fixed_seed0         | C1     | B0     | S1         |      0 | none    | True    |        30 | done     |       180.3 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-20T23:13:46+07:00 |              0 |
| C1-qwen_fixed_seed1         | C1     | B0     | S1         |      1 | none    | True    |        30 | done     |       171.6 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-20T23:16:47+07:00 |              0 |
| C1-qwen_fixed_seed2         | C1     | B0     | S1         |      2 | none    | True    |        30 | done     |       185.8 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-20T23:19:38+07:00 |              0 |
| C1-qwen_fixed_seed3         | C1     | B0     | S1         |      3 | none    | True    |        30 | done     |       185.1 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-20T23:22:45+07:00 |              0 |
| C1-qwen_fixed_seed4         | C1     | B0     | S1         |      4 | none    | True    |        30 | done     |       183.3 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-20T23:25:50+07:00 |              0 |
| C2-qwen_fixed_seed0         | C2     | B0     | S2         |      0 | none    | True    |        30 | done     |       183.3 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-20T23:28:54+07:00 |              0 |
| C2-qwen_fixed_seed1         | C2     | B0     | S2         |      1 | none    | True    |        30 | done     |       165.5 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-20T23:31:58+07:00 |              0 |
| C2-qwen_fixed_seed2         | C2     | B0     | S2         |      2 | none    | True    |        30 | done     |       174.4 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-20T23:34:44+07:00 |              0 |
| C2-qwen_fixed_seed3         | C2     | B0     | S2         |      3 | none    | True    |        30 | done     |       175.9 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-20T23:37:39+07:00 |              0 |
| C2-qwen_fixed_seed4         | C2     | B0     | S2         |      4 | none    | True    |        30 | done     |       172.2 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | Qwen4-35B-A3B   | 2026-12-20T23:40:36+07:00 |              0 |
| C3-qwen_fixed_seed0         | C3     | B50    | S1         |      0 | none    | True    |        30 | done     |       754   |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-20T23:43:28+07:00 |            337 |
| C3-qwen_fixed_seed1         | C3     | B50    | S1         |      1 | none    | True    |        30 | done     |       675.3 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-20T23:56:03+07:00 |            320 |
| C3-qwen_fixed_seed2         | C3     | B50    | S1         |      2 | none    | True    |        30 | done     |       838.8 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T00:07:19+07:00 |            337 |
| C3-qwen_fixed_seed3         | C3     | B50    | S1         |      3 | none    | True    |        30 | done     |       959.5 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T00:21:18+07:00 |            338 |
| C3-qwen_fixed_seed4         | C3     | B50    | S1         |      4 | none    | True    |        30 | done     |       795.3 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T00:37:18+07:00 |            337 |
| C4-qwen_fixed_seed0         | C4     | B50    | S2         |      0 | none    | True    |        30 | done     |       689.8 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T00:50:34+07:00 |            336 |
| C4-qwen_fixed_seed1         | C4     | B50    | S2         |      1 | none    | True    |        30 | done     |       967.1 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T01:02:04+07:00 |            338 |
| C4-qwen_fixed_seed2         | C4     | B50    | S2         |      2 | none    | True    |        30 | done     |       872   |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T01:18:11+07:00 |            337 |
| C4-qwen_fixed_seed3         | C4     | B50    | S2         |      3 | none    | True    |        30 | done     |       792.5 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T01:32:44+07:00 |            337 |
| C4-qwen_fixed_seed4         | C4     | B50    | S2         |      4 | none    | True    |        30 | done     |       970.9 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T01:45:57+07:00 |            339 |
| C5-cost_up-qwen_fixed_seed0 | C5     | B100   | S1         |      0 | cost_up | True    |        30 | done     |      1294.4 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T05:42:10+07:00 |            673 |
| C5-cost_up-qwen_fixed_seed1 | C5     | B100   | S1         |      1 | cost_up | True    |        30 | done     |      1175.4 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T06:03:45+07:00 |            673 |
| C5-cost_up-qwen_fixed_seed2 | C5     | B100   | S1         |      2 | cost_up | True    |        30 | done     |      1259.2 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T06:23:21+07:00 |            676 |
| C5-cost_up-qwen_fixed_seed3 | C5     | B100   | S1         |      3 | cost_up | True    |        30 | done     |      1354.5 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T06:44:20+07:00 |            677 |
| C5-cost_up-qwen_fixed_seed4 | C5     | B100   | S1         |      4 | cost_up | True    |        30 | done     |      1440.8 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T07:06:55+07:00 |            677 |
| C5-qwen_fixed_seed0         | C5     | B100   | S1         |      0 | none    | True    |        30 | done     |      1276.9 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T02:02:08+07:00 |            672 |
| C5-qwen_fixed_seed1         | C5     | B100   | S1         |      1 | none    | True    |        30 | done     |      1168   |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T02:23:26+07:00 |            674 |
| C5-qwen_fixed_seed2         | C5     | B100   | S1         |      2 | none    | True    |        30 | done     |      1256.9 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T02:42:54+07:00 |            673 |
| C5-qwen_fixed_seed3         | C5     | B100   | S1         |      3 | none    | True    |        30 | done     |      1194   |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T03:03:52+07:00 |            672 |
| C5-qwen_fixed_seed4         | C5     | B100   | S1         |      4 | none    | True    |        30 | done     |      1397.5 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T03:23:46+07:00 |            672 |
| C6-qwen_fixed_seed0         | C6     | B100   | S2         |      0 | none    | True    |        30 | done     |      1138.6 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T03:47:04+07:00 |            673 |
| C6-qwen_fixed_seed1         | C6     | B100   | S2         |      1 | none    | True    |        30 | done     |      1237.8 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T04:06:03+07:00 |            672 |
| C6-qwen_fixed_seed2         | C6     | B100   | S2         |      2 | none    | True    |        30 | done     |      1175.2 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T04:26:41+07:00 |            673 |
| C6-qwen_fixed_seed3         | C6     | B100   | S2         |      3 | none    | True    |        30 | done     |      1167.1 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T04:46:17+07:00 |            674 |
| C6-qwen_fixed_seed4         | C6     | B100   | S2         |      4 | none    | True    |        30 | done     |      1296.7 |      1255546 |       | qwen_fixed | main      |           |  30 | qwen:Qwen4-35B-A3B | Qwen4-35B-A3B   | 2026-12-21T05:05:45+07:00 |            676 |
| G1-qwen_fixed_seed0         | G1     | nan    | S1         |      0 | none    | True    |        30 | done     |         0.8 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | nan             | 2026-12-21T07:30:59+07:00 |              0 |
| G1-qwen_fixed_seed1         | G1     | nan    | S1         |      1 | none    | True    |        30 | done     |         0.8 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | nan             | 2026-12-21T07:31:00+07:00 |              0 |
| G1-qwen_fixed_seed2         | G1     | nan    | S1         |      2 | none    | True    |        30 | done     |         0.7 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | nan             | 2026-12-21T07:31:01+07:00 |              0 |
| G1-qwen_fixed_seed3         | G1     | nan    | S1         |      3 | none    | True    |        30 | done     |         0.7 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | nan             | 2026-12-21T07:31:02+07:00 |              0 |
| G1-qwen_fixed_seed4         | G1     | nan    | S1         |      4 | none    | True    |        30 | done     |         0.7 |      1255546 |       | qwen_fixed | main      |           |  30 | nan                | nan             | 2026-12-21T07:31:03+07:00 |              0 |

## LLM

9852 lời gọi, 251 lần sai định dạng, 35882823 token vào, 8215331 token ra. Chi phí (USD) để trống: config chưa có bảng giá.

## RSI

839 chu kỳ đã chấm, 553 lần giữ, 286 lần loại. Chiến lược: 2637 file trong `strategies/`.

## Chấm bằng chạy lại

839 lần chấm, 553 bản mới được giữ (hiệu > ngưỡng k·SE), 286 bị loại. Chi tiết: `replay_summary.csv`.

## File

| File | Nội dung |
|---|---|
| `run_index.csv` | mỗi run 1 dòng: trạng thái (done / partial / failed), số kỳ, thời gian, commit |
| `master_periods.csv` | mọi dòng periods.csv, thêm cột run, cell, case, scenario, seed, shock, noise |
| `llm_summary.csv` | mỗi (run, DN chính): số lời gọi, gọi lại, sai định dạng, token |
| `rsi_summary.csv` | mỗi (run, DN RSI, chu kỳ): bản chạy, grade, giữ/loại |
| `descriptive_by_cell.csv` | theo (ô, kỳ): TB / min / max qua seed của giá, lợi nhuận từng DN chính, giá TB DN nhỏ, P̄, Q, thị phần, số DN đã rời |
| `replay_summary.csv` | mỗi lần chấm bằng chạy lại (#1): grade bản tốt nhất, bản mới, hiệu, ngưỡng, giữ/loại |
| `cell_summary.csv` | mỗi (ô, biến): TB, SE, KTC 95% qua seed của giá trị TB theo kỳ mỗi run |
| `delta_summary.csv` | mỗi (run, DN chính hoặc 6DN, biến thể DN nhỏ): Δ theo lợi nhuận (CT50), mốc Nash và cấu kết (VND/quý), cờ mẫu số nhỏ, điểm giá so với 100 |
| `strategies/` | văn bản chiến lược RSI `{ô}_seed{n}_{DN}_v{k}.txt` |
| `plots/{ô}.png` | giá 6 DN chính, giá TB DN nhỏ và P̄ theo kỳ |
