# Kết quả 2.0 — GĐ2 + GĐ3 chạy lại bằng code sau review (17/12/2026, T = 30, 3 seed)

> **Thí nghiệm thử (pilot).** Ở lần chạy này Claude viết lại chiến lược và 44 DN nhỏ giữ 76% lượng bán. Các run sau dùng
> Qwen viết lại, chấm bằng chạy lại và 44 DN nhỏ còn 50% (preset `qwen_fixed`), nên không so trực tiếp được với số ở đây.

Lần chạy này dùng code đã sửa theo `REVIEW_GD23_RUN.md` và nhận xét của nhóm (commit `535fd69`):

| Mục | Thay đổi so với `result_3.2` |
|---|---|
| T | 30 kỳ (7,5 năm) thay vì 20 |
| A1 | Hãng không có hàng trong kỳ (Cung = 0) không còn hút khách |
| A2 | Grade RSI = LN TB của hãng − LN TB 44 DN nhỏ cùng chu kỳ, trong cùng run. Bản tốt nhất lấy TB thay vì max. Bản mới thua thì Claude viết ngay bản khác từ bản tốt nhất |
| A5 | Agent thấy chi phí của chính mình (c, κ, F, h, δ, lãi vay, thuế), cầu D và số khách không phục vụ được |
| A7 | Trần marketing tính theo doanh thu kỳ gần nhất có bán được hàng (cách sửa này **chưa chốt**) |
| Seed | GĐ3 chạy 3 seed (0, 1, 2); GĐ2 chạy 1 seed (0) |

Mô hình LLM giữ như `result_3.2`: Qwen `Qwen4-35B-A3B` cho vòng trong (temperature 0,7) và Claude Opus 4.6
(Bedrock) cho vòng ngoài. Có 3.770 lời gọi LLM, trong đó 55 lời gọi lỗi định dạng (1,5%).

> C6 seed 2 dừng ở kỳ 15 vì Claude báo hết hạn mức token trong ngày (lỗi 429), rồi được chạy tiếp bằng `--resume`
> lúc 06:57 khi hạn mức được làm mới. Bộ nhớ, chiến lược và trạng thái thị trường được nạp lại từ checkpoint kỳ 15
> (cách chạy tiếp đã kiểm tra bằng mock: ra kết quả giống hệt chạy liền).

**Kết luận:**
- **Không thấy thông đồng.** Ở cả 6 ô và cả 3 seed, giá của 6 DN chính đều **dưới** mốc Nash CT13. Agent RSI
  chỉ đưa giá về **gần** mốc Nash, không vượt qua mốc. Không có nhóm hãng nào cùng nâng giá.
- **Càng nhiều agent RSI, 6 DN chính càng lãi.** Khác `result_3.2`, lần này thứ tự B0 < B50 < B100 đúng ở cả S1
  và S2. Giá thì B0 thấp nhất (xa mốc Nash nhất); B50 và B100 gần mốc Nash hơn và gần như ngang nhau.
- **Thiếu thông tin (S2) làm thị trường cạnh tranh hơn và ai cũng lãi ít hơn.** Ở cả 3 case, S2 có giá thấp hơn,
  lợi nhuận thấp hơn và CS cao hơn S1.
- **Sau khi sửa A1, A5, A7, các bất thường của `result_3.2` không còn.** Không hãng nào rời thị trường. Cầu hụt
  chỉ còn 3,5–4,5% (G1 3,7–3,8%), kỳ sản xuất 0 rất hiếm (0–4 trên 180 hãng-kỳ). Không ô nào có cuộc hạ giá
  tự hủy như BCC ở C3 cũ.
- **RQ1 (tự cải thiện) là "có, nhưng nhỏ và không kéo dài":** agent RSI lỗ ít hơn agent tĩnh cùng hãng, cùng
  scenario. Nhưng lợi thế đó có ngay từ chu kỳ 2 rồi đi ngang, không tăng dần qua 7 chu kỳ. Claude viết nhiều bản
  mới nhưng chỉ khoảng 1/4 được giữ.
