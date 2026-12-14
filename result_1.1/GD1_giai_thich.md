# GĐ1 đã làm gì — giải thích không cần đọc code

File này mô tả lần chạy 1 của GĐ1 (14/12/2026). Lần chạy 2 sửa một số luật và dữ liệu, xem `../result_1.2/GD1_result.md`.

## 1. GĐ1 để làm gì

Mục tiêu cả dự án là cho 6 agent LLM điều hành 6 công ty xi măng trong một thị trường giả lập, rồi xem chúng
cạnh tranh hay thông đồng. Trước khi đưa LLM vào, phải chắc chắn **thị trường giả lập chạy đúng**. Nếu môi trường
sai thì mọi kết luận về agent đều sai.

Vì vậy GĐ1 chạy thị trường **không có LLM nào** ("0 LLM"). Không hãng nào đổi chiến lược, nên kết quả đúng phải là:
thị trường lặp lại đúng năm 2025 theo báo cáo tài chính. Đây là "nhóm đối chứng" để GĐ2–3 so sánh.

## 2. Thị trường giả lập gồm những gì

- **50 hãng** bán cùng một loại hàng (xi măng / vật liệu xây dựng):
  - 6 DN chính có thật: HT1, BCC, BTS, QNC, HOM, SCJ. Số liệu lấy từ BCTC 2025.
  - 44 DN nhỏ đại diện cho phần còn lại của ngành (73 mã niêm yết trừ 6 DN chính). Ở lần 1, phần còn lại
    được chia đều nên 44 DN giống hệt nhau.
- **Đơn vị hàng:** "giỏ chuẩn", 1 giỏ = 100 đồng doanh thu theo giá 2025. Giá 100 nghĩa là giá bằng năm 2025.
- **Thời gian:** 1 kỳ = 1 quý; mỗi lần chạy 20 kỳ = 5 năm.
- **Mỗi kỳ, mỗi hãng chọn 3 thứ:** giá bán, sản lượng sản xuất, tiền chi marketing.
- **Người mua** chọn hãng theo giá (rẻ hơn thì hấp dẫn hơn), độ nổi tiếng nền của hãng, và marketing tích lũy.
  5% người mua chọn không mua.

## 3. Trước khi chạy: hiệu chỉnh từ số liệu 2025

Code đọc `data.xlsx` (BCTC 2025) rồi tính các tham số sao cho, nếu mọi hãng giữ hành động năm 2025, mô hình ra đúng
thị phần, lượng bán và lợi nhuận 2025:
- **Đổi năm sang quý:** doanh thu, chi phí, lãi vay chia 4.
- **Công suất K:** doanh thu / 100 × 1,2. Không có số liệu công suất thật, nên coi mọi hãng chạy 83% công suất.
- **Chi phí sản xuất mỗi giỏ (c):** chỉnh để chi phí trung bình ở sản lượng 2025 đúng bằng giá vốn trên BCTC.
- **Độ nổi tiếng nền của mỗi hãng (a):** chỉnh để ở giá 100, thị phần mô hình đúng bằng thị phần 2025.
- **Độ nhạy giá của người mua (μ):** tính từ chênh lệch giữa giá và chi phí biên.
- **Marketing ban đầu:** 12,2% chi phí bán hàng; phần còn lại của chi phí bán hàng và quản lý là chi phí cố định.
- **Quy mô thị trường M:** tổng lượng bán 2025 / 0,95.
- **Giá Nash tham chiếu:** mức giá mà mỗi hãng tối đa hóa lợi nhuận nếu ai cũng cạnh tranh. Dùng làm mốc đo
  thông đồng ở GĐ3. Kết quả: 102–111 cho 6 DN chính.

Kết quả hiệu chỉnh lưu ở `calibrated.json` và `firms_2025_quarter.csv`.

## 4. Một kỳ thị trường tính những gì

Mỗi kỳ code làm đúng 8 bước theo thứ tự của CT24 trong sheet công thức:

1. **Hãng ra quyết định** (giá, sản lượng, marketing), bị chặn trong biên: giá 70–150, sản lượng ≤ công suất,
   marketing ≤ 3% doanh thu kỳ trước.
2. **Marketing tích lũy** = chi kỳ này + 80% phần tích lũy kỳ trước.
3. **Thị phần và cầu** của từng hãng: dựa vào giá, độ nổi tiếng và marketing. Cầu được nhân một nhiễu ngẫu
   nhiên khoảng ±10%.
4. **Hàng có để bán** = sản xuất kỳ này + 97% tồn kho kỳ trước (3% hao hụt). Hãng nào thiếu hàng thì một nửa số
   khách không mua được chuyển sang hãng còn hàng.
5. **Tồn kho cuối kỳ** = hàng có − lượng bán.
6. **Chi phí và lợi nhuận** = doanh thu − (chi phí sản xuất + chi phí cố định + marketing + phí giữ kho).
7. **Vốn chủ** += lợi nhuận − lãi vay − thuế 20%. Vốn chủ âm 4 kỳ liên tiếp thì hãng rời thị trường.
8. **Chỉ số giá chung P̄** (giá trung bình theo lượng bán) và tổng lượng bán. Đây là thông tin hãng thấy ở kỳ sau.

