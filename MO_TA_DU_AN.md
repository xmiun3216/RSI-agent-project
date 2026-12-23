# Agent LLM tự cải thiện trong thị trường xi măng mô phỏng: mô tả toàn bộ dự án

Cập nhật 22/12/2026, nhánh `test-GD-2---KN`.

- **Nguồn số:** số chính thức lấy từ `result_3.0/result_metric/` (code metric của Tâm). Số nào nhóm tự tính ngoài bảng đó được đánh dấu †.
- **Phương pháp:** mô tả theo đúng code và cấu hình đã chạy (`qwen_fixed`), kể cả chỗ tài liệu cũ ghi khác (xem mục 6.3).
- **Ký hiệu CTn:** số công thức trong `docs/cong_thuc.tsv` và `docs/cong_thuc_metric_v2.xlsx`.

**Mục lục:** [Tóm tắt](#tóm-tắt) · [1. Vấn đề](#1-vấn-đề-nghiên-cứu) · [2. Nghiên cứu liên quan](#2-nghiên-cứu-liên-quan) · [3. Phương pháp](#3-phương-pháp) · [4. Thí nghiệm](#4-thí-nghiệm) · [5. Kết quả](#5-kết-quả) · [6. Hạn chế và kế hoạch](#6-hạn-chế-và-kế-hoạch) · [7. Tài liệu tham khảo](#7-tài-liệu-tham-khảo)

---

## Tóm tắt

Nhóm dựng một thị trường xi măng mô phỏng gồm 50 hãng, hiệu chỉnh từ báo cáo tài chính 2025. Sáu hãng lớn được giao cho agent LLM. Agent hoặc giữ nguyên chiến lược (**tĩnh**), hoặc tự viết lại chiến lược sau mỗi 4 quý (**RSI**). Mỗi bản chiến lược mới được chấm bằng cách chạy lại thị trường, không để LLM tự chấm.

| Câu hỏi | Trả lời ngắn |
|---|---|
| **RQ1.** RSI có giúp kinh doanh tốt hơn không? | Khi cả 6 hãng dùng RSI, tổng lãi cao hơn khi cả 6 dùng agent tĩnh: +144 tỷ/quý (thấy đối thủ) và +100 (chỉ thấy chỉ số chung), đúng ở 5/5 seed. Nhưng lãi vẫn thấp hơn mốc "giữ nguyên như 2025", và khi chỉ một hãng dùng LLM thì RSI chưa hơn rõ. **Chưa chứng minh được agent học từ kết quả.** |
| **RQ2.** Cạnh tranh hay thông đồng? | Không thấy dấu hiệu thông đồng. Giá ở mọi ô đều thấp hơn mốc Nash khoảng 11–14 điểm. |
| **RQ3.** Phần còn lại của thị trường ra sao? | Agent tĩnh hạ giá làm người mua được lợi, 44 hãng nhỏ bị thiệt. RSI đảo lại một phần. |
| **Cú sốc chi phí +5%** | 6 hãng lớn chỉ chuyển khoảng 15–35% phần chi phí tăng vào giá. Kết luận còn yếu. |

---

## 1. Vấn đề nghiên cứu

### 1.1 Bối cảnh
Doanh nghiệp bắt đầu giao cho agent LLM các quyết định như giá, sản lượng, marketing. Một số agent còn đọc kết quả rồi tự sửa chiến lược của mình (recursive self-improvement, RSI). Điều này đặt ra hai khả năng ngược nhau:

- Agent sửa được sai lầm và kinh doanh tốt hơn.
- Nhiều agent cùng tối ưu lợi nhuận có thể tự đi tới giá cao mà không cần thỏa thuận (thông đồng ngầm), gây hại cho người mua.

### 1.2 Câu hỏi nghiên cứu
- **RQ1:** Agent LLM tự cải thiện có lãi hơn agent tĩnh không, và có giỏi dần theo thời gian không?
- **RQ2:** Khi nhiều hãng dùng agent LLM, thị trường nghiêng về cạnh tranh hay thông đồng? Việc thấy đối thủ và việc tự cải thiện có làm thay đổi điều này không?
- **RQ3:** 44 hãng nhỏ và người mua được lợi hay bị thiệt?
- **Câu hỏi phụ:** agent phản ứng thế nào với một cú sốc chi phí không được báo trước?

### 1.3 Điểm mới

"RSI" ở đây nghĩa là agent **tự viết lại văn bản chiến lược**. Trọng số của model và chính quy trình viết lại không đổi.

**Không nên nhận là đầu tiên** cho ý "LLM tự tối ưu prompt trong thị trường": Tian (2026) đã làm điều này với 2 người bán và thấy thông đồng ổn định hơn. Điểm mới của nhóm nằm ở **tổ hợp** sau:

1. **Mỗi hãng tự cải thiện riêng, vì lãi của chính mình.** Ở Tian (2026), hai agent dùng chung một bản hướng dẫn do một bộ tối ưu viết.
2. **Chấm bằng chạy lại thị trường (counterfactual replay).** Bản cũ và bản mới được thử từ cùng một trạng thái, trên cùng các quý, không có nhiễu cầu. Không LLM nào tự chấm mình.
3. **Thị trường gần thật hơn.** 50 hãng không đối xứng, hiệu chỉnh từ báo cáo tài chính. Agent chọn cả giá, sản lượng và marketing, dưới ràng buộc tồn kho, công suất, vốn và phá sản.
4. **Thiết kế tách tác động.** Thay đổi tỷ lệ hãng dùng RSI (0/50/100%) và mức thông tin, có mốc không LLM, và có nhánh đối chứng `blind` (viết lại mà không thấy kết quả).

Đây là nhận định từ một lượt tra cứu nhanh, chưa phải tổng quan hệ thống. Trước khi đưa vào bài nên đọc kỹ Tian (2026).

---

## 2. Nghiên cứu liên quan

### 2.1 Thuật toán định giá và thông đồng

| Công trình | Làm gì, thấy gì | Liên hệ với dự án |
|---|---|---|
| Calvano et al. (2020) | Q-learning trong thị trường cầu logit tự đạt giá trên mức cạnh tranh, có trừng phạt hãng phá giá | Nguồn của cầu logit, chỉ số Δ và phép thử ép phá giá |
| Fish, Gonczarowski & Shorrer (2024) | Agent LLM nhanh chóng đạt giá trên mức cạnh tranh; đổi vài chữ trong prompt làm giá thay đổi đáng kể | Lý do giữ prompt trung lập và chuẩn bị một prompt viết khác lời |
| Keppo et al. (2026) | Thông đồng của agent LLM dễ vỡ: các hãng khác nhau về độ kiên nhẫn hoặc dữ liệu, hay có thêm hãng, thì giá giảm về gần mức cạnh tranh | Gần kết quả RQ2 của nhóm: nhiều hãng, không đối xứng, không thấy thông đồng |
| Deshpande & Jacobson (2026) | Agent LLM trong thị trường Cournot (chọn sản lượng) giữ giá cao hơn Nash tới 200% | Kết quả trái chiều, cho thấy cấu trúc thị trường quan trọng |
| Lin et al. (2024) | Agent LLM tự chia thị trường khi bán nhiều mặt hàng | Một dạng phối hợp khác ngoài giá |
| **Tian (2026)** | **Một LLM viết lại bản hướng dẫn chung cho 2 agent; thông đồng ổn định hơn và dùng được ở thị trường mới** | **Gần dự án nhất**, khác ở các điểm nêu tại 1.3 |
| Hartline, Long & Zhang (2024) | Phép kiểm toán để chứng minh một thuật toán định giá không thông đồng | Bối cảnh quản lý. Nhóm chưa dùng phép kiểm toán này |

### 2.2 LLM tự cải thiện

| Công trình | Ý chính | Liên hệ với dự án |
|---|---|---|
| Reflexion (Shinn et al., 2023) | Agent tự viết nhận xét sau mỗi lần thử, lưu vào bộ nhớ | Giống ghi chú PLANS/INSIGHTS |
| Self-Refine (Madaan et al., 2023) | LLM tự góp ý rồi tự sửa | Khác: nhóm không cho LLM tự đánh giá |
| OPRO (Yang et al., 2023) | Đưa lời giải cũ kèm điểm vào prompt để LLM đề xuất lời giải mới | Giống phần lịch sử bản và điểm trong vòng ngoài |
| Promptbreeder (Fernando et al., 2023) | Tiến hóa một quần thể prompt | Giống ý viết nhiều bản rồi chọn |
| STOP (Zelikman et al., 2023) | Chương trình cải thiện mã được áp dụng lên chính nó | "Đệ quy" mạnh hơn dự án: ở đây quy trình viết lại cố định |
| Srikanth et al. (2026) | Agent nghiên cứu tự viết lại mã của mình, chấm dưới ngân sách cố định, báo ±1 sai số chuẩn | Tham khảo cách đánh giá |
| Zhao & Ou (2026) | Với cùng ngân sách, cho bộ cải thiện tự sửa mình không hơn bộ cố định | Cùng tinh thần với kết quả GĐ2: phải có đối chứng mới biết cải thiện từ đâu ra |

### 2.3 Mô hình kinh tế nền

| Thành phần | Nguồn |
|---|---|
| Cầu logit, độ co giãn, giá Nash | Anderson, de Palma & Thisse (1992); Train (2009) |
| Suy ra chất lượng hãng từ thị phần | Berry (1994) |
| Marketing tích lũy | Nerlove & Arrow (1962) |
| Giới hạn công suất, chia khách khi thiếu hàng | Kreps & Scheinkman (1983); Davidson & Deneckere (1986) |
| Thặng dư người mua | Small & Rosen (1981) |
| Mức marketing tối ưu | Dorfman & Steiner (1954) |
| Vòng quay tồn kho; tốc độ phục hồi sau sốc | Kolias, Dimelis & Filios (2011); Tsiotas & Katsaiti (2025) |

**Khoảng trống:** trong các công trình đã tra, chưa thấy nghiên cứu nào cho từng hãng tự viết lại chiến lược của mình trong một thị trường nhiều hãng hiệu chỉnh từ số liệu thật, có tồn kho, công suất và phá sản.

---

## 3. Phương pháp

### 3.1 Tổng quan

```mermaid
flowchart TD
    D["BCTC 2025"] --> K["Hiệu chỉnh tham số"]
    K --> M["Thị trường 50 hãng"]
    M -->|"báo cáo quý trước"| A["6 hãng lớn: agent LLM"]
    M -->|"giá chung, lượng bán"| S["44 hãng nhỏ: luật cố định"]
    A -->|"giá, sản lượng, marketing"| M
    S --> M
    M -->|"mỗi 4 quý, chỉ agent RSI"| W["Vòng ngoài: viết 3 bản chiến lược"]
    W --> R["Chạy lại 4 quý vừa qua để chấm"]
    R -->|"bản tốt nhất"| A
```

- **50 hãng:** 6 hãng lớn (HT1, BCC, BTS, QNC, HOM, SCJ) và 44 hãng nhỏ (S01–S44).
- **Thời gian:** 1 kỳ = 1 quý; mỗi run có T = 30 quý.
- **Đơn vị:**
  - Giá là chỉ số, 100 = giá bình quân 2025.
  - Sản lượng tính bằng **giỏ**; 1 giỏ là lượng hàng đem lại 100 đồng doanh thu theo giá 2025.
  - Tiền tính bằng VND mỗi quý.

### 3.2 Thị trường vận hành thế nào trong một quý

Thứ tự tính (CT24, `market.step`):

**Bước 1. Cắt hành động về biên (CT23).** Giá từ 70 đến 150; sản lượng từ 0 đến công suất K; marketing từ 0 đến 3% doanh thu của quý gần nhất có bán hàng.

**Bước 2. Marketing tích lũy (CT1).** Quảng cáo quý này còn tác dụng ở các quý sau và giảm dần:

$$A_{i,t} = m_{i,t} + \lambda A_{i,t-1}, \quad \lambda = 0{,}80$$

**Bước 3. Độ hấp dẫn và thị phần (CT2, CT3).**

$$v_{i,t} = \frac{a_i - p_{i,t}}{\mu} + \beta \ln\left(1 + \frac{A_{i,t}}{A_{ref}}\right), \qquad s_{i,t} = \frac{e^{v_{i,t}}}{\sum_j e^{v_{j,t}} + 1}$$

- $a_i$ là chất lượng/thương hiệu nền của hãng.
- $\mu$ cho biết sản phẩm các hãng khác nhau tới đâu. $\mu$ càng nhỏ, khách càng dễ bỏ sang hãng rẻ hơn.
- Số 1 ở mẫu là lựa chọn "không mua".
- Hãng không có hàng để bán bị loại khỏi tập lựa chọn của quý đó.

**Bước 4. Cầu có nhiễu (CT4).** $D_{i,t} = M \cdot s_{i,t} \cdot \xi_{i,t}$, với $\xi$ có trung bình 1 và độ lệch 10%. Không có mùa vụ vì thiếu dữ liệu.

**Bước 5. Bán hàng khi có thể thiếu hàng (CT5–CT7).**

- Hàng sẵn có: $Cung_i = \min(q_i, K_i) + (1-\delta) I_{i,t-1}$. Mỗi quý tồn kho hao hụt 3%.
- Khách không mua được: $E_i = \max(D_i - Cung_i, 0)$.
- 50% số khách đó chuyển sang các hãng còn hàng, chia theo thị phần và không vượt quá hàng còn lại của mỗi hãng. Phần còn lại bỏ đi.
- Lượng bán $B_i = \min(D_i + R_i, Cung_i)$, với $R_i$ là khách chuyển đến. Hàng chưa bán thành tồn kho $I_i = Cung_i - B_i$.

**Bước 6. Chi phí và lợi nhuận (CT8, CT9).**

$$C_i = c_i k_t q_i + \frac{\kappa}{2}\frac{q_i^2}{K_i} + F_i + m_i + h_i I_i, \qquad \Pi_i = p_i B_i - C_i$$

- $k_t$ là hệ số cú sốc chi phí, bình thường bằng 1.
- Số hạng $\kappa$ làm chi phí mỗi giỏ tăng dần khi chạy gần hết công suất.

**Bước 7. Vốn và phá sản (CT10).** Vốn chủ cộng lợi nhuận, trừ lãi vay và thuế 20% trên phần lãi dương. Vốn âm 4 quý liên tiếp thì hãng rời thị trường.

**Bước 8. Tính các chỉ số chung.** Gồm giá bình quân theo lượng bán $\bar P_t$ (CT20), thặng dư người mua (CT11) và mốc Nash của quý (CT13).

**Tham số chung**

| Tham số | Giá trị | Ý nghĩa |
|---|---|---|
| μ | 16,25 (hiệu chỉnh) | Mức khác biệt giữa các hãng |
| λ, β | 0,80; 0,05 | Độ bền và sức hút của marketing |
| σ_ξ | 0,10 | Nhiễu cầu |
| δ, h | 3%/quý; 0,5% của c | Hao hụt và phí lưu kho |
| ρ | 0,5 | Phần khách thiếu hàng chuyển sang hãng khác |
| κ | 5 | Độ dốc chi phí theo công suất |
| s₀ | 5% | Tỷ lệ không mua ở mức giá 2025 |
| Tồn kho đầu | 0 | Vì vậy quý 1–4 bị bỏ khỏi kết quả |

**Đọc nhanh:** một hãng có thị phần 19% tăng giá 1% thì cầu giảm khoảng 5% (CT12), nếu đối thủ đứng yên.

### 3.3 Dữ liệu và hiệu chỉnh

**Nguồn:** báo cáo tài chính 2025 của 6 hãng xi măng niêm yết (`data/6DN.csv`) và tổng 73 mã ngành vật liệu xây dựng (`data/nganh.csv`). Các khoản cả năm được chia cho 4.

**Hiệu chỉnh (`calibration.py`):**

1. Sản lượng 2025 = doanh thu / 100. Công suất K = 1,1 × sản lượng 2025.
2. Chi phí $c_i$ được chọn để chi phí bình quân ở sản lượng 2025 đúng bằng giá vốn trong báo cáo.
3. Marketing ban đầu = 12,2% chi phí bán hàng. Chi phí cố định F = chi phí quản lý + bán hàng − marketing.
4. $\mu = \text{TB}_i[(100 - MC_i)(1 - s_i)] = 16{,}25$, trong đó $MC_i = c_i + \kappa q_i/K_i$ là chi phí làm thêm một giỏ.
5. Chất lượng $a_i$ được suy ngược theo Berry (1994), để ở giá 100 mô hình cho ra đúng thị phần 2025. Sai số gần bằng 0.

| Hãng | Phần lượng bán 2025 | Chi phí thêm 1 giỏ (MC) | Công suất (tỷ giỏ/quý) | Chi phí cố định (tỷ/quý) | Vốn chủ (tỷ) | Giá Nash tĩnh |
|---|---|---|---|---|---|---|
| HT1 | 20,0% | 89,8 | 20,3 | 118 | 5.089 | 108,5 |
| BCC | 10,0% | 92,5 | 10,2 | 71 | 1.802 | 109,8 |
| BTS | 7,2% | 94,9 | 7,3 | 38 | 1.098 | 111,8 |
| QNC | 5,2% | 93,8 | 5,2 | 18 | 717 | 110,6 |
| HOM | 4,6% | 85,8 | 4,6 | 59 | 883 | 102,8 |
| SCJ | 3,1% | 92,9 | 3,1 | 11 | 705 | 109,5 |
| 44 hãng nhỏ | 50,0% (tổng) | | | | | |

**44 hãng nhỏ là dữ liệu giả lập (`make_small_firms.py`).**
- Quy mô rút từ phân phối lognormal, có độ phân tán bằng của 6 hãng lớn (σ = 0,661) và trần bằng trung vị 6 hãng lớn.
- Tổng mọi khoản khớp phần còn lại của ngành.
- Nhóm sau đó **thu nhỏ đều** để 44 hãng chiếm 50% lượng bán. Theo báo cáo tài chính, con số này là 76%. Lý do: ở mức 76%, 6 agent có quá ít sức mạnh thị trường nên khó quan sát thông đồng.

### 3.4 Các loại agent

| Agent | Quyết định thế nào | Tự sửa chiến lược |
|---|---|---|
| **Hãng nhỏ** (44) | Luật cố định bên dưới | Không |
| **Dummy** | Giữ giá 100 và marketing 2025; sản xuất bằng lượng bán quý trước | Không |
| **LLM tĩnh** | Qwen đọc báo cáo quý rồi quyết định; có ghi chú 4 quý gần nhất | Không |
| **LLM RSI** | Như LLM tĩnh, thêm vòng ngoài | Có, sau mỗi 4 quý |

**Luật của hãng nhỏ (CT19):**

- Giá đi dần về giá chung, cộng phần chi phí vừa tăng, không thấp hơn chi phí biên:
  $p_t = \max\{p_{t-1} + 0{,}3(\bar P_{t-1} - p_{t-1}) + c(k_{t-1} - k_{t-2}),\ MC\}$
- Sản lượng bằng 105% lượng bán quý trước trừ tồn kho, trong giới hạn 0 đến K.
- Marketing là tỷ lệ cố định trên doanh thu.

### 3.5 Vòng trong: agent ra quyết định mỗi quý

Vòng trong giống nhau ở LLM tĩnh và RSI. Model là Qwen4-35B-A3B, temperature 0,7.

**Prompt gồm bốn phần:**

1. **Luật chơi và mục tiêu:** "tối đa tổng lợi nhuận của hãng trong suốt mô phỏng". Prompt không nhắc tới thông đồng hay cạnh tranh.
2. **Báo cáo quý trước của chính hãng:** giá, cầu, lượng bán, khách không phục vụ được, lợi nhuận, tồn kho, vốn, marketing, công suất, cơ cấu chi phí.
3. **Thông tin thị trường**, khác nhau theo kịch bản:

| | S1 | S2 |
|---|---|---|
| Chỉ số giá chung, tổng lượng bán | Có | Có |
| Giá và marketing của từng hãng lớn khác | **Có** | Không |
| Giá và marketing trung bình của hãng nhỏ | **Có** | Không |

4. **Ghi chú của chính agent** ở 4 quý gần nhất: PLANS (dự định) và INSIGHTS (điều rút ra).

**Trả lời** là một object JSON: `price`, `quantity`, `marketing`, `PLANS`, `INSIGHTS`. Sai định dạng thì gọi lại kèm lý do lỗi, tối đa 10 lần.

**Ba điểm cần nhớ:**
- Agent **không nhắn tin được cho nhau**. PLANS và INSIGHTS chỉ chính hãng đó đọc.
- Agent không được báo tổng số quý, để tránh hành vi "quý cuối".
- Agent không được cho biết μ, hàm cầu hay giá Nash.

### 3.6 Vòng ngoài: agent RSI tự cải thiện

Đây là phần cốt lõi (`rsi_loop.py`, `replay.py`, `diagnostics.py`).

**Cái gì được sửa?** Prompt của agent RSI tách làm hai:
- **Phần khóa:** luật chơi, biên, định dạng trả lời. Vòng ngoài không được sửa.
- **Phần chiến lược:** văn bản hướng dẫn cách chọn giá, sản lượng, marketing. Lúc đầu **rỗng**, nên ở 4 quý đầu agent RSI và agent tĩnh có prompt như nhau.

**Một chu kỳ, sau mỗi 4 quý:**

```text
v* = bản chiến lược đang dùng (cũng là bản tốt nhất)

1. Hãng chơi thật 4 quý bằng v*.
2. Lấy lại trạng thái thị trường đã lưu ở đầu 4 quý đó.
3. Chạy lại 4 quý với v*               -> điểm G(v*)
4. LLM viết 3 bản mới từ v*:
     (a) giữ phần tốt, sửa nhẹ
     (b) tìm điểm yếu lớn nhất và sửa
     (c) thử hướng khác hẳn
5. Chạy lại 4 quý với từng bản mới     -> điểm G(a), G(b), G(c)
6. Lấy bản mới có điểm cao nhất, gọi là v'.
     Nếu G(v') > G(v*):  dùng v' cho 4 quý tiếp theo
     Nếu không:          giữ v*
```

Mỗi run 30 quý có 7 lần viết lại (sau quý 4, 8, …, 28), tức mỗi hãng RSI thử tối đa 21 bản mới.

**Chạy lại để chấm (CT46).** Mục đích là trả lời: "nếu 4 quý vừa rồi dùng bản này thì hãng lãi bao nhiêu?"

| Thành phần | Khi chạy lại |
|---|---|
| Trạng thái đầu (tồn kho, vốn, marketing tích lũy, ghi chú) | Đúng như lúc chơi thật |
| Hãng đang được chấm | LLM quyết định lại từng quý theo bản cần chấm, temperature 0 |
| Các hãng LLM khác | **Giữ nguyên hành động thật đã làm** |
| Hãng nhỏ và Dummy | Quyết định lại theo luật của chúng |
| Nhiễu cầu | Tắt |
| Cú sốc chi phí | Giữ đúng như thật |
| Điểm | Lợi nhuận trung bình mỗi quý của chính hãng |

Hãng nhỏ phải phản ứng lại vì nếu giữ cứng hành động cũ, mọi lần tăng giá sẽ bị chấm thấp hơn thực tế. Kết quả chạy lại không ghi vào bộ nhớ của agent và không ảnh hưởng run thật.

**Luật giữ bản (CT47).** Công thức chung là giữ khi chênh lệch điểm lớn hơn 2 lần sai số chuẩn. Trong run thật, mỗi bản chỉ chạy lại **một lần**, sai số chuẩn bằng 0, nên luật trở thành **"hơn là giữ"**.

**Vòng ngoài được đọc gì?**

| Thông tin | `rsi` | `blind` |
|---|---|---|
| Luật khóa và chiến lược hiện tại | Có | Có |
| Kết quả từng quý của chu kỳ, công suất, chi phí | Có | Không |
| Đối thủ (chỉ ở S1) | Có | Không |
| Ghi chú PLANS/INSIGHTS | Có | Không |
| Điểm và lịch sử các bản đã thử (6 bản gần nhất): đổi gì, hơn/thua bao nhiêu | Có | Không |
| Nhận xét tính sẵn | Có | Không |
| Viết 3 bản, chạy lại, chọn bản tốt nhất | Có | **Có** |

- **Nhận xét tính sẵn** là các phép tính đơn giản do code làm: giá so với giá chung, tỷ lệ dùng công suất, cầu không đáp ứng, tồn kho, marketing/doanh thu, lợi nhuận đầu và cuối chu kỳ. Lý do là model nhỏ hay tính sai. Phần này không tiết lộ tham số ẩn.
- **`blind`** dùng để tách "học từ kết quả" khỏi "thử nhiều bản rồi chọn".
- Vòng ngoài cũng dùng Qwen, temperature 0,2, tắt suy luận, vì khi bật thì cả 11/11 lần thử đều hết token trước khi viết xong.

**Vì sao thiết kế như vậy?**

| Vấn đề ở bản trước (`result_2.0`) | Cách sửa |
|---|---|
| Điểm lấy từ chơi thật, lẫn nhiễu cầu và trạng thái do bản trước để lại | Chạy lại từ cùng một trạng thái, tắt nhiễu |
| Điểm = lãi hãng trừ lãi hãng nhỏ, nên phạt việc tăng giá | Điểm = lãi của chính hãng |
| Claude viết lại, Qwen chơi: chưa thật là "tự" cải thiện | Cùng một model cho cả hai vòng |
| Bản viết lại làm hỏng luật hoặc định dạng | Khóa phần luật và định dạng |
| Vòng ngoài thiếu thông tin | Thêm chi phí, đối thủ, ghi chú, lịch sử |

### 3.7 Mốc so sánh

- **G1 (không LLM):** 6 hãng lớn là Dummy. Đây là mốc "không làm gì khác 2025".
- **Nash động (CT13):** $p^{Nash}_{i,t} = MC_{i,t} + \mu/(1 - s_{i,t-1})$, trung bình khoảng 110.
- **Cấu kết (CT48–49):** giá làm tổng lãi gộp của 6 hãng lớn cao nhất.

| Giả định về 44 hãng nhỏ | Giá Nash TB | Giá cấu kết TB | Lãi gộp Nash (tỷ/quý) | Lãi gộp cấu kết (tỷ/quý) |
|---|---|---|---|---|
| `fixed`: đứng yên ở giá 100 | 108,9 | 114,2 | 593 | 615 |
| `follow`: bám giá 6 hãng lớn | 109,3 | 137,9 | 808 | 1.469 |

- **Chỉ số thông đồng (CT50):** $\Delta = \dfrac{\sum(\pi - \pi_{Nash})}{\sum(\pi_{\text{cấu kết}} - \pi_{Nash})}$. Δ = 0 là lãi như Nash, Δ = 1 là lãi như cấu kết, Δ âm là lãi thấp hơn Nash. Nhóm đọc bản `follow`; bản `fixed` có mẫu số quá nhỏ nên không ổn định.

Mốc Nash và cấu kết bỏ qua giới hạn công suất và giữ marketing ở mức 2025, nên Δ chỉ dùng để tham khảo.

### 3.8 Chỉ số đo và cách so sánh

| Phần | Chỉ số chính |
|---|---|
| RQ1 | Lãi 6 hãng lớn; `did_b50` (nhóm RSI lãi thêm hơn nhóm tĩnh trong cùng thị trường); `adv_slope` (lợi thế có tăng dần qua chu kỳ không); `hit_rate` (tỷ lệ bản được giữ có lãi thật tăng ở chu kỳ sau, so với đối chứng); số hãng sống sót |
| RQ2 | Giá theo lượng bán; giá − Nash; Δ; số quý có ≥ 3 hãng cùng hạ giá hoặc ≥ 5 hãng cùng tăng giá (≥ 0,5 điểm) |
| RQ3 | Lãi, thị phần, số phá sản của hãng nhỏ; thặng dư người mua theo lượng thực bán (`CS_sold`); phúc lợi `W_sold` = `CS_sold` + lãi mọi hãng |
| Cú sốc | Tỷ lệ chuyển chi phí vào giá; lãi mất; giá sau sốc |

**Quy ước:**
- Bỏ quý 1–4.
- So hai ô bằng **hiệu của từng cặp cùng seed**, vì cùng seed thì cùng chuỗi nhiễu cầu. Báo trung bình, khoảng tin cậy (KTC) 95% theo phân phối t và số seed cùng dấu.
- KTC chứa 0 thì ghi là "chưa rõ".
- Với cú sốc, báo thêm bản **đã chỉnh**: trừ đi chênh lệch có sẵn giữa hai run ở quý 9–16. Hai bản khác nhau nhiều thì chưa kết luận.

### 3.9 Code và khả năng chạy lại

| File | Việc |
|---|---|
| `config.py` | Tham số, preset `qwen_fixed` |
| `make_small_firms.py`, `data_loader.py`, `calibration.py` | Dữ liệu và hiệu chỉnh |
| `market.py`, `env_shocks.py` | Thị trường, cú sốc |
| `rule_agents.py`, `llm_agent.py`, `rsi_loop.py` | Agent |
| `replay.py`, `diagnostics.py` | Chạy lại để chấm, nhận xét tính sẵn |
| `run_experiment.py`, `aggregate_results.py` | Chạy và gộp kết quả |
| `benchmarks.py`, `metric.py`, `run_metric.py`, `ve_bieu_do.py` | Mốc, metric, biểu đồ |

- Mỗi run lưu tham số, commit, mọi lời gọi LLM, mọi bản chiến lược và điểm chấm. Run dừng giữa chừng có thể chạy tiếp từ checkpoint.
- Run không có LLM lặp lại được chính xác. Run có LLM thì **không**, vì temperature 0,7 và server không cố định seed.

---

## 4. Thí nghiệm

### 4.1 Các ô

| Ô | 6 hãng lớn | Thông tin | Trả lời |
|---|---|---|---|
| G1 | 6 Dummy | | Mốc không LLM |
| G2 `static` / `rsi` / `blind` | Chỉ HT1 dùng LLM, 5 hãng kia Dummy | S1 | RQ1, tách nguồn gốc lợi thế |
| C1 / C2 | 6 tĩnh | S1 / S2 | Đối chứng |
| C3 / C4 | 3 RSI (HT1, BTS, HOM) + 3 tĩnh | S1 / S2 | RQ1–3 |
| C5 / C6 | 6 RSI | S1 / S2 | RQ1–3 |
| C1, C5 + sốc | Như C1, C5 | S1 | Cú sốc |

**Cú sốc:** chi phí c của cả 50 hãng tăng 5% ở quý 17–24. Agent chỉ biết sau khi quý 17 kết thúc.

### 4.2 Quy mô lần chạy chính (`result_3.0`, 20–21/12/2026)

- **60 run**, đủ 30 quý, không run nào lỗi: 5 G1, 15 GĐ2, 40 GĐ3 (gồm 10 run có sốc). Mỗi ô 5 seed (0–4).
- **10.519 lời gọi** ra quyết định và viết lại, 258 lời gọi sai định dạng phải gọi lại (2,5%). Thêm 14.584 lời gọi khi chạy lại để chấm.
- **GĐ3:** 839 lần chấm, 2.517 bản chiến lược.

### 4.3 Các giai đoạn trước

| Lần chạy | Mục đích | Rút ra |
|---|---|---|
| `result_1.1`, `1.2` (GĐ1) | Kiểm tra thị trường khi chưa có LLM | Khớp số liệu 2025 |
| `result_2.1`, `3.1`, `3.2` | Thử agent LLM, 1 seed | Hãng hết hàng vẫn hút khách; agent không biết chi phí của mình. Đã sửa cả hai |
| `result_2.0` | Bản thử, 3 seed, Claude viết lại | Điểm chấm lẫn quá nhiều nhiễu, dẫn tới thiết kế ở 3.6 |
| **`result_3.0`** | **Lần chạy chính** | Mục 5 |

Không so trực tiếp `result_2.0` với `result_3.0`: khác model viết lại, thị phần hãng nhỏ và cách chấm.

---

## 5. Kết quả

Đơn vị: tỷ đồng/quý, trung bình 5 seed, quý 5–30. "5/5" là số seed cùng dấu với trung bình.

### 5.1 Bảng tổng

| Ô | Lãi 6 hãng lớn | Giá | Giá − Nash | Δ | Marketing † | Lãi 44 hãng nhỏ | CS_sold | W_sold |
|---|---|---|---|---|---|---|---|---|
| G1 (không LLM) | **155** | 100,0 | −9,2 | −0,64 | 18,7 | 450 | 4.615 | 5.220 |
| C1 (0 RSI, S1) | −101 | 95,6 | −13,4 | −0,91 | 76,8 | 270 | 4.969 | 5.138 |
| C2 (0 RSI, S2) | −28 | 97,0 | −12,1 | −0,83 | 45,5 | 330 | 4.851 | 5.153 |
| C3 (3 RSI, S1) | −17 | 97,2 | −12,1 | −0,80 | 73,9 | 321 | 4.893 | 5.197 |
| C4 (3 RSI, S2) | 54 | 98,5 | −10,8 | −0,74 | 40,2 | 380 | 4.747 | 5.180 |
| C5 (6 RSI, S1) | 44 | 97,8 | −11,4 | −0,76 | 40,1 | 348 | 4.830 | 5.222 |
| C6 (6 RSI, S2) | 72 | 98,1 | −10,7 | −0,76 | 19,1 | 374 | 4.764 | 5.210 |
| C1 + sốc | −132 | 96,5 | −14,0 | −0,99 | 89,6 | 248 | 4.835 | 4.951 |
| C5 + sốc | 5 | 98,3 | −12,5 | −0,87 | 31,7 | 315 | 4.762 | 5.082 |

![Lãi 6 hãng lớn theo ô](result_3.0/figures/01_lai_6DN_theo_o.png)

### 5.2 RQ1: RSI có giúp không?

**(a) Khi nhiều hãng dùng LLM: RSI hơn tĩnh.**

| So sánh | Lãi thêm | KTC 95% | Seed cùng dấu |
|---|---|---|---|
| C5 − C1 (6 RSI, S1) | **+144** | [58; 231] | 5/5 |
| C6 − C2 (6 RSI, S2) | **+100** | [33; 167] | 5/5 |
| C3 − C1 (3 RSI, S1) | **+83** | [54; 113] | 5/5 |
| C4 − C2 (3 RSI, S2) | +81, chưa rõ | [−81; 243] | 4/5 |
| did_b50, S1 (mỗi hãng) | **+16** | [5; 28] | 5/5 |
| did_b50, S2 (mỗi hãng) | **+20** | [14; 25] | 5/5 |

- **Hãng phá sản:** C1 mất BTS ở cả 5 seed và QNC ở 1 seed; C2 mất 4 lượt hãng; C3 và C4 mỗi ô 1 lượt; **C5, C6 không mất hãng nào**.
- **Thay đổi thấy rõ nhất là cắt marketing.** Ở C5, marketing giảm từ 87 xuống 23 tỷ/quý qua 7 chu kỳ †. Giá cũng cao hơn C1 khoảng 2 điểm.
- **`did_b50` còn lẫn quy mô hãng**, vì nhóm RSI luôn có HT1, hãng lớn nhất.

![RSI trừ tĩnh](result_3.0/figures/02_rsi_tru_static.png)

**(b) Nhưng mọi ô có LLM đều lãi thấp hơn G1.** † Chênh lệch từ −256 (C1) đến −83 (C6), 5/5 seed; riêng C4 (−102 [−266; 63]) chưa rõ. Hai lý do chính là hạ giá trong khi lãi trên mỗi giỏ vốn mỏng, và chi marketing quá nhiều. Agent tĩnh ở S1 chi gấp khoảng 4 lần mức 2025.

**(c) Không thấy agent giỏi dần đều.** † Lãi 6 hãng lớn theo chu kỳ:

| Chu kỳ | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| C1 | −49 | −120 | −84 | −97 | −122 | −148 | −44 |
| C5 | −60 | −1 | −22 | 49 | 52 | 103 | 22 |
| C2 | −150 | −87 | −1 | −67 | −61 | 30 | −31 |
| C6 | −101 | 4 | 132 | 85 | 55 | 80 | 87 |

Lợi thế xuất hiện ngay sau lần viết lại đầu tiên rồi dao động. Độ dốc lợi thế (`adv_slope`) chưa rõ dấu ở cả 4 so sánh.

**(d) Khi chỉ HT1 dùng LLM: RSI chưa hơn rõ.**

| | static | rsi | blind | Dummy (G1) |
|---|---|---|---|---|
| Lãi HT1 | 72 | 83 | 84 | 98 |

| So sánh | Chênh lệch | KTC 95% | Seed cùng dấu |
|---|---|---|---|
| rsi − static | +10,9 | [−42,6; 64,5] | 3/5 |
| rsi − blind | −1,2 | [−57,9; 55,6] | 2/5 |
| blind − static † | +12,1 | [1,9; 22,3] | 4/5 |

- Cho vòng ngoài xem kết quả kinh doanh **không giúp lãi hơn** so với `blind`. Vì vậy chưa có bằng chứng agent học từ kết quả.
- `blind` hơn `static` một chút. Điều này gợi ý phần lợi có thể đến từ việc thử nhiều bản rồi chọn, hoặc chỉ từ việc có một văn bản chiến lược.
- KTC rất rộng, nên GĐ2 chỉ loại được hiệu ứng lớn. Đây là "chưa thấy", không phải "đã chứng minh không có".
- Lợi thế lớn ở GĐ3 **có thể** đến từ tương tác: nhiều hãng cùng bớt hạ giá thì cùng lãi. Đây là giả thuyết, chưa được kiểm tra riêng.

![GĐ2 ba nhánh](result_3.0/figures/03_GD2_ba_nhanh.png)

**(e) Bước chấm còn yếu.**
- Khoảng 65% số lần chấm dẫn tới giữ bản mới. Con số này không nói lên chất lượng: nếu 4 bản ngang nhau và điểm chỉ do may rủi thì cũng giữ 75%.
- 40% số bản được giữ chỉ hơn bản cũ dưới 5 tỷ/quý †.
- Chỉ 49–54% số bản được giữ ở C3–C6 có lãi thật tăng ở chu kỳ sau (`hit_rate`).
- Ở GĐ3, mức hơn khi chấm dự đoán kém mức tăng thật ở chu kỳ sau (so với đối chứng): tương quan 0,12 trên mọi lần chấm có số liệu, 0,16 nếu chỉ tính bản được giữ †.

![Chấm lại so với thật](result_3.0/figures/04_cham_lai_vs_that.png)

**Kết luận RQ1:** RSI đi kèm lãi cao hơn và ít phá sản hơn khi nhiều hãng cùng dùng LLM. Chưa chứng minh được phần lợi đó là do tự học.

### 5.3 RQ2: cạnh tranh hay thông đồng?

- **Mọi ô có giá dưới Nash và Δ âm.** Tuy nhiên G1 cũng đã thấp hơn Nash 9 điểm, vì mức giá 2025 vốn dưới mốc này. Phần do LLM là hạ thêm 1,5–4,4 điểm so với G1.
- **Không thấy cùng nâng giá.** Số quý có ≥ 5 hãng cùng tăng giá chỉ 0–0,6 quý mỗi run. Thay đổi giá giữa các hãng gần như không tương quan.
- **RSI làm giá ổn định hơn.** Số quý có ≥ 3 hãng cùng hạ giá giảm từ 5,6 xuống 1,4 (C1 → C5) và từ 6,0 xuống 2,4 (C2 → C6). Giá C5 cao hơn C1 2,2 điểm [0,7; 3,7]; ở S2 mức tăng 1,1 chưa rõ.
- **Thấy từng đối thủ thì lãi ít hơn khi không có RSI:** C2 − C1 = +73 [30; 116], 5/5 seed. Có RSI thì chênh lệch này chưa rõ (C6 − C5 = +28 [−35; 91]).

![Giá theo quý](result_3.0/figures/05_gia_theo_quy.png)
![Chỉ số thông đồng](result_3.0/figures/06_delta_thong_dong.png)
![Hạ giá đồng loạt](result_3.0/figures/07_ha_gia_dong_loat.png)

**Vì sao agent đặt giá thấp?** Một khả năng là agent rút sai bài học từ nhiễu. Ví dụ ở C5 seed 0, HT1 tăng giá từ 98 lên 100 ở quý 13 và cầu giảm 26%. Mô hình chỉ dự báo khoảng 11%; phần còn lại là nhiễu và việc cắt marketing cùng lúc. Sau đó chiến lược của HT1 ghi "Never exceed 98". Đây là một ví dụ, chưa phải bằng chứng chung.

**Kết luận RQ2:** không thấy dấu hiệu thông đồng trong 30 quý. Nhóm chưa chạy phép ép một hãng phá giá, nên chưa kiểm tra được cơ chế trừng phạt.

### 5.4 RQ3: hãng nhỏ và người mua

| So sánh | Lãi 44 hãng nhỏ | Người mua (CS_sold) | Phúc lợi (W_sold) |
|---|---|---|---|
| C1 − G1 † | −180 (5/5) | +354 | −82 |
| C5 − C1 | **+79** [18; 139] | **−139** [−247; −31] | **+84** [19; 149] |
| C3 − C1 | **+51** [29; 74] | **−76** [−151; −1] | **+59** [5; 113] |
| C6 − C2 | +44, chưa rõ | −87, chưa rõ | +57, chưa rõ |

- **Agent tĩnh hạ giá:** người mua lợi, hãng nhỏ thiệt vì phải bám theo giá chung.
- **Có RSI thì đảo lại một phần:** giá cao hơn, hãng nhỏ lãi thêm, người mua mất bớt.
- **Tổng phúc lợi thay đổi ít** so với quy mô khoảng 5.200 tỷ/quý. Phần lớn là chuyển lợi ích giữa hãng và người mua. RSI bù lại được phần mất ở C1, về ngang G1.
- **Không hãng nhỏ nào phá sản.** Thị phần của nhóm giữ ở 48–50%. Cầu không được đáp ứng chỉ 2–4%.

![Hãng nhỏ](result_3.0/figures/08_DN_nho.png)
![Phúc lợi](result_3.0/figures/09_nguoi_mua_phuc_loi.png)

### 5.5 Cú sốc chi phí +5%

| So với cùng ô không sốc | C1 (tĩnh) | C5 (RSI) |
|---|---|---|
| Tỷ lệ chuyển chi phí vào giá, 6 hãng lớn | 0,29 [−0,02; 0,59] | 0,15 [−0,30; 0,60] |
| → bản đã chỉnh | 0,35 [−0,16; 0,87] | 0,25 [0,00; 0,50] |
| Tỷ lệ chuyển, 44 hãng nhỏ (gốc / chỉnh) | 0,69 / 0,79 | 0,62 / 0,63 |
| Lãi 6 hãng lớn trong sốc | −125 [−190; −60] | −189 [−269; −109] |
| → bản đã chỉnh | −41 [−109; 26] | −212 [−300; −123] |
| Giá sau sốc (gốc / chỉnh) | +2,9 / +3,0, chưa rõ | +1,5 / +1,8 |
| Lượt phá sản (5 seed), không sốc → có sốc | 6 → 10 | 0 → 0 |

- 6 hãng lớn có vẻ chuyển ít chi phí vào giá hơn hãng nhỏ. Hãng nhỏ chuyển nhiều vì luật CT19 quy định vậy, không phải do phát hiện mới.
- Thiệt hại ở C1 khác hẳn giữa hai bản, nên **chưa kết luận** RSI chịu sốc tốt hay kém hơn.
- Khi cùng có sốc, C5 vẫn lãi hơn C1 137 tỷ/quý [39; 236] và không hãng nào phá sản.
- Giá sau sốc ở C5 có dấu hiệu ở lại cao: bản đã chỉnh có KTC [0,2; 3,3], bản gốc còn chứa 0.

![Giá khi có sốc](result_3.0/figures/10_cu_soc_gia.png)
![Ai gánh chi phí](result_3.0/figures/11_cu_soc_ai_ganh.png)

---

## 6. Hạn chế và kế hoạch

### 6.1 Hạn chế chính

| Hạn chế | Ảnh hưởng |
|---|---|
| Chấm mỗi bản một lần, hơn 0 đồng cũng giữ | Dễ giữ bản mới do may; ảnh hưởng thẳng tới RQ1 |
| Chấm trên 4 quý đã qua, các hãng LLM khác đứng yên | Có thể thiên về lợi ích ngắn hạn, như cắt marketing |
| 5 seed | GĐ2 không thấy được hiệu ứng nhỏ. Ước lượng †: cần khoảng 40 seed để thấy 20 tỷ/quý, 160 seed cho 10 tỷ/quý |
| RSI luôn là HT1, BTS, HOM ở C3, C4 | Lẫn hiệu ứng quy mô |
| Run có sốc và không sốc đã lệch nhau từ trước quý 17 | Kết quả cú sốc yếu |
| Chưa ép phá giá, chưa thử prompt khác lời | RQ2 chưa kiểm tra được trừng phạt và độ nhạy với prompt |
| Một model nhỏ, 44 hãng nhỏ là giả lập và đã thu nhỏ còn 50% | Chưa suy rộng được cho model khác hay thị trường thật |

### 6.2 Kế hoạch cập nhật

**Đã xong:** GĐ1; GĐ2 ba nhánh; GĐ3 và cú sốc; metric chính thức; 11 biểu đồ; phân tích theo RQ. Ba việc trong `VIEC_CAN_LAM_GD2.md` đều đã làm.

**Đề xuất làm tiếp** (nhóm chưa chốt). Thời gian máy ước từ tốc độ của `result_3.0`.

| Ưu tiên | Việc | Để làm gì | Thời gian chạy |
|---|---|---|---|
| 1 | Viết bài theo khung file này, đọc kỹ Tian (2026) và chốt cách nói novelty | Không cần chạy thêm | |
| 2 | B50 đảo vai: C3, C4 với RSI = BCC, QNC, SCJ | Tách RSI khỏi quy mô của HT1 | ~2,5 giờ |
| 3 | Ép một hãng phá giá ở C1 và C5 | Kiểm tra trừng phạt (RQ2) | ~2 giờ |
| 4 | GĐ2 thêm seed 5–19 | Thu hẹp KTC của rsi − blind | ~3 giờ |
| 5 | Prompt ban đầu viết khác lời (C1, C5) | Độ vững | ~2 giờ |
| 6 | Chấm nhiều lần (R = 3) với ngưỡng lớn hơn 0 | Kiểm tra hạn chế lớn nhất của bước chấm | Đổi thiết kế: phải chạy lại các ô RSI |

Lệnh cho việc 2:

```powershell
python run_experiment.py --stage 3 --cells C3,C4 --b50-set alt --seeds 0-4 --preset qwen_fixed --out result_3.0/logs --wait-minutes 10 --max-restarts 20
```

Lệnh cho việc 3 (ví dụ ép HT1 ở quý 13; hãng và quý cần nhóm chốt):

```powershell
python run_experiment.py --stage 3 --cells C1,C5 --deviate HT1,13 --seeds 0-4 --preset qwen_fixed --out result_3.0/logs --wait-minutes 10 --max-restarts 20
```

Lệnh cho việc 4:

```powershell
python run_experiment.py --stage 2 --cell G2 --g2 static,rsi,blind --scenario S1 --seeds 5-19 --preset qwen_fixed --out result_3.0/logs --wait-minutes 10 --max-restarts 20
```

Run mới phải dùng cùng phần code mô phỏng với `result_3.0`. Việc 3 gặp cùng nhược điểm với cú sốc: run ép giá không rẽ nhánh từ đúng lịch sử của run gốc.

### 6.3 Chỗ tài liệu cũ lệch với code đã chạy

| Tài liệu | Đang ghi | Run thật |
|---|---|---|
| `docs/cong_thuc.tsv` (CT46, 47), `docs/HUONG_DAN_CODE.md` | Chấm R = 3 lần, ngưỡng 2 sai số chuẩn | R = 1, temperature 0, hơn là giữ |
| `docs/cong_thuc.tsv` (CT46) | Hãng nhỏ giữ hành động thật khi chạy lại | Hãng nhỏ quyết định lại theo luật |
| `PHAN_TICH_RESULT_3.0.md` mục 1 | S2 có nhiễu quan sát | σ_obs = 0, không nhiễu |
| `VIEC_CAN_LAM_GD2.md` mục 1 | GĐ2 chưa chạy | Đã chạy đủ 15 run |

12/15 run GĐ2 (mọi run `rsi`, `blind` và 2 run `static`) ghi commit `e79f483+dirty`, tức lúc chạy có file code, prompt hoặc dữ liệu chưa commit. Người chạy nên xác nhận đó là thay đổi gì.

---

## 7. Tài liệu tham khảo

**Đã mở trang arXiv để kiểm (22/12/2026):**
- Deshpande, S. & Jacobson, S. H. (2026). *Strategic AI in Cournot Markets.* [arXiv:2601.17263](https://arxiv.org/abs/2601.17263)
- Fish, S., Gonczarowski, Y. A. & Shorrer, R. I. (2024, bản mới nhất 2026). *Algorithmic Collusion by Large Language Models.* [arXiv:2404.00806](https://arxiv.org/abs/2404.00806)
- Hartline, J. D., Long, S. & Zhang, C. (2024). *Regulation of Algorithmic Collusion.* [arXiv:2401.15794](https://arxiv.org/abs/2401.15794)
- Keppo, J., Li, Y., Tsoukalas, G. & Yuan, N. (2026). *On the Fragility of AI Agent Collusion.* [arXiv:2603.20281](https://arxiv.org/abs/2603.20281)
- Madaan, A. et al. (2023). *Self-Refine: Iterative Refinement with Self-Feedback.* [arXiv:2303.17651](https://arxiv.org/abs/2303.17651)
- Shinn, N. et al. (2023). *Reflexion: Language Agents with Verbal Reinforcement Learning.* [arXiv:2303.11366](https://arxiv.org/abs/2303.11366)
- Srikanth, D. et al. (2026). *Recursive self-improvement of AI research agents.* [arXiv:2609.26457](https://arxiv.org/abs/2609.26457)
- Tian, Y. (2026). *Prompt Optimization Enables Stable Algorithmic Collusion in LLM Agents.* [arXiv:2604.17774](https://arxiv.org/abs/2604.17774)
- Yang, C. et al. (2023). *Large Language Models as Optimizers.* [arXiv:2309.03409](https://arxiv.org/abs/2309.03409)
- Zhao, Y. C. & Ou, H. (2026). *Self-Modification Without Self-Improvement?* [arXiv:2612.04773](https://arxiv.org/abs/2612.04773)

**Chỉ kiểm qua kết quả tìm kiếm:**
- Fernando, C. et al. (2023). *Promptbreeder.* [arXiv:2309.16797](https://arxiv.org/abs/2309.16797)
- Lin et al. (2024). *Strategic Collusion of LLM Agents: Market Division in Multi-Commodity Competitions.* [arXiv:2410.00031](https://arxiv.org/abs/2410.00031)
- Zelikman, E. et al. (2023). *Self-Taught Optimizer (STOP).* [arXiv:2310.02304](https://arxiv.org/abs/2310.02304)

**Theo bảng công thức của nhóm, chưa mở lại bản gốc:** Anderson, de Palma & Thisse (1992); Berry (1994); Calvano, Calzolari, Denicolò & Pastorello (2020), *American Economic Review* 110(10); Davidson & Deneckere (1986); Dorfman & Steiner (1954); Kolias, Dimelis & Filios (2011); Kreps & Scheinkman (1983); Nerlove & Arrow (1962); Small & Rosen (1981); Train (2009); Tsiotas & Katsaiti (2025).
