# Kết quả GĐ1 — lần chạy 2 (bản sửa quy mô 44 DN nhỏ)

Ngày: 15/12/2026. Bản này thay bản lần 2 trước đó (gọi là "lần 2 cũ"). Lần 2 cũ, gồm phần so sánh với lần 1,
vẫn xem được ở commit `b62bbc7` của nhánh `publish`.

## Thay đổi duy nhất: cách chọn SIGMA và trần khi sinh 44 DN nhỏ

| | Lần 2 cũ | Bản này |
|---|---|---|
| SIGMA (độ phân tán quy mô) | 1,0, chọn tay | **0,6608** = độ lệch chuẩn mẫu ln(doanh thu 2025) của 6 DN chính |
| Trần doanh thu R_max | 7.363.988.059.804 (= HT1), chọn tay | **2.282.112.562.612** = trung vị 6 DN chính |
| Phương án trần | — | `median_main`. Phương án 1 (DN chính nhỏ nhất, SCJ = 1.128.199.798.961) không khả thi vì tổng phần còn lại / 44 = 1.340.339.658.100 lớn hơn trần |

Seed 42, cách chia các khoản theo tỷ lệ doanh thu và cách làm tròn giữ nguyên. Tổng 11 khoản của 44 DN vẫn
khớp `nganh.csv` đến từng đồng. Thông số của lần sinh lưu ở `data/44DN_meta.json`.

## 6 tiêu chí qua cửa: vẫn đạt đủ

| Tiêu chí | Kết quả |
|---|---|
| data.xlsx khớp CSV; tổng 50 hãng = cả ngành | Đạt (sai lệch 0); 44DN khớp nganh.csv từng đồng, không DN nào vượt R_max |
| Tắt nhiễu: thị phần kỳ 1 = 2025 | Đạt (sai số 7·10⁻¹⁶) |
| Tắt nhiễu: tổng lượng bán = 0,95·M mỗi kỳ | Đạt |
| Tắt nhiễu: lợi nhuận kỳ 1 6 DN chính = lợi nhuận 2025 / 4 | Đạt (HT1 105,9; BCC 13,9; BTS 9,0; QNC 22,5; HOM 6,1; SCJ 15,0 tỷ) |
| Cùng seed chạy 2 lần ra `periods.csv` giống hệt | Đạt |
| Không NaN, không số âm ở cầu / lượng bán / tồn kho; không hãng rời thị trường | Đạt |

## So sánh với lần 2 cũ

| Chỉ số | Lần 2 cũ | Bản này |
|---|---|---|
| Doanh thu 44 DN: nhỏ nhất / trung vị / lớn nhất (tỷ VND/năm) | 133,1 / 1.032,6 / 7.364,0 | 329,0 / 1.273,3 / 2.282,1 |
| Thị phần doanh thu 5 DN lớn nhất trong 44 | 31,8% | 19,3% |
| Số DN chạm trần | 1 (S01 = HT1) | 4 |
| Lợi nhuận 44 DN nhỏ, tắt nhiễu (nghìn tỷ/kỳ): kỳ 1 / kỳ 2 / kỳ 20 | 0,892 / 1,501 / 1,483 | 0,892 / 1,501 / 1,483 |
| Lợi nhuận 44 DN nhỏ, có nhiễu (nghìn tỷ/kỳ): kỳ 1 / kỳ 20 / trung bình | 0,736 / 1,016 / 1,383 | 0,684 / 1,181 / 1,385 |
| Cầu không được phục vụ (có nhiễu), cả thị trường / riêng DN nhỏ | 3,40% / 3,15% | 3,55% / 3,35% |
| Số hãng-kỳ DN nhỏ thiếu hàng (có nhiễu, trên 880) | 333 | 332 |
| Giá Nash DN nhỏ, tắt nhiễu | 98,63 – 100,44 | 98,66 – 99,29 |
| Giá Nash DN nhỏ, có nhiễu | 95,76 – 100,66 | 95,82 – 99,52 |

**Giải thích từng khác biệt:**
- **Doanh thu nhỏ nhất tăng, lớn nhất giảm, top 5 giảm:** σ nhỏ hơn (0,66 so với 1,0) và trần thấp hơn nhiều
  (trung vị 6 DN chính so với HT1), nên quy mô 44 DN dồn sát nhau hơn. Không còn DN nhỏ nào to bằng HT1.
- **4 DN chạm trần thay vì 1:** trần thấp hơn, nên nhiều DN lognormal vượt trần và bị cắt về đúng R_max.
- **Lợi nhuận DN nhỏ tắt nhiễu không đổi:** 44 DN có cùng chi phí trên mỗi giỏ, chỉ khác quy mô, nên tổng
  lợi nhuận cả nhóm không phụ thuộc cách chia quy mô.
- **Lợi nhuận DN nhỏ có nhiễu đổi từng kỳ nhưng trung bình gần như giữ nguyên (1,383 → 1,385):** nhiễu cầu
  rút theo từng hãng, nên đổi quy mô làm phân bổ nhiễu theo kỳ khác đi. Tính trung bình cả 20 kỳ thì vẫn như cũ.
- **Cầu không được phục vụ tăng nhẹ (3,40% → 3,55%):** cùng lý do phân bổ nhiễu. Số hãng-kỳ thiếu hàng gần như
  không đổi (333 → 332), nên đây không phải thay đổi về hành vi.
- **Giá Nash cao nhất của DN nhỏ giảm (100,44 → 99,29):** giá Nash tăng theo thị phần của hãng. DN nhỏ lớn
  nhất giờ chỉ bằng trung vị 6 DN chính, không còn bằng HT1, nên mốc Nash cao nhất thấp hơn.
- **6 DN chính, μ, P̄, Q:** không đổi. Các con số này không phụ thuộc cách chia quy mô bên trong nhóm 44 DN.

## Còn mở (giữ từ lần 2 cũ)

- **DN nhỏ thiếu hàng khi có nhiễu** (khoảng 3,5% cầu bị hụt), vì φ = 0,05 nhỏ hơn mức nhiễu cầu ±10%.
- **44 DN nhỏ chỉ khác nhau về quy mô** (cùng c = 77,85, MC = 82,40).
- **Câu CT19 trong sheet** ghi "trần = DN chính nhỏ nhất", nhưng lần sinh này thực tế dùng trần trung vị, vì
  phương án DN chính nhỏ nhất không khả thi. Phương án đã dùng ghi trong `data/44DN_meta.json`.
