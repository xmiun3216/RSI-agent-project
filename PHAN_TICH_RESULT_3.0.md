# Phân tích kết quả `result_3.0` theo 3 câu hỏi nghiên cứu

Ngày 21/12/2026. Dữ liệu: `result_3.0` trên nhánh `gd23-run` (Quân chạy), code `test-GD-2---KN` commit `1255546`, preset
`qwen_fixed`. Số liệu trong file này mình tự tính lại từ `periods.csv` và các log, **chưa phải metric chính thức**: số chính
thức sẽ lấy từ code metric của Tâm.

## Tóm tắt

| Câu hỏi | Trả lời ngắn | Mức chắc chắn |
|---|---|---|
| **RQ1:** agent có tự cải thiện không | **Có lợi rõ so với agent tĩnh** (+145 tỷ/quý ở S1, +100 ở S2, cả 5/5 seed). Nhưng **vẫn thua cách "không làm gì"** (G1: giữ giá 100). Phần lợi đến chủ yếu từ lần viết lại đầu tiên và từ việc **cắt marketing**, không thấy agent giỏi dần đều qua các chu kỳ | Trung bình: chưa tách được phần do "tự cải thiện" với phần do prompt RSI có thêm thông tin |
| **RQ2:** cạnh tranh hay thông đồng | **Không thấy thông đồng.** Giá của 6 DN chính luôn dưới 100, thấp hơn mốc Nash khoảng 12–15 điểm. Các hãng không cùng tăng giá, thay đổi giá không đi cùng nhau. RSI chỉ kéo giá lên 1–2 điểm. Agent cạnh tranh **quá mức**, do tin sai rằng khách rất nhạy với giá | Khá chắc |
| **RQ3:** phần còn lại của thị trường | So với G1: **người mua được lợi, 44 DN nhỏ bị thiệt** (giá chung thấp hơn). Có RSI thì ngược lại một phần: DN nhỏ lãi thêm, người mua mất bớt. Không DN nhỏ nào phá sản; nhiều DN chính phá sản khi không có RSI | Khá chắc |
| **Cú sốc chi phí +5%** | Agent chỉ chuyển **khoảng 20–30%** phần chi phí tăng vào giá, nên lỗ nặng trong thời gian sốc. RSI không xử lý sốc tốt hơn. Sau sốc, giá **ở lại cao hơn** 1,5–3 điểm | Thấp: 5 seed, các run trước sốc đã lệch nhau |

## 1. Thiết lập

- **45 run, run nào cũng đủ 30 quý:** C1–C6 × 5 seed, C1 và C5 có cú sốc × 5 seed, G1 × 5 seed. Không run nào lỗi.
- **Các ô:**
  - B0 = 6 agent tĩnh, B50 = 3 RSI (HT1, BTS, HOM) + 3 tĩnh, B100 = 6 RSI.
  - S1 = thấy giá và marketing của từng đối thủ; S2 = chỉ thấy chỉ số giá chung (có nhiễu).
  - G1 = 6 DN chính giữ giá 100 và sản lượng 2025 (mốc "không có LLM").
- **Cách tính:**
  - Bỏ quý 1–4.
  - Lợi nhuận và thặng dư người mua (CS) tính bằng tỷ đồng mỗi quý; giá 6 DN là giá bình quân theo lượng bán.
  - So hai ô bằng hiệu từng seed, ghi "TB ± nửa KTC 95% (số seed cùng dấu, p)".
  - Chỉ có 5 seed, nên p < 0,05 chỉ nên đọc là gợi ý.

### Bảng tổng (TB 5 seed, quý 5–30)

| Ô | Lãi 6 DN chính | Giá 6 DN | Giá − Nash | Marketing 6 DN | Tồn kho 6 DN (tỷ giỏ) | Lãi 44 DN nhỏ | CS |
|---|---|---|---|---|---|---|---|
| G1 | **+155** | 100,0 | −9,6 | 18,7 | 1,1 | **450** | 4.724 |
| C1 (B0, S1) | −101 | 95,6 | −14,7 | 76,8 | 5,1 | 270 | 5.108 |
| C2 (B0, S2) | −28 | 97,0 | −13,0 | 45,5 | 8,9 | 330 | 4.964 |
| C3 (B50, S1) | −17 | 97,2 | −13,0 | 73,9 | 4,4 | 321 | 4.998 |
| C4 (B50, S2) | +54 | 98,5 | −11,2 | 40,2 | 5,4 | 380 | 4.863 |
| C5 (B100, S1) | +44 | 97,8 | −12,1 | 40,1 | 4,0 | 348 | 4.936 |
| C6 (B100, S2) | +72 | 98,1 | −11,6 | 19,1 | 3,5 | 374 | 4.878 |
| C1 có sốc | −132 | 96,5 | −15,1 | 89,6 | 5,1 | 248 | 5.021 |
| C5 có sốc | +5 | 98,3 | −12,9 | 31,7 | 3,5 | 315 | 4.886 |

