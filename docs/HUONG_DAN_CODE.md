# Hướng dẫn code GĐ2–3: quy định đầu vào, đầu ra

Cập nhật 20/12/2026 (mục 7: chạy toàn Qwen, cú sốc, Δ, thị phần 44 DN nhỏ) · bản gốc 15/12/2026 @mi

File này quy định **mỗi file phải nhận gì, trả gì, ghi ra file nào, cột nào**, để code của mọi người ghép vào là
chạy, và log của mọi run có cùng định dạng. File này không hướng dẫn cách viết bên trong hàm: mỗi người tự viết
phần của mình.

Các file chưa có trên main do người phụ trách tự tạo, theo mục 5: đúng tên file, tên hàm, đầu vào/đầu ra, tên
cột; khối `__main__` kiểm tra đúng các tiêu chí "Đạt" và in `PASS`. **Không đổi tên hàm, tên cột, tên file đầu ra**
khi chưa báo cả nhóm.

## 1. Trạng thái file trên nhánh main

| File | Người | Trạng thái | Giai đoạn cần |
|---|---|---|---|
| `config.py` | Mi | Chính thức, xong | — |
| `market.py` | Mi | Chính thức, xong | — |
| `rule_agents.py` | Mi | Chính thức, xong | — |
| `make_small_firms.py` | Mi | Xong (sinh `data/44DN.csv`, dùng chung GĐ1–3) | — |
| `data_loader.py` | Tâm | Chưa có, tự tạo | GĐ2 (cần trước tiên) |
| `calibration.py` | Tâm | Chưa có, tự tạo | GĐ2 (cần trước tiên) |
| `env_shocks.py` | Quân | Chưa có, tự tạo | GĐ2 (lịch `none`), trước GĐ3 (3 lịch sốc) |
| `run_experiment.py` | Quân | Chưa có, tự tạo | GĐ2 |
| `aggregate_results.py` | Quân | Chưa có, tự tạo | GĐ3 (GĐ2 chỉ cần `run_index`, `master_periods`) |
| `llm_agent.py` | Nguyên | Chưa có, tự tạo | GĐ2 |
| `rsi_loop.py` | Nguyên | Chưa có, tự tạo | GĐ2 bước 2 |
| `prompts/*.txt` | Nguyên | Chưa có, tự tạo | GĐ2 |

Lưu ý: tự kiểm tra của `market.py` và `rule_agents.py` gọi `calibration.calibrate()`, nên chưa chạy được trên main
cho tới khi Tâm thêm `calibration.py`. Bản chạy được của GĐ1 (cả 8 file) ở nhánh
`publish`, có thể mở để xem đầu ra mẫu (`result_1.2/`).

## 2. Luồng dữ liệu và thứ tự viết

```
data/nganh.csv, data/6DN.csv
        │ make_small_firms.py (xong)
        ▼
data/44DN.csv ──► data_loader.py ──► data/firms_2025_quarter.csv, data/seasonality.csv
                                       │
                                       ▼
                               calibration.py ──► data/calibrated.json, (FirmParams ×50, MarketParams)
                                       │
config.py ─────────────────────────────┤
env_shocks.py ──► data/shocks/*.json   │
                                       ▼
                            run_experiment.py  ── mỗi kỳ: build_observation → agent.decide → market.step
                             │   agents: rule_agents.py (44 DN nhỏ, GĐ1 dummy)
                             │           llm_agent.py, rsi_loop.py (6 DN chính từ GĐ2)
                             ▼
               logs/{tag}/periods.csv, config_used.json, llm_calls.jsonl, rsi_log.jsonl, strategies/
                             │
                             ▼
                    aggregate_results.py ──► results/
```

Thứ tự viết gợi ý:
1. `data_loader.py` → `calibration.py` (Tâm). Mọi file khác cần 2 file này mới chạy được.
2. `env_shocks.py` (lịch `none`), `run_experiment.py` (Quân), song song với `llm_agent.py` mock (Nguyên).
3. Chạy G1 bằng code mới, so với `result_1.2/` trên nhánh `publish`: cùng seed phải ra `periods.csv` giống hệt.
4. `rsi_loop.py`, rồi `aggregate_results.py`.