Kết quả mỗi kỳ của từng hãng ghi thành 1 dòng trong `logs/.../periods.csv`.

## 5. Ở GĐ1 các hãng quyết định thế nào

- **6 DN chính (bản giả, chỗ này GĐ2 sẽ thay bằng LLM):** luôn giữ giá 100, marketing như 2025, sản xuất bằng
  lượng bán kỳ trước.
- **44 DN nhỏ (luật CT19):**
  - giá dịch 30% về phía giá chung, nhưng không thấp hơn chi phí biên;
  - sản xuất = lượng bán kỳ trước × 1,05;
  - marketing = tỷ lệ cố định × doanh thu kỳ trước.

Ai cũng bắt đầu ở giá 100 và giá chung cũng là 100, nên **giá đứng yên ở 100 suốt 20 kỳ**. Đây là điều mong đợi.

## 6. Hai lần chạy

| Run | Khác nhau | Dùng để |
|---|---|---|
| `G1_seed0_nonoise` | Tắt nhiễu cầu | So từng con số với năm 2025 |
| `G1_seed0` | Có nhiễu cầu ±10%, seed 0 | Xem môi trường có chịu được biến động không: không vỡ, không ra số vô lý |

"Seed" là con số cố định cho phần ngẫu nhiên. Cùng seed thì chạy lại bao nhiêu lần cũng ra đúng một kết quả.

## 7. Đã kiểm tra môi trường bằng những phép thử nào

| Phép thử | Cách làm | Kết quả lần 1 |
|---|---|---|
| Dữ liệu nhập đúng | So từng ô của `data.xlsx` với 2 file CSV | Khớp hoàn toàn |
| Không mất / thừa tiền khi chia cho 50 hãng | Cộng 50 hãng, so với số cả ngành (doanh thu, giá vốn, chi phí, lãi vay, vốn chủ, công suất) | Sai lệch ≈ 0 |
| Hiệu chỉnh đúng | Ở giá 100, thị phần mô hình so với thị phần 2025 | Sai số 10⁻¹⁷ |
| Tái tạo 2025 | Run tắt nhiễu: thị phần kỳ 1 so với 2025 | Sai số 4·10⁻¹⁶ |
| Tổng thị trường đúng | Run tắt nhiễu: tổng lượng bán so với 0,95·M mỗi kỳ | Đúng 0,95 cả 20 kỳ |
| Lợi nhuận đúng | Run tắt nhiễu: lợi nhuận kỳ 1 của 6 DN chính so với lợi nhuận kế toán 2025 / 4 | Khớp: HT1 105,9; BCC 13,9; BTS 9,0; QNC 22,5; HOM 6,1; SCJ 15,0 tỷ |
| Lặp lại được | Chạy 2 lần cùng seed, so file | Giống hệt từng byte |
| Không số vô lý | Đếm ô trống (NaN), cầu / lượng bán / tồn kho âm, hãng phá sản | 0 / 0 / 0 |
| Từng file code | Mỗi file có phần tự kiểm tra riêng, in PASS khi đúng (ví dụ market.py: giữ hành động 2025 thì lượng bán = sản lượng 2025, không bán quá hàng có, tồn kho không âm; S2 không lộ giá đối thủ) | Cả 6 file PASS |
| Hai scenario S1 / S2 | Chạy thêm S2, so với S1 | Giống hệt (đúng vì ở GĐ1 chưa ai dùng thông tin đối thủ); S2 không lộ giá và marketing đối thủ |

Script `check_gd1.py` ở gốc nhánh làm lại phần lớn các phép thử trên (bản hiện tại kiểm tra theo dữ liệu
lần 2; muốn kiểm tra đúng lần 1 thì dùng code ở commit `cc39b4f` của nhánh `publish`).

## 8. Đọc kết quả thế nào

Mở `logs/G1_seed0/periods.csv` (Excel đọc được). Mỗi dòng là 1 hãng trong 1 kỳ, 50 × 20 = 1000 dòng. Cột chính:
- `price`, `quantity`, `marketing`: quyết định của hãng.
- `D`: cầu.
- `B`: lượng bán thật. D > B tức là thiếu hàng.
- `I`: tồn kho cuối kỳ.
- `profit`, `equity`: lợi nhuận, vốn chủ.
- `P_bar`: giá chung.
- `Q`: tổng lượng bán.
- `CS`: lợi ích của người mua.

`master_periods.csv` gộp cả 2 run, lọc bằng cột `noise`.

**Kết quả chính của lần 1:**
- Giá đứng ở 100. Lượng bán và lợi nhuận chỉ dao động theo nhiễu. Không hãng nào phá sản.
- Run tắt nhiễu khớp năm 2025 ở mọi phép thử. **Môi trường đạt, đi tiếp được GĐ2.**
- **Điểm cần sửa (đã sửa ở lần 2):** DN nhỏ sản xuất dư 5% mỗi kỳ mà không trừ tồn kho, nên tồn kho cứ tăng (kỳ 20
  bằng 0,76 lần lượng bán) và lợi nhuận DN nhỏ chỉ bằng khoảng 59% số liệu 2025.
- **Còn lại:** 15 điểm nhóm cần chốt, liệt kê trong `GD1_result.md`.