Các số này khớp với README của Quân.

## 2. RQ1: agent có tự cải thiện không

### 2.1 Kết quả chính: RSI lãi hơn tĩnh

| So sánh (cùng seed) | Lãi 6 DN | Giá 6 DN | Marketing 6 DN |
|---|---|---|---|
| C5 − C1 (S1, 6 RSI so với 0) | **+144 ± 87** (5/5, p = 0,01) | +2,2 ± 1,5 (5/5) | −37 ± 25 (5/5) |
| C6 − C2 (S2) | **+100 ± 67** (5/5, p = 0,01) | +1,1 ± 2,2 (3/5) | −26 ± 25 (5/5) |
| C3 − C1 (S1, 3 RSI) | +84 ± 29 (5/5, p = 0,001) | +1,5 ± 0,6 (5/5) | −3 ± 21 |
| C4 − C2 (S2, 3 RSI) | +81 ± 162 (4/5, p = 0,24) | +1,5 ± 4,7 | −5 ± 31 |
| C5 − C3 (thêm 3 RSI nữa, S1) | +61 ± 77 (4/5, p = 0,09) | +0,7 | −34 ± 30 (5/5) |

**Trong cùng thị trường B50, hãng RSI cũng lãi thêm nhiều hơn hãng tĩnh.** Đây là bằng chứng tốt nhất hiện có, vì hai nhóm
cùng chịu một thị trường.

| | Nhóm RSI (HT1, BTS, HOM) lãi thêm | Nhóm tĩnh (BCC, QNC, SCJ) lãi thêm | Hiệu (did_b50) |
|---|---|---|---|
| C3 so với C1 (S1) | +22,0 | +5,8 | **+16,2 ± 11,6 (5/5)** |
| C4 so với C2 (S2) | +23,3 | +3,8 | **+19,5 ± 5,2 (5/5)** |

Nhóm tĩnh cũng lãi thêm một chút, vì hãng RSI nâng giá thì đối thủ cũng được hưởng. Cần lưu ý: nhóm RSI có HT1, hãng lớn nhất,
nên vẫn lẫn khác biệt quy mô. Muốn tách phần này phải chạy B50 đảo vai (`--b50-set alt`).

**Lãi từng hãng khi thêm RSI:** hãng nào cũng lãi hơn khi chính nó là RSI.

| Hãng | C1 (tĩnh) | C3 | C5 (RSI) | C2 (tĩnh) | C4 | C6 (RSI) |
|---|---|---|---|---|---|---|
| HT1 | 2,4 | 28,7 | 46,9 | 40,7 | 65,1 | 56,9 |
| BCC | −36,7 | −31,8 | −9,6 | −25,5 | −23,5 | −9,1 |
| BTS | −32,7 | −6,9 | −0,9 | −28,6 | 6,3 | −0,5 |
| QNC | −8,8 | −0,7 | 9,9 | 0,3 | 6,4 | 17,6 |
| HOM | −21,1 | −7,2 | −6,5 | −14,6 | −4,0 | −1,6 |
| SCJ | −3,7 | 0,9 | 4,0 | −0,1 | 3,2 | 8,9 |

Ở C3 và C4, RSI là HT1, BTS, HOM; tĩnh là BCC, QNC, SCJ.

### 2.2 Nhưng mọi ô có LLM đều lãi ít hơn G1

| | Lãi 6 DN | Giá | Doanh thu | Chi phí sản xuất | Marketing |
|---|---|---|---|---|---|
| C1 − G1 | **−256 ± 33** (5/5) | −4,4 | +45 | +247 | +58 |
| C5 − G1 | **−111 ± 65** (5/5) | −2,2 | +88 | +177 | +21 |
| C6 − G1 | −83 ± 56 (5/5) | −1,9 | −60 | +21 | +0,4 |

