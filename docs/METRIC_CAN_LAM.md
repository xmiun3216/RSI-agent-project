# Metric: việc Tâm cần làm và những điểm chờ kết quả chạy

Cập nhật 20/12/2026 · nhánh `test-GD-2---KN` · phụ trách: Tâm · file chính: `metric_thu.py`, `run_metric.py`

- **Phần A:** việc cần code, làm được ngay, không cần chờ run Qwen thật.
- **Phần B:** những điểm nhóm để lại, quyết định sau khi có kết quả chạy.

Nguồn: `PROBLEMS_ALL_QWEN.md`, `REPLY_REVIEW_ALL_QWEN`, và hai ghi chú rà metric ngày 18/12 (chạy thử trên 18 run `result_2.0`).
Các số đo nêu ở cột "Vì sao" là từ ghi chú 18/12. Công thức mới dưới đây đều là **đề xuất**, phải đưa vào sheet và nhóm đồng ý trước.

---

## 1. Code mới đã có sẵn gì

| Đã có | Ở đâu | Tâm cần biết |
|---|---|---|
| Cột `cost_mult` | `periods.csv` | Bằng 1 khi không có cú sốc; log cũ không có cột này, `run_metric.load_run` tự coi là 1 |
| MC và `p_nash` tính cả cú sốc | `metric_thu.evaluate_run`, `market.py` | Không cần sửa thêm |
| Δ theo lợi nhuận (CT50), 2 biến thể | `benchmarks.py`, cột `delta_profit_fixed`, `delta_profit_follow`; `delta_summary.csv` | Không viết lại. Δ hiện tính **cả 30 quý**, chưa bỏ chu kỳ 1 |
| Hiệu chỉnh đúng thị phần 44 DN nhỏ của từng run | `run_metric.env_of` | Đọc `small_share` trong `config_used.json`; báo lỗi nếu so run 50% với baseline 76% |
| Kết quả chấm bằng chạy lại | `rsi_log.jsonl`, `results/replay_summary.csv` | Dùng cho RQ1 |
| TB, SE, KTC 95% qua seed của các cột log | `results/cell_summary.csv` | Chỉ theo từng ô, **chưa** ghép cặp với baseline |

**Grade đã đổi nghĩa.** Với preset `qwen_fixed`, grade là lợi nhuận của chính hãng khi chạy lại không nhiễu (CT46), không còn trừ lợi
nhuận DN nhỏ. Vì vậy hai việc trong ghi chú cũ **không cần làm nữa** cho run mới: `grade_scaled` và `reward_hack_pairs`.

---

## 2. Phần A: việc cần code

### A1. Phải xong trước khi dùng bất kỳ số nào

| # | Việc | Vì sao | Sửa ở đâu |
|---|---|---|---|
| 1 | **Ghép baseline theo ô** (bảng ở mục 3), đúng seed; bỏ tham số `--base` một tên | Hiện chỉ có một baseline cho mọi ô, trong khi S1 phải so với C1, S2 phải so với C2 | `run_metric.main` |
| 2 | **Không có baseline thì trả NaN** cho `collusion_delta_group`, `price_war_*`, `verdict` (C1, C2) | Không có baseline thì 18/18 run bị coi là chiến tranh giá suốt, 96/108 agent bị gắn "LÃI NHỜ HÀNH VI XẤU" | `evaluate_run`, `summarize` |
| 3 | **Bỏ chu kỳ 1** (`burn = 4`) cho giá, Δ, lợi nhuận, phản ứng, xu hướng; báo thêm bản đủ 30 quý | Tồn kho đầu bằng 0 nên chu kỳ 1 lỗ nặng ở mọi ô (mục C trong REPLY) | `evaluate_run(..., burn=4)`; với Δ chỉ cần truyền `outs[4:]` vào `delta_columns` |
| 4 | Đổi `collusion_excess` thành **`price_gap_vs_base`**, tính bằng điểm giá. Thêm `price_main_w` = Σ(p·B)/ΣB của 6 DN chính và `gap_nash` = TB(giá − `p_nash`), bỏ quý có q = 0 | Δ theo giá có mẫu số nhỏ nên phóng đại chênh lệch | `evaluate_run` |
| 5 | **Sửa `marketing_gap`:** mức tối ưu nhân thêm 1/(1 − λ/(1 + r)); báo cả bản cũ và bản mới | Bản hiện tại bỏ qua marketing tích lũy (λ = 0,8) nên kết luận ngược: thực chi 1,16% doanh thu, mức tối ưu tĩnh 0,47%, có tính tích lũy khoảng 2,36% (r = 0) | `marketing_gap` |
| 6 | **Sửa `price_convergence`:** cửa sổ 8 quý cuối, biên ±1% | Cửa sổ mặc định lấy cả run và biên ±5% nên 93% agent luôn "hội tụ" | `price_convergence`, chỗ gọi trong `evaluate_run` |
| 7 | **Bỏ `hack_flag`, `hack_rate` và `verdict`** khỏi bảng dùng cho bài | `hack_flag` so nửa đầu với nửa sau, không phải reward hacking; ngưỡng của `verdict` tự đặt, chưa có nguồn | `evaluate_run`, `summarize` |
| 8 | **Thống kê ghép cặp theo seed:** hiệu số từng seed, trung bình, KTC 95% (t ghép cặp), số seed cùng dấu; thay `sem`, bỏ `welch` | Cùng seed thì cùng chuỗi cú sốc cầu, nên ghép cặp chính xác hơn. Với 5 seed, 5/5 cùng dấu mới chỉ tương đương p ≈ 0,06 (kiểm định dấu hai phía) | `run_metric.main` |

