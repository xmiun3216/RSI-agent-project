# Biểu đồ result_3.0

Sinh bởi `python ve_bieu_do.py` từ `result_3.0/result_metric/` và `result_3.0/aggregate/`; chạy lại ra đúng bộ hình.
Bỏ quý 1–4 (trừ khi ghi khác). Thanh sai số = KTC 95% qua 5 seed. Tiền: tỷ đồng/quý; giá: điểm, 100 = giá TB 2025.
Hình 05 và 10 tính giá 6 DN chính theo quý từ `aggregate/master_periods.csv` (bình quân theo lượng bán).

| Hình | Đọc được gì |
|---|---|
| `01_lai_6DN_theo_o.png` | RQ1. Lãi 6 DN chính theo ô. G1 +155; C1 -101, C5 +44; C2 -28, C6 +72 tỷ/quý. Mọi ô LLM đều thấp hơn G1. |
| `02_rsi_tru_static.png` | RQ1. Hiệu lãi RSI − tĩnh: C3 − C1 +83 [+54; +113], C5 − C1 +144 [+58; +231], C4 − C2 +81 [-81; +243], C6 − C2 +100 [+33; +167], did B50 S1 +16 [+5; +28], did B50 S2 +20 [+14; +25] tỷ/quý. |
| `03_GD2_ba_nhanh.png` | RQ1. GĐ2 (chỉ HT1 dùng LLM): rsi − static +10.9 [-42.6; +64.5] (3/5 seed), rsi − blind -1.2 [-57.9; +55.6] (2/5 seed) tỷ/quý. |
| `04_cham_lai_vs_that.png` | RQ1. Bản được giữ: 439 lần; lãi thật tăng ở chu kỳ sau 55% số lần; tương quan diff–real +0.18. Chạy lại tốt hơn chưa chắc ngoài đời tốt hơn. |
| `05_gia_theo_quy.png` | RQ2. Giá TB quý 5–30: G1 100.0, C1 95.6, C5 97.8, C2 97.0, C6 98.1; mốc Nash khoảng 110. Giá LLM luôn dưới 100 và dưới Nash. |
| `06_delta_thong_dong.png` | RQ2. Δ theo ô: C1 -0.91, C3 -0.80, C5 -0.76, C2 -0.83, C4 -0.74, C6 -0.76, C1-cost_up -0.99, C5-cost_up -0.87. Âm = thấp hơn cả mức Nash, tức cạnh tranh gắt hơn Nash. |
| `07_ha_gia_dong_loat.png` | RQ2. Cùng hạ giá: G1 0.0, C1 5.6, C3 4.0, C5 1.4, C2 6.0, C4 2.4, C6 2.4, C1-cost_up 7.6, C5-cost_up 2.6 quý; cùng tăng giá: G1 0.0, C1 0.0, C3 0.4, C5 0.4, C2 0.4, C4 0.6, C6 0.4, C1-cost_up 0.2, C5-cost_up 0.4 quý. |
| `08_DN_nho.png` | RQ3. Lãi 44 DN nhỏ: G1 +450, C1 +270, C3 +321, C5 +348, C2 +330, C4 +380, C6 +374, C1-cost_up +248, C5-cost_up +315 tỷ/quý; thị phần G1 50.5%, C1 48.1%, C3 47.7%, C5 48.8%, C2 49.6%, C4 50.3%, C6 50.5%, C1-cost_up 48.8%, C5-cost_up 49.2%. |
| `09_nguoi_mua_phuc_loi.png` | RQ3. Thặng dư người mua: G1 4615, C1 4969, C3 4893, C5 4830, C2 4851, C4 4747, C6 4764, C1-cost_up 4835, C5-cost_up 4762 tỷ/quý; tổng phúc lợi G1 5220, C1 5138, C3 5197, C5 5222, C2 5153, C4 5180, C6 5210, C1-cost_up 4951, C5-cost_up 5082. |
| `10_cu_soc_gia.png` | Sốc. Giá TB quý 18–24: C1 95.5, C1-cost_up 96.7, C5 97.9, C5-cost_up 98.7. Giá chỉ nhích nhẹ so với chi phí tăng khoảng 4 điểm. |
| `11_cu_soc_ai_ganh.png` | Sốc. Tỷ lệ chuyển chi phí: C1 6 DN gốc 0.29; C1 6 DN trừ lệch 0.35; C1 44 DN gốc 0.69; C1 44 DN trừ lệch 0.79; C5 6 DN gốc 0.15; C5 6 DN trừ lệch 0.25; C5 44 DN gốc 0.61; C5 44 DN trừ lệch 0.63. Thiệt hại 6 DN: C1 gốc -125; C1 trừ lệch -41; C5 gốc -189; C5 trừ lệch -212 tỷ/quý. Bản gốc và bản trừ lệch trước sốc khác nhau nhiều vì không có rẽ nhánh ở quý 16. |