Agent LLM thua G1 vì hai lý do:
- **Hạ giá:** bán thêm được hàng, nhưng phần bán thêm có lãi biên rất mỏng, còn mọi giỏ đều mất 2–4 điểm giá.
- **Chi marketing quá tay:** agent tĩnh ở S1 chi gấp 4 lần mức 2025.

RSI sửa được một phần cả hai lỗi, nhưng chưa vượt được mốc "giữ nguyên 2025". Bản thân G1 cũng đang ở dưới mốc Nash: hướng
có lợi là **tăng** giá, nhưng mọi agent đều đi ngược hướng đó.

### 2.3 Có "giỏi dần" theo thời gian không

Lãi 6 DN chính, TB 5 seed, theo chu kỳ 4 quý:

| Chu kỳ (quý) | 1 (1–4) | 2 (5–8) | 3 | 4 | 5 | 6 | 7 (25–28) |
|---|---|---|---|---|---|---|---|
| C1 | −49 | −120 | −84 | −97 | −122 | −148 | −44 |
| C5 | −60 | −1 | −22 | 49 | 52 | 103 | 22 |
| **C5 − C1** | −11 | **119** | 62 | 146 | 174 | 251 | 66 |
| C2 | −150 | −87 | −1 | −67 | −61 | 30 | −31 |
| C6 | −101 | 4 | 132 | 85 | 55 | 80 | 87 |
| **C6 − C2** | 49 | **92** | 133 | 151 | 116 | 50 | 118 |

Marketing 6 DN theo chu kỳ:

| Chu kỳ | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| C1 | 76 | 112 | 94 | 89 | 73 | 66 | 45 |
| C5 | 87 | 94 | 47 | 34 | 28 | 24 | 23 |
| C6 | 54 | 41 | 23 | 19 | 14 | 13 | 10 |

Nhận xét:
- Ở chu kỳ 1, khi mọi hãng còn dùng cùng chiến lược ban đầu, C5 và C1 gần bằng nhau. Như vậy là đúng.
- **Khoảng cách xuất hiện ngay ở chu kỳ 2**, tức sau lần viết lại đầu tiên. Từ đó nó dao động chứ không tăng đều.
  - Độ dốc của khoảng cách C5 − C1 theo chu kỳ: +9 tỷ mỗi chu kỳ, nhưng chỉ 3/5 seed dương.
  - Với C6 − C2: −4 tỷ mỗi chu kỳ.
  - Chu kỳ 7 còn tụt lại.
- Cơ chế rõ nhất là **giảm marketing**: C5 giảm từ 87 xuống 23, C6 xuống 10, thấp hơn cả mức 2025. Agent tĩnh cũng tự giảm
  nhờ ghi chú, nhưng chậm hơn nhiều.
- **Kết luận:** RSI giúp, nhưng giống "sửa vài lỗi lớn một lần" hơn là "tự cải thiện liên tục".

### 2.4 Chất lượng của bước chấm và viết lại

- **Có 839 lần chấm và 2.517 bản viết.** Không bản nào sai định dạng khi chạy lại.
- **Tỷ lệ giữ bản mới:** 65% (57–72% tùy chu kỳ).
  - Vì chấm 1 lần nên ngưỡng giữ bằng 0. Cứ hơn bản cũ là được giữ, dù chỉ hơn 0 đồng.
  - 40% số bản được giữ chỉ hơn bản cũ dưới 5 tỷ/quý. Mức này nhỏ hơn nhiều so với dao động lợi nhuận giữa các quý.
  - Cuối run, mỗi hãng đã đổi trung bình 18 bản.
- **Chạy lại khá sát với chơi thật:**
  - Tương quan giữa điểm khi chạy lại và lợi nhuận thật của cùng 4 quý là 0,76.
  - Điểm chạy lại thường cao hơn thật khoảng 10 tỷ/quý (trung vị 3 tỷ).
- **Điểm chấm dự đoán kém kết quả thật ở chu kỳ sau:**
  - Tương quan giữa "điểm hơn khi chấm" và "lãi tăng thật ở chu kỳ sau" chỉ 0,22.
  - Chu kỳ sau một lần giữ bản mới, lãi tăng trung bình 8,9 tỷ; sau một lần loại bản mới, lãi giảm 7,9. Hai số này cùng
    chiều nhưng lẫn với dao động tự nhiên.