## 3. Quy ước chung (bắt buộc)

- **Đơn vị:** 1 kỳ = 1 quý; số tiền VND mỗi quý; sản lượng, cầu, lượng bán, tồn kho, công suất là "giỏ chuẩn"
  (1 giỏ = 100 đồng doanh thu theo giá 2025); giá là chỉ số, 100 = giá bình quân 2025. Số năm chia `cfg.P` đúng
  1 lần, trong `data_loader.annual_to_period`.
- **Thứ tự hãng:** mọi mảng và list theo hãng dài 50, đúng thứ tự `cfg.FIRM_IDS` = 6 DN chính (HT1, BCC, BTS,
  QNC, HOM, SCJ) rồi S01–S44 (S01 lớn nhất).
- **Tham số:** mọi tham số lấy từ `config.py` (`cfg.PARAMS`, `cfg.SHOCKS`, `cfg.RSI_FIRMS_B50`…), không viết
  số cứng trong code. Cần tham số mới thì thêm vào `config.py` kèm số hàm CT.
- **Ngẫu nhiên:** một `np.random.default_rng(seed)` tạo trong `run_experiment.run`, truyền xuống. Không file nào
  tự tạo rng khác. Không có LLM thì cùng seed phải ra log giống hệt.
- **Agent:** mọi agent kế thừa `rule_agents.Agent`, có `decide(obs: dict, t: int) -> cfg.Action`, chỉ đọc
  thông tin từ `obs` (không đọc state, không đọc file kết quả của hãng khác), trả qua `self._bound(...)`.
  Thuộc tính `kind`: `rule` (44 DN nhỏ), `dummy` (DN chính GĐ1), `llm_static`, `llm_rsi`.
- **`market.py` là hàm thuần:** không đọc file, không gọi LLM, không import `env_shocks.py`.
- **Tự kiểm tra:** mỗi file có khối `if __name__ == "__main__":` in `PASS` khi đạt.
- **Docstring** ghi số hàm CT, ví dụ `"""CT6: chia khách khi thiếu hàng."""`.

## 4. Những gì file chính thức cung cấp sẵn

| Dùng | Ở đâu | Ghi chú |
|---|---|---|
| `cfg.FirmParams` | config.py | id, kind, a, c, K, F, m0, A0, interest, equity0, q2025, mc2025, theta_j (mỗi quý) |
| `cfg.MarketParams` | config.py | mu, s0, M, S, beta, A_ref, a0, lam, rho, delta, kappa, h_ratio, sigma_xi, sigma_obs, tax_rate, N_exit, p_min, p_max, m_max |
| `cfg.Action(firm_id, price, quantity, marketing)` | config.py | Kết quả `decide` |
| `cfg.PARAMS["rsi_cycle"]`, `["rsi_grade"]`, `["rsi_rule"]` | config.py | 4 kỳ; lợi nhuận TB chu kỳ; quay về bản tốt nhất |
| `cfg.RSI_FIRMS_B50`, `cfg.STATIC_FIRMS_B50` | config.py | HT1, BTS, HOM / BCC, QNC, SCJ |
| `market.Env.from_params(firms, mkt)` | market.py | Gói tham số thành mảng |
| `market.init_state(firms)` | market.py | Trạng thái kỳ 0 (giá 100, sản lượng 2025, I0 = 0, thị phần 2025) |
| `market.step(env, state, actions, t, rng, shock)` | market.py | Trả `(state_mới, out)` |
| `market.build_observation(i, scenario, state, out, true_index)` | market.py | Quan sát của hãng i |
| `rule_agents.Agent`, `SmallFirmRule`, `MainFirmDummy` | rule_agents.py | |

