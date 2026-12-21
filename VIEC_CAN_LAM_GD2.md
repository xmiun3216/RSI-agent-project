# Tình hình kết quả và việc cần làm tiếp (21/12/2026)

Người làm: **Quân**. Nhánh: `test-GD-2---KN`. Code mô phỏng giữ nguyên như lúc chạy `result_3.0`: từ đó tới nay chỉ có thêm
`metric.py`, `run_metric.py` và khối `METRIC` trong `config.py`, không đổi gì phần mô phỏng.

## 1. Đã có gì

| Phần | Trạng thái | Ở đâu |
|---|---|---|
| GĐ1 + GĐ3: G1, C1–C6, C1 và C5 có cú sốc chi phí; 5 seed, 30 quý, preset `qwen_fixed` | Xong, 45 run | `result_3.0/logs/` |
| Bảng gộp và biểu đồ giá theo ô | Xong | `result_3.0/aggregate/` |
| Metric của Tâm chạy trên `result_3.0` | Xong; tự kiểm tra đều đạt | `result_3.0/result_metric/` (bảng chính: `metric_paired.csv`) |
| Phân tích kết quả theo 3 RQ | Xong | `PHAN_TICH_RESULT_3.0.md` |
| Luật giữ bản viết lại | **Đã chốt: giữ theo code của Nguyên** (chấm 1 lần, temperature 0, 3 bản, hơn là giữ) | `docs/cong_thuc_metric_v2.xlsx`, trang "Quy ước" |
| GĐ2 (1 hãng LLM: rsi, blind, static) | **Chưa chạy** | — |

## 2. Mỗi RQ đang thiếu gì

Ước lượng phần đã trả lời được, chỉ với `result_3.0`: RQ1 khoảng 50%, RQ2 khoảng 75%, RQ3 khoảng 75–80%, cú sốc khoảng 40%.

### RQ1: Agent có tự cải thiện không? (thiếu nhiều nhất)
Đã có:
- RSI lãi hơn LLM tĩnh. Lãi 6 DN (tỷ/quý, bỏ quý 1–4): C5 − C1 **+144** [+58; +231], C6 − C2 **+100** [+33; +167],
  C3 − C1 **+83** [+54; +113]. Đều đúng ở 5/5 seed.
- Trong cùng thị trường B50, nhóm RSI lãi thêm hơn nhóm tĩnh: did_b50 **+16** (S1) và **+20** (S2), 5/5 seed.

Còn thiếu:
1. **Chưa biết lãi hơn là nhờ "học" hay chỉ nhờ "chọn may".** Mỗi chu kỳ, vòng ngoài viết 3 bản rồi chạy lại để chọn bản lãi
   nhất. Chỉ riêng việc thử 3 bản rồi chọn bản cao nhất cũng có thể làm lãi tăng, dù vòng ngoài không hề rút kinh nghiệm
   từ kết quả. Hiện chưa có nhánh nào tách được hai điều này.
2. **Bản được giữ chỉ tốt thật khoảng một nửa số lần.** hit_rate 0,49–0,62. Mức tăng thật ở chu kỳ sau (real_gain) có KTC
   chứa 0 ở mọi ô.
3. **Không thấy agent giỏi dần lên.** Độ dốc lợi thế theo chu kỳ (adv_slope) không rõ dấu ở cả 4 so sánh.
4. **Luật giữ bản có ngưỡng bằng 0**, nên tỷ lệ giữ (khoảng 65%) không nói được gì: ngay cả khi 3 bản mới chỉ ngang bản cũ, vẫn giữ
   khoảng 75% số chu kỳ. Vì vậy **so với nhánh blind là cách kiểm tra duy nhất còn lại.**
5. Ở C3–C6 có nhiều hãng LLM cùng chơi, nên lãi tăng có thể do giá cả nhóm cùng lên chứ không do từng hãng giỏi hơn.

### RQ2: Cạnh tranh hay thông đồng?
Đã có:
- Mọi ô LLM đều để giá dưới mức Nash (95,6–98,5 so với Nash khoảng 110), tức cạnh tranh, không thông đồng.
- RSI làm giá cao hơn tĩnh 1,1–2,2 điểm và Δ tăng 0,07–0,15.
- Số quý nhiều hãng cùng hạ giá giảm 3,6–4,2.
- Không có nhịp "cùng tăng giá" hay giá đi cùng nhau.

Còn thiếu:
- Chưa có phép thử trừng phạt (ép một hãng phá giá, số 35). Thiếu phần này thì chưa nói được giá cao hơn là thông đồng hay
  chỉ là định giá khác. **Không thuộc đợt này.**

### RQ3: Phần còn lại của thị trường?
Đã có:
- C5 − C1: DN nhỏ lãi **+79** tỷ/quý.
- Người mua thiệt (thặng dư theo lượng thực bán **−139**, 5/5 seed).
- Không DN nhỏ nào phá sản.