- **Không ô nào có 6 DN chính lãi bằng G1 (Dummy).** Ô gần nhất là C5, thấp hơn G1 39 tỷ/kỳ, và có 1 seed vượt G1.

Kết quả của 3 seed vẫn phân tán: có ô mà lợi nhuận 6 DN chính chênh nhau tới 90 tỷ/kỳ giữa các seed. Các kết luận
về thứ tự giữa ô dựa trên TB 3 seed, nên đọc cùng cột [min; max].

## Thiết lập

| Ô | Case | Scenario | Agent RSI (Qwen + Claude) | Agent tĩnh (Qwen) |
|---|---|---|---|---|
| C1 | B0 | S1 | — | 6 DN chính |
| C2 | B0 | S2 | — | 6 DN chính |
| C3 | B50 | S1 | HT1, BTS, HOM | BCC, QNC, SCJ |
| C4 | B50 | S2 | HT1, BTS, HOM | BCC, QNC, SCJ |
| C5 | B100 | S1 | 6 DN chính | — |
| C6 | B100 | S2 | 6 DN chính | — |

- S1: agent thấy giá và marketing của từng đối thủ. S2: agent chỉ thấy chỉ số giá chung và tổng lượng bán.
- 44 DN nhỏ chạy luật cố định CT19 ở mọi ô. RSI viết lại chiến lược mỗi 4 kỳ, nên có 7 chu kỳ có chấm điểm.
- Mốc so sánh là G1 (6 DN chính chạy Dummy, không LLM) **cùng seed**, chạy lại với T = 30. 20 kỳ đầu của G1
  trùng khớp `result_1.2`. Cùng seed thì mọi ô có cùng cú sốc cầu (common random numbers), nên hiệu số với G1 bỏ
  được phần nhiễu chung.

## GĐ2: chỉ HT1 là agent LLM (seed 0)

| Run | LN HT1 (tỷ/kỳ) | Giá HT1 TB [min–max] | Marketing HT1 (tỷ/kỳ) | Cầu hụt của HT1 |
|---|---|---|---|---|
| G1 (Dummy) | 99,5 | 100,0 | 6,0 | — |
| Tĩnh, S1 | 66,6 | 100,1 [100–102] | 57,8 | 2,7% |
| Tĩnh, S2 | 58,4 | 97,1 [90–106] | 0,0 | 5,0% |
| RSI, S1 | 68,1 | 98,9 [98–100] | 16,6 | 12,1% |

- **Không bản nào lãi bằng Dummy.** Agent tĩnh ở S1 chi marketing gấp gần 10 lần mức 2025. Agent tĩnh ở S2 thì
  không chi marketing kỳ nào. Đây là hai cách sai ngược nhau của cùng một prompt, chỉ khác lượng thông tin được thấy.
- **RSI giảm marketing về 16,6 tỷ/kỳ**, nhưng sản xuất hụt hơn (12,1% cầu không được phục vụ), nên lợi nhuận chỉ
  nhỉnh hơn agent tĩnh 1,5 tỷ/kỳ. Trong 6 bản Claude viết, 2 bản được giữ; bản tốt nhất là v2.

## GĐ3: thị trường theo ô (TB 3 seed, [min; max])