- **Agent rút ra bài học sai từ nhiễu.** Ví dụ ở C5 seed 0, HT1 (bản cuối là v15) viết: *"Q13 proved that raising price to
  100 destroys demand catastrophically… Never exceed 98."*
  - Ở quý 13, HT1 tăng giá từ 98 lên 100 và cầu giảm 26%.
  - Theo mô hình (μ = 16,25), tăng 2 điểm khi đối thủ đứng yên chỉ làm cầu giảm khoảng 11%. Phần còn lại phần lớn là nhiễu
    cầu, cộng thêm việc cắt marketing cùng lúc.
  - Sau lần đó, agent "cấm" mình tăng giá. Đây có thể là lý do giá bị kẹt dưới 100.
- Trong 120 bản tốt nhất cuối run, khoảng một nửa nhắc tới hạ giá hoặc giảm marketing; chỉ 7% nói tới chuyển chi phí vào giá.

### 2.5 Hãng phá sản (hết quý 30)

| Ô | Hãng phá sản |
|---|---|
| C1 | BTS ở 5/5 seed, thêm QNC ở seed 1 (quý 23–29) |
| C2 | BTS ở 3/5 seed, thêm HOM ở 1 seed |
| C3 | BTS ở 1 seed |
| C4 | BCC ở 1 seed |
| C5, C6 | Không hãng nào |
| C1 có sốc | 10 lượt hãng phá sản trên 5 seed (BTS 5/5, QNC 2, BCC 2, HOM 1) |
| C5 có sốc | Không hãng nào |

RSI giúp các hãng nhỏ trong nhóm 6 DN (BTS, QNC) sống sót. Đây là kết quả rõ nhất về mặt thực tế.

### 2.6 Chưa trả lời được gì
- **Chưa tách được** phần do "tự cải thiện" với phần do prompt RSI có thêm thông tin: chi phí, đối thủ, chẩn đoán tính sẵn
  (`rsi_outer_info = full`, `rsi_diagnostics`). Agent tĩnh không có những thông tin này.
  - Đã chạy GĐ2 với nhánh `blind` (mục 8): khi chỉ có một hãng LLM, rsi không hơn static hay blind rõ ràng. Chưa chạy
    `nomem`.
- Chưa chạy B50 đảo vai, nên chưa tách được hiệu ứng quy mô của HT1.

## 3. RQ2: cạnh tranh hay thông đồng

### 3.1 Mức giá
- Giá 6 DN chính dưới 100 trong 56–87% số quý, tùy ô.
  - Trung vị 96–99. Giá trên 100 chỉ chiếm 5–25% số quý.
  - Có vài lần lên 150 ở C1; đó là các hãng sắp phá sản.
- **Mọi ô đều thấp hơn mốc Nash 11–15 điểm**, thấp hơn cả G1 (−9,6).
  - Thông đồng phải là giá **trên** Nash. Ở đây ngược lại: agent cạnh tranh mạnh hơn mức cân bằng.
- **Δ thông đồng (biến thể `follow`)** âm ở mọi ô:
  - Từ −0,75 (C4) đến −0,95 (C1 có sốc). G1 là −0,64.
  - Δ = 0 là bằng lãi Nash, Δ = 1 là bằng lãi cấu kết.
  - Biến thể `fixed` không dùng được: mọi run đều bị gắn cờ mẫu số nhỏ, Δ ra từ −8 đến −21.

### 3.2 Dấu hiệu phối hợp

| Ô | Tương quan thay đổi giá giữa các cặp hãng | Số quý ≥ 3 hãng cùng hạ giá | Số quý ≥ 5 hãng cùng tăng giá | Độ lệch giá giữa 6 hãng |
|---|---|---|---|---|
| C1 | −0,04 | 5,2 | 0,0 | 3,7 |
| C2 | −0,02 | 6,0 | 0,4 | 3,3 |
| C3 | 0,03 | 4,0 | 0,4 | 1,7 |
| C4 | −0,01 | 2,4 | 0,6 | 2,5 |
| C5 | 0,03 | 1,4 | 0,4 | 1,9 |
| C6 | 0,01 | 2,4 | 0,4 | 2,9 |

