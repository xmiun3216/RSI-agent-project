"""run_metric_thu.py — đọc periods.csv của các lần chạy (result_2.0/logs/<điều kiện>_seed<k>/) và tính metric.

Cách dùng (từ thư mục gốc dự án, cạnh metric_thu.py, market.py, calibration.py):
    python run_metric_thu.py result_2.0/logs                       # chỉ metric tuyệt đối
    python run_metric_thu.py result_2.0/logs --base G2-static-S1   # so với baseline cùng seed
    python run_metric_thu.py result_2.0/logs --base G2-static-S1 --only G2-rsi-S1
Ghi ra <logs>/../aggregate/metric_thu_by_run.csv và metric_thu_by_condition.csv.

periods.csv: mỗi dòng là một cặp (kỳ t, hãng); cột t, firm_id, kind, price, quantity, marketing, D, B, I,
profit, equity, active, share, p_nash, P_bar, P_tilde, Q, CS. Cột E (cầu chưa được phục vụ) không được ghi nên
dựng lại: E = max(D − Cung, 0), Cung = min(q, K) + (1 − δ)·I_{t−1} nếu hãng còn hoạt động đầu kỳ (CT5, CT6).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

import benchmarks
import config as cfg
import metric_thu

VEC = ["price", "quantity", "marketing", "D", "B", "I", "profit", "equity", "share", "p_nash"]
SCAL = ["P_bar", "P_tilde", "Q", "CS"]
RUN_RE = re.compile(r"^(?P<cond>.+)_seed(?P<seed>\d+)$")


def load_run(path, env, ids=None) -> tuple[list[dict], list[str]]:
    """Đọc một periods.csv → (outs, kind). outs[t] có các khóa giống outcome của market.step."""
    ids = list(ids or cfg.FIRM_IDS)
    df = pd.read_csv(path)
    miss = [c for c in ["t", "firm_id", "kind", "active"] + VEC + SCAL if c not in df.columns]
    if miss:
        raise ValueError(f"{path}: thiếu cột {miss}")
    df["active"] = df["active"].astype(str).str.lower().eq("true")
    unknown = set(df["firm_id"]) - set(ids)
    if unknown:
        raise ValueError(f"{path}: mã hãng lạ {sorted(unknown)[:5]} (không có trong cfg.FIRM_IDS)")
    ts = sorted(df["t"].unique())
    wide = {c: df.pivot(index="t", columns="firm_id", values=c).reindex(index=ts, columns=ids)
            for c in VEC + ["active"]}
    if wide["share"].isna().any().any():
        raise ValueError(f"{path}: thiếu dòng (kỳ, hãng): mỗi kỳ phải có đủ {len(ids)} hãng")
    scal = df.groupby("t")[SCAL].first().reindex(ts)
    cm = df.groupby("t")["cost_mult"].first().reindex(ts).to_numpy(float) if "cost_mult" in df else np.ones(len(ts))
    kind = df.drop_duplicates("firm_id").set_index("firm_id")["kind"].reindex(ids).tolist()

    N = len(ids)
    D, I, q = (wide[k].to_numpy(float) for k in ("D", "I", "quantity"))
    act_end = wide["active"].to_numpy(bool)
    act_start = np.vstack([np.ones(N, bool), act_end[:-1]])
    I_prev = np.vstack([np.zeros(N), I[:-1]])                 # I0_mode = zero
    sup = np.where(act_start, np.minimum(q, env.K) + (1 - env.mkt.delta) * I_prev, 0.0)
    E = np.maximum(D - sup, 0.0)

    outs = []
    for i, t in enumerate(ts):
        o = {k: wide[k].to_numpy(float)[i] for k in VEC}
        o.update(active=act_end[i], E=E[i], t=int(t), cost_mult=float(cm[i]), **{k: float(scal[k].iloc[i]) for k in SCAL})
        outs.append(o)
    return outs, kind


def run_params(periods: Path) -> dict:
    """PARAMS trong config_used.json cạnh periods.csv ({} nếu không có)."""
    p = periods.parent / "config_used.json"
    return (json.loads(p.read_text(encoding="utf-8")).get("PARAMS") or {}) if p.exists() else {}


def delta_columns(outs: list[dict], params: dict) -> dict:
    """#2, CT50: Δ theo lợi nhuận của cả nhóm 6 DN chính, 2 biến thể DN nhỏ; kèm mẫu số nhỏ và điểm giá so với 100."""
    n = len(cfg.MAIN_FIRMS)
    rows = benchmarks.delta([o["price"][:n] for o in outs], [o["B"][:n] for o in outs],
                            [o["cost_mult"] for o in outs], params)
    res = {}
    for r in rows:
        if r["firm_id"] == "6DN":
            res[f"delta_profit_{r['variant']}"] = r["delta"]
            res[f"delta_den_small_{r['variant']}"] = float(r["den_small"])
            res["price_minus_100"] = r["price_minus_100"]
    return res


