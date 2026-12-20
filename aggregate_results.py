"""aggregate_results.py — gom và kiểm tra log mọi lần chạy (Quân).

Chỉ đọc thư mục log, chỉ ghi thư mục kết quả. Chạy lại ra đúng bộ file cũ. Không tính metric của sheet
(CT14, 16, 17, 18 làm sau). Tên file và tên cột theo docs/HUONG_DAN_CODE.md.

Thêm 19/12/2026 (PROBLEMS_ALL_QWEN.md #1, #6, #7, #15, #21; CHƯA CHỐT): run_index.csv thêm cột nhánh, preset,
bộ B50, ép giá, T, model viết lại / model server, thời điểm, số lời gọi chạy lại; llm_summary.csv thêm lời gọi chạy
lại; file mới replay_summary.csv (chấm bằng chạy lại) và cell_summary.csv (TB, SE, KTC 95% qua seed của từng ô).
Thêm 20/12/2026: cột cost_mult của periods.csv; delta_summary.csv (#2, CT50). Metric khác của sheet vẫn không tính ở đây.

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

import benchmarks
import config as cfg

LOG_COLS = ["t", "firm_id", "kind", "price", "quantity", "marketing", "D", "B", "I",
            "profit", "equity", "active", "share", "p_nash", "P_bar", "P_tilde", "Q", "CS", "cost_mult"]
OLD_LOG_COLS = LOG_COLS[:-1]          # log trước 20/12/2026 chưa có cost_mult (coi là 1: không có cú sốc)
INDEX_COLS = ["run", "cell", "case", "scenario", "seed", "shock", "noise", "periods", "status",
              "runtime_s", "api_cost_usd", "git_commit", "log_dir",
              "arm", "preset", "b50_set", "deviate", "T", "rewrite_model", "server_models", "started_at",
              "replay_calls"]
RUN_COLS = ["run", "cell", "case", "scenario", "seed", "shock", "noise"]
LLM_COLS = ["run", "firm_id", "calls", "retries", "parse_errors", "tokens_in", "tokens_out", "cost_usd",
            "replay_calls", "replay_tokens_in", "replay_tokens_out"]
RSI_COLS = ["run", "firm_id", "cycle", "version", "grade", "accepted", "start_t"]
REPLAY_COLS = ["run", "firm_id", "cycle", "start_t", "end_t", "window_start", "live_profit_mean", "base",
               "base_mean", "base_se", "n_candidates", "chosen", "chosen_mean", "chosen_se", "diff", "threshold",
               "accepted"]
DELTA_COLS = ["run", "cell", "seed", "firm_id", "variant", "delta", "den_small", "profit", "profit_nash",
              "profit_joint", "price_minus_100"]
CELL_COLS = ["cell", "n_seeds", "variable", "mean", "se", "ci95_low", "ci95_high"]
# t(0,975; df) cho KTC 95% qua seed; df > 30 dùng 1,96
_T975 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145, 2.131,
         2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042]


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
    if list(df.columns) not in (LOG_COLS, OLD_LOG_COLS):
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
                     "arm": meta.get("g2_step"), "preset": meta.get("preset"), "b50_set": meta.get("b50_set"),
                     "deviate": ("{}@{}".format(*meta["deviate"]) if meta.get("deviate") else None),
                     "T": T, "rewrite_model": meta.get("rewrite_model"),
                     "server_models": ";".join(meta.get("server_models") or []) or None,
                     "started_at": meta.get("started_at"), "replay_calls": meta.get("replay_calls"),
                     "_issues": "; ".join(issues)})
    return pd.DataFrame(rows, columns=INDEX_COLS + ["_issues"])


def merge_periods(index: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for _, r in index.iterrows():
        p = Path(r["log_dir"]) / "periods.csv"
        if p.exists():
            df = pd.read_csv(p)
            if "cost_mult" not in df:
                df["cost_mult"] = 1.0
            parts.append(df.assign(**{c: r[c] for c in RUN_COLS}))
    if not parts:
        return pd.DataFrame(columns=LOG_COLS + RUN_COLS)
    return pd.concat(parts, ignore_index=True)[LOG_COLS + RUN_COLS]


def summarize_llm(index: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in index.iterrows():
        calls = _jsonl(Path(r["log_dir"]) / "llm_calls.jsonl")
        reps = _jsonl(Path(r["log_dir"]) / "replay_calls.jsonl")
        for fid in [f for f in cfg.MAIN_FIRMS if any(c["firm_id"] == f for c in calls)]:
            c = [x for x in calls if x["firm_id"] == fid]
            rc = [x for x in reps if x["firm_id"] == fid]
            rows.append({"run": r["run"], "firm_id": fid, "calls": len(c),
                         "retries": sum(1 for x in c if x["attempt"] > 1),
                         "parse_errors": sum(1 for x in c if x["error"]),
                         "tokens_in": sum(x.get("tokens_in") or 0 for x in c),
                         "tokens_out": sum(x.get("tokens_out") or 0 for x in c),
                         "cost_usd": None, "replay_calls": len(rc),
                         "replay_tokens_in": sum(x.get("tokens_in") or 0 for x in rc),
                         "replay_tokens_out": sum(x.get("tokens_out") or 0 for x in rc)})
    return pd.DataFrame(rows, columns=LLM_COLS)


def summarize_rsi(index: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in index.iterrows():
        for x in _jsonl(Path(r["log_dir"]) / "rsi_log.jsonl"):
            rows.append({"run": r["run"], "firm_id": x["firm_id"], "cycle": x["cycle"],
                         "version": x["version"], "grade": x["grade"], "accepted": x["accepted"],
                         "start_t": x["start_t"]})
    return pd.DataFrame(rows, columns=RSI_COLS)


def summarize_replay(index: pd.DataFrame) -> pd.DataFrame:
    """#1: mỗi lần chấm bằng chạy lại: grade bản tốt nhất, bản mới được chọn, hiệu, ngưỡng k·SE, giữ hay không."""
    rows = []
    for _, r in index.iterrows():
        for x in _jsonl(Path(r["log_dir"]) / "rsi_replay.jsonl"):
            ch = next((c for c in x["candidates"] if c["version"] == x["chosen"]), {"mean": None, "se": None})
            rows.append({"run": r["run"], "firm_id": x["firm_id"], "cycle": x["cycle"], "start_t": x["start_t"],
                         "end_t": x["end_t"], "window_start": x["window_start"],
                         "live_profit_mean": x["live_profit_mean"], "base": x["base"], "base_mean": x["base_mean"],
                         "base_se": x["base_se"], "n_candidates": len(x["candidates"]), "chosen": x["chosen"],
                         "chosen_mean": ch["mean"], "chosen_se": ch["se"], "diff": x["diff"],
                         "threshold": x["threshold"], "accepted": x["accepted"]})
    return pd.DataFrame(rows, columns=REPLAY_COLS)


