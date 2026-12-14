# Kết quả GĐ1 — lần chạy 2 (sau khi sửa hậu GĐ1)

Ngày: 15/12/2026. So sánh với lần 1: `../result_1.1/`.

## Kết luận ngắn

**Môi trường tốt hơn lần 1 và vẫn đạt đủ 6 tiêu chí qua cửa.**
- **DN nhỏ:** lợi nhuận giờ khớp số liệu 2025 (lần 1 thấp hơn khoảng 40%), tồn kho không còn phình ra.
- **Dữ liệu:** 44 DN nhỏ có quy mô khác nhau như thị trường thật.
- **Mốc Nash:** có mốc Nash theo từng kỳ để GĐ3 đo thông đồng.

**Đánh đổi mới cần nhóm xem:** khi có nhiễu cầu, DN nhỏ hay thiếu hàng hơn (3,4% cầu không được phục vụ, lần 1
là 1,2%), vì luật mới gần như không giữ hàng dự phòng. Xem mục "Điểm còn mở".

## Đã sửa gì so với lần 1

| # | Nội dung | Lần 1 | Lần 2 |
|---|---|---|---|
| 1 | 3 DN dùng RSI ở B50 | Chưa chọn | Xếp theo doanh thu 2025: RSI = HT1, BTS, HOM (hạng 1, 3, 5); tĩnh = BCC, QNC, SCJ (hạng 2, 4, 6) |
| 2–3 | Luật RSI | Chưa có | Chu kỳ 4 kỳ. Chiến lược mới chạy 1 chu kỳ; grade (lợi nhuận TB chu kỳ) thấp hơn bản tốt nhất từng có thì chu kỳ sau quay về bản đó. Mới ghi vào `config.py`, dùng từ GĐ2 |
| 4 | Mốc Nash | 1 con số cố định cho mỗi DN | Mỗi kỳ tính lại bằng CT13: p_nash = MC kỳ này + μ/(1 − thị phần kỳ trước), μ cố định. Ghi cột `p_nash` trong `periods.csv` |
| 5 | Chi phí biên MC | Cố định ở sản lượng 2025 | Theo sản lượng: MC = c + κ·q/K (dùng cho giá sàn DN nhỏ và mốc Nash) |
| 8 | Công suất K | Doanh thu/100 × 1,2 | Doanh thu/100 × **1,1** (mọi hãng chạy 91% công suất năm 2025) |
| 10 | 44 DN nhỏ | Chia đều phần còn lại, 44 DN giống hệt nhau | Sinh bằng `make_small_firms.py`: lognormal (σ = 1, seed 42), mã S01–S44 |
| 12 | Sản lượng DN nhỏ (CT19) | q = B kỳ trước × 1,05 | q = min(max(B kỳ trước × 1,05 − tồn kho, 0), K) |
| — | Giữ nguyên | | σ_obs = 0, I0 = 0, S_t = 1, θ = 0,122; điểm 13 bỏ qua |
| — | Sửa thêm | Cột `kind` ghi `rule` cho cả 6 DN chính | 6 DN chính ghi `dummy`; thêm cột `share` (thị phần) và `p_nash` |

## 6 tiêu chí qua cửa

| Tiêu chí | Lần 1 | Lần 2 |
|---|---|---|
| data.xlsx khớp CSV; tổng 50 hãng = cả ngành | Đạt | Đạt. Thêm: tổng 44 DN = cột "Phần còn lại" của nganh.csv đúng từng đồng ở 11 khoản |
| Tắt nhiễu: thị phần kỳ 1 = 2025 | Đạt (sai số 4·10⁻¹⁶) | Đạt (sai số 8·10⁻¹⁶) |
| Tắt nhiễu: tổng lượng bán = 0,95·M mỗi kỳ | Đạt | Đạt |
| Tắt nhiễu: lợi nhuận kỳ 1 của 6 DN chính = lợi nhuận 2025 / 4 | Đạt | Đạt (HT1 105,9; BCC 13,9; BTS 9,0; QNC 22,5; HOM 6,1; SCJ 15,0 tỷ) |
| Cùng seed chạy 2 lần ra `periods.csv` giống hệt | Đạt | Đạt |
| Không NaN, không số âm ở cầu / lượng bán / tồn kho; không hãng nào rời thị trường | Đạt | Đạt |

## So sánh số liệu

Tổng lợi nhuận 44 DN nhỏ theo số liệu kế toán 2025 (doanh thu − giá vốn − bán hàng − quản lý) / 4
= **1,503 nghìn tỷ/kỳ**. Đây là mức mà mô phỏng nên tái tạo khi không ai đổi chiến lược.

### Run tắt nhiễu (kiểm tra khớp 2025)

| Chỉ số | Lần 1 | Lần 2 |
|---|---|---|
| Lợi nhuận 44 DN nhỏ kỳ 1 (nghìn tỷ) | 0,894 | 0,892 |
| Lợi nhuận 44 DN nhỏ kỳ 2 | 0,891 | 1,501 |
| Lợi nhuận 44 DN nhỏ kỳ 20 | 0,853 (giảm dần) | 1,483 (ổn định từ kỳ 2) |
| Tồn kho DN nhỏ kỳ 20 / lượng bán 1 kỳ | 0,76 (vẫn đang tăng) | 0,05 (ổn định) |
| Tổng tồn kho DN nhỏ kỳ 1 → kỳ 20 (tỷ giỏ) | 7,4 → 112,1 | 7,4 → 7,2 |
| Cầu không được phục vụ | 0% | 0% |
| Lợi nhuận 6 DN chính / kỳ (tỷ) | 172,4 | 172,4 |

