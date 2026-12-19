# Phản hồi review `PROBLEMS_ALL_QWEN.md`

Ngày: 19/12/2026. Đối chiếu với:
- dữ liệu `result_2.0`: `master_periods.csv` (18 run C1–C6), `rsi_summary.csv`, 378 bản chiến lược trong `aggregate/strategies/`;
- `llm_calls.jsonl` của 21 run (3.770 lời gọi), `rsi_log.jsonl`, `metric_thu_by_run.csv`;
- code: `market.py`, `calibration.py`, `rsi_loop.py`, `llm_agent.py`, `run_experiment.py`, `make_small_firms.py`,
  `metric_thu.py`, `run_metric.py`, `prompts/`. Code chạy ra `result_2.0` giống code hiện tại (sau commit chạy chỉ thêm
  `metric_thu.py`, `run_metric.py`);
- dữ liệu gốc: `data/6DN.csv`, `data/44DN.csv`, `data/nganh.csv`; G1 (T = 30, seed 0–2) chạy lại để lấy mốc.

---

## 1. Không đồng ý / sai số liệu

| # | Review viết | Thực tế (đã kiểm) | Cần sửa |
|---|---|---|---|
| **4** | "S1 prices end up *lower* than S2 in every pair" | **Ngược lại.** S2 rẻ hơn S1 ở **9/9 cặp** cùng seed. P̄ của C2−C1, C4−C3, C6−C5 theo seed 0/1/2: −0,02/−1,41/−0,74; −1,47/−1,06/−1,77; −0,77/−0,08/−1,66 | Bỏ lập luận "S1 quá tải thông tin" và "neo theo giá DN nhỏ rẻ". Đề xuất chỉ cho S1 thấy 5 DN chính + 1 dòng TB DN nhỏ vẫn có thể giữ, nhưng lý do là **cho S1 khớp với câu hỏi của RQ2** (agent có phản ứng với đối thủ chính không), không phải để sửa lỗi. Đã kiểm code: S1 đúng là liệt kê mọi đối thủ còn hoạt động, tức 49 hãng (`market.py:248`, `llm_agent.py:274–277`) |
| **18** | "small-firm mean profit is small" | LN TB **một** DN nhỏ khoảng **32 tỷ/kỳ** ở G1 (1.404/44); trong các run LLM của `result_2.0` khoảng **29 tỷ/kỳ** (26–34 tùy run). Con số này lớn hơn LN G1 của BTS (7,1), HOM (3,2), SCJ (14,0). Vì vậy grade của các hãng này **gần như luôn âm** theo cấu trúc: theo `rsi_summary.csv`, grade TB của BTS là −28, HOM −30; grade chỉ dương ở 11% chu kỳ của BTS và 6% của HOM | Sửa câu lập luận. Hướng của vấn đề vẫn đúng (grade phạt việc tăng giá). Đề xuất đổi sang grade = LN chính hãng qua replay vẫn đúng và còn xử lý luôn độ lệch cố định này |
| **5** | "or a 2-quarter cycle" | Một chiến lược cần vài quý mới thể hiện tác động: tồn kho, marketing tích lũy λ = 0,8, DN nhỏ bám P̄ với α = 0,3/quý. Khi đã có replay (#1), rút ngắn chu kỳ không còn cần thiết | Chỉ giữ phương án **tăng T** (60–100), giữ chu kỳ 4 quý |

---

## 2. Đồng ý nhưng kèm bổ sung

| # | Đánh giá | Bổ sung / cụ thể hóa |
|---|---|---|
| **2** Δ | Đồng ý, nhưng **phải xử lý mẫu số** | Đã giải với tham số hiệu chỉnh (μ = 16,20): Nash tĩnh TB 6 DN khoảng **108,2** (gần cột `p_nash` của log ở kỳ 1, TB 108,7; chênh do mốc động tính MC theo sản lượng thực); cấu kết 6 DN khi DN nhỏ đứng yên ở 100 khoảng **110,1**; lãi gộp lần lượt 521 và 525 tỷ/quý, chỉ chênh khoảng **4 tỷ/quý**. Mẫu số Δ gần bằng 0, nên Δ theo lợi nhuận sẽ dao động rất mạnh. Cần thêm biến thể **DN nhỏ bám giá** (trạng thái dài hạn của CT19), mốc giá khoảng **137,7**, lãi gộp khoảng 1.465 tỷ/quý. Báo cả hai, kèm điểm giá so với 100 |
| **3** | Đồng ý ở mức **P3** | Phải hiệu chỉnh lại μ, a_i, Nash. Hiện μ bị 44 DN quyết định (DN nhỏ đóng góp 17,3, 6 DN chính chỉ 8,05), nên biến thể này cũng là phép kiểm độ vững của mốc Nash |
| **7** | Đồng ý, tối thiểu 5 seed | Tính lực kiểm định từ `result_2.0` (t ghép cặp, 80%, α = 0,05): **S2 (C6−C2) cần khoảng 3–4 seed** (n = 3 đã ra p = 0,032); **S1 (C5−C1) cần khoảng 28 seed**, vì C1 seed 1 lệch hẳn. Kèm hạ temperature vòng trong 0,7 → khoảng 0,2 để thu hẹp dao động |
| **13** | Đồng ý một phần, **đã kiểm `llm_calls.jsonl`** | 55 lỗi đều là của Qwen vòng trong (385 lời gọi Claude = 385 dòng `rsi_log`, Claude không phải gọi lại lần nào). 43 lỗi là "có hơn 1 object JSON", 12 lỗi là "không có object JSON". Chỉ **11/55** lỗi chạm 2.048 token. Vậy nguyên nhân chính là định dạng, không phải giới hạn token: nâng `qwen_max_tokens` chỉ giải quyết phần nhỏ, chặn lỗi định dạng (#10, nhắc lại lỗi khi gọi lại) quan trọng hơn |

---

## 3. Chưa đề cập, còn thiếu, và giải pháp

| # | Vấn đề | Ảnh hưởng | Giải pháp | File | Người |
|---|---|---|---|---|---|
| **A** | `nash_reference(env.c, …)` dùng c gốc, **không nhân `cost_mult`**. Khi có cú sốc chi phí, `p_nash` trong kỳ sốc thấp hơn thực tế. `result_2.0` chưa có cú sốc (`shock=None`, `run_experiment.py:232`), nên lỗi này chưa ảnh hưởng số liệu đã có | RQ2, cú sốc | Truyền `env.c * sh["cost_mult"]`; ghi `cost_mult` vào `periods.csv` | `market.py` | Mi |
| **B** | **CT19 không truyền chi phí vào giá:** giá DN nhỏ chỉ bám P̄, sàn MC (khoảng 82) không chạm. Với cú sốc +5% c, 76% thị trường không tăng giá | Cú sốc, RQ3 | Ghi rõ trong thiết kế cú sốc; hoặc thêm phần ΔMC vào luật CT19 (cần chốt trên sheet) | `rule_agents.py`, `cong_thuc.tsv` | Mi |
| **C** | **Chu kỳ khởi động:** I0 = 0, chu kỳ 1 lỗ nặng ở mọi ô (−148 đến −447 tỷ/kỳ so với G1) | RQ1–3 | Bỏ chu kỳ 1 khỏi metric, hoặc thêm vài kỳ khởi động không tính; báo cả hai | `run_metric.py`, `config.py` | Mi/Tâm |
| **D** | **CS tính trên cầu chưa giới hạn công suất** (CT11), nên phúc lợi ở các ô có cầu hụt cao (RSI) bị tính cao hơn thực tế | RQ3 | Báo phúc lợi kèm tỷ lệ cầu hụt; nếu kịp, thêm bản CS chỉ tính lượng thực bán | `metric_thu.py` | Mi/Tâm |
