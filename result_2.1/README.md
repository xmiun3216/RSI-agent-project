# GĐ2 — lần chạy 1 (seed 0)

Nhánh `gd23-run`, code ở commit `d39a401` (TRƯỚC khi gộp main có bản sửa llm_agent/rsi_loop và calibration/data_loader mới).
Cần chạy lại bằng code sau gộp để dùng làm kết quả chính thức.

| Run | Lệnh |
|---|---|
| `G2-static-S1_seed0` | `python run_experiment.py --stage 2 --cell G2 --g2 static --scenario S1 --seed 0` |
| `G2-static-S2_seed0` | `... --g2 static --scenario S2 --seed 0` |
| `G2-rsi-S1_seed0` | `... --g2 rsi --scenario S1 --seed 0` |

Model thực tế server trả về: `Qwen3.8-27B` (config gọi `Qwen4-35B-A3B`); Claude: `claude-opus-4-6` qua Bedrock.