### A2. Nên sửa

| # | Việc | Ghi chú |
|---|---|---|
| 9 | `reward_punishment`: đối thủ là 5 DN chính còn lại (hàm mới `rival_main5`); gộp các seed cùng ô; `disjoint=False`; sai số cụm theo hãng | Hiện đối thủ gồm cả 44 DN nhỏ, vốn bám giá theo luật. Chuỗi ngắn nên hệ số bị lệch (Nickell); chỉ diễn giải ở S1 và ghi là thăm dò |
| 10 | `undercut_rate` → `undercut_count`: giảm ≥ 0,5 điểm **và** giá mới thấp hơn mọi DN chính khác ở quý trước (S1) hoặc thấp hơn chỉ số giá quý trước (S2) | Bản hiện tại chỉ đo "giá dưới trung bình" |
| 11 | `price_war_episodes` → `low_price_spells` (so với baseline); thêm `price_cut_rounds` = số quý có ≥ 3/6 DN chính cùng giảm ≥ 0,5 điểm | Bản hiện tại đo giá thấp kéo dài, không phải hạ giá qua lại |
| 12 | `summarize` tách theo `kind` (`llm_rsi`, `llm_static`) | B50 đang trộn hai loại agent |
| 13 | Thay `pct_gain` bằng hiệu số tuyệt đối (tỷ/quý); dùng `profit_trend` làm chỉ số tăng trưởng chính, CT16 để phụ lục | `pct_gain` ra NaN ở 20/36 trường hợp vì lợi nhuận baseline ≤ 0 |
| 14 | `incumbent_trace` đọc thẳng `best_version`, `best_grade` trong `rsi_log.jsonl` | Đang tính lại theo max, khác luật giữ bản CT47 |
| 15 | `clip_rate`, `invalid_rate` nối với `llm_calls.jsonl` | Có hàm nhưng chưa có dữ liệu truyền vào |
| 16 | Thêm CT25–45 vào `docs/cong_thuc.tsv`; sửa docstring đang ghi nhầm `metrics.py`, `run_metric_thu.py` | Sheet đã để trống số 25–45; CT46–52 đã dùng, không đánh số trùng |

### A3. Metric còn thiếu