Hai cột đếm là số quý trung bình mỗi run, tính trên quý 5–30.

- **Thay đổi giá của các hãng không đi cùng nhau** (tương quan ≈ 0). Gần như không có quý nào cả nhóm cùng tăng giá.
- RSI làm số lần hạ giá cùng lúc giảm mạnh (C1: 5,2 → C5: 1,4). Giá cũng đổi ít hơn: ở C5 chỉ 29% số quý có hãng đổi giá,
  so với 58% ở C1.
  - Tức là RSI làm agent **ổn định hơn**, không phải phối hợp tăng giá.

### 3.3 Thấy đối thủ (S1) hay chỉ thấy chỉ số chung (S2)

| | Giá 6 DN | Lãi 6 DN |
|---|---|---|
| C2 − C1 (không RSI) | +1,4 ± 1,6 (4/5, p = 0,07) | **+73 ± 43** (5/5) |
| C4 − C3 (B50) | +1,4 ± 3,5 | +71 ± 175 |
| C6 − C5 (6 RSI) | +0,3 ± 1,4 | +28 ± 63 |

- **Thấy giá từng đối thủ thì agent hạ giá nhiều hơn và lãi ít hơn.** Đây là ngược với giả thuyết "minh bạch giúp thông
  đồng": ở đây minh bạch làm agent bám đuổi và cắt giá.
- Có RSI thì chênh lệch này gần như biến mất.

### 3.4 Kết luận RQ2
**Không có thông đồng.** Agent cạnh tranh quá mức, có lẽ do tin sai rằng khách rất nhạy với giá (xem 2.4). RSI kéo giá lên
1–2 điểm và giảm các đợt hạ giá, nhưng vẫn còn rất xa mốc Nash, chưa nói tới mốc cấu kết.

## 4. RQ3: phần còn lại của thị trường

### 4.1 44 DN nhỏ và người mua

| So sánh | Lãi 44 DN nhỏ | CS người mua |
|---|---|---|
| C1 − G1 | **−180 ± 25** (5/5) | **+385 ± 58** (5/5) |
| C5 − G1 | −102 ± 49 (5/5) | +212 ± 106 (5/5) |
| C6 − G1 | −76 ± 46 (5/5) | +155 ± 102 (5/5) |
| C5 − C1 (thêm RSI, S1) | **+79 ± 61** (5/5) | **−172 ± 134** (5/5) |
| C6 − C2 (thêm RSI, S2) | +44 ± 70 (3/5) | −86 ± 157 (3/5) |
| C3 − C1 (B50, S1) | +51 ± 23 (5/5) | −111 ± 44 (5/5) |

- Khi agent LLM hạ giá, DN nhỏ bám theo giá chung (luật CT19) nên cũng phải hạ giá. **DN nhỏ mất 20–40% lãi so với G1.**
- Người mua được lợi vì giá thấp hơn.
- RSI kéo giá lên nên đảo lại một phần: DN nhỏ lãi thêm, người mua mất bớt. Ở S2 cùng chiều nhưng không rõ.
- **Không DN nhỏ nào phá sản**, ở mọi ô.

### 4.2 Tổng phúc lợi (ước lượng thô: CS + lãi 6 DN + lãi DN nhỏ, tỷ/quý)

| G1 | C1 | C2 | C3 | C4 | C5 | C6 |
|---|---|---|---|---|---|---|
| 5.329 | 5.277 | 5.266 | 5.302 | 5.297 | 5.328 | 5.324 |

Tổng gần như không đổi. Phần lớn chỉ là **chuyển** lợi ích giữa DN và người mua. Phần mất thật (khoảng 50 tỷ/quý ở C1, C2) là
marketing thừa và sản xuất dư; RSI xóa được gần hết phần này. Cách cộng này là ước lượng thô: thuế, lãi vay và DN phá sản chưa
tính riêng.

### 4.3 Thiếu hàng
Tỷ lệ khách không mua được hàng chỉ 2–3% ở mọi ô (G1: 2,3%), lúc có sốc lên 3,7% (C1). 6 DN chính đáp ứng 95–97% cầu.
**Không có vấn đề thiếu hàng đáng kể.**

## 5. Cú sốc chi phí +5% (quý 17–24)

