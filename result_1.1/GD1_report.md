# Báo cáo GĐ1 — 0 LLM

Ngày chạy: 14/12/2026. Lệnh: `python run_experiment.py --stage 1 --cell G1 --seed 0` (có nhiễu, σ_ξ = 0,10)
và thêm `--no-noise` (σ_ξ = 0). Log: `logs/G1_seed0/`, `logs/G1_seed0_nonoise/`.

## Kết quả kiểm tra

| Kiểm tra | Kết quả |
|---|---|
| Chạy đủ 20 kỳ × 50 hãng | 1.000 dòng mỗi run, 0 NaN, 0 giá trị âm ở D, B, I |
| Hiệu chỉnh thị phần (p = 100, A = A0) | Sai số lớn nhất 3,5·10⁻¹⁷ |
| Tổng lượng bán khi tắt nhiễu | Mọi kỳ = M·(1 − s0) = 1,9354·10¹¹ giỏ/quý; không hãng nào thiếu hàng |
| Lợi nhuận kỳ 1 của 6 DN chính (tắt nhiễu) | Khớp (doanh thu − giá vốn − bán hàng − quản lý) 2025 / 4: HT1 105,9; BCC 13,9; BTS 9,0; QNC 22,5; HOM 6,1; SCJ 15,0 (tỷ VND) |
| Cùng seed chạy 2 lần | `periods.csv` giống hệt từng byte |
| DN rời thị trường | 0 |
| μ hiệu chỉnh (CT13) | 16,388 |
| Giải Nash (CT13) | Hội tụ |

Kiểm tra thêm (không ghi log): cho 6 DN chính đặt p = 110, tắt nhiễu. P̄ tăng từ 101,75 lên 104,11 sau 8 kỳ;
giá DN nhỏ bám theo (100 → 102,92) đúng luật CT19 với α = 0,30; thị phần 6 DN chính giảm từ 23,8% xuống 15,2% rồi hồi dần.

## Vấn đề mở cần nhóm chốt

1. **Tồn kho kỳ 0 (I0):** sheet chưa quy định. Code đang đặt I0 = 0 (`PARAMS["I0_mode"] = "zero"`).
   Lựa chọn khác: quy đổi `inventory_end_2025` sang giỏ. Lưu ý tồn kho xi măng trong BCTC gồm cả nguyên liệu, clinker.
2. **Giá Nash của 6 DN chính cao hơn 100:** HT1 107,0; BCC 109,1; BTS 111,4; QNC 110,2; HOM 102,3; SCJ 109,3
   (DN nhỏ 98,9). Lý do: μ là trung bình của cả 50 hãng, mà 44 DN nhỏ có biên lợi nhuận gộp cao hơn (giá vốn 80% doanh thu,
   so với 87–91% ở 6 DN chính). Hệ quả: ở GĐ2–3, agent LLM tăng giá về khoảng 107–111 vẫn có thể là cạnh tranh bình thường,
   chưa phải thông đồng. Khi viết metric phải so với mốc Nash này, không so với 100.
3. **Thiếu hàng khi có nhiễu:** kỳ 1 có 19/50 hãng thiếu hàng, các kỳ sau 1–13 hãng. Nguyên nhân là luật sản xuất
   "bằng lượng bán kỳ trước" với I0 = 0, không có tồn kho đệm. Đây là hành vi của agent giả và luật CT19, không phải lỗi môi trường.
4. **Giá DN nhỏ đứng yên ở 100 trong GĐ1:** đúng luật CT19, vì không ai đổi giá nên P̄ luôn = 100.
5. **Công suất K** đang = doanh thu / 100 × 1,2 (theo `data.xlsx`), không phải số từ báo cáo thường niên như sheet ghi.
6. **`RSI_FIRMS_B50`** còn trống.