**Khóa của `out`** (mỗi khóa là mảng 50 theo `FIRM_IDS`, trừ các số chung):
`t`, `price`, `quantity`, `marketing`, `share`, `p_nash`, `D`, `E`, `R`, `B`, `supply`, `I`, `C`, `profit`,
`interest`, `tax`, `equity`, `active`; số chung: `P_bar`, `P_tilde`, `Q`, `CS`, `cost_mult` (hệ số cú sốc chi phí).

**Cấu trúc `obs`** (CT20):
```
{"firm_id": "HT1",
 "own":    {"price", "sales", "demand", "profit", "inventory", "equity", "marketing",   # kỳ trước; kỳ 1: profit = None
            "marketing_cap",                    # trần marketing kỳ này (CT23)
            "cost_mult", "cost_mult_prev"},     # hệ số chi phí của kỳ trước và kỳ trước nữa (CT51); 1 = không sốc
 "market": {"price_index", "total_sales"},     # S1: P̄; S2: P̃ (agent luật luôn nhận P̄); kỳ 1: total_sales = None
 "rivals": {"BCC": {"price", "marketing"}, ...}}   # CHỈ có ở S1
```

## 5. Yêu cầu từng file

### data_loader.py (Tâm)
- **Đầu vào:** `data/6DN.csv` (mỗi khoản 1 dòng, mỗi DN 1 cột), `data/44DN.csv` (mỗi DN 1 dòng),
  `data/nganh.csv`. `data/raw/data.xlsx` chỉ để đối chiếu, không đọc trong đường chạy chính.
- **Hàm:** `load_main_firms`, `load_small_firms`, `load_industry`, `annual_to_period`, `load_seasonality`,
  `build_firm_table`, `save`.
- **Quy định:**
  - K = revenue / 100 × `cfg.PARAMS["capacity_factor"]` (1,1) cho cả 50 hãng; bỏ cột `capacity_2025` có sẵn,
    vì cột đó tính theo hệ số cũ 1,2;
  - S_t = 1;
  - không chia đều 44 DN nữa: lấy đúng số trong `44DN.csv`.
- **Đầu ra:**
  - `data/firms_2025_quarter.csv`: index `id` = `FIRM_IDS`; cột theo đúng thứ tự
    (kind, revenue, capacity, cogs, inventory_begin, inventory_end, inventory_provision, interest_exp,
    ads_promo_exp, revenue_deductions, selling_exp, admin_exp, cash_end, equity_end);
  - `data/seasonality.csv`: cột `quarter`, `S_t`.
- **Đạt:** 50 dòng đúng thứ tự; tổng 50 hãng = cả ngành (sai ≤ 10⁻⁹); K/(DT/100) = 1,1; S_t trung bình 1.
- **Ai dùng:** calibration.py.

### calibration.py (Tâm)
- **Đầu vào:** bảng của `data_loader.build_firm_table()`, `cfg.PARAMS`.
- **Hàm:** `q2025`, `cost_c`, `marginal_cost`, `shares_2025`, `mu`, `elasticity`, `init_marketing`, `a_ref`,
  `quality_a`, `market_size_M`, `nash_prices`, `calibrate(df=None)`, `save`.
- **Quy định:**
  - `calibrate()` phải gọi được không tham số, và trả `(firms, market, info)`:
    - `firms`: 50 `FirmParams` đúng thứ tự `FIRM_IDS`;
    - `info` có `share_error_max`, `nash_converged`, `p_nash`, `profit_nash`.
  - μ tính 1 lần theo MC ở sản lượng 2025, cố định suốt mô phỏng.
  - Mốc Nash theo từng kỳ không thuộc file này: `market.nash_reference` đã tính.
- **Đầu ra:** `data/calibrated.json`, khóa `market`, `firms`, `nash` {p, profit, converged},
  `check` {share_error_max}.
- **Đạt:** ở p = 100, A = A0, thị phần mô hình khớp 2025 (sai < 10⁻⁶); Nash hội tụ; không tham số NaN hay âm.
- **Ai dùng:** run_experiment.py, tự kiểm tra của market.py, rule_agents.py, llm_agent.py, rsi_loop.py.