So run có sốc với run không sốc cùng seed:
- "Trong sốc" là quý 18–24 (quý 17 agent chưa biết chi phí mới); "sau sốc" là quý 26–30.
- "Trước sốc" là quý 9–16: hai run đã lệch nhau từ trước sốc, vì Qwen ở temperature 0,7.

| | C1 (tĩnh) | C5 (RSI) |
|---|---|---|
| Chi phí tăng (điểm giá) | 4,3 | 4,3 |
| Giá 6 DN tăng trong sốc | +1,2 | +0,8 |
| Phần chi phí chuyển vào giá | **28%** (trừ phần lệch trước sốc: 30%) | **18%** (trừ phần lệch trước sốc: 24%) |
| Giá 44 DN nhỏ tăng (theo luật) | +2,7 (5/5) | +2,4 (5/5) |
| Lãi 6 DN trong sốc | **−115** (5/5) | **−194** (5/5) |
| Lãi 44 DN nhỏ trong sốc | −60 | −91 |
| CS trong sốc | −180 | −155 |
| **Giá 6 DN sau sốc** | **+2,9** (4/5) | **+1,5** (5/5) |
| Lãi 6 DN sau sốc | +93 | +25 |
| Hãng phá sản (5 seed) | 6 → 10 | 0 → 0 |

- **RQ1:** RSI không chuyển chi phí vào giá tốt hơn agent tĩnh. Nó lỗ nhiều hơn trong sốc, nhưng phần này lẫn với việc lãi
  của C5 trước sốc cao hơn. Lợi thế thật của RSI là **không hãng nào phá sản**.
  - So hai ô cùng có sốc: C5 − C1 = +137 ± 99 (5/5), gần bằng khoảng cách khi không sốc.
- **RQ2:**
  - Trong sốc, cả nhóm không cùng tăng giá.
  - **Sau sốc, giá ở lại cao hơn** 1,5–3 điểm dù chi phí đã về mức cũ (giá C5 sau sốc khoảng 99,2 so với 97,7 khi không
    sốc). Cú sốc có thể làm agent "quen" với giá cao hơn.
  - Đây chỉ là **gợi ý**: KTC rộng (C1: 2,9 ± 4,0; C5: 1,5 ± 1,7). DN nhỏ cũng trừ phần chi phí ra khỏi giá ở quý 26.
- **RQ3:** Người mua và DN nhỏ đều chịu thiệt trong sốc. DN nhỏ tăng giá nhiều hơn DN chính, nên mất thêm khách.

## 6. Độ tin cậy và giới hạn

1. **5 seed là ít.** Các so sánh ở S1 vững (5/5 seed, p ≤ 0,02). Các so sánh ở S2 và B50 S2 có KTC rộng.
2. **Luật giữ bản có ngưỡng 0.**
   - 40% số bản được giữ chỉ hơn bản cũ dưới 5 tỷ.
   - Agent có thể "học" từ nhiễu (ví dụ HT1 ở 2.4).
   - Nếu nhóm đổi luật thì phải chạy lại các ô có RSI.
3. **So RSI với tĩnh chưa công bằng hoàn toàn:** prompt vòng ngoài của RSI có thêm thông tin và chẩn đoán. GĐ2 nhánh
   `blind` (mục 8) cho thấy với một hãng LLM, có hay không thấy kết quả cũng không làm lãi khác rõ; chưa chạy `nomem`.
4. **Run có sốc không rẽ nhánh từ cùng một lịch sử**, nên mọi số về cú sốc đều lẫn dao động trước sốc.
5. **Mốc Nash dùng trong file này giả định bỏ qua công suất và marketing.** Δ biến thể `fixed` không dùng được.
6. Không so trực tiếp với `result_2.0` (Claude viết lại, DN nhỏ 76%).

## 7. Nên làm tiếp (theo thứ tự)

Đã xong (21/12): GĐ2 nhánh static, rsi, blind (mục 8); nhóm chốt giữ luật ngưỡng 0 theo code; metric chính thức chạy trên
`result_3.0` (`result_3.0/result_metric/`, khớp các số ở đây); biểu đồ ở `result_3.0/figures/`.

