# Kế hoạch chạy model và phân công code

Bản đầy đủ nằm ở Claude Doc "Kế hoạch chạy model và PCCV code"; file này là bản rút gọn cho repo.

## Phân công

| Người | File | Cần xong trước |
|---|---|---|
| Mi | `config.py`, `market.py`, `rule_agents.py` | GĐ1 |
| Tâm | `data_loader.py`, `calibration.py` | Hết GĐ1 |
| Nguyên | `llm_agent.py`, `rsi_loop.py` | GĐ2 |
| Quân | `run_experiment.py`, `env_shocks.py`, `aggregate_results.py` | GĐ2 (C1–C6), trước GĐ3 (sốc), GĐ3 (tổng hợp) |

Từ GĐ3: Quân và Nguyên chạy chính thức và tổng hợp kết quả; Mi và Tâm viết metric.

## Ba giai đoạn và tiêu chí qua cửa

### GĐ1 — 0 LLM
50 hãng chạy luật: 44 DN nhỏ theo `SmallFirmRule` (CT19), 6 DN chính theo `MainFirmDummy` (p = 100, m = m0,
sản xuất bằng lượng bán kỳ trước).

- [x] Chạy đủ 20 kỳ không lỗi, không NaN, không số âm ở D, B, I.
- [x] Tắt nhiễu, giữ p = 100: thị phần kỳ 1 khớp 2025.
- [x] Tổng lượng bán mỗi kỳ = M·S_t·(1 − s0) khi không thiếu hàng.
- [x] Lợi nhuận kỳ 1 của mỗi DN chính = (doanh thu − giá vốn − chi phí bán hàng − quản lý) 2025 / 4.
- [x] Giá DN nhỏ ổn định trong 20 kỳ.
- [x] Hai lần chạy cùng seed cho `periods.csv` giống hệt.

### GĐ2 — 1 LLM
HT1 do Qwen điều hành, 49 hãng còn lại chạy luật. Bước 1: `StaticLLMAgent` ở S1 rồi S2. Bước 2: `RSIAgent` ở S1.
Chạy `mock=True` trước khi gọi API thật.

- [ ] Parse thành công ≥ 99% sau retry; quá 10 lần lỗi thì dừng run và ghi lỗi.
- [ ] `llm_calls.jsonl`, `rsi_log.jsonl` đủ trường.
- [ ] Claude viết lại chiến lược ≥ 1 lần; luật quay lại bản cũ chạy đúng.
- [ ] Ghi thời gian và chi phí API của 1 run để tính số seed ở GĐ3.
- [ ] Xem giá HT1 có ổn định trong 20 kỳ không; nếu không, nhóm quyết định có tăng T.

Cần chốt trước GĐ2: 3 DN dùng RSI ở B50, grade của RSI, độ dài chu kỳ RSI.

### GĐ3 — 6 LLM
6 ô C1–C6 × ≥ 3 seed, lịch sốc `none`. Ba lịch sốc (`demand_drop`, `cost_up`, `high_noise`, đều từ kỳ 9)
là phần chạy thêm nếu còn thời gian.

- [ ] Đủ 6 ô × số seed đã chốt, mỗi thư mục log đủ file.
- [ ] Bộ file trong `results/` qua kiểm tra và bàn giao cho Mi và Tâm.

## Tổng hợp kết quả (Quân, Nguyên — `aggregate_results.py`)

Chỉ đọc `logs/`, chỉ ghi `results/`; chạy lại bằng 1 lệnh ra đúng bộ file cũ.

1. `run_index.csv`: mỗi run 1 dòng (cell, case, scenario, seed, lịch sốc, trạng thái, số kỳ, thời gian, chi phí, commit).
2. Kiểm tra từng run: đủ 50 × T dòng, không NaN, B ≤ Cung, I ≥ 0, giá trong biên, `config_used.json` khớp ô.
3. `master_periods.csv`: nối mọi `periods.csv` + cell, case, scenario, seed, lịch sốc.
4. `llm_summary.csv`, `rsi_summary.csv`, `strategies/`.
5. `descriptive_by_cell.csv` và `plots/` (giá theo kỳ mỗi ô) — mô tả nhanh, không phải metric.
6. `README.md`: run bị loại và lý do, tham số đổi giữa chừng.
