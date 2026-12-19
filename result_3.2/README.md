# Kết quả GĐ3 — lần chạy 2 (16/12/2026, seed 0, đủ C1–C6)

> **Đã sửa sau review (16/12/2026).** README này đã sửa theo `REVIEW_GD23_RUN.md` và nhận xét của nhóm (mục
> "Đính chính" bên dưới). Lần chạy này dùng thiết kế **chưa sửa**: hãng không có hàng vẫn hút khách (A1), agent
> không thấy chi phí và cầu (A5), grade theo lợi nhuận thô. Nên đọc đây là **bản xem trước**. Kết quả chính,
> chạy bằng code đã sửa và T = 30, nằm ở `result_2.0/`.

**Kết luận (đã sửa):**
- **Không thấy thông đồng.** Thông đồng nghĩa là giá **trên** mốc Nash CT13. Ở cả 6 ô, giá TB của 6 DN chính
  (bỏ các kỳ q = 0) đều dưới mốc Nash: khoảng cách giá − Nash từ −11,8 đến −6,5. Không có nhóm DN nào cùng nâng giá.
  P̄ ≤ 100 là bằng chứng yếu, vì 74–80% lượng bán là của 44 DN nhỏ chạy luật bám P̄ (A4). Vì vậy RQ2 đo trên
  giá riêng của 6 DN chính.
- **C3 có cầu hụt 16,8% vì hai nguyên nhân chồng lên nhau, không phải một cuộc hạ giá có chủ đích:**
  - **(A1) Lỗi mô hình:** BCC sản xuất 0 từ kỳ 9 đến 20 và đặt giá sàn 70, nhưng vẫn ở trong tập lựa chọn và hút
    khoảng 20% cầu. Riêng phần này gây 11,1 trong 16,8 điểm cầu hụt.
  - **(A5) Agent tối ưu sai vì thiếu thông tin:** ở kỳ 6–8, BCC đã chạy hết công suất (10,16 tỷ giỏ) mà vẫn hạ giá
    từ 80 xuống 70, trong khi cầu đổ về nó là 28–55 tỷ giỏ. Hạ giá khi đang thiếu hàng chỉ làm mất doanh thu.
    Agent không thấy chi phí và cầu của mình.
- **Số agent RSI và lợi nhuận không đi theo một chiều.** Ở S1: B0 −20, **B50 −95 (thấp nhất)**, B100 +69 tỷ/kỳ.
  Ở S2: B0 −47, B50 +43, B100 +43. B50 S1 thấp nhất chủ yếu vì lỗi A1 ở C3.
- **RQ1 mới là gợi ý, chưa thành kết luận.** Ở S1, khoảng cách giữa 6 agent RSI và Dummy thu hẹp qua các chu kỳ
  (C5 − Dummy: −272, −126, −23, +18, −15 tỷ/kỳ), còn 6 agent tĩnh thì không (C1 − Dummy: −233, −237, −47, −208,
  −133). Nhưng đây chỉ là 1 seed. Cùng chiến lược v0 ở chu kỳ 1 mà C1 và C5 đã lệch nhau khoảng 40 tỷ/kỳ, chỉ do
  độ ngẫu nhiên của LLM. Ở S2, kết quả lẫn lộn.
- **RSI không giúp được HT1.** So công bằng với TB mọi lần chạy v0, bản v2 do Claude viết thua ở cả 4 ô (bảng ở
  mục Đính chính), và chu kỳ v2 chạy không phải năm xấu.
- **Không ô nào có LLM lãi bằng GĐ1 (Dummy, 151,7 tỷ/kỳ).** Agent LLM chi marketing nhiều hơn mức 2025 và
  quyết định sản lượng chưa khớp cầu.

Chỉ 1 seed, nên đây là quan sát mô tả, chưa phải kết luận thống kê. Các metric CT14, 16, 17, 18 trong sheet chưa tính.
Lần chạy 1 (thiếu ô, code cũ) ở `result_3.1/`.

## Thiết lập