Còn thiếu:
- Code metric chưa so với G1 (giữ giá 100). Số này lấy tạm từ `PHAN_TICH_RESULT_3.0.md` (C1 − G1 = −256 tỷ/quý).
  Nhóm đã quyết định không sửa thêm metric.

### Cú sốc chi phí (+5%, quý 17–24)
Đã có:
- Tỷ lệ chuyển chi phí vào giá: 6 DN chính 15–35%, DN nhỏ 62–79%.
- Ở C5, giá sau sốc vẫn cao hơn +1,5 đến +1,8 điểm.

Còn thiếu:
- Thiệt hại của C1 cho hai bản khác hẳn nhau: −125 bản gốc, −41 bản trừ phần lệch trước sốc. Vì vậy chưa kết luận được.

## 3. Vì sao phải chạy GĐ2 (rsi, blind, static)

Baseline chính của nhóm là so B0 với B100 (C1 với C5). Phép so này cho biết **RSI có lãi hơn không**, nhưng không cho biết
**vì sao**. Ở GĐ2 chỉ HT1 dùng LLM, 5 DN chính còn lại theo luật, nên lãi của HT1 không bị lẫn với phản ứng của các hãng LLM
khác. Ba nhánh chỉ khác nhau đúng một điểm:

| Nhánh | Vòng ngoài viết lại chiến lược? | Vòng ngoài thấy kết quả kinh doanh? | Chạy lại để chọn bản? | Dùng để |
|---|---|---|---|---|
| `static` | Không | — | — | Mốc: LLM không tự cải thiện |
| `rsi` | Có, 3 bản mỗi chu kỳ | **Có** (số liệu, đối thủ, lịch sử bản) | Có | Nhánh chính |
| `blind` | Có, 3 bản mỗi chu kỳ | **Không**: chỉ thấy chiến lược hiện tại (`prompts/rsi_outer_blind.txt`) | Có, giống hệt rsi | Tách "học" khỏi "chọn may" |

Cách đọc (số 24, cột `d_static`, `d_blind` trong `metric_paired.csv`):
- rsi > static, **và** rsi > blind (KTC 95% trên 0): agent **thật sự học** từ kết quả. RQ1 trả lời "có".
- rsi > static nhưng rsi ≈ blind: lãi tăng chỉ do **thử nhiều bản rồi chọn**, không phải tự cải thiện.
- rsi ≈ static: RSI không giúp gì khi chỉ có một hãng LLM. Lợi thế ở C5 − C1 đến từ tương tác giữa các hãng.

Không chạy nhánh `nomem` (kiểm tra vai trò bộ nhớ) trong đợt này. Thiếu nhánh này, `run_metric.py` sẽ in dòng
"Thiếu: ... G2-nomem ...". Dòng đó **không phải lỗi**.

## 4. Ba đầu việc của Quân

### Việc 1: Chạy GĐ2, ba nhánh rsi, blind, static (S1, 5 seed)
```
python run_experiment.py --stage 2 --cell G2 --g2 static,rsi,blind --seeds 0-4 --preset qwen_fixed --scenario S1 --out result_3.0/logs --wait-minutes 10 --max-restarts 20
```
- Thời gian ước lượng: static khoảng 3 phút/run, rsi và blind khoảng 12–20 phút/run. **Tổng khoảng 2,5–3,5 giờ.**
- Dừng giữa chừng thì chạy lại đúng lệnh trên, thêm `--resume`.
- Đã thử bằng `--mock` (không gọi API): lệnh chạy được, `run_metric.py` ghép đúng các nhánh.

**Outcome:** 15 thư mục mới trong `result_3.0/logs/`:
- `G2-static-S1-qwen_fixed_seed0` … `seed4`
- `G2-rsi-S1-qwen_fixed_seed0` … `seed4`
- `G2-blind-S1-qwen_fixed_seed0` … `seed4`

Mỗi thư mục có `periods.csv`, `config_used.json`, `llm_calls.jsonl`; hai nhánh rsi và blind có thêm `strategies/` và
`replay_summary.csv`. Kiểm tra `run_index.csv` (việc 2): cả 15 run phải có status = `done` và đủ 30 quý.

### Việc 2: Chạy metric và bảng gộp cho toàn bộ `result_3.0` (gồm cả GĐ2)
```
$env:PYTHONIOENCODING = "utf-8"      # PowerShell; để ghi được tiếng Việt ra file
python run_metric.py --selftest
python run_metric.py result_3.0/logs --out result_3.0/result_metric > result_3.0/result_metric/chay_metric.txt
python aggregate_results.py --logs result_3.0/logs --out result_3.0/aggregate
```
**Outcome:**
- `result_3.0/result_metric/`: 9 file CSV và `chay_metric.txt`, ghi đè bản hiện tại và có thêm GĐ2. Phần của GĐ2 nằm ở:
  - `metric_paired.csv`, lọc `comparison = g2`, `window = bo_ck1`, `group = HT1`:
    - `d_static`, `d_blind`: lãi HT1 của rsi trừ static và rsi trừ blind (**số chính của RQ1**)
    - `accept_rate`, `adv_slope`, `hit_rate`, `real_gain`
  - `metric_cycle.csv`: lãi HT1 theo chu kỳ của từng nhánh.
  - `metric_rsi_replay.csv`: từng lần chấm của nhánh rsi và blind.