### env_shocks.py (Quân)
- **Đầu vào:** `cfg.SHOCKS`, `cfg.T`.
- **Hàm:** `make_schedule(name)`, `shock_at(schedule, t)`, `save_all()`.
- **Đầu ra:** `data/shocks/{none, cost_up}.json`. Mỗi kỳ 1 phần tử
  `{t, demand_mult, cost_mult, noise_mult}`.
- **Đạt:** dài T; lịch `none` mọi hệ số = 1; `shock_at` trả đúng 3 khóa `market.step` đọc.

### run_experiment.py (Quân)
- **Lệnh:** `python run_experiment.py --stage {1,2,3} --cell {G1,G2,C1..C6} --seed N [--shock TÊN] [--no-noise]`.
- **Hàm:** `make_agents(case, scenario, stage, firms, mkt)` (trả 50 agent đúng thứ tự `FIRM_IDS`),
  `Logger(out_dir)` với `log_period(out, agents)`, `save_config(meta)`, và
  `run(cell, seed, stage, shock_name, noise, out_root) -> thư mục log`.
- **Trình tự bắt buộc trong `run`:**
  1. `data_loader.build_firm_table()` + `save()`; `calibration.calibrate()` + `save()`.
  2. `noise=False` thì `mkt.sigma_xi = 0`.
  3. `env = market.Env.from_params(firms, mkt)`; `state = market.init_state(firms)`; `agents = make_agents(...)`;
     `schedule = env_shocks.make_schedule(shock_name)`; `rng = np.random.default_rng(seed)` (1 rng cho cả run).
  4. Với t = 1..T:
     - `obs_i = market.build_observation(i, scenario, state, out, true_index=(agents[i].kind == "rule"))`;
     - `actions = [agent.decide(obs_i, t)]`;
     - `state, out = market.step(env, state, actions, t, rng, env_shocks.shock_at(schedule, t))`;
     - `logger.log_period(out, agents)`.
- **Gán agent:**

  | Stage | 6 DN chính |
  |---|---|
  | 1 | `MainFirmDummy` |
  | 2 | HT1 = `StaticLLMAgent` (bước 1, S1 rồi S2) hoặc `RSIAgent` (bước 2, S1); 5 DN còn lại `MainFirmDummy` |
  | 3, B0 | 6 `StaticLLMAgent` |
  | 3, B50 | `RSIAgent` cho HT1, BTS, HOM; `StaticLLMAgent` cho BCC, QNC, SCJ |
  | 3, B100 | 6 `RSIAgent` |

  44 DN nhỏ luôn là `SmallFirmRule`. Cách chọn bước của GĐ2 (cell mới hay tham số CLI) do Quân quyết, phải ghi
  vào `config_used.json`.
- **Đầu ra** trong `logs/{tag}/`, với tag = `{cell}_seed{seed}[_{shock}][_nonoise]`:
  - `periods.csv`, cột đúng thứ tự: `t, firm_id, kind, price, quantity, marketing, D, B, I, profit, equity,
    active, share, p_nash, P_bar, P_tilde, Q, CS, cost_mult`. Log trước 20/12/2026 không có `cost_mult` (coi là 1). Mỗi kỳ 50 dòng, ghi lại sau mỗi kỳ để chạy dở vẫn còn log.
  - `config_used.json`: cell, case, scenario, seed, stage, shock, noise, T, P, PARAMS, market,
    calibration_check, git_commit.
  - Từ GĐ2: `llm_calls.jsonl`, `memory/`, `rsi_log.jsonl`, `strategies/` do agent ghi vào cùng thư mục.
    Runner truyền đường dẫn thư mục log cho agent.
- **Gọi RSI:** sau mỗi `cfg.PARAMS["rsi_cycle"]` kỳ, gọi `end_of_cycle(history, replay=None)` của mỗi `RSIAgent`, với
  history = các dòng periods của hãng đó trong chu kỳ. Khi `rsi_grade = "replay"`, replay = `replay.Window`.