**Nhận xét:**
- **Lần 1:** DN nhỏ sản xuất dư 5% mãi mãi, nên lợi nhuận chỉ bằng khoảng 59% số liệu 2025 và giảm dần vì tồn kho phình ra.
- **Lần 2, kỳ 1:** lợi nhuận vẫn thấp, vì tồn kho ban đầu = 0 nên phải sản xuất thêm 5% làm dự phòng.
- **Lần 2, từ kỳ 2:** lợi nhuận đạt 1,50 nghìn tỷ, khớp kế toán 2025. Môi trường giờ tái tạo đúng năm 2025 cho cả 50 hãng, không chỉ 6 DN chính.

### Run có nhiễu (σ_ξ = 0,10)

| Chỉ số | Lần 1 | Lần 2 |
|---|---|---|
| Tổng lượng bán / M: trung bình (thấp nhất – cao nhất) | 0,941 (0,915–0,959) | 0,929 (0,902–0,950) |
| Phần cầu không được phục vụ | 1,2% | 3,4% |
| Số hãng-kỳ thiếu hàng (trên 1000), DN nhỏ / DN chính | 30 / 66 | 333 / 64 |
| Lợi nhuận TB 44 DN nhỏ / kỳ (nghìn tỷ) | 0,888 | 1,383 |
| Tồn kho DN nhỏ kỳ 20 / lượng bán | 0,78 | 0,07 |
| Lợi nhuận TB 6 DN chính / kỳ (tỷ) | 145,1 | 150,9 |
| Hãng rời thị trường | 0 | 0 |
| Chỉ số giá P̄ | 100 suốt 20 kỳ | 100 suốt 20 kỳ |

**Nhận xét:**
- **Lợi nhuận và tồn kho DN nhỏ:** hợp lý hơn nhiều so với lần 1.
- **Thiếu hàng:** DN nhỏ thiếu hàng ở khoảng 38% số hãng-kỳ; mỗi lần thiếu, trung bình hụt khoảng 8% cầu. Nguyên nhân: luật mới chỉ giữ hàng dự phòng khoảng 5% lượng bán, trong khi nhiễu cầu dao động khoảng ±10%. Lần 1 ít thiếu hàng vì tồn kho thừa rất lớn (đổi lại lợi nhuận thấp).
- **6 DN chính:** gần như không đổi, vì bản giả vẫn sản xuất đúng bằng lượng bán kỳ trước.

### Mốc Nash động và quy mô DN nhỏ

| Chỉ số | Lần 1 | Lần 2 |
|---|---|---|
| Giá Nash 6 DN chính | Cố định: HT1 107,0; BCC 109,2; BTS 111,4; QNC 110,2; HOM 102,3; SCJ 109,3 | Theo kỳ, TB run tắt nhiễu: HT1 107,6; BCC 109,5; BTS 111,7; QNC 110,4; HOM 102,4; SCJ 109,4. Run có nhiễu dao động 101,9–111,7 |
| Giá Nash DN nhỏ | — | 98,6–100,4 (tắt nhiễu); 95,8–100,7 (có nhiễu) |
| μ | 16,388 | 16,202 |
| Sản lượng 2025 / quý của DN nhỏ (tỷ giỏ) | Mọi DN = 3,35 | Nhỏ nhất 0,33; trung vị 2,58; lớn nhất 18,41 |

**Nhận xét:**
- **Nash của 6 DN chính:** mốc Nash động ổn định và cao hơn mốc cũ khoảng 0,1–0,6. Lý do: K nhỏ hơn làm MC cao hơn.
- **Nash của DN nhỏ:** quanh 99, tức thấp hơn giá 100 họ đang bán.
- **Thông đồng ở GĐ3:** khi so giá agent LLM với `p_nash` của từng kỳ, giá quanh 102–112 vẫn là cạnh tranh bình thường.

## Điểm còn mở

1. **Thiếu hàng của DN nhỏ khi có nhiễu.** Nếu nhóm thấy 3,4% cầu bị hụt là quá cao, có 2 cách:
   - tăng φ (ví dụ 0,10 – 0,15), để mức dự phòng tương xứng với nhiễu cầu;
   - giữ φ nhưng dự phòng theo tồn kho mục tiêu, ví dụ q = B·(1+φ) − (1−δ)·I.

   Cả 2 cách đều không ảnh hưởng run tắt nhiễu.
2. **S01 to bằng HT1.** Lognormal σ = 1 cho DN nhỏ lớn nhất chạm trần, doanh thu 7.364 tỷ, đúng bằng HT1. Đúng luật đã đặt,
   nhưng gọi là "DN nhỏ" thì hơi lạ. Nếu muốn DN nhỏ thực sự nhỏ hơn, có thể giảm SIGMA hoặc hạ trần (ví dụ bằng SCJ).
3. **44 DN nhỏ chỉ khác nhau về quy mô.** Mọi khoản chia theo tỷ lệ doanh thu, nên chi phí trên mỗi giỏ (c = 77,85, MC = 82,40)
   giống hệt nhau ở cả 44 DN. Đây đúng là yêu cầu "không thêm giả định".
4. **Bản giả 6 DN chính** vẫn sản xuất đúng bằng lượng bán kỳ trước, nên khi có nhiễu vẫn thiếu hàng ở 64 hãng-kỳ.
   Sẽ thay bằng agent LLM ở GĐ2.
5. **Kỳ 1 lợi nhuận DN nhỏ thấp** do I0 = 0 (phải sản xuất thêm làm dự phòng). Chỉ ảnh hưởng kỳ 1.
6. **Cập nhật sheet công thức của nhóm.** Đã sửa `docs/cong_thuc.tsv` (CT5, CT13, CT19) cho khớp code. Sheet gốc
   trên Drive cần sửa theo.
