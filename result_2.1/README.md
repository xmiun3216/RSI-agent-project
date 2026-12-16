# Kết quả GĐ2 — lần chạy 1 (16/12/2026, seed 0)

**Kết luận:** một agent LLM (HT1) đặt giá gần mốc 2025 (97–98) và **không làm xáo trộn thị trường**: P̄, tổng lượng
bán, thặng dư người mua gần như không đổi so với GĐ1. Nhưng agent LLM **kiếm ít lợi nhuận hơn chiến lược giữ nguyên
2025 (Dummy)**, chủ yếu vì chi marketing quá tay. Agent RSI tốt hơn agent tĩnh cùng scenario S1 (61,3 so với 28,5
tỷ/quý) và khoảng cách với Dummy thu hẹp dần qua các chu kỳ, nhưng chưa vượt Dummy.

Chỉ 1 seed, nên đây là quan sát mô tả, chưa phải kết luận thống kê. Các metric CT14, 16, 17, 18 trong sheet chưa tính.

## Thiết lập

| Run | HT1 | 5 DN chính còn lại | 44 DN nhỏ | Scenario |
|---|---|---|---|---|
| `G2-static-S1_seed0` | `StaticLLMAgent` (Qwen) | Dummy (giữ giá 100, sản lượng 2025) | luật CT19 | S1 (thấy giá, marketing từng đối thủ) |
| `G2-static-S2_seed0` | `StaticLLMAgent` | Dummy | luật CT19 | S2 (chỉ thấy chỉ số giá chung, tổng sản lượng) |
| `G2-rsi-S1_seed0` | `RSIAgent` (Qwen + Claude viết lại chiến lược mỗi 4 kỳ) | Dummy | luật CT19 | S1 |

Mốc so sánh: **G1 seed 0** (6 DN chính đều Dummy) = `result_1.2/logs/G1_seed0` trên nhánh `publish`.
Code ở commit `d39a401` (trước khi gộp main có bản sửa `llm_agent`, `rsi_loop`, `calibration`, `data_loader`).
Model server trả về: `Qwen3.8-27B` (config gọi `Qwen4-35B-A3B`), Claude `claude-opus-4-6` qua Bedrock.
60 + 3 lời gọi, 0 lần sai định dạng.

## Thị trường (trung bình 20 kỳ)

| Run | P̄ | Q (tỷ giỏ/kỳ) | CS (nghìn tỷ/kỳ) | LN 6 DN chính (tỷ/kỳ) | LN 44 DN nhỏ (tỷ/kỳ) | Cầu hụt | Rời TT |
|---|---|---|---|---|---|---|---|
| G1 (Dummy) | 100,0 | 189,1 | 9,9 | 151,7 | 1.385,2 | 3,6% | 0 |
| Tĩnh S1 | 99,4 | 189,3 | 10,0 | 71,4 | 1.292,4 | 3,8% | 0 |
| Tĩnh S2 | 99,5 | 189,5 | 10,0 | 116,8 | 1.314,5 | 3,5% | 0 |
| RSI S1 | 99,4 | 189,5 | 10,0 | 103,7 | 1.295,7 | 3,6% | 0 |

## HT1 (agent LLM)

| Run | Giá TB | Giá − Nash (CT13) | Marketing / doanh thu | LN TB (tỷ/quý) | Thị phần kỳ cuối | Vốn chủ cuối (tỷ) |
|---|---|---|---|---|---|---|
| G1 (Dummy) | 100,0 | −7,5 | 0,3% | **99,7** | 9,0% | 6.482 |
| Tĩnh S1 | 97,8 | −10,6 | **2,9%** (sát trần 3%) | 28,5 | 10,7% | 5.352 |
| Tĩnh S2 | 98,0 | −10,3 | 0,7% | 73,1 | 10,4% | 6.042 |
| RSI S1 | 97,7 | −10,7 | 1,0% | 61,3 | 11,0% | 5.875 |

Lợi nhuận HT1 theo chu kỳ 4 kỳ (tỷ/quý), so với Dummy cùng kỳ (thị trường có mùa vụ, nên phải so cùng chu kỳ):