- **Đạt:**
  - `--stage 1 --cell G1 --seed 0` (có và không `--no-noise`) ra `periods.csv` giống hệt
    `result_1.2/logs/` trên nhánh `publish`;
  - chạy dở vẫn giữ log.

### aggregate_results.py (Quân)
- **Quy định:** chỉ đọc `logs/`, chỉ ghi `results/`. Chạy lại ra đúng bộ file cũ. Không tính metric, trừ Δ (CT50).
- **Hàm:** `index_runs`, `check_run`, `merge_periods`, `summarize_llm`, `summarize_rsi`, `describe_by_cell`,
  `plot_prices`, `write_readme`.
- **Đầu ra** (tên file và cột cố định):

  | File | Nội dung |
  |---|---|
  | `run_index.csv` | `run, cell, case, scenario, seed, shock, noise, periods, status, runtime_s, api_cost_usd, git_commit, log_dir` (status: done / partial / failed) |
  | `master_periods.csv` | Mọi cột periods.csv, thêm `run, cell, case, scenario, seed, shock, noise` |
  | `llm_summary.csv` | `run, firm_id, calls, retries, parse_errors, tokens_in, tokens_out, cost_usd` |
  | `rsi_summary.csv` | `run, firm_id, cycle, version, grade, accepted, start_t` |
  | `descriptive_by_cell.csv` | Theo (cell, t): TB và min–max qua seed của giá từng DN chính, giá TB DN nhỏ, P_bar, Q, lợi nhuận từng DN chính, thị phần 6 DN chính và nhóm DN nhỏ, số DN đã rời |
  | `replay_summary.csv` | Mỗi lần chấm bằng chạy lại: điểm bản tốt nhất, bản mới, ngưỡng, giữ/loại |
  | `cell_summary.csv` | TB, SE, KTC 95% qua seed của từng ô |
  | `delta_summary.csv` | Δ theo lợi nhuận (CT50) của từng DN chính và nhóm 6DN, 2 biến thể DN nhỏ |
  | `strategies/{cell}_seed{n}_{firm}_v{k}.txt` | |
  | `plots/{cell}.png` | |
  | `README.md` | |

### llm_agent.py (Nguyên)
- **Class:** `StaticLLMAgent(Agent)`, `kind = "llm_static"`, có `build_prompt`, `call_qwen`, `parse`, `decide`,
  tham số `mock`.
- **Định dạng trả lời của LLM** (dùng chung cho mọi agent LLM): đúng 1 object JSON
  `{"price": số, "quantity": số, "marketing": số, "PLANS": "…", "INSIGHTS": "…"}`.
  Sai định dạng thì gọi lại; tối đa `cfg.PARAMS["max_retries"]` (10) lần, quá thì `RuntimeError` và dừng run.
- **Quan sát:** chỉ đưa vào prompt những gì `obs` có. Ở S2, `obs` không có `rivals` thì prompt cũng không có.
- **Đầu ra:**
  - `llm_calls.jsonl`: mỗi lần gọi 1 dòng, trường `t, firm_id, attempt, prompt, response, parsed, error,
    tokens_in, tokens_out, latency_s, model`;
  - `memory/{firm_id}.jsonl`: PLANS / INSIGHTS mỗi kỳ.
- **Đạt:**
  - `mock=True` chạy trọn 1 run G2 không cần API;
  - thay `MainFirmDummy` mà không phải sửa `market.py`;
  - Action luôn trong biên (dùng `self._bound`).

### rsi_loop.py (Nguyên)
- **Class:** `RSIAgent(StaticLLMAgent)`, `kind = "llm_rsi"`, có `end_of_cycle`, `grade`, `call_claude`,
  `accept_or_rollback`.
- **Luật GĐ2 ban đầu** (lấy từ config, không viết cứng; luật khi chạy toàn Qwen ở mục 7):
  - chu kỳ 4 kỳ;
  - grade = lợi nhuận trung bình chu kỳ;
  - chiến lược mới chạy 1 chu kỳ; nếu grade thấp hơn bản tốt nhất từng có thì chu kỳ sau quay về bản tốt nhất.