def summarize_cells(master: pd.DataFrame) -> pd.DataFrame:
    """#7: mỗi run 1 giá trị (TB theo kỳ), rồi TB, SE, KTC 95% (phân phối t) qua các seed của cùng ô.
    Đây chỉ là thống kê mô tả, không phải metric của sheet."""
    if master.empty:
        return pd.DataFrame(columns=CELL_COLS)
    m = master.assign(label=master.run.map(_label))
    main = m[m.firm_id.isin(cfg.MAIN_FIRMS)]
    per_run = []
    for (run, label), g in m.groupby(["run", "label"], sort=False):
        gm = main[main.run == run]
        act = gm[gm.active]
        byt = g.drop_duplicates("t")
        rec = {"label": label, "P_bar": byt.P_bar.mean(), "Q": byt.Q.mean(), "CS": byt.CS.mean(),
               "price_main_mean": act.price.mean(),
               "price_main_at_100_share": float((act.price.round(6) == 100.0).mean()) if len(act) else float("nan"),
               "share_small": g[g.firm_id.isin(cfg.SMALL_FIRMS)].groupby("t").share.sum().mean()}
        for f in cfg.MAIN_FIRMS:
            rec[f"profit_{f}"] = gm[gm.firm_id == f].profit.mean()
        per_run.append(rec)
    pr = pd.DataFrame(per_run)
    out = []
    for label, g in pr.groupby("label", sort=True):
        n = len(g)
        for var in [c for c in pr.columns if c != "label"]:
            x = g[var].dropna()
            mean = float(x.mean()) if len(x) else float("nan")
            se = float(x.std(ddof=1) / len(x) ** 0.5) if len(x) > 1 else float("nan")
            tc = _T975[len(x) - 2] if 2 <= len(x) <= 31 else 1.96
            out.append({"cell": label, "n_seeds": n, "variable": var, "mean": mean, "se": se,
                        "ci95_low": mean - tc * se, "ci95_high": mean + tc * se})
    return pd.DataFrame(out, columns=CELL_COLS)