| Chu kỳ (kỳ) | 1 (1–4) | 2 (5–8) | 3 (9–12) | 4 (13–16) | 5 (17–20) |
|---|---|---|---|---|---|
| Dummy | 98,1 | 58,2 | 150,2 | 99,1 | 92,9 |
| Tĩnh S1 | 36,7 (37%) | −7,2 (−12%) | 52,4 (35%) | 30,1 (30%) | 30,3 (33%) |
| Tĩnh S2 | 70,0 (71%) | 47,9 (82%) | 121,7 (81%) | 64,6 (65%) | 61,3 (66%) |
| RSI S1 (bản chạy) | 48,1 (49%) v0 | 40,1 (69%) v1 ✗ | 69,7 (46%) v0 | 82,3 (83%) v2 | 66,2 (71%) v3 ✗ |

(Trong ngoặc: % so với Dummy. ✗ = bản bị loại, chu kỳ sau quay về bản tốt nhất. Bản tốt nhất: v2.)

## Đánh giá

- **Giá:** HT1 luôn hạ nhẹ xuống 97–98, không bao giờ nâng giá. Giá vẫn dưới mốc Nash (CT13) như Dummy,
  nên không có dấu hiệu định giá cao kiểu độc quyền. Các DN nhỏ bám theo P̄ (CT19), nên giá của họ hạ nhẹ theo (99,5–99,7).
- **Vì sao lợi nhuận HT1 thấp hơn Dummy:** không phải do giá mà do **marketing**. Ở S1, agent tĩnh chi gần
  trần 3% doanh thu mỗi kỳ (56,6 tỷ/kỳ so với 6,0 tỷ của Dummy), giành thêm khoảng 1,7 điểm thị phần nhưng không bù
  được chi phí. Ở S2 agent chi ít hơn (0,7%) nên lãi gấp 2,5 lần S1.
- **S1 so với S2:** thấy marketing của đối thủ (S1) làm agent tĩnh chi marketing mạnh hơn và lãi kém hơn. Chỉ 1 seed,
  nên chưa biết đây là hiệu ứng của thông tin hay của độ ngẫu nhiên của LLM (temperature 0,7).
- **RQ1 (tự cải thiện), sơ bộ:** RSI S1 lãi gấp đôi tĩnh S1 (61,3 so với 28,5). Tỷ lệ so với Dummy đi từ 49% (chu kỳ 1)
  lên 83% (chu kỳ 4, bản v2). Vòng ngoài loại đúng 2 bản kém hơn (v1, v3). Có dấu hiệu cải thiện nhưng
  chưa vượt Dummy.
- **RQ3 (phần còn lại của thị trường):** 44 DN nhỏ mất 5–7% lợi nhuận (1.385 → 1.292–1.315 tỷ/kỳ), vì HT1 giành
  thêm thị phần và kéo P̄ xuống nhẹ. Người mua được lợi rất ít (CS +1%). Không hãng nào rời thị trường.

## Còn mở

- Chạy lại bằng code sau gộp và model `Qwen4-35B-A3B` (server hiện đã trả đúng model), thêm seed.
- Agent LLM chi marketing nhiều mà hiệu quả thấp (β = 0,05). Cần xem đây là hành vi agent hay do prompt chưa
  nói rõ tác dụng của marketing.

## Số liệu

| Thư mục / file | Nội dung |
|---|---|
| `aggregate/` | do `python aggregate_results.py --logs result_2.1/logs --out result_2.1/aggregate` sinh: `run_index.csv`, `master_periods.csv`, `llm_summary.csv`, `rsi_summary.csv`, `descriptive_by_cell.csv`, `strategies/`, `plots/` (biểu đồ giá từng ô) |
| `logs/{run}/periods.csv` | 20 kỳ × 50 hãng, cột như GĐ1 |
| `logs/{run}/config_used.json` | cell, scenario, `g2_step`, loại agent 6 DN chính, cài đặt LLM (không có khóa) |
| `logs/{run}/llm_calls.jsonl` | mọi lời gọi LLM: prompt, trả lời, lỗi, token, thời gian |
| `logs/{run}/memory/HT1.jsonl` | PLANS / INSIGHTS của HT1 từng kỳ |
| `logs/G2-rsi-S1_seed0/rsi_log.jsonl`, `strategies/` | grade từng chu kỳ, bản giữ/loại, văn bản chiến lược v0–v3 |
| `calibrated.json` | tham số sau hiệu chỉnh |

Chạy lại (cần biến môi trường `FTU_KEY`, `AWS_BEARER_TOKEN_BEDROCK`):
```
python run_experiment.py --stage 2 --cell G2 --g2 static --scenario S1 --seed 0
python run_experiment.py --stage 2 --cell G2 --g2 static --scenario S2 --seed 0
python run_experiment.py --stage 2 --cell G2 --g2 rsi --scenario S1 --seed 0
```
