"""aggregate_results.py — gom và kiểm tra log mọi lần chạy (Quân).

BẢN TỐI GIẢN cho GĐ1 (Mi viết để chạy thử): gộp periods.csv và lập run_index.csv.
Quân bổ sung llm_summary, rsi_summary, descriptive_by_cell, plots, README ở GĐ3.
Chỉ đọc logs/, chỉ ghi results/. Không dùng hàm nào của sheet công thức.
"""
from __future__ import annotations

import json

import pandas as pd

import config as cfg


def index_runs() -> pd.DataFrame:
    rows = []
    for d in sorted(p for p in cfg.LOGS_DIR.iterdir() if p.is_dir()):
        meta = json.loads((d / "config_used.json").read_text()) if (d / "config_used.json").exists() else {}
        n = pd.read_csv(d / "periods.csv")["t"].max() if (d / "periods.csv").exists() else 0
        rows.append({"run": d.name, "cell": meta.get("cell"), "case": meta.get("case"),
                     "scenario": meta.get("scenario"), "seed": meta.get("seed"),
                     "shock": meta.get("shock"), "noise": meta.get("noise"), "periods": n,
                     "status": "done" if n == cfg.T else "partial",
                     "git_commit": meta.get("git_commit")})
    return pd.DataFrame(rows)


def merge_periods(index: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for _, r in index.iterrows():
        df = pd.read_csv(cfg.LOGS_DIR / r["run"] / "periods.csv")
        parts.append(df.assign(run=r["run"], cell=r["cell"], case=r["case"],
                               scenario=r["scenario"], seed=r["seed"], shock=r["shock"],
                               noise=r["noise"]))
    return pd.concat(parts, ignore_index=True)


if __name__ == "__main__":
    cfg.RESULTS_DIR.mkdir(exist_ok=True)
    idx = index_runs()
    idx.to_csv(cfg.RESULTS_DIR / "run_index.csv", index=False)
    merge_periods(idx).to_csv(cfg.RESULTS_DIR / "master_periods.csv", index=False)
    print(f"PASS aggregate_results.py ({len(idx)} run)")