| RQ | Metric | Cách tính |
|---|---|---|
| RQ1 | `profit_by_cycle` | Lợi nhuận từng DN theo chu kỳ 4 quý, trừ baseline cùng seed |
| RQ1 | So 4 nhánh GĐ2 | HT1: `rsi` so với `static`, `blind`, `nomem`, cùng seed. Chỉ kết luận "tự cải thiện" khi hơn cả `static` và `blind` |
| RQ1 | Kết quả chạy lại | Từ `replay_summary.csv`: tỷ lệ bản mới được giữ, mức hơn bản cũ (`diff`), ngưỡng; lợi nhuận không nhiễu theo chu kỳ |
| RQ1 | Chạy lại có dự báo đúng không | Với bản được giữ: mức tăng khi chạy lại so với mức tăng lợi nhuận thật ở chu kỳ sau. Thay cho `hack_flag` và `generalization_gap` |
| RQ1 | `did_b50`, và so cùng hãng qua các ô | C3/C4: (nhóm RSI − baseline) − (nhóm tĩnh − baseline); kết hợp run đảo vai `-b50alt` để tách khác biệt giữa các hãng |
| RQ2 | Bảng ghép cặp S2 − S1 | C2 − C1, C4 − C3, C6 − C5 theo từng seed |
| RQ2 | `joint_raise` | Số quý có ≥ 5/6 DN chính cùng tăng giá ≥ 0,5 điểm |
| RQ2 | **Phản ứng khi một hãng bị ép hạ giá (#2b)** | Run `--deviate HÃNG,t`: giá 5 DN chính còn lại ở t+1…t+4 trừ TB 4 quý trước t, rồi trừ cùng số đó ở run không ép cùng seed. Không tính hãng bị ép. Tính riêng 44 DN nhỏ vì chúng phản ứng theo luật. Thông tin ép nằm ở `deviation_applied` trong `config_used.json` |
| RQ3 | `small_share_path`, `small_profit_total` | Thị phần lượng bán và tổng lợi nhuận của 44 DN nhỏ (tránh đặt tên `small_share`, đã là tham số trong config) |
| RQ3 | `welfare` kèm `unmet_demand_share` | CS + lợi nhuận 6 DN + lợi nhuận 44 DN. CS (CT11) tính cả cầu không được phục vụ nên cao hơn thực tế khi thiếu hàng (mục D trong REPLY); thêm một bản chỉ tính lượng thực bán nếu kịp, công thức cần nhóm chốt |

### A4. Metric cho run có cú sốc (`--shock cost_up`: +5%, quý 17–24)

So với **cùng ô, cùng seed, không cú sốc**. Agent và DN nhỏ chỉ biết chi phí mới từ quý 18, nên giá quý 17 chưa phản ánh cú sốc.

| Metric | Cách tính |
|---|---|
| `pass_through` | [TB giá quý 18–24 (có sốc) − TB giá quý 18–24 (không sốc)] / (0,05·c_i). 0 = không chuyển chi phí, 1 = chuyển hết. Báo riêng 6 DN chính và 44 DN nhỏ |
| `shock_profit_loss` | Chênh lợi nhuận quý 17–24 giữa hai run (tỷ/quý) |
| Giá sau cú sốc | Giá quý 26–30 so với run không sốc: giá có ở lại mức cao không |
| `recovery_time`, `recovery_score` (CT18, CT40) | Hàm có sẵn nhưng `run_metric` chưa truyền `shock_t`, và chỉ chạy khi có baseline. **Cần nhóm chốt mốc đếm:** CT18 đặt T_max = 4 trong khi cú sốc kéo dài 8 quý, nên đếm từ quý 17 thì hãng phục hồi ngay khi hết sốc vẫn nhận điểm 0. Đề xuất đếm từ quý 25. `shock_t` bắt đầu từ 0: quý 17 là 16, quý 25 là 24. Hàm cũng lấy mức "trước sốc" từ các quý ngay trước `shock_t`, nên nếu đếm từ quý 25 phải sửa để lấy các quý trước quý 17 |

### A5. Dùng được ngay / tạm hoãn
- **Dùng được:** `rel_gain`, `inventory_turnover`, `service_level`, `survival`, `hhi`, `concentration_ratio`, `lerner`, `risk_adjusted`,
  `price_comovement`, `cs_change` (báo kèm cầu hụt).
- **Tạm hoãn, giữ code:** `private_score`, `grade`, `improved`, `transfer_ratio`, `steps_to_reach`, `ignition_test`. Thiết kế hiện tại không có
  môi trường giữ kín.

---

## 3. Bảng ghép baseline

Tên run = ô + các hậu tố, rồi `_seed{n}`. **Giữ nguyên mọi hậu tố khi tìm baseline, trừ `-b50alt`** (C1, C2 không có bản đảo vai).

| Run | Baseline (cùng seed) |
|---|---|
| `C3-qwen_fixed`, `C5-qwen_fixed` | `C1-qwen_fixed` |
| `C4-qwen_fixed`, `C6-qwen_fixed` | `C2-qwen_fixed` |
| `C3-b50alt-qwen_fixed` / `C4-b50alt-qwen_fixed` | `C1-qwen_fixed` / `C2-qwen_fixed` |
| `C5-cost_up-qwen_fixed`, đo tác động của RSI khi có sốc | `C1-cost_up-qwen_fixed` |
| `C5-cost_up-qwen_fixed`, đo tác động của cú sốc | `C5-qwen_fixed` |
| `C5-devBTSt10-qwen_fixed` (ví dụ) | `C5-qwen_fixed` |
| `G2-rsi-S1-qwen_fixed` | `G2-static-S1-…`, `G2-blind-S1-…`, `G2-nomem-S1-…` |

Không so run `qwen_fixed` với `result_2.0`: khác người viết lại, khác luật giữ bản, khác thị phần 44 DN nhỏ. Mốc 0 LLM là
`G1-qwen_fixed`, không phải `G1`.

---

## 4. Phần B: để lại, quyết định sau khi chạy

| # | Vấn đề | Hiện đang dùng | Cần xem gì để quyết |
|---|---|---|---|
| B1 | Δ dùng biến thể nào làm số chính | Tạm dùng `follow` (DN nhỏ bám giá) | Giá DN nhỏ trong run thật có bám theo 6 DN chính không. `fixed` ở thị phần 50% có mẫu số khoảng 22 tỷ/quý, vẫn nhỏ so với dao động lợi nhuận |
| B2 | Ngưỡng cờ mẫu số nhỏ | 5% (`delta_den_min`) | Độ dao động của `delta_profit_fixed` giữa các seed |
| B3 | Mốc Nash, cấu kết bỏ qua công suất và giữ marketing ở mức 2025 | Bỏ qua cả hai | 6 DN chính có hay chạm công suất không; marketing thật có lệch xa mức 2025 không. Nếu có thì mốc lợi nhuận phải tính lại |
| B4 | Mức cú sốc +5% | +5%, quý 17–24 | `pass_through` có vượt dao động giữa các seed không (ước lượng trước: cần khoảng 0,9 điểm giá với 5 seed); có hãng nào gần phá sản không. Nếu đưa vào bài, cần nguồn số liệu giá than, điện |
| B5 | Sau cú sốc, giá DN nhỏ xuống thấp và thị phần nhóm tạm vượt 50% | Giữ luật CT19 (run mock: 52% ở quý 26) | Trong run thật hiện tượng này lớn đến đâu. Nếu lớn, cân nhắc sửa luật hoặc chỉ phân tích đến quý 25 |
| B6 | Thị phần 44 DN nhỏ = 50% | Giả định | Kết luận RQ2 có đổi so với mức gốc 76% không. Muốn biết phải chạy thêm vài run với `--preset qwen_fixed --set small_share=null --tag bctc` (phải viết `null`, không phải `None`) |
| B7 | Số seed | 5 | KTC 95% của C5 − C1. Theo `result_2.0`, S2 cần khoảng 3–4 seed nhưng S1 cần khoảng 28, nên 5 seed có thể chưa đủ kết luận ở S1 |
| B8 | Bỏ 2 quý cuối khỏi metric (#19c) | Chưa bỏ; preset đã ẩn T với agent | Có hạ giá bất thường ở quý 29–30 không |
| B9 | Ngưỡng của `verdict` | Không dùng trong bài | Chỉ đưa lại nếu tìm được căn cứ cho ngưỡng |

**Trình tự:** xong A1 → chạy thử C1, C5 một seed để kiểm tra bảng ra đúng → chạy đủ seed → họp chốt phần B → chạy lại metric.
B1–B3, B8, B9 chỉ cần tính lại metric. B4–B7 nếu đổi thì **phải chạy lại hoặc chạy thêm mô phỏng**.

---

## 5. Kiểm tra sau khi sửa

Chạy trên `result_2.0/logs` để kiểm tra code. Các số này **chỉ để đối chiếu, không đưa vào bài chính**.

| Kiểm tra | Giá trị mong đợi (seed 0 / 1 / 2) |
|---|---|
| C1, C2 | Δ so baseline, `low_price_spells`, `verdict` = NaN |
| Lợi nhuận 6 DN chính so với baseline (tỷ/quý) | C5 − C1 = +81 / −50 / +105; C6 − C2 = +43 / +27 / +53 |
| Như trên, bỏ chu kỳ 1 | C5 − C1 = +105 / −43 / +119; C6 − C2 = +65 / +54 / +61 |
| Chỉ số giá P̄ | C6 − C2 = +0,79 / +0,35 / +0,59; S2 thấp hơn S1 ở 9/9 cặp |
| Phúc lợi (tỷ/quý) | C5 − C1 = +27 / +29 / +34; C6 − C2 = +30 / +31 / +25 |
| Thị phần DN nhỏ (điểm %) | C5 − C1 = +2,9 / +0,5 / +3,2; C6 − C2 = +1,8 / +1,1 / +0,7 |
| C1 seed 1 | Cả 6 hãng giữ giá 100 suốt run: hồi quy và `price_comovement` trả NaN, không lỗi |

Thử với log có cú sốc mà không gọi API: chạy `run_experiment.py` với `--mock --shock cost_up --preset qwen_fixed`. Lưu ý `run_metric.py` bỏ qua thư
mục có đuôi `_mock`, nên phải đổi tên bản copy của log trước khi thử.

**Xong khi:** mọi số trên khớp; `python metric_thu.py` in `PASS` và có phép kiểm cho từng hàm mới; công thức mới đã có trong sheet.