| Ô | Case | Scenario | Agent RSI (Qwen + Claude) | Agent tĩnh (Qwen) |
|---|---|---|---|---|
| C1 | B0 | S1 | — | 6 DN chính |
| C2 | B0 | S2 | — | 6 DN chính |
| C3 | B50 | S1 | HT1, BTS, HOM | BCC, QNC, SCJ |
| C4 | B50 | S2 | HT1, BTS, HOM | BCC, QNC, SCJ |
| C5 | B100 | S1 | 6 DN chính | — |
| C6 | B100 | S2 | 6 DN chính | — |

S1: agent thấy giá và marketing từng đối thủ. S2: chỉ thấy chỉ số giá chung và tổng sản lượng. 44 DN nhỏ luôn chạy
luật CT19. Mốc so sánh: G1 seed 0 (6 DN chính Dummy, giữ giá 100) = `result_1.2` trên nhánh `publish`.

Code: nhánh `gd23-run` sau khi gộp main (commit `0d3de08` trở đi). Model: `Qwen4-35B-A3B` (temperature 0,7),
`claude-opus-4-6` qua Bedrock. 772 lời gọi, 13 lần sai định dạng (đều gọi lại thành công). Chạy 18:04–18:59.

## Thị trường (trung bình 20 kỳ)

| Ô | P̄ | P̄ 4 kỳ cuối | Q (tỷ giỏ/kỳ) | CS (nghìn tỷ/kỳ) | LN 6 DN chính (tỷ/kỳ) | LN 44 DN nhỏ (tỷ/kỳ) | Cầu hụt | Rời TT |
|---|---|---|---|---|---|---|---|---|
| G1 (Dummy) | 100,0 | 100,0 | 189,1 | 9,9 | 151,7 | 1.385,2 | 3,6% | 0 |
| C1 B0 S1 | 98,1 | 97,5 | 189,5 | 10,3 | −20,2 | 1.127,1 | 4,2% | 0 |
| C2 B0 S2 | 99,1 | 99,3 | 185,1 | 10,0 | −46,5 | 1.353,4 | 7,2% | **QNC (kỳ 13), BTS (kỳ 15)** |
| C3 B50 S1 | 97,7 | 96,2 | **176,1** | **10,7** | **−95,2** | **999,0** | **16,8%** | 0 |
| C4 B50 S2 | 99,1 | 98,6 | 188,2 | 10,1 | 42,8 | 1.229,6 | 5,0% | 0 |
| C5 B100 S1 | 99,5 | 99,7 | 188,2 | 10,0 | **68,6** | 1.349,1 | 4,7% | 0 |
| C6 B100 S2 | 99,1 | 99,1 | 186,8 | 10,0 | 42,6 | 1.312,4 | 5,9% | 0 |

Đường P̄ theo kỳ:
- C1: giảm đều từ 99,9 xuống khoảng 97,5.
- C3: giảm mạnh nhất, từ 99,9 xuống 96,1.
- C5: ổn định nhất, trong khoảng 99,3–99,8.
- C2, C4, C6: dao động quanh 98,5–99,5.

## 6 DN chính: lợi nhuận TB (tỷ VND/quý) và giá TB

| DN | G1 Dummy | C1 B0 S1 | C3 B50 S1 | C5 B100 S1 | C2 B0 S2 | C4 B50 S2 | C6 B100 S2 |
|---|---|---|---|---|---|---|---|
| HT1 | 99,7 | 38,8 (97,0) | 36,9 (95,8)ᴿ | 73,9 (98,9)ᴿ | 81,9 (99,8) | 55,9 (98,0)ᴿ | 72,6 (98,1)ᴿ |
| BCC | 10,9 | −23,9 (97,6) | **−88,2 (85,8)** | 1,7 (100,2)ᴿ | −12,9 (101,4) | −12,0 (97,3) | −38,2 (100,8)ᴿ |
| BTS | 3,0 | −23,9 (97,0) | −3,5 (100,2)ᴿ | −25,9 (119,8)ᴿ | −51,4 (107,9) rời | −2,8 (99,5)ᴿ | −4,7 (112,3)ᴿ |
| QNC | 20,5 | −3,1 (96,9) | −20,6 (95,0) | 8,0 (98,8)ᴿ | −30,2 (94,1) rời | 11,6 (100,5) | 3,0 (98,1)ᴿ |
| HOM | 3,3 | −11,9 (96,7) | −18,7 (98,3)ᴿ | −1,3 (99,5)ᴿ | −43,6 (125,3) | −16,0 (102,2)ᴿ | −1,4 (98,3)ᴿ |
| SCJ | 14,3 | 3,8 (97,5) | −1,1 (105,0) | 12,2 (100,2)ᴿ | 9,7 (98,4) | 6,0 (99,0) | 11,4 (100,8)ᴿ |