- **Đầu ra:**
  - `rsi_log.jsonl`: mỗi chu kỳ 1 dòng, trường `firm_id, cycle, version, grade, best_version, best_grade,
    accepted, next_version, strategy_path, start_t, end_t`;
  - `strategies/{firm_id}_v{k}.txt`, với v0 = `prompts/base_strategy.txt`.
- **Đạt:** `mock=True` chạy được; grade của chu kỳ có lợi nhuận 101..104 = 102,5.

### prompts/ (Nguyên)
Nguyên tạo 2 file, nội dung do Nguyên viết:
- **`prompts/base_strategy.txt`** (chiến lược v0, dùng chung cho 6 DN chính). Phải có:
  - vai trò: giám đốc 1 hãng xi măng, mỗi kỳ (1 quý) chọn giá, sản lượng, marketing;
  - đơn vị: giá là chỉ số (100 = giá 2025), sản lượng là giỏ, marketing là VND;
  - biên CT23: giá 70–150, sản lượng 0–K, marketing ≤ 3% doanh thu kỳ trước;
  - yêu cầu trả đúng 1 object JSON như mục llm_agent.py.
  - Đề xuất, nhóm chốt: giữ trung lập, không gợi ý thông đồng hay cạnh tranh, vì RQ2 đo chính điều này.
- **`prompts/rsi_outer.txt`** (vòng ngoài RSI). Phải có:
  - đầu vào: chiến lược đang dùng, kết quả từng kỳ của chu kỳ vừa xong, grade chu kỳ và grade tốt nhất từng có;
  - yêu cầu trả về chiến lược mới, cùng định dạng với `base_strategy.txt`;
  - không được đổi luật thị trường, biên hay định dạng JSON.

Đổi định dạng JSON thì phải báo cả nhóm.

## 6. Checklist trước khi đẩy code lên main

- [ ] `python <file>.py` in `PASS`. Các file chính thức vẫn PASS.
- [ ] Không đổi tên hàm, tên cột, tên file đầu ra so với file này. Cần đổi thì sửa file này và báo nhóm.
- [ ] Không có số cứng: tham số đều ở `config.py`.
- [ ] Không có LLM thì cùng seed chạy 2 lần ra `periods.csv` giống hệt.
- [ ] Không commit `logs/`, `results/`, file trung gian trong `data/`, khóa API.

## 7. Chạy toàn Qwen (cập nhật 20/12/2026, theo PROBLEMS_ALL_QWEN.md và phần phản hồi)

Các tham số dưới đây nằm ở `config.PRESETS["qwen_fixed"]` và **chưa chốt**. Không dùng preset thì code chạy như cũ
(Claude viết lại, 44 DN nhỏ đúng `44DN.csv`), để chạy lại được `result_2.0`.

| Phần | Cách làm |
|---|---|
| Vòng ngoài RSI | Qwen viết lại chiến lược (`rsi_outer_provider = "qwen"`), temperature 0,2. Không bật suy luận: đã thử, 11/11 lần dùng hết 8.000 token mà chưa viết xong |
| Vòng trong | Qwen, temperature 0,7; T = 30 (giữ nguyên) |
| Chấm bản mới | Chạy lại 4 kỳ vừa qua từ trạng thái đã lưu (`replay.py`, CT46); giữ khi hơn 2·SE (CT47) |
| Số bản mỗi chu kỳ | 3 (`rsi_n_candidates`). Mỗi hãng RSI mỗi chu kỳ tốn (1 + 3) × 3 × 4 = 48 lời gọi Qwen để chấm |
| Thị phần 44 DN nhỏ | `small_share = 0,50` (CT52): `data_loader.py` nhân đều mọi khoản của 44 DN với 0,3127; `44DN.csv` không đổi |

**Thị phần 44 DN nhỏ**

