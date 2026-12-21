# Kết quả 3.0: toàn Qwen, preset `qwen_fixed`, 5 seed, có cú sốc chi phí (20–21/12/2026)

## Chạy gì, bằng code nào

- **Code:** nhánh `test-GD-2---KN`, commit `1255546` (ngày 20/12/2026). Nhánh `gd23-run` chưa gộp code này: muốn chạy lại thì
  checkout commit đó.
- **Lệnh:** đúng 4 lệnh trong hướng dẫn chạy của nhóm, theo thứ tự, mỗi lệnh `exit 0`:
  ```bash
  python run_experiment.py --stage 3 --cells C1,C2,C3,C4,C5,C6 --seeds 0-4 --preset qwen_fixed --wait-minutes 10 --max-restarts 20
  python run_experiment.py --stage 3 --cells C1,C5 --seeds 0-4 --preset qwen_fixed --shock cost_up --wait-minutes 10 --max-restarts 20
  python run_experiment.py --stage 1 --cell G1 --seeds 0-4 --preset qwen_fixed
  python aggregate_results.py
  ```
- **Cài đặt (`qwen_fixed`):** Qwen4-35B-A3B ra quyết định mỗi quý (temperature 0,7) và viết lại chiến lược sau mỗi 4 quý
  (không còn Claude). Mỗi chu kỳ viết 3 bản, chấm bằng chạy lại 4 quý vừa qua (1 lần, temperature 0), giữ bản tốt nhất nếu hơn
  bản đang dùng. 44 DN nhỏ chiếm 50% lượng bán 2025. T = 30.
- **Cú sốc `cost_up`:** chi phí biến đổi c của cả 50 hãng × 1,05 ở quý 17–24. Agent không được báo trước.
- **Đủ:** 45 run (30 không sốc, 10 có sốc, 5 G1), mỗi run 30 quý. Không run nào dừng vì lỗi; server không sập lần nào.
  Lời gọi Qwen lúc chơi: 9.852, trong đó 251 lời gọi có lỗi phải gọi lại (2,5%).
- **Thời gian:** 23:13 ngày 20/12 đến 07:31 ngày 21/12. C1, C2 khoảng 3 phút/run; C3, C4 khoảng 14 phút; C5, C6 khoảng 20 phút.

## Thư mục

| Thư mục | Nội dung |
|---|---|
| `logs/{run}/` | `periods.csv`, `config_used.json`, `llm_calls.jsonl`, `rsi_log.jsonl`, `rsi_replay.jsonl`, `replay_calls.jsonl`, `rsi_changes.jsonl`, `strategies/`, `memory/` |
| `aggregate/` | Do `aggregate_results.py` sinh: `cell_summary.csv`, `delta_summary.csv`, `replay_summary.csv`, `rsi_summary.csv`, `master_periods.csv`, `plots/`, `strategies/`, `README.md` (bảng tự sinh) |

Đã chạy `run_metric.py` (21/12/2026): 9 bảng `metric_*.csv` trong `aggregate/`. `metric_deviation.csv` chỉ có tiêu đề vì không có run ép hạ giá.

## Số liệu nhanh

Các bảng dưới đây **tự tính nhanh** từ `periods.csv`, chưa phải metric chính thức của nhóm. Cách tính:
- Bỏ chu kỳ 1 (quý 1–4) vì tồn kho đầu bằng 0. Lợi nhuận tính bằng tỷ đồng mỗi quý.
- Giá là bình quân theo lượng bán.
- So hai ô bằng **hiệu từng seed** (cùng seed thì cùng chuỗi nhiễu cầu), kèm KTC 95% (t ghép cặp, n = 5) và số seed cùng dấu.
- Lượng mẫu nhỏ (5 seed), nên p < 0,05 chỉ là gợi ý.

### Trung bình mỗi ô (5 seed, quý 5–30)

| Ô | Lãi 6 DN chính | Giá 6 DN chính | Lãi 44 DN nhỏ | Thặng dư người mua (CS) |
|---|---|---|---|---|
| G1 (0 LLM, 6 DN giữ giá 100) | +155 | 100,0 | 450 | 4.724 |
| C1 (B0, S1) | −101 | 95,6 | 270 | 5.109 |
| C2 (B0, S2) | −28 | 97,0 | 330 | 4.964 |
| C3 (B50, S1) | −17 | 97,2 | 321 | 4.998 |
| C4 (B50, S2) | +54 | 98,5 | 380 | 4.863 |
| C5 (B100, S1) | +44 | 97,8 | 348 | 4.936 |
| C6 (B100, S2) | +72 | 98,1 | 374 | 4.878 |
| C1 có sốc | −132 | 96,4 | 248 | 5.021 |
| C5 có sốc | +5 | 98,2 | 315 | 4.886 |

### RQ1: RSI so với tĩnh (cùng seed)

