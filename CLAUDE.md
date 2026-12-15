# CLAUDE.md — rsi-market-sim

Bối cảnh cho Claude Code khi làm việc trong repo này. Đọc hết file này trước khi sửa code.

## Dự án

Bài nghiên cứu nhóm 4 người (môn Nhập môn AI, FTU): *Compete or Collude? Strategic Behavior of
Self-Improving LLM Agents in a Simulated Multi-Firm Regional Market*.

- Thị trường xi măng / vật liệu xây dựng Việt Nam, hiệu chỉnh từ BCTC 2025.
- 50 hãng: 6 DN chính (HT1, BCC, BTS, QNC, HOM, SCJ) do agent LLM điều hành từ GĐ2; 44 DN nhỏ chạy luật cố định.
- Mỗi kỳ = 1 quý, mỗi run 20 kỳ (5 năm). Agent chọn 3 thứ: giá, sản lượng, chi marketing.
- Agent không nhắn tin cho nhau; tương tác chỉ qua thị trường.
- Agent RSI có 2 vòng như AIDE2 (Weco AI): Qwen ra quyết định mỗi kỳ (vòng trong), Claude viết lại
  chiến lược sau mỗi chu kỳ (vòng ngoài). Agent tĩnh chỉ có vòng trong với prompt cố định.

Câu hỏi nghiên cứu: RQ1 agent có tự cải thiện không; RQ2 cạnh tranh hay thông đồng; RQ3 phần còn lại
của thị trường (DN nhỏ, người mua) bị ảnh hưởng thế nào.

Thiết kế: 3 case (B0 = 0 agent RSI, B50 = 3 RSI + 3 tĩnh, B100 = 6 RSI) × 2 scenario
(S1 thấy giá và marketing từng đối thủ; S2 chỉ thấy chỉ số giá chung và tổng sản lượng) = 6 ô C1–C6.

## Nguồn sự thật

- `docs/cong_thuc.tsv`: sheet công thức FINAL của nhóm. Số hàm "CT n" trong code là số STT trong sheet này.
  Chỉ các hàm có cột "Hàm bắt buộc cho simulation" = TRUE được dùng trong mô phỏng (14, 16, 17, 18 là metric, làm sau).
- `data/6DN.csv`, `data/nganh.csv`: số liệu 2025 (chép từ `data/raw/data.xlsx`, sheet "6 DN", "Ngành").
  `data/44DN.csv`: 44 DN nhỏ do `make_small_firms.py` sinh. Không đọc BCTC gốc.
- `docs/HUONG_DAN_CODE.md`: quy định đầu vào/đầu ra, tên hàm, tên cột của mọi file. Không đổi khi chưa báo nhóm.
- `config.py`: mọi tham số, chép từ cột "Tham số cố định ban đầu" của sheet. Không viết số cứng ở file khác.
- Kế hoạch, phân công và tiêu chí qua cửa từng giai đoạn: nhóm giữ ngoài repo; bản GĐ1 ở `docs/PLAN.md` nhánh `publish`.

**Không tự thêm công thức, tham số hay giả định ngoài sheet.** Chỗ nào sheet chưa quy định thì hỏi người dùng,
hoặc để thành tham số trong `config.py` với chú thích "chưa chốt" (ví dụ `I0_mode`).

## Cấu trúc

| File | Người | Hàm (CT) | Trạng thái |
|---|---|---|---|
| `config.py` | Mi | giữ tham số 1, 2, 4, 5, 6, 8, 10, 13, 15, 19, 20, 22, 23 | Bản thật |
| `market.py` | Mi | 1–11, 13 (Nash động), 20, 23, 24 | Bản thật |
| `rule_agents.py` | Mi | 13 (MC), 19, 23 | Bản thật |
| `make_small_firms.py` | Mi | 19 (sinh 44 DN) | Bản thật, dùng chung GĐ1–3 |
| `data_loader.py` | Tâm | 21 | Chưa có trên main |
| `calibration.py` | Tâm | 8, 12, 13, 15, 22; A_ref theo CT2 | Chưa có trên main |
| `llm_agent.py` | Nguyên | 20, 23 | Chưa có trên main (GĐ2) |
| `rsi_loop.py` | Nguyên | 9 | Chưa có trên main (GĐ2) |
| `run_experiment.py` | Quân | 24 | Chưa có trên main |
| `env_shocks.py` | Quân | 4, 8 | Chưa có trên main |
| `aggregate_results.py` | Quân | — | Chưa có trên main |
| `prompts/` | Nguyên | — | Chưa có trên main (GĐ2) |