ᴿ = agent RSI; không đánh dấu = agent tĩnh. Số trong ngoặc là giá TB 20 kỳ.

## Agent RSI: tổng lợi nhuận 6 DN chính theo chu kỳ 4 kỳ (tỷ/quý)

Thị trường có mùa vụ, nên so cùng chu kỳ với Dummy (G1).

| Chu kỳ | 1 (kỳ 1–4) | 2 (5–8) | 3 (9–12) | 4 (13–16) | 5 (17–20) |
|---|---|---|---|---|---|
| Dummy (G1) | 133 | 134 | 203 | 157 | 131 |
| S1, 6 tĩnh (C1) | −100 | −103 | 156 | −51 | −2 |
| S1, 6 RSI (C5) | −139 | 8 | 180 | **175** | 116 |
| S2, 6 tĩnh (C2) | −347 | −49 | −2 | 168 | −2 |
| S2, 6 RSI (C6) | −361 | 339 | 108 | 61 | 69 |

Vòng ngoài RSI (chi tiết ở `logs/{ô}_seed0/rsi_log.jsonl`):
- **HT1** (DN lớn nhất, chiến lược gốc đã lãi): ở cả 4 ô C3–C6, mọi bản Claude viết lại đều bị loại. So với TB
  mọi lần chạy v0, bản v2 vẫn thua ở cả 4 ô (xem mục Đính chính), nên RSI không giúp được HT1.
- **Tỷ lệ giữ thật:** chỉ tính bản **mới** (bỏ chu kỳ 1 và các lần chạy lại bản tốt nhất, vốn được giữ tự động),
  thì 21 trên 51 bản mới được giữ (41%).
- **Các DN nhỏ hơn** (BCC, BTS, HOM, SCJ), bắt đầu bằng lỗ ở chu kỳ 1: bản viết lại thường được giữ. Ví dụ:
  - BTS ở C5: −181 → −16 → 5 → 62 tỷ/quý (v0 → v3).
  - BCC ở C5: −22 → 27 (v0 → v3).
  - SCJ ở C5: 0 → 20 (v0 → v2).

## Đánh giá

- **RQ2 (cạnh tranh hay thông đồng):**
  - **Không có dấu hiệu thông đồng.** Giá TB của 6 DN chính (bỏ kỳ q = 0) dưới mốc Nash CT13 ở mọi ô (bảng ở mục
    Đính chính). Vài hãng có giá trên Nash (BTS ở C5, C6; HOM ở C2, C4), nhưng đó là một hãng đơn lẻ đặt giá cao
    rồi mất thị phần, không phải cả nhóm cùng nâng giá.
  - **C1 (B0, S1) là ô hạ giá rõ nhất:** khoảng cách giá − Nash −11,8, xa mốc hơn các ô khác. Ở C3, phần lớn những
    gì trông như cuộc hạ giá thực ra là lỗi A1 cộng với agent tối ưu sai (A5); xem Kết luận.
  - **Agent RSI làm thị trường ổn định hơn.** B100 S1 (C5) có P̄ ổn định nhất (99,3–99,8) và 6 DN chính lãi nhiều
    nhất trong GĐ3. Đây là giá gần mức 2025 chứ không phải giá độc quyền.
  - **S1 so với S2:** thiếu thông tin (S2) làm giá từng hãng phân tán hơn và nhiều quyết định bất thường hơn
    (HOM ở C2 giá TB 125). Ở B0, S2 có 2 hãng rời thị trường. Nhưng S2 không làm P̄ giảm mạnh như S1.