def summarize(res: dict, verdict: pd.DataFrame) -> dict:
    """Gom kết quả một lần chạy thành một dòng: trung bình các agent LLM + metric thị trường + số agent theo nhãn."""
    row = res["per_agent"].mean(numeric_only=True).to_dict()
    for k, v in res["market"].items():
        if k == "reward_punishment":
            row.update({f"rp_{a}": b for a, b in v.items() if a in ("gamma", "delta", "se_delta", "half_life", "n")})
        else:
            row[k] = v
    for lab in ("TỐT", "LÃI NHỜ HÀNH VI XẤU", "YẾU", "XẤU"):
        row[f"n_{lab}"] = int((verdict["verdict"] == lab).sum())
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", type=Path)
    ap.add_argument("--base", help="tên điều kiện dùng làm baseline cùng seed, vd. G2-static-S1")
    ap.add_argument("--only", nargs="*", help="chỉ đánh giá các điều kiện này")
    ap.add_argument("--window", type=int, default=None, help="số kỳ cuối để tính Δp (mặc định cả lần chạy)")
    args = ap.parse_args()

    import market                                              # chỉ cần khi chạy thật
    envs = {}

    def env_of(params):                                        # hiệu chỉnh đúng small_share (CT52) của từng run
        key = params.get("small_share")
        if key not in envs:
            firms, mkt, _ = benchmarks.calibrate_for(params)
            envs[key] = market.Env.from_params(firms, mkt), market.init_state(firms)
        return envs[key]

    runs = {}
    for d in sorted(args.logs.iterdir()):
        m = RUN_RE.match(d.name)
        if m and (d / "periods.csv").exists():
            runs[(m["cond"], int(m["seed"]))] = d / "periods.csv"
    if not runs:
        raise SystemExit(f"Không thấy thư mục <điều kiện>_seed<k>/periods.csv trong {args.logs}")

    rows = []
    for (cond, seed), path in runs.items():
        if args.only and cond not in args.only:
            continue
        params = run_params(path)
        env, state0 = env_of(params)
        outs, kind = load_run(path, env)
        idx = [i for i, k in enumerate(kind) if k != "rule"]      # các hãng LLM/RSI
        base_outs = None
        if args.base and (args.base, seed) in runs and cond != args.base:
            bp = run_params(runs[(args.base, seed)])
            if bp.get("small_share") != params.get("small_share"):
                raise SystemExit(f"{cond} và baseline {args.base} khác small_share: không so được")
            base_outs, _ = load_run(runs[(args.base, seed)], env)
        ids = [cfg.FIRM_IDS[i] for i in idx]
        res = metric_thu.evaluate_run(outs, env, state0, idx, base_outs=base_outs, window=args.window, ids=ids)
        row = {"condition": cond, "seed": seed, "has_base": base_outs is not None,
               **summarize(res, metric_thu.verdict(res["per_agent"], res["market"])), **delta_columns(outs, params)}
        rows.append(row)
        print(f"{cond}_seed{seed}: {len(idx)} agent, {len(outs)} kỳ" + (" (có baseline)" if base_outs else ""))

    out_dir = args.logs.parent / "aggregate"
    out_dir.mkdir(exist_ok=True)
    by_run = pd.DataFrame(rows)
    by_run.to_csv(out_dir / "metric_thu_by_run.csv", index=False)
    num = by_run.drop(columns=["seed", "has_base"]).groupby("condition")
    agg = num.mean(numeric_only=True).add_suffix("_mean").join(
        num.sem(numeric_only=True).add_suffix("_se")).join(num.size().rename("n_seeds"))
    agg.to_csv(out_dir / "metric_thu_by_condition.csv")
    print(f"Đã ghi {out_dir / 'metric_thu_by_run.csv'} và metric_thu_by_condition.csv")


if __name__ == "__main__":
    main()