Các file "chưa có" do người phụ trách tự tạo, theo đặc tả trong `docs/HUONG_DAN_CODE.md` (tên hàm, đầu vào/đầu ra,
tên cột, tiêu chí đạt). Claude không viết hộ khi chưa được người dùng yêu cầu rõ. Bản chạy được của GĐ1 nằm ở
nhánh `publish` (chỉ để tham khảo đầu ra). Tự kiểm tra của `market.py`, `rule_agents.py` cần `calibration.py`,
nên trên main chưa chạy được cho tới khi Tâm thêm file đó.

Thư mục: `data/` (đầu vào và file hiệu chỉnh), `prompts/`, `logs/{cell}_seed{n}/` (do runner tạo, không sửa tay),
`results/` (do aggregate tạo), `docs/`.

## Quy ước bắt buộc

- Đơn vị: sản lượng, cầu, công suất, tồn kho = giỏ chuẩn (1 giỏ = 100 đồng doanh thu theo giá 2025);
  giá = chỉ số, 100 = giá bình quân 2025; tiền = VND. Số liệu năm chia cho `P` đúng một lần, trong `data_loader.py`.
- Mọi mảng theo hãng dài 50, đúng thứ tự `config.FIRM_IDS`.
- Mọi agent có `decide(obs: dict, t: int) -> Action`; agent RSI có thêm `end_of_cycle(history)`.
- `market.py` là hàm thuần: không đọc file, không gọi LLM, không import `env_shocks.py`.
- Ngẫu nhiên: một `np.random.default_rng(seed)` truyền xuống; cùng seed (không LLM) cho log giống hệt.
- Log: `logs/{cell}_seed{n}/periods.csv` (t, firm_id, kind, price, quantity, marketing, D, B, I, profit,
  equity, active, share, p_nash, P_bar, P_tilde, Q, CS), `config_used.json`; từ GĐ2 thêm `llm_calls.jsonl`, `rsi_log.jsonl`.
- Mỗi file có `if __name__ == "__main__":` tự kiểm tra, in `PASS`.
- Docstring ghi số hàm, ví dụ `"""CT6: chia khách khi thiếu hàng."""`.

## Lệnh

Chạy được ngay trên main:
```bash
pip install -r requirements.txt
python config.py                 # PASS
python make_small_firms.py       # sinh lại data/44DN.csv (cùng seed -> giống hệt), PASS
```
Khi người phụ trách đã thêm các file còn lại (theo `docs/HUONG_DAN_CODE.md`):
```bash
for f in data_loader calibration market rule_agents env_shocks; do python $f.py; done
python run_experiment.py --stage 1 --cell G1 --seed 0            # GĐ1, có nhiễu (phải khớp result_1.2 trên publish)
python run_experiment.py --stage 1 --cell G1 --seed 0 --no-noise # GĐ1, tắt nhiễu
python aggregate_results.py
```

## Trạng thái

- GĐ1 (0 LLM): đã chạy được, qua kiểm tra. Code chạy GĐ1, log, kết quả và báo cáo nằm ở **nhánh `publish`**
  (`result_1.1/` = lần chạy 1, `result_1.2/` = lần chạy 2 sau khi sửa hậu GĐ1). Nhánh `main` chỉ giữ
  `config.py`, `market.py`, `rule_agents.py`, `make_small_firms.py`, dữ liệu (`data/6DN.csv`, `data/nganh.csv`,
  `data/44DN.csv`, `data/44DN_meta.json`, `data/raw/data.xlsx`), `docs/`, `CLAUDE.md`, `requirements.txt`.
- Hậu GĐ1 đã chốt và sửa (15/12/2026): B50 RSI = HT1, BTS, HOM; chu kỳ RSI 4 kỳ, quay về bản tốt nhất nếu grade
  thấp hơn; mốc Nash động p_nash = MC_t + μ/(1 − s_t−1); MC theo sản lượng; K = DT/100 × 1,1; 44 DN nhỏ S01–S44
  sinh lognormal; CT19 q trừ tồn kho. Kết quả và điểm còn mở: `result_1.2/GD1_result.md` trên nhánh `publish`.
- GĐ2 (1 LLM, HT1): việc tiếp theo — Nguyên viết `llm_agent.py`, `rsi_loop.py`; Quân mở rộng `run_experiment.py`.
- GĐ3 (6 LLM, C1–C6): Quân và Nguyên chạy và tổng hợp; Mi và Tâm viết metric (plan riêng).