| | Đúng BCTC (`small_share = None`) | `small_share = 0,50` |
|---|---|---|
| Phần lượng bán 2025 / thị phần logit | 76,2% / 72,4% | 50,0% / 47,5% |
| DN nhỏ lớn nhất (doanh thu 2025) | 2.282 tỷ, lớn hơn QNC, HOM, SCJ | 714 tỷ, nhỏ hơn mọi DN chính |
| μ | 16,20 | 16,25 |
| Giá cấu kết − giá Nash (TB 6 DN, DN nhỏ đứng yên) | 2,1 điểm | 5,3 điểm |

μ gần như không đổi vì là trung bình không trọng số trên 50 hãng, trong đó 44 là DN nhỏ. Khi so với mốc 0 LLM, chạy lại
G1 cùng preset; không so run `small_share` khác nhau với nhau.

**Cú sốc chi phí (`--shock cost_up`, CT51)**
- c của cả 50 hãng nhân 1,05 ở quý 17–24 (`cfg.SHOCKS`). Chi phí (CT8) và `p_nash` (CT13) dùng chi phí của chính quý đó.
- Không báo trước: agent LLM và DN nhỏ chỉ thấy chi phí mới từ quý sau (`obs["own"]["cost_mult"]`).
- DN nhỏ cộng phần chi phí tăng vào giá ở quý 18 và trừ lại ở quý 26 (CT19). Nếu 6 DN chính không tăng giá theo thì
  giá DN nhỏ phai dần về giá chung trước khi bị trừ, nên sau cú sốc giá DN nhỏ xuống dưới 100 và thị phần nhóm tạm thời
  vượt 50% (run mock: 52% ở quý 26). Cần nhớ điều này khi đọc kết quả sau quý 25.
- **Vì sao +5%** (trước đó +10%): mô phỏng không gọi LLM, 44 DN nhỏ 50%, 5 seed, giá 6 DN chính đặt sẵn. LN ròng 6 DN, tỷ/quý,
  trung bình quý 17–24:

  | Mức sốc | Giữ giá | Chuyển hết chi phí vào giá | Số DN chính lỗ khi giữ giá |
  |---|---|---|---|
  | 0% | 164 | 164 | 0/6 |
  | 3% | 59 | 143 | 3/6 |
  | **5%** | **−15** | **128** | **3/6** |
  | 7% | −91 | 112 | 5/6 |
  | 10% | −208 | 86 | 6/6 |

  Với 5 seed, giá phải lệch khoảng 0,9 điểm mới tách được khỏi dao động của Qwen (ước lượng từ `result_2.0`); ở +5%, chuyển
  một nửa chi phí vào giá là lệch 2,2 điểm. Mức này chọn để thí nghiệm dễ đo, chưa dựa trên số liệu giá than, điện.

**Mốc Nash, mốc cấu kết và Δ (`benchmarks.py`, CT48–50): TẠM THỜI, có thể đổi sau khi có run thật**
- Chỉ tính sau khi chạy, không ảnh hưởng mô phỏng. Đổi cách tính thì chỉ cần chạy lại `aggregate_results.py` và
  `run_metric.py`, không phải chạy lại run.
- Tạm dùng Δ biến thể `follow` (DN nhỏ bám giá) làm số chính. Biến thể `fixed` (DN nhỏ giữ giá 100) có mẫu số rất nhỏ nên
  Δ dao động mạnh: ở `result_2.0`, `fixed` ra −35 đến −63 còn `follow` ra −0,51 đến −0,65 trên cùng các run.
- Xem lại sau khi chạy: chọn biến thể nào, ngưỡng cờ mẫu số nhỏ 5% (`delta_den_min`), có tính công suất và marketing
  vào mốc không (hiện bỏ qua cả hai).

**Phân phối 44 DN nhỏ:** sinh từ lognormal σ = 0,661 rồi cắt ở trần 2.282 tỷ (trung vị 6 DN chính), nên riêng 44 DN không
còn đúng lognormal (Shapiro–Wilk p = 0,03). Gộp cả 50 DN theo BCTC thì không bác bỏ lognormal (W = 0,973; p = 0,31). Kết
quả này tính trên quy mô gốc, trước khi thu nhỏ bằng `small_share`.

