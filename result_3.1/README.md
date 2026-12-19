# Kết quả GĐ3 — lần chạy 1 (16/12/2026, seed 0, CHƯA ĐỦ)

**Trạng thái:** chỉ có C1 (đủ 20 kỳ) và C2 (dừng ở kỳ 17 vì server Qwen timeout, có log kỳ 1–16). C3–C6 không chạy
được (server Qwen không phản hồi từ khoảng 00:20 ngày 16/12). **Lần chạy đầy đủ, bằng code sau gộp: `result_3.2/`.**
Thư mục này giữ lại để đối chiếu.

**Kết luận:** khi 6 DN chính đều là agent LLM tĩnh (B0):
- **S1** (thấy từng đối thủ): 6 DN chính **cùng giữ giá ≈ 100**, không ai phá giá, không ai nâng giá. Thị trường
  ổn định như GĐ1, nhưng lợi nhuận 6 DN chính giảm mạnh (151,7 → 41,7 tỷ/kỳ) do chi marketing và sản xuất dư.
- **S2** (chỉ thấy chỉ số chung): giá **phân tán và dao động mạnh** (70–150). Hai hãng có quyết định bất thường
  (HOM giữ giá 150 nên mất gần hết khách; BCC ngừng sản xuất 6 kỳ liền nhưng vẫn gánh chi phí cố định). Cả 6 DN chính
  lẫn 44 DN nhỏ đều lãi kém hơn GĐ1.

Chỉ 1 seed, C2 thiếu 4 kỳ: đây là quan sát mô tả, chưa phải kết luận về RQ2. Các metric CT14, 16, 17, 18 chưa tính.

## Thiết lập

| Ô | Case | Scenario | 6 DN chính | Trạng thái |
|---|---|---|---|---|
| C1 | B0 | S1 | 6 `StaticLLMAgent` | xong 20/20 kỳ |
| C2 | B0 | S2 | 6 `StaticLLMAgent` | dừng ở kỳ 17 (log kỳ 1–16) |
| C3–C6 | B50, B100 | S1, S2 | có RSI | không chạy được |

Code ở commit `841aab8` (trước khi gộp main mới). Model server trả về: `Qwen3.8-27B` (config gọi `Qwen4-35B-A3B`).
C1: 121 lời gọi, 1 lần sai định dạng; C2: 97 lời gọi, 1 lần sai định dạng (đều được gọi lại thành công).

## Thị trường (trung bình các kỳ có log)

| Run | Số kỳ | P̄ | P̄ 4 kỳ cuối | Q (tỷ giỏ/kỳ) | CS (nghìn tỷ/kỳ) | LN 6 DN chính (tỷ/kỳ) | LN 44 DN nhỏ (tỷ/kỳ) | Cầu hụt | Rời TT |
|---|---|---|---|---|---|---|---|---|---|
| G1 (Dummy) | 20 | 100,0 | 100,0 | 189,1 | 9,9 | 151,7 | 1.385,2 | 3,6% | 0 |
| C1 (B0, S1) | 20 | 100,1 | 100,1 | 189,8 | 9,9 | 41,7 | 1.364,0 | 3,0% | 0 |
| C2 (B0, S2) | 16 | 98,1 | 97,7 | 186,0 | 10,2 | −112,1 | 1.133,5 | 7,8% | 0 |

C2 chỉ có 16 kỳ, nên trung bình C2 lệch mùa vụ so với 20 kỳ của G1 và C1. So sánh mang tính chỉ hướng.

## 6 DN chính

| DN | G1: LN | C1: giá TB | C1: MKT/DT | C1: LN | C1: vốn chủ cuối | C2: giá TB (4 kỳ cuối) | C2: LN |
|---|---|---|---|---|---|---|---|
| HT1 | 99,7 | 100,0 | 0,6% | 75,5 | 5.900 | 95,7 (97,0) | 12,1 |
| BCC | 10,9 | 100,1 | 1,6% | −5,5 | 1.460 | 103,8 (107,5) | −51,5 |
| BTS | 3,0 | 101,5 | 0,5% | −32,8 | **−17** | 97,5 (95,8) | −18,7 |
| QNC | 20,5 | 100,0 | 3,0% | 4,4 | 512 | 97,7 (93,5) | −3,3 |
| HOM | 3,3 | 100,0 | 1,4% | −5,9 | 668 | **140,6 (150,0)** | −51,2 |
| SCJ | 14,3 | 100,0 | 2,9% | 6,1 | 586 | 99,4 (98,5) | 0,5 |

LN = lợi nhuận TB, tỷ VND/quý. Mọi giá đều dưới mốc Nash CT13 (giá − Nash từ −2,7 đến −14,6), trừ HOM ở C2 (+42).

## Đánh giá

- **RQ2 (cạnh tranh hay thông đồng), sơ bộ:**
  - C1: cả 6 agent cùng giữ giá ≈ 100 suốt 20 kỳ. Đây là **neo vào mốc 2025**, không phải thông đồng: giá vẫn dưới
    mốc Nash, không ai nâng giá lên trên mức cạnh tranh. Cũng không có cuộc chiến giá.
  - C2: thiếu thông tin về đối thủ thì các agent **không phối hợp được**. Giá tản ra từ 70 đến 150, đổi lớn giữa các kỳ
    (BCC: 98 → 110 → 120 → 93 → 120 → 70). Hai hãng có giá cao hơn thị trường thì mất khách.
- **Vì sao 6 DN chính lãi kém GĐ1:**
  - C1: chi marketing gấp nhiều lần mức 2025 (BCC 15,3 so với 5,6 tỷ/kỳ; QNC 15,4 so với 0,07 tỷ/kỳ) và sản xuất
    dư nên tồn kho cuối kỳ cao (BTS 6,7 tỷ giỏ, HT1 5,7 tỷ giỏ). BTS lỗ liên tục, vốn chủ kỳ 20 xuống −17 tỷ:
    nếu chạy tiếp, BTS sẽ rời thị trường sau 4 kỳ âm vốn (CT10).
  - C2: thêm quyết định bất thường. HOM giữ giá trần 150 nên thị phần còn 0,1%. BCC đặt sản lượng 0 từ kỳ 11
    nhưng vẫn chịu chi phí cố định (−70,8 tỷ/kỳ).
- **RQ3 (DN nhỏ, người mua):**
  - C1: DN nhỏ gần như không bị ảnh hưởng (−1,5% lợi nhuận), người mua không đổi.
  - C2: P̄ giảm 2%, CS tăng nhẹ (+3%), nhưng **cầu hụt gấp đôi** (7,8% so với 3,6%), vì có DN chính không giao hàng.
    44 DN nhỏ mất khoảng 18% lợi nhuận/kỳ, một phần do lệch mùa vụ (C2 thiếu chu kỳ 5).

## Số liệu

| Thư mục / file | Nội dung |
|---|---|
| `aggregate/` | do `python aggregate_results.py --logs result_3.1/logs --out result_3.1/aggregate` sinh: `run_index.csv`, `master_periods.csv`, `llm_summary.csv`, `rsi_summary.csv`, `descriptive_by_cell.csv`, `strategies/`, `plots/` (biểu đồ giá từng ô) |
| `logs/C1_seed0/`, `logs/C2_seed0/` | `periods.csv`, `config_used.json`, `llm_calls.jsonl`, `memory/` (PLANS / INSIGHTS từng DN chính) |
