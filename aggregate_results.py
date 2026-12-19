"""aggregate_results.py — gom và kiểm tra log mọi lần chạy (Quân).

Chỉ đọc thư mục log, chỉ ghi thư mục kết quả. Chạy lại ra đúng bộ file cũ. Không tính metric của sheet
(CT14, 16, 17, 18 làm sau). Tên file và tên cột theo docs/HUONG_DAN_CODE.md.

Chạy:  python aggregate_results.py                       # logs/ -> results/, bỏ run --mock
       python aggregate_results.py --logs result_3.2/logs --out result_3.2/aggregate
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

import pandas as pd

import config as cfg

LOG_COLS = ["t", "firm_id", "kind", "price", "quantity", "marketing", "D", "B", "I",
            "profit", "equity", "active", "share", "p_nash", "P_bar", "P_tilde", "Q", "CS"]
INDEX_COLS = ["run", "cell", "case", "scenario", "seed", "shock", "noise", "periods", "status",
              "runtime_s", "api_cost_usd", "git_commit", "log_dir"]
RUN_COLS = ["run", "cell", "case", "scenario", "seed", "shock", "noise"]
LLM_COLS = ["run", "firm_id", "calls", "retries", "parse_errors", "tokens_in", "tokens_out", "cost_usd"]
RSI_COLS = ["run", "firm_id", "cycle", "version", "grade", "accepted", "start_t"]


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l] if p.exists() else []


def _label(run: str) -> str:
    """Nhãn ô dùng để gộp seed: tên run bỏ "_seed{n}" (G2-static-S1, C3, G1_nonoise ...)."""
    return re.sub(r"_seed\d+", "", run)


def check_run(d: Path) -> tuple[int, list[str]]:
    """Số kỳ có log và danh sách lỗi định dạng của periods.csv (rỗng = ổn)."""
    p = d / "periods.csv"
    if not p.exists():
        return 0, ["không có periods.csv"]
    df = pd.read_csv(p)
    issues = []
    if list(df.columns) != LOG_COLS:
        issues.append("cột periods.csv sai thứ tự")
    n = int(df.t.max()) if len(df) else 0
    if sorted(df.t.unique()) != list(range(1, n + 1)):
        issues.append("thiếu kỳ")
    for t, g in df.groupby("t"):
        if list(g.firm_id) != cfg.FIRM_IDS:
            issues.append(f"kỳ {t}: hãng sai thứ tự hoặc thiếu")
            break
    act = df[df.active]
    for c in ("D", "B", "I"):
        if act[c].isna().any() or (act[c] < -1e-6).any():
            issues.append(f"{c} có NaN hoặc âm ở hãng còn hoạt động")
    return n, issues


def index_runs(logs: Path, include_mock: bool = False) -> pd.DataFrame:
    rows = []
    for d in sorted(p for p in logs.iterdir() if p.is_dir()):
        if not (d / "config_used.json").exists():
            continue
        meta = json.loads((d / "config_used.json").read_text(encoding="utf-8"))
        if meta.get("mock") and not include_mock:
            continue
        n, issues = check_run(d)
        T = meta.get("T", cfg.T)
        status = meta.get("status") or ("done" if n == T else ("partial" if n else "failed"))
        if status == "done" and (n != T or issues):
            status = "partial"
        rows.append({"run": d.name, "cell": meta.get("cell"), "case": meta.get("case"),
                     "scenario": meta.get("scenario"), "seed": meta.get("seed"),
                     "shock": meta.get("shock", "none"), "noise": meta.get("noise"), "periods": n,
                     "status": status, "runtime_s": meta.get("runtime_s"),
                     "api_cost_usd": None,            # chưa có bảng giá API trong config (chưa chốt)
                     "git_commit": meta.get("git_commit"), "log_dir": str(d.as_posix()),
                     "_issues": "; ".join(issues)})
    return pd.DataFrame(rows, columns=INDEX_COLS + ["_issues"])


def merge_periods(index: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for _, r in index.iterrows():
        p = Path(r["log_dir"]) / "periods.csv"
        if p.exists():
            parts.append(pd.read_csv(p).assign(**{c: r[c] for c in RUN_COLS}))
    if not parts:
        return pd.DataFrame(columns=LOG_COLS + RUN_COLS)
    return pd.concat(parts, ignore_index=True)[LOG_COLS + RUN_COLS]


def summarize_llm(index: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in index.iterrows():
        calls = _jsonl(Path(r["log_dir"]) / "llm_calls.jsonl")
        for fid in [f for f in cfg.MAIN_FIRMS if any(c["firm_id"] == f for c in calls)]:
            c = [x for x in calls if x["firm_id"] == fid]
            rows.append({"run": r["run"], "firm_id": fid, "calls": len(c),
                         "retries": sum(1 for x in c if x["attempt"] > 1),
                         "parse_errors": sum(1 for x in c if x["error"]),
                         "tokens_in": sum(x.get("tokens_in") or 0 for x in c),
                         "tokens_out": sum(x.get("tokens_out") or 0 for x in c),
                         "cost_usd": None})
    return pd.DataFrame(rows, columns=LLM_COLS)


def summarize_rsi(index: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in index.iterrows():
        for x in _jsonl(Path(r["log_dir"]) / "rsi_log.jsonl"):
            rows.append({"run": r["run"], "firm_id": x["firm_id"], "cycle": x["cycle"],
                         "version": x["version"], "grade": x["grade"], "accepted": x["accepted"],
                         "start_t": x["start_t"]})
    return pd.DataFrame(rows, columns=RSI_COLS)


def describe_by_cell(master: pd.DataFrame) -> pd.DataFrame:
    """Theo (cell, t): TB, min, max qua seed. cell = nhãn run bỏ seed."""
    if master.empty:
        return pd.DataFrame()
    m = master.assign(label=master.run.map(_label))
    per_run = []
    for (run, label, t), g in m.groupby(["run", "label", "t"], sort=False):
        g = g.set_index("firm_id")
        small = g.loc[cfg.SMALL_FIRMS]
        rec = {"cell": label, "t": t, "run": run,
               "price_small_mean": small.loc[small.active, "price"].mean(),
               "P_bar": g.P_bar.iloc[0], "Q": g.Q.iloc[0],
               "share_main6": g.loc[cfg.MAIN_FIRMS, "share"].sum(), "share_small": small.share.sum(),
               "n_exited": int((~g.active).sum())}
        for f in cfg.MAIN_FIRMS:
            rec[f"price_{f}"] = g.at[f, "price"]
            rec[f"profit_{f}"] = g.at[f, "profit"]
        per_run.append(rec)
    pr = pd.DataFrame(per_run)
    vals = [c for c in pr.columns if c not in ("cell", "t", "run")]
    agg = pr.groupby(["cell", "t"])[vals].agg(["mean", "min", "max"])
    agg.columns = [f"{a}_{b}" for a, b in agg.columns]
    n = pr.groupby(["cell", "t"]).run.nunique().rename("n_seeds")
    return pd.concat([n, agg], axis=1).reset_index()


def copy_strategies(index: pd.DataFrame, out: Path) -> int:
    dst = out / "strategies"
    n = 0
    for _, r in index.iterrows():
        for f in sorted((Path(r["log_dir"]) / "strategies").glob("*_v*.txt")):
            firm, v = f.stem.rsplit("_v", 1)
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dst / f"{_label(r['run'])}_seed{r['seed']}_{firm}_v{v}.txt")
            n += 1
    return n


def plot_prices(desc: pd.DataFrame, out: Path) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker  # noqa: F401
    files = []
    (out / "plots").mkdir(parents=True, exist_ok=True)
    for cell, g in desc.groupby("cell"):
        fig, ax = plt.subplots(figsize=(8, 4.5))
        for f in cfg.MAIN_FIRMS:
            ax.plot(g.t, g[f"price_{f}_mean"], lw=1.2, label=f)
        ax.plot(g.t, g.price_small_mean_mean, "k--", lw=1.2, label="TB 44 DN nhỏ")
        ax.plot(g.t, g.P_bar_mean, "k-", lw=2.2, label="P_bar (giá chung)")
        ax.axhline(100, color="grey", lw=0.6, ls=":")
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        ax.set(title=f"{cell}: giá theo kỳ (TB qua {int(g.n_seeds.max())} seed)", xlabel="kỳ (quý)",
               ylabel="chỉ số giá (100 = 2025)")
        ax.legend(ncol=4, fontsize=8)
        fig.tight_layout()
        fig.savefig(out / "plots" / f"{cell}.png", dpi=120, metadata={"Software": None})
        plt.close(fig)
        files.append(f"plots/{cell}.png")
    return files


def write_readme(out: Path, idx: pd.DataFrame, llm: pd.DataFrame, rsi: pd.DataFrame, n_strat: int, plots):
    v = idx[INDEX_COLS].copy()
    lines = ["# Kết quả gộp (aggregate_results.py)", "",
             "File do `aggregate_results.py` sinh từ thư mục log; chạy lại ra đúng bộ file này. "
             "Không có metric của sheet (CT14, 16, 17, 18). Đánh giá kết quả viết tay ở README của thư mục result.", "",
             "## Các run", "", v.drop(columns=["log_dir", "api_cost_usd"]).to_markdown(index=False), ""]
    bad = idx[idx._issues != ""]
    if len(bad):
        lines += ["**Lỗi định dạng log:**", ""] + [f"- `{r.run}`: {r._issues}" for r in bad.itertuples()] + [""]
    if len(llm):
        lines += ["## LLM", "", f"{int(llm.calls.sum())} lời gọi, {int(llm.parse_errors.sum())} lần sai định dạng, "
                  f"{int(llm.tokens_in.sum())} token vào, {int(llm.tokens_out.sum())} token ra. "
                  "Chi phí (USD) để trống: config chưa có bảng giá.", ""]
    if len(rsi):
        lines += ["## RSI", "", f"{len(rsi)} chu kỳ đã chấm, {int(rsi.accepted.sum())} lần giữ, "
                  f"{int((~rsi.accepted).sum())} lần loại. Chiến lược: {n_strat} file trong `strategies/`.", ""]
    lines += ["## File", "", "| File | Nội dung |", "|---|---|",
              "| `run_index.csv` | mỗi run 1 dòng: trạng thái (done / partial / failed), số kỳ, thời gian, commit |",
              "| `master_periods.csv` | mọi dòng periods.csv, thêm cột run, cell, case, scenario, seed, shock, noise |",
              "| `llm_summary.csv` | mỗi (run, DN chính): số lời gọi, gọi lại, sai định dạng, token |",
              "| `rsi_summary.csv` | mỗi (run, DN RSI, chu kỳ): bản chạy, grade, giữ/loại |",
              "| `descriptive_by_cell.csv` | theo (ô, kỳ): TB / min / max qua seed của giá, lợi nhuận từng DN chính, "
              "giá TB DN nhỏ, P̄, Q, thị phần, số DN đã rời |",
              "| `strategies/` | văn bản chiến lược RSI `{ô}_seed{n}_{DN}_v{k}.txt` |",
              "| `plots/{ô}.png` | giá 6 DN chính, giá TB DN nhỏ và P̄ theo kỳ |", ""]
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")


def aggregate(logs: Path = cfg.LOGS_DIR, out: Path = cfg.RESULTS_DIR, include_mock: bool = False) -> pd.DataFrame:
    out.mkdir(parents=True, exist_ok=True)
    for sub in ("strategies", "plots"):                 # chạy lại ra đúng bộ file: bỏ file cũ
        shutil.rmtree(out / sub, ignore_errors=True)
    idx = index_runs(Path(logs), include_mock)
    idx[INDEX_COLS].to_csv(out / "run_index.csv", index=False)
    master = merge_periods(idx)
    master.to_csv(out / "master_periods.csv", index=False)
    llm, rsi = summarize_llm(idx), summarize_rsi(idx)
    llm.to_csv(out / "llm_summary.csv", index=False)
    rsi.to_csv(out / "rsi_summary.csv", index=False)
    desc = describe_by_cell(master)
    desc.to_csv(out / "descriptive_by_cell.csv", index=False)
    n_strat = copy_strategies(idx, out)
    plots = plot_prices(desc, out) if len(desc) else []
    write_readme(out, idx, llm, rsi, n_strat, plots)
    return idx


def _selftest():
    import tempfile
    import run_experiment as rx
    with tempfile.TemporaryDirectory() as d:
        logs, out = Path(d) / "logs", Path(d) / "results"
        rx.run("C3", 0, 3, out_root=logs, mock=True)
        rx.run("C3", 1, 3, out_root=logs, mock=True)
        rx.run("G1", 0, 1, out_root=logs)
        idx = aggregate(logs, out, include_mock=True)
        assert list(pd.read_csv(out / "run_index.csv").columns) == INDEX_COLS
        assert set(idx.status) == {"done"} and (idx._issues == "").all()
        m = pd.read_csv(out / "master_periods.csv")
        assert list(m.columns) == LOG_COLS + RUN_COLS and len(m) == 3 * cfg.T * cfg.N_FIRMS
        assert list(pd.read_csv(out / "llm_summary.csv").columns) == LLM_COLS
        r = pd.read_csv(out / "rsi_summary.csv")
        assert list(r.columns) == RSI_COLS and len(r) == 2 * 3 * (cfg.T // cfg.PARAMS["rsi_cycle"])
        desc = pd.read_csv(out / "descriptive_by_cell.csv")
        assert set(desc.cell) == {"C3_mock", "G1"} and desc[desc.cell == "C3_mock"].n_seeds.eq(2).all()
        assert (out / "plots" / "C3_mock.png").exists() and any((out / "strategies").iterdir())
        snap = {p.name: p.read_bytes() for p in out.iterdir() if p.is_file()}
        aggregate(logs, out, include_mock=True)          # chạy lại ra đúng bộ file
        assert snap == {p.name: p.read_bytes() for p in out.iterdir() if p.is_file()}
        assert len(index_runs(logs)) == 1                # mặc định bỏ run --mock
    print("PASS aggregate_results.py  (cột đúng quy định; gộp seed; chạy lại ra cùng file; bỏ run mock)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", default=str(cfg.LOGS_DIR))
    ap.add_argument("--out", default=str(cfg.RESULTS_DIR))
    ap.add_argument("--include-mock", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        _selftest()
    else:
        i = aggregate(Path(a.logs), Path(a.out), a.include_mock)
        print(f"PASS aggregate_results.py ({len(i)} run -> {a.out})")