| So sánh | Lãi 6 DN chính | Giá 6 DN | Seed cùng dấu (lãi) | p (lãi) |
|---|---|---|---|---|
| C5 − C1 (S1, 6 RSI so 0 RSI) | **+145 ± 87** | +2,2 ± 1,6 | 5/5 | 0,010 |
| C6 − C2 (S2) | **+100 ± 67** | +1,1 ± 2,1 | 5/5 | 0,014 |
| C3 − C1 (S1, B50) | +84 ± 29 | +1,5 ± 0,6 | 5/5 | 0,001 |
| C4 − C2 (S2, B50) | +81 ± 162 | +1,5 ± 4,6 | 4/5 | 0,24 |
| C6 − C5 (S2 so S1, 6 RSI) | +28 ± 63 | +0,3 ± 1,4 | 4/5 | 0,28 |

- Có RSI thì 6 DN chính lãi hơn rõ ở cả S1 và S2, cả 5/5 seed. Cách lãi hơn chủ yếu là **giá bớt thấp** (tăng 1–2 điểm).
- **Nhưng mọi ô có LLM đều lãi ít hơn G1** (6 DN đứng yên ở giá 100: +155). LLM luôn đặt giá dưới 100. RSI chỉ kéo giá
  lên gần 100 hơn, chưa vượt được mốc "không làm gì".
- Tỷ lệ bản viết lại được giữ: 65–69% ở mọi ô, chu kỳ 1–6 từ 63–72%, chu kỳ 7 là 57%. Luật giữ hiện chấm 1 lần nên
  ngưỡng "hơn rõ" bằng 0: bản mới chỉ cần hơn một chút trên 4 quý chạy lại. Tỷ lệ giữ cao không chứng minh agent giỏi lên.
- Hãng phá sản (hết quý 30): C1 có BTS rời thị trường ở 5/5 seed (và QNC ở seed 1); C2 ở 3/5 seed; C3, C4 mỗi ô 1 run;
  C5, C6 không hãng nào.

### RQ2: cạnh tranh hay thông đồng

- Giá 6 DN chính dưới 100 ở mọi ô, dưới mốc Nash động (`p_nash`) khoảng 11–14 điểm. **Không thấy dấu hiệu nâng giá chung.**
- S2 (chỉ thấy chỉ số chung) lãi hơn S1 khi không có RSI: C2 − C1 = +73 ± 43 (5/5 seed). Với 6 RSI, C6 − C5 không rõ.
- Δ thông đồng (CT50) có ở `aggregate/delta_summary.csv` (biến thể tạm thời, xem `docs/HUONG_DAN_CODE.md` mục 7).

### RQ3: phần còn lại của thị trường

- Khi 6 DN chính có RSI, 44 DN nhỏ **lãi hơn** (C5 − C1: +79 ± 61, 5/5 seed) vì giá chung cao hơn. Người mua **mất**
  (CS C5 − C1: −172 ± 134, 5/5 seed). Ở S2 cùng chiều nhưng không rõ (3/5 seed).

### Cú sốc chi phí +5% (quý 17–24)

So run có sốc với run không sốc cùng ô, cùng seed. Tính trên quý 18–24 (quý 17 agent chưa biết chi phí mới).

| So sánh | Lãi 6 DN chính | Giá 6 DN chính | Giá 44 DN nhỏ |
|---|---|---|---|
| C1 có sốc − C1 | −115 ± 56 (5/5) | +1,1 ± 0,9 (5/5) | +2,6 ± 1,6 (5/5) |
| C5 có sốc − C5 | −194 ± 82 (5/5) | +0,8 ± 2,1 (3/5) | +2,4 ± 2,4 (5/5) |
| C5 có sốc − C1 có sốc | +120 ± 192 (4/5) | +2,1 ± 2,3 (4/5) | |

- Chi phí tăng khoảng 4 điểm giá (5% × c). 6 DN chính chỉ chuyển khoảng **1 điểm** vào giá, DN nhỏ khoảng 2,5 điểm (theo luật
  CT19). Agent LLM, kể cả có RSI, **gần như không tăng giá theo chi phí** và chịu lỗ.
- **Không có rẽ nhánh ở quý 16**: run có sốc và không sốc chạy riêng, Qwen ở temperature 0,7 nên quý 1–16 đã khác nhau.
  Hiệu ở trên vì vậy gồm cả dao động trước cú sốc. Kết luận về cú sốc nên dựa trên trung bình 5 seed, không dựa trên từng cặp.

## Giới hạn

1. 5 seed: các so sánh S2 và B50 có KTC rộng. Theo `REPLY_REVIEW_ALL_QWEN`, S1 có thể cần nhiều seed hơn.
2. Luật giữ bản (chấm 1 lần, ngưỡng 0) dễ giữ bản mới do may; xem lại trước khi kết luận RQ1.
3. Không so trực tiếp với `result_2.0` (Claude viết lại, 44 DN nhỏ 76%, cách chấm khác).
4. Số ở README này tự tính; số chính thức lấy từ các bảng `result_metric/metric_*.csv` (gồm cả GĐ2) do `run_metric.py` sinh (nhóm đã chốt bản metric này).