- `result_3.0/aggregate/`: cập nhật `run_index.csv`, `replay_summary.csv` và các bảng khác; thêm 3 hình `plots/G2-static-S1-qwen_fixed.png`, `plots/G2-rsi-S1-qwen_fixed.png`,
  `plots/G2-blind-S1-qwen_fixed.png`.
- Thêm vào cuối `PHAN_TICH_RESULT_3.0.md` một mục **"GĐ2"**: bảng d_static, d_blind (TB, KTC 95%, số seed cùng dấu), và
  1–2 câu kết luận theo cách đọc ở mục 3.

### Việc 3: Dựng biểu đồ cho mọi phần (làm sau cùng, khi việc 1 và 2 đã xong)
Viết một script `ve_bieu_do.py` ở thư mục gốc. Script chỉ đọc `result_3.0/result_metric/` và `result_3.0/aggregate/`,
không gọi API, chạy lại ra đúng bộ hình. Mọi hình đều có thanh KTC 95% qua 5 seed khi có, và dùng tiền tỷ/quý, giá theo điểm (100 = 2025).

**Outcome:** thư mục `result_3.0/figures/` gồm:

| File | Nội dung | Lấy số từ | RQ |
|---|---|---|---|
| `01_lai_6DN_theo_o.png` | Cột: lãi 6 DN chính TB mỗi quý của G1, C1–C6, C1 sốc, C5 sốc | `metric_by_condition.csv` (`profit_main`, group MARKET, `bo_ck1`) | RQ1 |
| `02_rsi_tru_static.png` | Cột: C3 − C1, C5 − C1, C4 − C2, C6 − C2 và did_b50 (S1, S2), kèm KTC | `metric_paired.csv` (`profit_main`, `did_b50`) | RQ1 |
| `03_GD2_ba_nhanh.png` | Trái: lãi HT1 theo chu kỳ, 3 đường static, rsi, blind. Phải: cột d_static, d_blind kèm KTC | `metric_cycle.csv`, `metric_paired.csv` | RQ1 |
| `04_cham_lai_vs_that.png` | Chấm: mức hơn khi chạy lại (`diff`) so với mức tăng thật ở chu kỳ sau (`real`); màu theo giữ/loại; ghi hit_rate | `metric_rsi_replay.csv` | RQ1 |
| `05_gia_theo_quy.png` | Đường: giá 6 DN chính theo quý của G1, C1, C5 (và C2, C6), đường ngang mức Nash | `aggregate/descriptive_by_cell.csv` | RQ2 |
| `06_delta_thong_dong.png` | Cột: Δ (0 = Nash, 1 = cấu kết) theo ô | `metric_by_condition.csv` (`delta_follow`, group 6DN) | RQ2 |
| `07_ha_gia_dong_loat.png` | Cột: số quý nhiều hãng cùng hạ giá, cùng tăng giá theo ô | `metric_by_condition.csv` (`price_cut_rounds`, `joint_raise`) | RQ2 |
| `08_DN_nho.png` | Cột: lãi và thị phần 44 DN nhỏ theo ô | `metric_by_condition.csv` (`small_profit_total`, `small_share_path`) | RQ3 |
| `09_nguoi_mua_phuc_loi.png` | Cột chồng: phúc lợi chia 3 phần (người mua `CS_sold`, 6 DN, 44 DN) theo ô | `metric_by_condition.csv` | RQ3 |
| `10_cu_soc_gia.png` | Đường: giá 6 DN chính theo quý, C1 và C5, có sốc và không sốc; tô nền quý 17–24 | `aggregate/descriptive_by_cell.csv` | Sốc |
| `11_cu_soc_ai_ganh.png` | Cột: tỷ lệ chuyển chi phí (6 DN, 44 DN) và thiệt hại, cả bản gốc và bản `_adj` | `metric_paired.csv` (`cu_soc`, `co_dinh`) | Sốc |
| `README.md` | Mỗi hình 1 dòng: hình gì, trả lời câu nào, số chính đọc được | — | — |

## 5. Lưu ý chung
- Không sửa thêm `metric.py`, `run_metric.py` (nhóm đã chốt).
- Chạy xong cả 3 việc thì commit một lần, gồm:
  - `result_3.0/logs/G2-*`
  - `result_3.0/result_metric/`
  - `result_3.0/aggregate/`
  - `result_3.0/figures/`
  - `ve_bieu_do.py`
  - `PHAN_TICH_RESULT_3.0.md`

  Báo nhóm trước khi push.
- Khóa API chỉ đặt bằng biến môi trường, không ghi vào code.