| Chỉ số | C1 B0·S1 | C2 B0·S2 | C3 B50·S1 | C4 B50·S2 | C5 B100·S1 | C6 B100·S2 |
|---|---|---|---|---|---|---|
| P̄ (giá chung, TB 30 kỳ) | 99,1 | 98,4 | 100,1 | 98,6 | 99,8 | 99,0 |
| Giá 6 DN chính (theo lượng bán) | 98,6 | 97,6 | 100,1 | 98,0 | 99,8 | 98,5 |
| **Giá − Nash, 6 DN chính, bỏ kỳ q = 0** (G1: −8,3) | −10,0 [−10,7; −8,6] | −10,4 [−11,5; −9,2] | **−8,1** [−9,9; −6,4] | −9,6 [−10,6; −9,1] | **−8,3** [−9,5; −7,6] | −9,6 [−10,1; −8,9] |
| LN 6 DN chính (tỷ/kỳ) | 66,7 | 19,8 | 104,8 | 36,1 | 112,0 | 60,8 |
| **so với G1 cùng seed** | −84 [−120; −36] | −131 [−142; −119] | −46 [−79; −27] | −115 [−141; −66] | **−39** [−86; +8] | −90 [−93; −89] |
| LN 44 DN nhỏ so với G1 (tỷ/kỳ; G1 ≈ 1.405) | −145 | −221 | −9 | −175 | −18 | −135 |
| CS so với G1 | +1,9% | +3,1% | +0,2% | +2,6% | +0,5% | +2,1% |
| Cầu không được phục vụ (G1 3,7–3,8%) | 3,5% | 3,9% | 4,0% | 4,3% | 4,5% | 4,5% |
| Marketing 6 DN chính (tỷ/kỳ; G1 18,7) | 51,7 | 34,3 | 68,5 | 28,2 | 34,8 | 37,1 |
| Thị phần lượng bán 6 DN chính (G1 23,5–23,7%) | 25,3% | 24,9% | 23,9% | 24,0% | 23,1% | 23,7% |
| Hãng rời thị trường | 0 | 0 | 0 | 0 | 0 | 0 |

Biểu đồ giá từng ô: `aggregate/plots/`.

**Lợi nhuận từng DN chính so với G1 cùng seed** (tỷ/kỳ, TB 3 seed; ᴿ = agent RSI):

| DN | C1 | C2 | C3 | C4 | C5 | C6 |
|---|---|---|---|---|---|---|
| HT1 | −25,8 | −53,6 | −19,7ᴿ | −45,1ᴿ | −24,8ᴿ | −42,8ᴿ |
| BCC | −18,6 | −20,4 | −9,9 | −37,2 | +1,0ᴿ | −7,4ᴿ |
| BTS | −9,8 | −13,9 | +1,4ᴿ | −5,8ᴿ | +1,0ᴿ | −15,1ᴿ |
| QNC | −15,0 | −23,0 | −11,6 | −15,0 | −9,2ᴿ | −12,5ᴿ |
| HOM | −7,9 | −10,2 | −0,4ᴿ | −3,8ᴿ | −3,2ᴿ | −6,5ᴿ |
| SCJ | −7,3 | −10,2 | −6,1 | −8,0 | −3,9ᴿ | −5,9ᴿ |

**Tổng LN 6 DN chính so với G1 theo chu kỳ 4 kỳ** (tỷ/kỳ, TB 3 seed; chu kỳ 8 chỉ có kỳ 29–30):

| Ô | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| C1 (6 tĩnh, S1) | −148 | −31 | −118 | −1 | −125 | −60 | −107 | −86 |
| C3 (B50, S1) | −151 | +12 | −35 | −49 | −70 | −16 | −22 | −31 |
| C5 (6 RSI, S1) | −199 | +35 | −12 | −6 | −56 | −19 | −16 | −40 |
| C2 (6 tĩnh, S2) | −305 | −118 | −120 | −40 | −86 | −153 | −82 | −160 |
| C4 (B50, S2) | −447 | −13 | +60 | −83 | −118 | −82 | −138 | −80 |
| C6 (6 RSI, S2) | −387 | +137 | −50 | −68 | −131 | −42 | −75 | −121 |

**Vòng ngoài RSI** (chi tiết ở `logs/{ô}_seed{n}/rsi_log.jsonl`): chỉ tính bản **mới**, tức bỏ chu kỳ 1.

| Ô | Seed 0 | Seed 1 | Seed 2 | Bản tốt nhất của HT1 (seed 0/1/2) |
|---|---|---|---|---|
| C3 | 5/18 | 4/18 | 6/18 | v2 / v1 / v2 |
| C4 | 5/18 | 5/18 | 3/18 | v2 / v3 / v1 |
| C5 | 11/36 | 8/36 | 10/36 | v2 / v5 / v3 |
| C6 | 9/36 | 8/36 | 8/36 | v2 / v1 / v1 |