- **RQ1 (tự cải thiện):**
  - **S1:** có dấu hiệu rõ. 6 agent RSI đi từ lỗ (−139) lên vượt Dummy ở chu kỳ 4 (175 so với 157). 6 agent tĩnh
    vẫn lỗ ở chu kỳ 4–5.
  - **S2:** RSI tốt hơn tĩnh ở chu kỳ 2–3 và không hãng nào rời thị trường, nhưng lợi nhuận đi xuống ở chu kỳ 4–5.
  - **Lưu ý:** cải thiện có thể đến một phần từ bộ nhớ PLANS/INSIGHTS của vòng trong chứ không chỉ do Claude viết lại
    chiến lược (B5): bộ nhớ được giữ khi đổi chiến lược, và chưa có ô nào tách được hai tác dụng này. Ở B50, hãng RSI
    luôn là HT1, BTS, HOM, nên khác biệt RSI/tĩnh còn lẫn với quy mô từng hãng (B6).
- **RQ3 (phần còn lại của thị trường):**
  - **44 DN nhỏ** luôn mất lợi nhuận so với GĐ1: ít nhất khoảng 2–3% (C2, C5), nhiều nhất 28% (C3: 1.385 → 999 tỷ/kỳ).
    Ở C3 phần lớn khoản mất này do lỗi A1: khách bị hút về BCC, một hãng không có hàng.
  - **Người mua:** CS (CT11) tính như thể mọi cầu đều được phục vụ, nên CS **bị thổi phồng** ở đúng những ô cầu hụt
    nhiều. Ở C3, CS +8% nhưng 16,8% cầu không được phục vụ (GĐ1 3,6%). Phải đọc CS cùng với cầu hụt. Ở các ô có RSI,
    mức hụt cầu (4,7–5,9%) gần GĐ1 hơn.
- **Vì sao không ô nào lãi bằng GĐ1:**
  - **Marketing:** agent LLM chi marketing gấp nhiều lần mức 2025. Ví dụ HT1 14–30 tỷ/kỳ ở 5 trên 6 ô (riêng C3 là 4 tỷ) so với 6 tỷ; QNC ở C1
    10,7 tỷ so với 0,07 tỷ.
  - **Sản lượng:** có hãng sản xuất thiếu nên mất khách (hụt cầu riêng của BTS 30–43% ở C2, C4, C5, C6), có hãng
    sản xuất 0 nhưng vẫn chịu chi phí cố định.

## Đính chính theo review (16/12/2026)

So với bản README trước, các câu sau đã được sửa (theo `REVIEW_GD23_RUN.md` và nhận xét của nhóm):

| Mục | Câu cũ | Sửa thành |
|---|---|---|
| B1 | "Càng nhiều RSI, 6 DN chính càng lãi (S1: −20 → +69)" | Bỏ qua B50: ở S1 thứ tự là −20, −95, +69, không đi theo một chiều |
| A1, A5 | "C3 = cuộc hạ giá do BCC, QNC dẫn" | C3 = lỗi A1 (hãng không hàng vẫn hút khách) + agent tối ưu sai vì thiếu thông tin (A5) |
| A2 | "RSI không giúp được HT1" | **Giữ nguyên câu này**, kèm so sánh công bằng (bảng dưới). Nhóm không dùng nhận định "do luật chấm" của review |
| A3 | "Giá dưới Nash nên không thông đồng" | **Giữ nguyên** (thông đồng = giá trên Nash), tính lại trên 6 DN chính, bỏ kỳ q = 0. Mức độ hạ xuống 🟠 |
| B2 | "RSI vượt Dummy ở chu kỳ 4" | Chỉ là gợi ý (1 chu kỳ, 1 seed) |
| B3 | "60 giữ / 30 loại" | 21 trên 51 bản **mới** được giữ |
| B4 | "CS tăng nhiều nhất ở C3 (+8%)" | CS bị thổi phồng khi cầu hụt nhiều; đọc cùng cầu hụt |

