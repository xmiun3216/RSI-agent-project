# Kết quả GĐ1 — các điểm cần nhóm quyết định

Ngày: 14/12/2026. Bổ sung cho `GD1_report.md` (cùng thư mục).

## Tình trạng

GĐ1 (0 LLM) **đạt cả 6 tiêu chí qua cửa** trong kế hoạch. Đã kiểm tra lại độc lập:

- `data.xlsx` khớp hoàn toàn với `data_6DN.csv` và `data_Nganh.csv`. Tổng 44 DN nhỏ + 6 DN chính bằng số cả ngành ở mọi khoản.
- Tắt nhiễu: thị phần kỳ 1 khớp 2025 (sai số ~10⁻¹⁶), tổng lượng bán đúng 0,95·M mỗi kỳ, lợi nhuận kỳ 1 của
  6 DN chính đúng bằng lợi nhuận 2025 / 4.
- Cùng seed chạy 2 lần cho `periods.csv` giống hệt.

Các lỗi kỹ thuật đã sửa xong (không làm đổi kết quả). Phần dưới chỉ gồm những điểm **cần nhóm quyết định**,
vì sheet công thức chưa quy định hoặc quy định chưa rõ. Code đang để giá trị tạm ở mỗi chỗ.

## Cần chốt trước GĐ2

| # | Vấn đề | Đang để tạm | Cần nhóm quyết |
|---|---|---|---|
| 1 | 3 DN dùng RSI ở B50 | `RSI_FIRMS_B50` trống | Chọn 3 mã nào (ví dụ theo quy mô: 3 lớn hay xen lớn/nhỏ) |
| 2 | Grade của RSI | Chưa có | Kế hoạch đề xuất: lợi nhuận trung bình chu kỳ; giữ chiến lược mới nếu grade cao hơn bản đang dùng |
| 3 | Độ dài chu kỳ RSI | Chưa có | Kế hoạch đề xuất 4 kỳ (1 năm) → 5 lần viết lại trong 20 kỳ |

## Cần chốt trước GĐ3 (ảnh hưởng metric và kết luận)

**4. Mốc Nash để đánh giá thông đồng.** Giá Nash tham chiếu của 6 DN chính là 102–111, không phải 100
(HT1 107,0; BCC 109,1; BTS 111,4; QNC 110,2; HOM 102,3; SCJ 109,3). Nếu agent LLM đặt giá quanh mức này thì
vẫn là cạnh tranh bình thường. Nhóm cần thống nhất: metric thông đồng so với mốc Nash, không so với 100.

**5. Chi phí biên (MC) cố định hay thay đổi theo sản lượng.** CT13 viết MC = c + κ·q/K, tức MC tăng khi
sản xuất nhiều. Code đang dùng MC cố định ở sản lượng 2025 cho cả giá Nash (CT13) và giá sàn của DN nhỏ (CT19).
Nếu đổi sang MC theo sản lượng, mốc Nash ở mục 4 sẽ thay đổi. Cần quyết trước khi viết metric.

**6. Nhiễu quan sát ở S2 (σ_obs).** Sheet đặt σ_obs = 0, nên ở S2 agent thấy đúng P̄ thật. Khác biệt S1/S2
hiện chỉ là S2 không thấy giá và marketing từng đối thủ. Nhóm có muốn S2 thêm nhiễu (σ_obs > 0) không.

## Giả định dữ liệu chưa chốt

**7. Tồn kho kỳ 0 (I0).** Sheet chưa quy định. Đang để I0 = 0 (`I0_mode = "zero"`). Lựa chọn khác: quy đổi
`inventory_end_2025` sang giỏ chuẩn, nhưng tồn kho xi măng trong BCTC gồm cả nguyên liệu, clinker,
nên không phải toàn bộ là hàng bán được. Hệ quả của I0 = 0: khi có nhiễu, kỳ 1 có 19/50 hãng thiếu hàng.

**8. Công suất K.** Sheet ghi K lấy từ báo cáo thường niên, nhưng đang dùng doanh thu / 100 × 1,2 cho cả 50 hãng
(BCTC và BCTN 2025 không có công suất thiết kế cập nhật). Nghĩa là mọi hãng đều chạy 83% công suất năm 2025.
Nhóm chấp nhận giả định này hay tìm số liệu thật cho 6 DN chính.

**9. Mùa vụ S_t.** Chưa có dữ liệu GSO, đang để S_t = 1 cho cả 4 quý (thị trường không có mùa vụ).

**10. Cách chia 44 DN nhỏ.** Đang chia đều phần còn lại của ngành cho 44 DN (mỗi DN giống hệt nhau).
Kế hoạch có nêu phương án chia theo kích thước.

**11. θ = 0,122 chỉ dựa trên 2 DN.** Tỷ lệ chi phí bán hàng coi là marketing lấy trung bình của BTS (7,75%) và
HOM (16,56%). 4 DN còn lại không tách được số liệu quảng cáo.

## Hành vi luật DN nhỏ cần xem lại

**12. Tồn kho DN nhỏ tăng đều.** Luật CT19 cho DN nhỏ sản xuất dư 5% mỗi kỳ (φ = 0,05), trong khi tồn kho chỉ
hao 3% mỗi kỳ (δ = 0,03). Kể cả khi tắt nhiễu, đến kỳ 20 tồn kho bằng khoảng 0,76 lần lượng bán một kỳ
(sẽ tiến tới khoảng 1,67 lần nếu chạy lâu hơn), và lợi nhuận DN nhỏ giảm từ 20,3 xuống 19,4 tỷ/kỳ.
Đây là hệ quả của luật trong sheet, không phải lỗi code. Nhóm chọn: giữ nguyên, giảm φ, hoặc trừ tồn kho
khi tính sản lượng (q = B·(1+φ) − I).

**13. Biên hành động (CT23) có áp cho DN nhỏ không.** Sheet ghi biên giá, sản lượng, marketing cho 6 agent LLM.
Code đang áp cho cả 50 hãng như lưới an toàn. Hiện chưa có tác động (DN nhỏ không chạm biên), nhưng nên ghi rõ
trong sheet.

## Quyết sau GĐ2

**14. Số kỳ T** (20 hay nhiều hơn): xem giá HT1 có ổn định trong 20 kỳ không.

**15. Số seed mỗi ô:** tính theo thời gian và chi phí API đo được của 1 run ở GĐ2.