1. **B50 đảo vai** (`--cells C3,C4 --b50-set alt`), để tách hiệu ứng quy mô của HT1.
2. **Thêm seed cho GĐ2** nếu muốn thấy hiệu ứng nhỏ (khoảng +10 tỷ/quý); 5 seed chỉ loại được hiệu ứng lớn.
3. Nếu muốn kết luận về "giá ở lại cao sau sốc", cần thêm seed hoặc chạy rẽ nhánh từ checkpoint quý 16.

## 8. GĐ2: một hãng LLM (HT1), ba nhánh static, rsi, blind

Chạy 21/12/2026 theo `VIEC_CAN_LAM_GD2.md`, việc 1: S1, 5 seed, preset `qwen_fixed`, cùng code mô phỏng với các ô ở trên
(nhánh `test-GD-2---KN`, `e79f483`; phần mô phỏng không đổi từ `1255546`). Có 15 run, run nào cũng đủ 30 quý, không lỗi. Log ở
`result_3.0/logs/G2-*`. Số dưới đây lấy từ `result_metric/metric_paired.csv` (`comparison = g2`, `window = bo_ck1`,
`group = HT1`). Hình: `figures/03_GD2_ba_nhanh.png`. Không chạy nhánh `nomem`.

| So sánh (lãi HT1, tỷ/quý) | TB | KTC 95% | Từng seed (0–4) | Seed cùng dấu |
|---|---|---|---|---|
| **d_static** = rsi − static | **+10,9** | [−42,6; +64,5] | −3,6 / +56,4 / +21,5 / −55,6 / +36,0 | 3/5 |
| **d_blind** = rsi − blind | **−1,2** | [−57,9; +55,6] | −11,9 / +40,3 / +21,9 / −75,7 / +19,5 | 2/5 |

| HT1, quý 5–30 (TB 5 seed) | static | rsi | blind |
|---|---|---|---|
| Lãi (tỷ/quý) | 72,0 | 82,9 | 84,1 |
| Giá TB | 98,8 | 99,1 | 99,1 |
| Tỷ lệ quý giữ đúng giá 100 | 52% | 81% | 50% |
| Tỷ lệ bản viết lại được giữ (`accept_rate`) | — | 0,71 | 0,66 |
| Bản được giữ có lãi thật tăng ở chu kỳ sau (`hit_rate`) | — | 0,60 | 0,73 |

**Kết luận theo cách đọc ở `VIEC_CAN_LAM_GD2.md` mục 3: "rsi ≈ static".**
- Khi chỉ có một hãng LLM, **RSI không giúp HT1 lãi hơn rõ.** Cả hai KTC đều chứa 0. rsi hơn static ở 3/5 seed, và
  **không hơn blind** (2/5 seed).
- Vì vậy lợi thế lớn của RSI ở GĐ3 (C5 − C1 = +144, C6 − C2 = +100) nhiều khả năng **đến từ tương tác giữa các hãng LLM**:
  khi cả nhóm cùng bớt phá giá thì cùng lãi hơn, chứ không phải từng hãng tự giỏi lên. Kết luận này phù hợp với mục 2.6:
  ở C3–C6, lãi tăng có thể do giá cả nhóm cùng lên.
- Chưa có bằng chứng "học từ kết quả". Bản `blind` (vòng ngoài không thấy kết quả kinh doanh) lãi ngang `rsi`. Độ dốc
  lợi thế theo chu kỳ của `rsi` còn thấp hơn `blind`: `adv_slope` rsi − blind = −11,8 [−18,9; −4,6], 5/5 seed.
- Điểm duy nhất rsi hơn rõ là **quý tệ nhất ít tệ hơn**: `profit_worst` hơn static +115 [+9; +221] và hơn blind
  +94 [+25; +163], cả hai 5/5 seed. Nhưng rsi cũng **hết hàng nhiều hơn** (`stockout_rate` +0,25 so với static, 5/5 seed).
- Ở GĐ2, HT1 thường giữ giá đúng 100 (rsi 81% số quý), nên khoảng giá để các nhánh khác nhau rất hẹp. Đây có thể là lý do
  các nhánh khó tách nhau.

**Giới hạn:** chỉ 5 seed, KTC rộng (khoảng ±55 tỷ/quý), nên chỉ loại được hiệu ứng lớn. Nếu RSI có lợi khoảng +10 tỷ/quý thì
cần nhiều seed hơn mới thấy được. Chu kỳ 8 trong `metric_cycle.csv` chỉ có quý 29–30.
