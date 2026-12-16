# GĐ3 — lần chạy 1 (seed 0, chưa xong)

Nhánh `gd23-run`. Lệnh: `python run_experiment.py --stage 3 --cell Cx --seed 0`.

| Ô | Case, scenario | Trạng thái |
|---|---|---|
| C1 | B0, S1 | xong 20/20 kỳ |
| C2 | B0, S2 | partial: dừng ở kỳ 17 (server Qwen timeout), có log kỳ 1–16 |
| C3–C6 | B50/B100 | chưa có: server Qwen (llm.ftds.online) không phản hồi từ khoảng 00:20 ngày 16/12 |

Model thực tế server trả về: `Qwen3.8-27B` (config gọi `Qwen4-35B-A3B`); Claude: `claude-opus-4-6` qua Bedrock.

Code ở commit `841aab8` (TRƯỚC khi gộp main mới). Lần chạy sau nên chạy lại cả C1–C6 bằng code sau gộp.