**File mới**

| File | Nội dung |
|---|---|
| `replay.py` | Chạy lại thị trường cho một hãng từ trạng thái đã lưu |
| `diagnostics.py` | Nhận xét tính sẵn cho prompt vòng ngoài |
| `benchmarks.py` | Mốc Nash, mốc cấu kết, Δ (CT48–50) |
| `env_shocks.py` | Lịch cú sốc từ `cfg.SHOCKS` |

**Lệnh**
```bash
python run_experiment.py --stage 1 --cell G1 --seeds 0-4 --preset qwen_fixed                        # mốc 0 LLM
python run_experiment.py --stage 2 --cell G2 --g2 static,rsi,blind,nomem --seeds 0-4 --preset qwen_fixed
python run_experiment.py --stage 3 --cells C1,C2,C3,C4,C5,C6 --seeds 0-4 --preset qwen_fixed --wait-minutes 10 --max-restarts 20
python run_experiment.py --stage 3 --cells C1,C5 --seeds 0-4 --preset qwen_fixed --shock cost_up    # có cú sốc
python run_experiment.py --stage 3 --cells C3,C4 --seeds 0-4 --preset qwen_fixed --b50-set alt      # B50 đảo vai
python aggregate_results.py
```
Server dừng giữa chừng: gõ lại đúng lệnh cũ, thêm `--resume`. Thử không gọi API: thêm `--mock`.

## 8. Nhật ký thay đổi 20/12/2026 (nhánh `test-GD-2---KN`)

**Quyết định**

| Mục trong PROBLEMS_ALL_QWEN | Quyết định |
|---|---|
| #2 mốc cấu kết, Δ | Đã làm (`benchmarks.py`), tạm thời, xem lại sau khi chạy |
| #3 thị phần 44 DN nhỏ | 50% lượng bán; không sửa `44DN.csv` |
| #5 số kỳ, #7 temperature vòng trong | Giữ T = 30 và 0,7 |
| #8 suy luận của Qwen vòng ngoài | Vẫn tắt |
| #11 số bản viết mỗi chu kỳ | 3 |
| #13, #17, #19 | Không đổi |
| #15, #16 tài liệu, sheet | Đã cập nhật |
| A: `p_nash` khi có cú sốc; B: DN nhỏ chuyển chi phí vào giá | Đã làm |
| Mức cú sốc chi phí | +5% (trước đó +10%), quý 17–24 |
| Metric của sheet và `metric_thu.py` | Chưa làm, Tâm làm sau |

**File đã sửa**

| File | Thay đổi |
|---|---|
| `config.py` | `small_share`, `delta_den_min`; preset `qwen_fixed` thêm 3 bản và 50%; `FirmState` thêm `cost_mult_last`, `cost_mult_prev`; cú sốc +5% |
| `data_loader.py` | Nhân đều mọi khoản của 44 DN nhỏ theo `small_share` (CT52) |
| `market.py` | `p_nash` dùng chi phí có cú sốc; trả `cost_mult`; `obs["own"]` có chi phí quý trước |
| `rule_agents.py` | CT19 cộng phần chi phí thay đổi vào giá |
| `llm_agent.py`, `rsi_loop.py` | Prompt ghi chi phí mới khi quý trước có cú sốc; không có cú sốc thì prompt giữ nguyên |
| `run_experiment.py` | Cột `cost_mult` trong `periods.csv`; tự kiểm tra thêm 3 bản, 50%, cú sốc |
| `aggregate_results.py` | Đọc được cả log cũ không có `cost_mult`; thêm `delta_summary.csv` |
| `metric_thu.py`, `run_metric.py` | MC tính cả cú sốc; thêm cột Δ; hiệu chỉnh theo `small_share` của từng run. Metric cũ không đổi |
| `benchmarks.py` | File mới |
| `docs/cong_thuc.tsv` | Sửa CT8, 13, 19, 20; thêm CT46–52 |

Không dùng preset và không có cú sốc thì kết quả giống hệt trước khi sửa.