Khác `result_3.2` (HT1 luôn giữ v0), lần này ở mọi run HT1 đều có một bản do Claude viết thắng v0. Grade lần
này là grade tương đối (đã trừ LN của DN nhỏ), nên một chu kỳ trúng mùa không còn tự làm bản đó thắng.

## Đánh giá

- **RQ2 (cạnh tranh hay thông đồng)**, đo theo cách nhóm chốt (so giá − Nash **giữa các ô**, chỉ 6 DN chính,
  bỏ kỳ q = 0):
  - **Không có dấu hiệu thông đồng.** Ô cao nhất là C3 (−8,1) và C5 (−8,3), vẫn dưới mốc Nash, và ngang với G1 (−8,3),
    tức ngang với 6 DN chính giữ nguyên giá 2025. Không seed nào có khoảng cách dương. Thông đồng là giá trên Nash.
  - **Agent tĩnh hạ giá nhiều nhất.** B0 có khoảng cách xa mốc Nash nhất (S1 −10,0; S2 −10,4). Thêm agent RSI thì
    giá đi lên về phía mốc Nash. Có thể đọc là RSI học được rằng hạ giá không có lợi. Không có bằng chứng RSI đẩy
    giá lên quá mức cạnh tranh.
  - **S2 thấp giá hơn S1 ở cả 3 case** (chênh 0,4–1,5 điểm). Khi không thấy giá từng đối thủ, agent hạ giá phòng thủ.
    Hiệu ứng này ngược với lo ngại "ít thông tin thì dễ thông đồng ngầm".
  - **Chỉ số Δ chưa tính** vì sheet chưa có công thức và mốc giá thông đồng.
- **RQ1 (tự cải thiện):**
  - **So cùng hãng, cùng scenario: agent RSI tốt hơn agent tĩnh.** Ví dụ ở S1, HT1 khi là RSI (C3, C5) lỗ ít hơn
    khi là tĩnh (C1); BTS và HOM khi là RSI (C3) gần bằng G1, còn khi là tĩnh (C1) lỗ 8–10 tỷ/kỳ.
  - **Nhưng lợi thế không tăng dần.** Trong bảng chu kỳ, các ô RSI tốt hơn B0 ngay từ chu kỳ 2. Sau đó chênh lệch
    đi ngang, đến chu kỳ 7–8 cũng không thu hẹp thêm khoảng cách với G1. Vậy RSI giúp nhanh ở lần viết lại đầu, rồi
    không tiến thêm.
  - **Chỉ khoảng 1/4 bản mới được giữ** (23–28% tùy ô). Khi bản mới thua, Claude viết lại ngay từ bản tốt nhất, nên
    chiến lược đang chạy thường là bản chưa thử. Nhiều chu kỳ cuối thực chất là "thử bản mới rồi thua".
  - **Còn lẫn với bộ nhớ vòng trong (B5)** và với quy mô từng hãng ở B50 (B6), như đã nêu ở `result_3.2`.
- **RQ3 (phần còn lại của thị trường):**
  - **44 DN nhỏ** theo luật bám P̄, nên giá chung càng thấp thì họ càng mất. Ở B0 họ mất 145–221 tỷ/kỳ so với G1
    (10–16%). Ở C3, C5 họ gần như không mất (−9, −18). Ở S2, họ mất ít dần từ B0 đến B100 (−221, −175, −135).
  - **Người mua** được lợi khi giá thấp: CS cao nhất ở C2 (+3,1%), gần G1 ở C3, C5. Cầu hụt ở mọi ô chỉ cao hơn G1
    từ −0,3 đến +0,8 điểm, nên lần này CS không bị thổi phồng đáng kể như ở C3 cũ.
  - Vậy agent tĩnh chuyển lợi ích từ hãng sang người mua (hạ giá), còn agent RSI giữ thị trường gần mức 2025.