def summarize_delta(index: pd.DataFrame, master: pd.DataFrame) -> pd.DataFrame:
    """#2, CT50: Δ theo lợi nhuận của từng DN chính và cả nhóm "6DN", mỗi run, 2 biến thể DN nhỏ (benchmarks.py).
    Mốc tính theo small_share trong config_used.json của run đó."""
    rows = []
    for _, r in index.iterrows():
        g = master[(master.run == r["run"]) & master.firm_id.isin(cfg.MAIN_FIRMS)]
        if g.empty:
            continue
        meta = json.loads((Path(r["log_dir"]) / "config_used.json").read_text(encoding="utf-8"))
        wide = {c: g.pivot(index="t", columns="firm_id", values=c)[cfg.MAIN_FIRMS].to_numpy(float) for c in ("price", "B")}
        cm = g.groupby("t").cost_mult.first().to_numpy(float)
        rows += [{"run": r["run"], "cell": _label(r["run"]), "seed": r["seed"], **x}
                 for x in benchmarks.delta(wide["price"], wide["B"], cm, meta.get("PARAMS"))]
    return pd.DataFrame(rows, columns=DELTA_COLS)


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


def write_readme(out: Path, idx: pd.DataFrame, llm: pd.DataFrame, rsi: pd.DataFrame, n_strat: int, plots,
                 rep: pd.DataFrame | None = None):
    rep = rep if rep is not None else pd.DataFrame(columns=REPLAY_COLS)
    v = idx[INDEX_COLS].copy()
    lines = ["# Kết quả gộp (aggregate_results.py)", "",
             "File do `aggregate_results.py` sinh từ thư mục log; chạy lại ra đúng bộ file này. "
             "Ngoài Δ (CT50), không có metric của sheet (CT14, 16, 17, 18). Đánh giá kết quả viết tay ở README của thư mục result.", "",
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
    if len(rep):
        lines += ["## Chấm bằng chạy lại", "", f"{len(rep)} lần chấm, {int(rep.accepted.sum())} bản mới được giữ "
                  f"(hiệu > ngưỡng k·SE), {int((~rep.accepted).sum())} bị loại. Chi tiết: `replay_summary.csv`.", ""]
    lines += ["## File", "", "| File | Nội dung |", "|---|---|",
              "| `run_index.csv` | mỗi run 1 dòng: trạng thái (done / partial / failed), số kỳ, thời gian, commit |",
              "| `master_periods.csv` | mọi dòng periods.csv, thêm cột run, cell, case, scenario, seed, shock, noise |",
              "| `llm_summary.csv` | mỗi (run, DN chính): số lời gọi, gọi lại, sai định dạng, token |",
              "| `rsi_summary.csv` | mỗi (run, DN RSI, chu kỳ): bản chạy, grade, giữ/loại |",
              "| `descriptive_by_cell.csv` | theo (ô, kỳ): TB / min / max qua seed của giá, lợi nhuận từng DN chính, "
              "giá TB DN nhỏ, P̄, Q, thị phần, số DN đã rời |",
              "| `replay_summary.csv` | mỗi lần chấm bằng chạy lại (#1): grade bản tốt nhất, bản mới, hiệu, ngưỡng, giữ/loại |",
              "| `cell_summary.csv` | mỗi (ô, biến): TB, SE, KTC 95% qua seed của giá trị TB theo kỳ mỗi run |",
              "| `delta_summary.csv` | mỗi (run, DN chính hoặc 6DN, biến thể DN nhỏ): Δ theo lợi nhuận (CT50), mốc Nash và "
              "cấu kết (VND/quý), cờ mẫu số nhỏ, điểm giá so với 100 |",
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
    rep = summarize_replay(idx)
    rep.to_csv(out / "replay_summary.csv", index=False)
    summarize_cells(master).to_csv(out / "cell_summary.csv", index=False)
    summarize_delta(idx, master).to_csv(out / "delta_summary.csv", index=False)
    desc = describe_by_cell(master)
    desc.to_csv(out / "descriptive_by_cell.csv", index=False)
    n_strat = copy_strategies(idx, out)
    plots = plot_prices(desc, out) if len(desc) else []
    write_readme(out, idx, llm, rsi, n_strat, plots, rep)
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
        cs = pd.read_csv(out / "cell_summary.csv")
        assert list(cs.columns) == CELL_COLS
        pb = cs[(cs.cell == "C3_mock") & (cs.variable == "P_bar")].iloc[0]
        assert pb.n_seeds == 2 and pb.ci95_low <= pb["mean"] <= pb.ci95_high
        one = pd.read_csv(out / "master_periods.csv").query("run == 'C3_seed0_mock'")
        assert abs(cs[(cs.cell == "C3_mock") & (cs.variable == "P_bar")]["mean"].iloc[0]
                   - (one.drop_duplicates("t").P_bar.mean()
                      + pd.read_csv(out / "master_periods.csv").query("run == 'C3_seed1_mock'")
                      .drop_duplicates("t").P_bar.mean()) / 2) < 1e-9
        ds = pd.read_csv(out / "delta_summary.csv")
        assert list(ds.columns) == DELTA_COLS and len(ds) == 3 * 2 * 7 and ds[ds.firm_id == "6DN"].delta.notna().all()
        old = Path(d) / "old"                             # log cũ chưa có cost_mult: vẫn đọc được, coi là 1
        shutil.copytree(logs / "G1_seed0", old / "G1_seed0")
        pd.read_csv(old / "G1_seed0/periods.csv").drop(columns="cost_mult").to_csv(old / "G1_seed0/periods.csv", index=False)
        assert (aggregate(old, Path(d) / "old_out")._issues == "").all()
        assert (pd.read_csv(Path(d) / "old_out/master_periods.csv").cost_mult == 1.0).all()
        # preset qwen_fixed: bảng chạy lại, nhãn ô riêng, cột mới của run_index
        rx.run("C3", 0, 3, out_root=logs, mock=True, preset="qwen_fixed", overrides={"T": 8})
        idx = aggregate(logs, out, include_mock=True)
        rep = pd.read_csv(out / "replay_summary.csv")
        assert list(rep.columns) == REPLAY_COLS and len(rep) == 3 and set(rep.firm_id) == set(cfg.RSI_FIRMS_B50)
        ri = pd.read_csv(out / "run_index.csv").set_index("run")
        assert ri.at["C3-qwen_fixed_seed0_mock", "preset"] == "qwen_fixed" and ri.at["C3-qwen_fixed_seed0_mock", "T"] == 8
        assert ri.at["C3-qwen_fixed_seed0_mock", "rewrite_model"].startswith("qwen:")
        assert ri.at["C3-qwen_fixed_seed0_mock", "replay_calls"] == pd.read_csv(out / "llm_summary.csv").query(
            "run == 'C3-qwen_fixed_seed0_mock'").replay_calls.sum() > 0
        assert "C3-qwen_fixed_mock" in set(pd.read_csv(out / "cell_summary.csv").cell)
    print("PASS aggregate_results.py  (cột đúng quy định; gộp seed; chạy lại ra cùng file; bỏ run mock; "
          "KTC 95% qua seed; bảng chấm bằng chạy lại; nhãn preset)")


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