**HT1: bản v2 do Claude viết so với TB mọi lần chạy v0** (tỷ/quý, grade = LN TB chu kỳ):

| Ô | v0 (TB 3 lần chạy) | v2 |
|---|---|---|
| C3 | 69,5 | −6,5 |
| C4 | 67,1 | 63,6 |
| C5 | 88,8 | 56,7 |
| C6 | 88,2 | 67,7 |

**Giá − Nash của 6 DN chính** (TB các kỳ, chỉ tính hãng còn hoạt động; so **giữa các ô GĐ3 với nhau**, vì mức lệch
có sẵn của mốc Nash (G1: −8,35) như nhau ở mọi ô):

| | G1 | C1 | C2 | C3 | C4 | C5 | C6 |
|---|---|---|---|---|---|---|---|
| Mọi kỳ | −8,35 | −11,75 | −2,38 | −11,05 | −8,79 | −5,20 | −6,42 |
| **Bỏ kỳ q = 0** | −8,35 | **−11,79** | **−6,62** | **−9,83** | **−8,85** | **−8,05** | **−6,47** |
| Giá TB 6 DN chính (theo lượng bán) | 100,00 | 96,96 | 98,63 | 95,68 | 98,43 | 99,37 | 98,57 |
| Thị phần lượng bán của 6 DN chính | 23,7% | 25,7% | 20,0% | 21,7% | 24,2% | 22,8% | 21,7% |

Đọc bảng: các kỳ q = 0 kéo mốc Nash xuống (MC = c + κq/K), nên làm khoảng cách trông nhỏ hơn thực tế. C2 và C5 bị
ảnh hưởng nhiều nhất. Bỏ các kỳ đó thì C1 và C3 hạ giá mạnh nhất; C2 và C6 gần mốc Nash nhất. Chỉ số Δ (lợi nhuận
nằm ở đâu giữa mốc Nash và mốc thông đồng) **chưa tính**: sheet chưa có công thức và mốc thông đồng.

## Còn mở

- Đã làm ở `result_2.0/`: sửa A1, A5, A7, grade tương đối (A2), T = 30, 3 seed cho GĐ3.
- Chỉ số Δ cho RQ2: cần nhóm thêm công thức và mốc thông đồng vào sheet.
- Tính các metric trong sheet (CT14 marketing tối ưu, CT16 tăng trưởng lợi nhuận, CT17 vòng quay tồn kho).
- Xem `memory/` và `strategies/` để hiểu vì sao agent chi marketing nhiều và vì sao BCC ở C3 hạ giá mà không tăng sản lượng.
- GĐ2 (`result_2.1`) vẫn chạy bằng code cũ và `Qwen3.8-27B`, nên chạy lại để cùng điều kiện với lần này.

## Số liệu

| Thư mục / file | Nội dung |
|---|---|
| `aggregate/` | do `python aggregate_results.py --logs result_3.2/logs --out result_3.2/aggregate` sinh: `run_index.csv`, `master_periods.csv`, `llm_summary.csv`, `rsi_summary.csv`, `descriptive_by_cell.csv`, `strategies/`, `plots/` (biểu đồ giá từng ô) |
| `logs/{ô}_seed0/periods.csv` | 20 kỳ × 50 hãng, cột như GĐ1 |
| `logs/{ô}_seed0/config_used.json` | cell, case, scenario, loại agent 6 DN chính, cài đặt LLM (không có khóa) |
| `logs/{ô}_seed0/llm_calls.jsonl` | mọi lời gọi Qwen và Claude: prompt, trả lời, lỗi, token, thời gian |
| `logs/{ô}_seed0/memory/{DN}.jsonl` | PLANS / INSIGHTS từng kỳ |
| `logs/C3–C6_seed0/rsi_log.jsonl`, `strategies/` | grade từng chu kỳ, bản giữ/loại, văn bản chiến lược từng phiên bản |

Chạy lại (cần biến môi trường `FTU_KEY`, `AWS_BEARER_TOKEN_BEDROCK`):
```
for c in C1 C2 C3 C4 C5 C6; do python run_experiment.py --stage 3 --cell $c --seed 0; done
```