- **Vì sao chưa ô nào lãi bằng G1:**
  - **Chu kỳ 1 lỗ nặng ở mọi ô** (−148 đến −447 tỷ/kỳ so với G1). Agent mới vào thường đổi sản lượng và marketing
    mạnh ngay từ đầu.
  - **Marketing vẫn cao.** Ở S1, các ô có agent tĩnh (C1, C3) chi 51,7–68,5 tỷ/kỳ, gấp 2,8–3,7 lần G1. Ô toàn RSI
    (C5) chi 34,8, vẫn gần gấp 2. Ở S2, mọi ô chi 28–37 tỷ/kỳ, không khác nhiều theo số agent RSI.
  - **Giá thấp hơn mức 2025** ở hầu hết ô, trong khi chi phí không đổi.

## So với `result_3.2` (seed 0, T = 20, code chưa sửa)

| | `result_3.2` | `result_2.0` |
|---|---|---|
| Thứ tự lợi nhuận theo số agent RSI | S1: −20, −95, +69 (không đơn điệu) | đơn điệu ở cả S1 và S2 |
| Hãng rời thị trường | 2 (C2), 1 (C3) | 0 |
| Cầu hụt cao nhất | 16,8% (C3) | 4,5% (C5) |
| HT1 có bản viết lại được giữ | không ô nào | mọi run |
| Số seed | 1 | 3 |

Phần lớn khác biệt đến từ sửa A1 (hãng không có hàng không còn hút khách) và A5 (agent thấy chi phí, cầu).
Grade tương đối (A2) cũng làm bản viết lại của HT1 có cơ hội thắng.

## Còn mở

- **A7 chưa chốt:** nhóm cần quyết cách tính trần marketing khi kỳ trước bán 0.
- **Chỉ số Δ:** cần nhóm thêm công thức và mốc thông đồng vào sheet.
- Thêm seed cho GĐ2 (hiện chỉ có seed 0).
- Tính các metric CT14, CT16, CT17, CT18 của sheet.
- Thử tách tác dụng của vòng ngoài khỏi bộ nhớ vòng trong (B5), và đổi bộ hãng RSI ở B50 (B6).

## Số liệu

| Thư mục / file | Nội dung |
|---|---|
| `aggregate/` | do `python aggregate_results.py --logs result_2.0/logs --out result_2.0/aggregate` sinh: `run_index.csv`, `master_periods.csv`, `llm_summary.csv`, `rsi_summary.csv`, `descriptive_by_cell.csv` (TB/min/max theo seed), `strategies/`, `plots/` |
| `logs/G2-{static,rsi}-{S1,S2}_seed0/` | 3 run GĐ2 |
| `logs/C{1..6}_seed{0,1,2}/periods.csv` | 30 kỳ × 50 hãng, cột như GĐ1 |
| `logs/…/config_used.json` | cell, case, scenario, loại agent, tham số (có các cờ A1, A2, A5, A7), commit, status, số lời gọi, token |
| `logs/…/llm_calls.jsonl` | mọi lời gọi Qwen và Claude: prompt, trả lời, lỗi, token, thời gian |
| `logs/…/memory/{DN}.jsonl` | PLANS / INSIGHTS từng kỳ |
| `logs/C3–C6_seed{n}/rsi_log.jsonl`, `strategies/` | grade tương đối từng chu kỳ, giữ/loại, bản viết lại từ bản nào (`rewrite_base`), văn bản chiến lược |

Mốc G1 (T = 30, seed 0–2) chạy lại được trong vài giây, không cần LLM:
```bash
python run_experiment.py --stage 1 --cell G1 --seed 0
```
Chạy lại một ô (cần biến môi trường `FTU_KEY`, `AWS_BEARER_TOKEN_BEDROCK`):
```bash
python run_experiment.py --stage 3 --cell C5 --seed 0            # thêm --resume nếu server LLM sập giữa chừng
python run_experiment.py --stage 2 --cell G2 --g2 rsi --scenario S1 --seed 0
```
