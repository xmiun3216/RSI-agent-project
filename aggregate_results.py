"""aggregate_results.py — gom, kiểm tra và mô tả log mọi lần chạy.

KHUNG RỖNG. Người phụ trách: Quân. Yêu cầu đầy đủ: docs/HUONG_DAN_CODE.md, mục aggregate_results.py.
Không dùng hàm nào của sheet công thức, không tính metric (metric do Mi và Tâm viết).

Quy định: CHỈ đọc logs/, CHỈ ghi results/. Chạy lại `python aggregate_results.py` phải ra đúng bộ file cũ.
Đầu ra trong results/:
  run_index.csv, master_periods.csv, llm_summary.csv, rsi_summary.csv, descriptive_by_cell.csv,
  strategies/, plots/, README.md
"""
from __future__ import annotations

import pandas as pd

import config as cfg

RUN_INDEX_COLS = ["run", "cell", "case", "scenario", "seed", "shock", "noise", "periods", "status",
                  "runtime_s", "api_cost_usd", "git_commit", "log_dir"]       # status: done / partial / failed
MASTER_EXTRA_COLS = ["run", "cell", "case", "scenario", "seed", "shock", "noise"]  # thêm vào sau cột periods.csv
LLM_SUMMARY_COLS = ["run", "firm_id", "calls", "retries", "parse_errors", "tokens_in", "tokens_out", "cost_usd"]
RSI_SUMMARY_COLS = ["run", "firm_id", "cycle", "version", "grade", "accepted", "start_t"]


def index_runs() -> pd.DataFrame:
    """Mỗi thư mục trong logs/ = 1 dòng, cột RUN_INDEX_COLS (đọc config_used.json + periods.csv)."""
    raise NotImplementedError("TODO(Quân)")


def check_run(run_dir) -> str:
    """Trả "done" (đủ cfg.T kỳ × 50 hãng, đúng cột), "partial" hoặc "failed"."""
    raise NotImplementedError("TODO(Quân)")


def merge_periods(index: pd.DataFrame) -> pd.DataFrame:
    """Nối mọi periods.csv (run status done), giữ nguyên cột gốc, thêm MASTER_EXTRA_COLS. Dạng dài."""
    raise NotImplementedError("TODO(Quân)")


def summarize_llm(index: pd.DataFrame) -> pd.DataFrame:
    """Từ llm_calls.jsonl: mỗi (run, firm) 1 dòng, cột LLM_SUMMARY_COLS."""
    raise NotImplementedError("TODO(Quân)")


def summarize_rsi(index: pd.DataFrame) -> pd.DataFrame:
    """Từ rsi_log.jsonl: mỗi (run, firm, version) 1 dòng, cột RSI_SUMMARY_COLS. Chép strategies/ sang
    results/strategies/{cell}_seed{n}_{firm}_v{k}.txt."""
    raise NotImplementedError("TODO(Quân)")


def describe_by_cell(master: pd.DataFrame) -> pd.DataFrame:
    """Theo (cell, t): trung bình và min–max qua seed của giá từng DN chính, giá TB DN nhỏ, P_bar,
    Q, lợi nhuận từng DN chính, thị phần 6 DN chính và nhóm DN nhỏ, số DN đã rời thị trường."""
    raise NotImplementedError("TODO(Quân)")


def plot_prices(master: pd.DataFrame) -> None:
    """results/plots/{cell}.png: giá theo kỳ của 6 DN chính, giá TB DN nhỏ, P_bar (và p_nash TB 6 DN chính)."""
    raise NotImplementedError("TODO(Quân)")


def write_readme(index: pd.DataFrame) -> None:
    """results/README.md: danh sách run, run bị loại và lý do, tham số đổi giữa chừng (nếu có)."""
    raise NotImplementedError("TODO(Quân)")


if __name__ == "__main__":
    try:
        idx = index_runs()
    except NotImplementedError:
        print("TODO aggregate_results.py (khung rỗng, chưa viết)")
        raise SystemExit(0)
    cfg.RESULTS_DIR.mkdir(exist_ok=True)
    idx.to_csv(cfg.RESULTS_DIR / "run_index.csv", index=False)
    master = merge_periods(idx)
    master.to_csv(cfg.RESULTS_DIR / "master_periods.csv", index=False)
    summarize_llm(idx).to_csv(cfg.RESULTS_DIR / "llm_summary.csv", index=False)
    summarize_rsi(idx).to_csv(cfg.RESULTS_DIR / "rsi_summary.csv", index=False)
    describe_by_cell(master).to_csv(cfg.RESULTS_DIR / "descriptive_by_cell.csv", index=False)
    plot_prices(master)
    write_readme(idx)
    assert list(idx.columns) == RUN_INDEX_COLS
    assert list(master.columns)[-len(MASTER_EXTRA_COLS):] == MASTER_EXTRA_COLS
    print(f"PASS aggregate_results.py ({len(idx)} run)")
