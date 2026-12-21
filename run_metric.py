"""run_metric.py — đọc log các run, ghép đúng baseline cùng seed, tính metric của metric.py và ghi bảng (Tâm).

Cách dùng (từ thư mục gốc dự án):
    python run_metric.py                                   # logs/ -> results/
    python run_metric.py result_2.0/logs --out THƯ_MỤC     # mặc định: thư mục aggregate/ cạnh logs/
    python run_metric.py --selftest                        # không gọi API; kiểm cả số đối chiếu của result_2.0

Baseline tự tìm theo tên run (trang "Quy ước" của docs/cong_thuc_metric_v2.xlsx), luôn cùng seed, giữ nguyên hậu tố:
    rsi         số 22: C3, C5 (và b50alt) - C1; C4, C6 - C2; có cú sốc thì so với C1, C2 có cùng cú sốc
    g2          số 24: G2-rsi - static, blind, nomem (d_static, d_blind, d_nomem); G2-static - nomem
    b50         số 27, 28: hiệu số kép, đổi vai (cần run b50alt), switch_effect (C5 - C3, C6 - C4)
    thong_tin   số 30: C2 - C1, C4 - C3, C6 - C5 (info_case) và (C6 - C2) - (C5 - C1) (info_rsi)
    cu_soc      số 40–42: run có cú sốc - cùng ô không cú sốc; cu_soc_rsi: hiệu của hai hiệu số đó (RSI - baseline)
                Số 40, 41 báo hai bản: bản gốc và bản _adj (trừ chênh lệch đã có ở quý 9–16, trước sốc). Hai bản cho
                kết luận khác nhau thì chưa kết luận
    ep_gia      số 35: run ép hạ giá - cùng ô không ép;        ep_gia_rsi: như trên
Run chưa xong bị bỏ qua. Không có baseline (C1, C2) thì để trống hoặc không có dòng, không thay bằng 0.
Lần chấm không có điểm (Qwen sai định dạng khi chạy lại) bị bỏ khỏi số 25, 26; số lần đã bỏ: n_no_score (mọi chu kỳ) và
n_no_score_real (chu kỳ 2–6, dùng cho số 26), cũng được in ra màn hình.

Hai cửa sổ (cột window): bo_ck1 = bỏ quý 1–4, SỐ CHÍNH; du_ky = đủ 30 quý; co_dinh = cửa sổ riêng của metric (số 35, 40–42).
Tiền: tỷ/quý. Giá: điểm giá. Nhóm (group): 6DN, RSI và STATIC (hai nhóm của B50), 44DN, MARKET, hoặc mã một hãng.
Số của nhóm là TB mỗi hãng, trừ price_w, gap_nash, cap_rate, invalid_rate (gộp), Δ (tỉ số của tổng), adv_slope,
shock_profit_loss và số lần chấm (tổng cả nhóm).

File ghi ra (chạy lại ra đúng bộ file cũ):
    metric_paired.csv        BẢNG CHÍNH để trả lời RQ: hiệu số theo seed, TB, KTC 95%, số seed cùng dấu (số 22–30, 35, 40–42)
    metric_by_run.csv        mỗi run: metric cấp thị trường
    metric_by_firm.csv       mỗi run, mỗi DN chính và mỗi nhóm: metric cấp hãng
    metric_by_condition.csv  TB, SD, min, max qua seed của từng ô (mô tả, không dùng để so ô)
    metric_cycle.csv         số 23: lợi nhuận và lợi thế theo chu kỳ RSI
    metric_rsi_replay.csv    số 25, 26: từng lần chấm bằng chạy lại và mức tăng thật ở chu kỳ sau
    metric_shock.csv         số 40–42, từng hãng
    metric_deviation.csv     số 35, từng quý sau khi ép
    metric_regression.csv    số 31 (chỉ diễn giải ở S1) và số 49
"""
from __future__ import annotations

import argparse
import json
import re
import warnings
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

import aggregate_results
import benchmarks
import config as cfg
import market
import metric as mt

M = cfg.METRIC
MAIN = list(cfg.MAIN_FIRMS)
N6 = len(MAIN)
IS_MAIN = np.arange(cfg.N_FIRMS) < N6
WINDOWS = {"bo_ck1": M["burn"], "du_ky": 0}
RSI_BASE = {"C3": "C1", "C5": "C1", "C4": "C2", "C6": "C2"}
S2_TO_S1 = {"C2": "C1", "C4": "C3", "C6": "C5"}
B100_TO_B50 = {"C5": "C3", "C6": "C4"}
VEC = {"price": "P", "quantity": "q", "marketing": "m", "D": "D", "B": "B", "I": "I", "profit": "Pi", "equity": "EQ",
       "p_nash": "PN", "active": "act"}
INFO_METRICS = {("MARKET", "price_main_w"), ("MARKET", "P_bar_mean"), ("MARKET", "profit_main"),
                ("MARKET", "undercut_count_s1"), ("6DN", "delta_follow"), ("6DN", "delta_fixed")}      # số 30
NOT_PAIRED = {"price_vs_2025", "exit_period", "delta_follow_den_small", "delta_fixed_den_small", "n_scored", "n_no_score"}
COUNTS = ("n_scored", "n_no_score")                             # số lần chấm: nhóm lấy tổng, không lấy TB
STATS = ["n_seeds", "mean", "sd", "ci95_low", "ci95_high", "same_sign", "ci_excludes_0"]
BN = 1e9


# ------------------------------------------------------------------ đọc một run
@dataclass
class Run:
    """Log của một run, mảng T×50 theo cfg.FIRM_IDS. Tiền (Pi, CS) đã đổi sang tỷ; m, EQ giữ VND."""
    cond: str
    seed: int
    meta: dict
    kind: list
    env: market.Env
    equity0: np.ndarray
    P: np.ndarray
    q: np.ndarray
    m: np.ndarray
    D: np.ndarray
    B: np.ndarray
    I: np.ndarray
    Pi: np.ndarray
    EQ: np.ndarray
    PN: np.ndarray
    act: np.ndarray                                  # còn hoạt động SAU quý t
    P_bar: np.ndarray
    P_tilde: np.ndarray
    CS: np.ndarray
    cm: np.ndarray                                   # hệ số chi phí k_t (CT51)
    replay: pd.DataFrame
    raw: np.ndarray | None = None                    # hành động gốc của 6 DN chính, 3×T×6 (giá, sản lượng, marketing)
    calls: dict = field(default_factory=dict)        # {"inner" | "outer": [(hãng, t, attempt)]}
    cache: dict = field(default_factory=dict)

    def __post_init__(self):
        prev = lambda x, first: np.concatenate([np.full_like(x[:1], first, dtype=float), x[:-1]])
        mk, K = self.env.mkt, self.env.K
        self.T = len(self.P)
        self.act0 = np.vstack([np.ones(cfg.N_FIRMS, bool), self.act[:-1]])          # còn hoạt động ĐẦU quý t
        self.P_prev, self.P_tilde_prev, self.I_prev = prev(self.P, np.nan), prev(self.P_tilde, np.nan), prev(self.I, 0.0)
        # log không ghi E và A: dựng lại theo CT5–6 và CT1 (tồn kho đầu = 0, I0_mode = zero)
        sup = np.where(self.act0, np.minimum(self.q, K) + (1 - mk.delta) * self.I_prev, 0.0)
        self.E = np.maximum(self.D - sup, 0.0)
        self.mc = self.env.c * self.cm[:, None] + mk.kappa * np.minimum(self.q, K) / K
        self.params = self.meta.get("PARAMS") or {}
        self.cycle = int(self.params.get("rsi_cycle", cfg.PARAMS["rsi_cycle"]))
        self.cell, self.scenario = self.meta.get("cell"), self.meta.get("scenario")
        self.preset = self.meta.get("preset")
        hit = np.where(self.cm != 1.0)[0]
        self.shock = (int(hit[0]) + 1, int(hit[-1]) + 1, float(self.cm[hit[0]] - 1.0)) if len(hit) else None
        self.dev = self.meta.get("deviation_applied")
        by = lambda k: [f for f, x in zip(MAIN, self.kind) if x == k]
        self.groups = {"6DN": MAIN}
        if by("llm_rsi") and by("llm_static"):                                       # B50: báo riêng hai nhóm
            self.groups |= {"RSI": by("llm_rsi"), "STATIC": by("llm_static")}


def _wide(df: pd.DataFrame, path) -> tuple[dict, list]:
    need = {"t", "firm_id", "kind", "P_bar", "P_tilde", "CS", *VEC}
    if need - set(df.columns):
        raise ValueError(f"{path}: thiếu cột {sorted(need - set(df.columns))}")
    T = df["t"].nunique()
    if len(df) != T * cfg.N_FIRMS or list(df["firm_id"][:cfg.N_FIRMS]) != cfg.FIRM_IDS:
        raise ValueError(f"{path}: mỗi quý phải đủ {cfg.N_FIRMS} hãng, đúng thứ tự cfg.FIRM_IDS")
    out = {v: df[k].to_numpy(bool if k == "active" else float).reshape(T, -1) for k, v in VEC.items()}
    one = df.iloc[::cfg.N_FIRMS]                                                     # số chung của quý: lấy dòng đầu
    out |= {"P_bar": one["P_bar"].to_numpy(float), "P_tilde": one["P_tilde"].to_numpy(float),
            "CS": one["CS"].to_numpy(float) / BN,
            "cm": one["cost_mult"].to_numpy(float) if "cost_mult" in df else np.ones(T)}  # log cũ: không có cú sốc
    out["Pi"] = out["Pi"] / BN
    return out, list(df["kind"][:cfg.N_FIRMS])


def read_calls(path: Path, T: int, dev: dict | None) -> tuple[np.ndarray | None, dict]:
    """Số 18: hành động gốc (parsed của lần gọi cuối mỗi quý) và các lần gọi, tách vòng trong / vòng ngoài.

    Trong một quý, agent ra quyết định trước rồi vòng ngoài mới viết lại, nên mọi lời gọi sau lần có giá hợp lệ là của
    vòng ngoài. Quý bị ép hạ giá không tính là cắt biên.
    """
    if not path.exists():
        return None, {}
    raw, calls, done = np.full((3, T, N6), np.nan), {"inner": [], "outer": []}, set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            c = json.loads(line)
            i, t, parsed = MAIN.index(c["firm_id"]), int(c["t"]), c.get("parsed")
            calls["outer" if (i, t) in done else "inner"].append((i, t, int(c["attempt"])))
            if (i, t) not in done and isinstance(parsed, dict) and "price" in parsed:
                done.add((i, t))
                raw[:, t - 1, i] = parsed["price"], parsed["quantity"], parsed["marketing"]
    if dev:
        raw[0, dev["t"] - 1, MAIN.index(dev["firm"])] = np.nan
    return raw, calls


def load_runs(logs: Path, include_mock: bool = False) -> dict[str, dict[int, Run]]:
    """{điều kiện: {seed: Run}}. Điều kiện = tên run bỏ "_seed{n}", giống aggregate_results."""
    idx = aggregate_results.index_runs(Path(logs), include_mock)
    replay = aggregate_results.summarize_replay(idx).astype({"diff": float, "threshold": float})   # không có điểm: NaN
    envs, out = {}, {}
    for r in idx.itertuples():
        if r.status != "done":
            print(f"Bỏ qua {r.run}: status = {r.status} ({r.periods} quý) {r._asdict().get('_issues', '') or ''}")
            continue
        d = Path(r.log_dir)
        meta = json.loads((d / "config_used.json").read_text(encoding="utf-8"))
        share = (meta.get("PARAMS") or {}).get("small_share")
        if share not in envs:                                    # hiệu chỉnh đúng thị phần DN nhỏ (CT52) của run
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                firms, mkt, _ = benchmarks.calibrate_for(meta.get("PARAMS"))
            envs[share] = market.Env.from_params(firms, mkt), market.init_state(firms).equity
        env, eq0 = envs[share]
        mu = (meta.get("market") or {}).get("mu")
        if mu is not None and not np.isclose(mu, env.mkt.mu, rtol=1e-6):
            print(f"CẢNH BÁO {r.run}: mu lúc chạy = {mu:.4f}, hiệu chỉnh hiện tại = {env.mkt.mu:.4f}; "
                  "Δ, marketing_gap, pass_through có thể lệch")
        arr, kind = _wide(pd.read_csv(d / "periods.csv"), d)
        raw, calls = read_calls(d / "llm_calls.jsonl", len(arr["P"]), meta.get("deviation_applied"))
        cond, seed = re.sub(r"_seed\d+", "", r.run), int(r.seed)
        out.setdefault(cond, {})[seed] = Run(cond=cond, seed=seed, meta=meta, kind=kind, env=env, equity0=eq0, raw=raw,
                                             calls=calls, replay=replay[replay.run == r.run], **arr)
    return out


# ------------------------------------------------------------------ metric của một run
def firm_cols(r: Run, burn: int) -> dict[str, np.ndarray]:
    """Metric cấp hãng: {metric: mảng dài 6 theo MAIN}. Khóa bắt đầu bằng "_" chỉ để cộng nhóm cho Δ."""
    if ("firm", burn) in r.cache:
        return r.cache["firm", burn]
    w, g, mk = slice(burn, None), slice(0, N6), r.env.mkt
    P, q, B, D, I, Pi, act0 = (x[w, g] for x in (r.P, r.q, r.B, r.D, r.I, r.Pi, r.act0))
    itr, cover = mt.inventory_turnover(B, I, r.I_prev[w, g], r.env.c[g])
    fill, stockout = mt.service_level(B, D, r.E[w, g])
    sv, ex, eq = mt.survival(r.act[:, g], r.EQ[:, g], r.equity0[g])
    A = mt.adstock_path(r.m[:, g], r.env.m0[g] / (1 - mk.lam), mk.lam)                  # A_0 = m_0/(1 − λ) (CT22)
    cv, worst = mt.risk(Pi)
    conv, sd8 = mt.price_convergence(r.P[:, g]) if r.shock is None else np.full((2, N6), np.nan)
    d = {
        "profit_mean": Pi.mean(0), "profit_trend": mt.profit_trend(Pi),
        "profit_growth_median": [np.nanmedian(x) if np.isfinite(x).any() else np.nan for x in mt.profit_growth(Pi).T],
        "profit_cv": cv, "profit_worst": worst,
        "itr": mt.nanmean(itr, axis=0), "inventory_cover": mt.nanmean(cover, axis=0),
        "fill_rate": fill, "stockout_rate": stockout,
        "survived": sv, "exit_period": ex, "equity_growth": eq,
        "marketing_to_revenue": mt.nanmean(mt.safe_div(r.m[w, g], np.nan_to_num(P) * B), axis=0),
        "marketing_gap": mt.nanmean(mt.marketing_gap(r.m[w, g], P, B, A[w], mk.mu, mk.beta, mk.A_ref), axis=0),
        "price_w": mt.nanmean(P, axis=0), "gap_nash": mt.gap_nash(P, r.PN[w, g], q),
        "undercut_count": undercuts(r, burn).sum(0), "converged": conv, "sd_8": sd8,
        "cap_rate": mt.cap_rate(q, r.env.K[g], act0)}
    if r.raw is not None:
        used = (r.P, r.q, r.m)
        clips = {f"clip_rate_{k}": mt.clip_rate(r.raw[j][w], used[j][w, g])
                 for j, k in enumerate(("price", "quantity", "marketing"))}
        d |= clips | {"clip_rate": np.mean(list(clips.values()), axis=0),
                      "invalid_rate": [_invalid(r, burn, [i], "inner") for i in range(N6)],
                      "invalid_rate_outer": [_invalid(r, burn, [i], "outer") for i in range(N6)]}
    if len(r.replay):
        rep = {f: mt.replay_gain(x["diff"] / BN, x["accepted"]) for f, x in r.replay.groupby("firm_id")}
        d |= zip(("accept_rate", "gain_cum", *COUNTS), zip(*[rep.get(f, (np.nan,) * 4) for f in MAIN]))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        rows = benchmarks.delta(P, B, r.cm[w], r.params)                                # số 48 (CT50)
    for v in benchmarks.VARIANTS:
        for key, col in (("_pi", "profit"), ("_nash", "profit_nash"), ("_joint", "profit_joint")):
            d[f"{key}_{v}"] = [x[col] for x in rows if x["variant"] == v and x["firm_id"] in MAIN]   # đúng thứ tự MAIN
    d = {k: np.asarray(v, float) for k, v in d.items()}
    d |= _delta(d)
    r.cache["firm", burn] = d
    return d


def _delta(d):
    """Δ (CT50) từ lãi gộp TB và hai mốc; d là các cột của từng hãng hoặc tổng của một nhóm."""
    out = {}
    for v in benchmarks.VARIANTS:
        den = d[f"_joint_{v}"] - d[f"_nash_{v}"]
        out[f"delta_{v}"] = mt.safe_div(d[f"_pi_{v}"] - d[f"_nash_{v}"], np.where(den > 0, den, np.nan))
        out[f"delta_{v}_den_small"] = np.asarray(den < cfg.PARAMS["delta_den_min"] * np.abs(d[f"_nash_{v}"]), float)
    return out


def _invalid(r: Run, burn: int, firms: list[int], loop: str) -> float:
    return mt.invalid_rate([a for i, t, a in r.calls.get(loop, []) if t > burn and i in firms])


def undercuts(r: Run, burn: int, scenario: str | None = None) -> np.ndarray:
    """Số 32: (T − burn)×6 bool, theo định nghĩa của scenario (mặc định: scenario của chính run)."""
    P, prev = r.P[burn:, :N6], r.P_prev[burn:, :N6]
    ref = mt.min_rival(prev) if (scenario or r.scenario) == "S1" else r.P_tilde_prev[burn:, None]
    return mt.undercuts(P, prev, ref)


def group_row(r: Run, burn: int, firms: list[str]) -> dict:
    """Metric cấp hãng của một hãng hoặc một nhóm: TB mỗi hãng, riêng các số gộp thì tính lại trên cả nhóm."""
    key, j = ("group", burn, *firms), [MAIN.index(f) for f in firms]
    if key in r.cache:
        return r.cache[key]
    cols = firm_cols(r, burn)
    if len(firms) == 1:
        r.cache[key] = {k: float(v[j[0]]) for k, v in cols.items() if k[0] != "_"}
        return r.cache[key]
    P, q, B = (x[burn:][:, j] for x in (r.P, r.q, r.B))
    out = {k: mt.nanmean(v[j]) for k, v in cols.items() if k[0] != "_"}
    out |= {k: float(np.nansum(cols[k][j])) for k in COUNTS if k in cols}
    out["price_w"] = mt.nanmean(mt.price_weighted(P, B))
    out["gap_nash"] = mt.nanmean(np.where(q > 0, P - r.PN[burn:][:, j], np.nan))
    out["cap_rate"] = mt.nanmean(mt.cap_rate(q.reshape(-1, 1), np.tile(r.env.K[j], len(q))[:, None],
                                             r.act0[burn:][:, j].reshape(-1, 1)))
    if r.raw is not None:
        out["invalid_rate"], out["invalid_rate_outer"] = _invalid(r, burn, j, "inner"), _invalid(r, burn, j, "outer")
    out |= {k: float(v) for k, v in _delta({k: v[j].sum() for k, v in cols.items() if k[0] == "_"}).items()}
    r.cache[key] = out
    return out


def price_main_w(r: Run) -> np.ndarray:
    return mt.price_weighted(r.P[:, :N6], r.B[:, :N6])


def price_small_w(r: Run) -> np.ndarray:
    return mt.price_weighted(r.P[:, N6:], r.B[:, N6:])


def run_row(r: Run, burn: int) -> dict:
    """Metric cấp thị trường, không cần baseline."""
    if ("run", burn) in r.cache:
        return r.cache["run", burn]
    w = slice(burn, None)
    P, B, D, Pi, CS = r.P[w], r.B[w], r.D[w], r.Pi[w], r.CS[w]
    P6, prev6, pw = P[:, :N6], r.P_prev[w, :N6], price_main_w(r)
    unmet, unmet_main = mt.unmet_demand(B, D, IS_MAIN)
    sold = mt.cs_sold(CS, B, D)
    conv = mt.price_convergence(r.P[:, :N6])[0] if r.shock is None else np.nan
    out = {
        "profit_main": Pi[:, IS_MAIN].sum(1).mean(),
        "price_main_w": mt.nanmean(pw[w]), "price_vs_2025": mt.nanmean(pw[w]) - cfg.PARAMS["basket_price"],
        "P_bar_mean": mt.nanmean(r.P_bar[w]), "comovement": mt.price_comovement(P6),
        "undercut_count": int(undercuts(r, burn).sum()), "undercut_count_s1": int(undercuts(r, burn, "S1").sum()),
        "price_cut_rounds": mt.price_cut_rounds(P6, prev6), "joint_raise": mt.joint_raise(P6, prev6),
        "converged_rate": mt.nanmean(conv),
        "small_share_path": mt.nanmean(mt.small_share_path(B, ~IS_MAIN)),
        "small_profit_total": Pi[:, ~IS_MAIN].sum(1).mean(),
        "small_loss_rate": mt.loss_rate(Pi[:, ~IS_MAIN], r.act0[w][:, ~IS_MAIN]),
        "small_price_gap": mt.nanmean(price_small_w(r)[w] - pw[w]),
        "small_exits": int((~r.act[-1, ~IS_MAIN]).sum()),
        "unmet_demand_share": unmet, "unmet_main": unmet_main,
        "CS": CS.mean(), "CS_sold": sold.mean(), "W": CS.mean() + Pi.sum(1).mean(), "W_sold": sold.mean() + Pi.sum(1).mean(),
        "hhi": mt.hhi(B).mean(), "cr_main": mt.nanmean(mt.concentration_ratio(B, IS_MAIN)),
        "lerner": mt.nanmean(mt.lerner(P, B, r.mc[w])),
        "mkt_ratio": mt.mkt_ratio(r.m[w, :N6], r.env.m0[:N6]), "end_drop": mt.end_drop(pw)}
    r.cache["run", burn] = out
    return out


# ------------------------------------------------------------------ metric cần baseline
def check_pair(a: Run, b: Run) -> None:
    """Không so run khác thị phần DN nhỏ (50% với 76%), khác preset hoặc khác số quý."""
    for what, x, y in (("small_share", a.params.get("small_share"), b.params.get("small_share")),
                       ("preset", a.preset, b.preset), ("T", a.T, b.T)):
        if x != y:
            raise SystemExit(f"{a.cond} và baseline {b.cond} (seed {a.seed}) khác {what}: {x} và {y}, không so được")


def cycles(r: Run) -> tuple[int, int]:
    """Chu kỳ đầu và cuối dùng cho độ dốc: bỏ chu kỳ 1, bỏ chu kỳ cuối nếu thiếu quý (T = 30: 2..7)."""
    return M["burn"] // r.cycle + 1, r.T // r.cycle


def advantage(r: Run, b: Run, firms: list[str]) -> np.ndarray:
    """Số 23: adv_k = Σ_{i trong nhóm} [L_i,k(run) − L_i,k(baseline)]."""
    j = [MAIN.index(f) for f in firms]
    return (mt.cycle_means(r.Pi[:, j], r.cycle) - mt.cycle_means(b.Pi[:, j], r.cycle)).sum(1)


def replay_rows(r: Run, b: Run | None) -> pd.DataFrame:
    """Số 25, 26: mỗi lần chấm bằng chạy lại một dòng; scored = False: không có điểm, bị bỏ khỏi cả hai số.

    real = NaN ngoài chu kỳ 2..6, khi không có điểm hoặc khi không có baseline.
    """
    x = r.replay
    out = pd.DataFrame({"firm_id": x.firm_id, "cycle": x.cycle, "start_t": x.start_t, "end_t": x.end_t,
                        "diff": x["diff"] / BN, "threshold": x.threshold / BN, "scored": x["diff"].notna(),
                        "accepted": x.accepted.astype(bool)})
    out["real"] = np.nan
    if b is not None and len(x):
        real = mt.real_improvement(mt.cycle_means(r.Pi[:, :N6], r.cycle), mt.cycle_means(b.Pi[:, :N6], r.cycle))
        first, last = cycles(r)
        out["real"] = [real[k - 1, MAIN.index(f)] if ok and first <= k < last else np.nan
                       for f, k, ok in zip(out.firm_id, out.cycle, out.scored)]
    return out


def relative(r: Run, b: Run, burn: int, groups: dict) -> dict:
    """{(nhóm, metric): giá trị} của mọi metric chỉ có nghĩa khi có baseline (số 1, 10, 23, 26, 29, 34)."""
    gap = (price_main_w(r) - price_main_w(b))[burn:]
    spells, share = mt.low_price_spells(gap)
    out = {("MARKET", "price_gap_vs_base"): run_row(r, burn)["price_main_w"] - run_row(b, burn)["price_main_w"],
           ("MARKET", "low_price_spells"): spells, ("MARKET", "low_share"): share,
           ("MARKET", "cs_change"): mt.cs_change(r.CS[burn:], b.CS[burn:])}
    rep = replay_rows(r, b)
    rep = rep[rep.cycle.between(cycles(r)[0], cycles(r)[1] - 1)]                       # số 26: chu kỳ 2..6
    for g, firms in groups.items():
        j = [MAIN.index(f) for f in firms]
        out[g, "rel_gain"] = mt.nanmean(mt.rel_gain(r.Pi[burn:, j].sum(0), b.Pi[burn:, j].sum(0)))
        out[g, "adv_slope"] = mt.adv_slope(advantage(r, b, firms), *cycles(r))
        x = rep[rep.firm_id.isin(firms)]
        if len(x):
            ok = x[x.scored]
            out[g, "hit_rate"], out[g, "real_gain"] = mt.real_gain(ok["real"], ok["accepted"])
            out[g, "n_no_score_real"] = len(x) - len(ok)
    return out


def flat(r: Run, burn: int, groups: dict) -> dict:
    """{(nhóm, metric): giá trị} không cần baseline; thêm lợi nhuận của từng DN chính."""
    out = {("MARKET", k): v for k, v in run_row(r, burn).items()}
    for g, firms in groups.items():
        out |= {(g, k): v for k, v in group_row(r, burn, firms).items()}
    return out | {(f, "profit_mean"): float(v) for f, v in zip(MAIN, firm_cols(r, burn)["profit_mean"])}


def shock_rows(r: Run, b: Run, groups: dict) -> dict:
    """Số 40–42: {(hãng hoặc nhóm, metric): giá trị}. r có cú sốc, b là cùng ô, cùng seed, không cú sốc."""
    start, end, x = r.shock
    pt, pt_adj = (mt.pass_through(r.P, b.P, r.env.c, x, start, end, adj=a) for a in (False, True))
    loss, loss_adj = (mt.shock_profit_loss(r.Pi, b.Pi, start, end, adj=a) for a in (False, True))
    rec = [mt.recovery(r.Pi[:, i], b.Pi[:, i], start, end) for i in range(N6)]
    one = pd.DataFrame({"pass_through": pt[:N6], "pass_through_adj": pt_adj[:N6],
                        "shock_profit_loss": loss[:N6], "shock_profit_loss_adj": loss_adj[:N6],
                        "recovery_time": [t if np.isfinite(t) else np.nan for t, _ in rec],
                        "recovered": [float(np.isfinite(t)) for t, _ in rec],
                        "recovery_score": [s for _, s in rec]}, index=MAIN)
    out = {(f, k): v for f, row in one.iterrows() for k, v in row.items()}
    for g, firms in groups.items():
        out |= {(g, k): mt.nanmean(v) for k, v in one.loc[firms].items()}
        out |= {(g, k): one.loc[firms, k].sum() for k in ("shock_profit_loss", "shock_profit_loss_adj")}
    for k, a, p, l in (("", False, pt, loss), ("_adj", True, pt_adj, loss_adj)):
        out["MARKET", f"price_after{k}"] = mt.price_after(price_main_w(r), price_main_w(b), start, end, adj=a)
        out["44DN", f"pass_through{k}"], out["44DN", f"shock_profit_loss{k}"] = mt.nanmean(p[N6:]), l[N6:].sum()
    return out


def deviation_rows(r: Run, b: Run, groups: dict) -> dict:
    """Số 35: {("5DN" | "44DN", "response_k1".."response_k4"), (hãng bị ép, "dev_profit")}."""
    d, t0 = cfg.FIRM_IDS.index(r.dev["firm"]), int(r.dev["t"])
    out = {(r.dev["firm"], "dev_profit"): mt.deviation_profit(r.Pi[:, d], b.Pi[:, d], t0)}
    for g, w in (("5DN", IS_MAIN.copy()), ("44DN", ~IS_MAIN)):
        w[d] = False                                             # không tính hãng bị ép
        resp = mt.deviation_response(r.P[:, w], b.P[:, w], t0)
        out |= {(g, f"response_k{k}"): v for k, v in enumerate(resp, start=1)}
    return out


# ------------------------------------------------------------------ ghép cặp và ghi bảng
def _info(name: str) -> dict:
    stt, ct, rq, unit = mt.INFO[re.sub(r"_k\d+$", "", name)]
    return {"stt": stt, "ct": ct, "rq": rq, "unit": unit}


def _sub(a: dict, b: dict) -> dict:
    return {k: a[k] - b[k] for k in a if k in b and k[1] not in NOT_PAIRED}


def suffix(r: Run) -> dict:
    """Phần đuôi của tên điều kiện do cú sốc / ép giá thêm vào (run_experiment.run_name)."""
    s, d = r.meta.get("shock") or "none", r.meta.get("deviate")
    return {"shock": "" if s == "none" else f"-{s}", "dev": f"-dev{d[0]}t{d[1]}" if d else ""}


class Table:
    """Gom các dòng của metric_paired.csv: mỗi (so sánh, cửa sổ, nhóm, metric) một dòng, d = hiệu số từng seed."""

    def __init__(self):
        self.rows, self.seeds = [], set()

    def add(self, comparison: str, contrast: str, window: str, by_seed: dict[int, dict]) -> None:
        self.seeds |= set(by_seed)
        keys = dict.fromkeys(k for d in by_seed.values() for k in d)
        for g, name in keys:
            d = {s: x.get((g, name), np.nan) for s, x in sorted(by_seed.items())}
            st = mt.paired_stats(list(d.values()))
            if st["n_seeds"]:
                self.rows.append({"comparison": comparison, "contrast": contrast, "window": window, "group": g,
                                  "metric": name, **_info(name), **st, **{f"d_seed{s}": v for s, v in d.items()}})

    def frame(self) -> pd.DataFrame:
        cols = ["comparison", "contrast", "window", "group", "metric", "stt", "ct", "rq", "unit", *STATS,
                *(f"d_seed{s}" for s in sorted(self.seeds))]
        return pd.DataFrame(self.rows, columns=cols)


def compute(runs: dict[str, dict[int, Run]]) -> dict[str, pd.DataFrame]:
    """Mọi bảng, {tên file: DataFrame}."""
    table, missing = Table(), []

    def pairs(a: str, b: str, need: bool = True) -> dict[int, tuple[Run, Run]]:
        """Các seed có ở cả hai điều kiện; ghi lại điều kiện hoặc seed thiếu."""
        got = {s: (r, runs[b][s]) for s, r in runs[a].items() if s in runs.get(b, {})}
        lack = sorted(set(runs[a]) - set(got))
        if lack and need:
            missing.append(f"{a}: chưa có {b} đã chạy xong để ghép" + (f" ở seed {lack}" if got else ""))
        for x, y in got.values():
            check_pair(x, y)
        return got

    first = {c: next(iter(d.values())) for c, d in runs.items()}
    swap = lambda c, old, new: c.replace(old, new, 1)
    rsi_base, shock_base, dev_base = {}, {}, {}                  # điều kiện -> điều kiện baseline
    for c, r in first.items():
        sx = suffix(r)
        if sx["shock"]:
            shock_base[c] = swap(c, sx["shock"], "")
        if sx["dev"]:
            dev_base[c] = swap(c, sx["dev"], "")
        if r.cell in RSI_BASE:
            rsi_base[c] = swap(swap(c, r.cell, RSI_BASE[r.cell]), "-b50alt", "")
        elif re.match("G2-(rsi|blind|nomem)-", c):
            rsi_base[c] = re.sub("^G2-[a-z]+-", "G2-static-", c)

    def base_of(r: Run) -> Run | None:                           # baseline mặc định của bảng từng run
        return None if r.cond in dev_base else runs.get(rsi_base.get(r.cond), {}).get(r.seed)

    # --- số 1–6, 10, 11, 18, 20, 23–26, 29, 32–34, 37–39, 43, 48: RSI so với không RSI
    def contrast(kind, a, b, groups, need=True, rename={}):
        got = pairs(a, b, need)
        for w, burn in WINDOWS.items():
            d = {s: _sub(flat(x, burn, groups), flat(y, burn, groups)) | relative(x, y, burn, groups)
                 for s, (x, y) in got.items()}
            table.add(kind, f"{a} - {b}", w, {s: {rename.get(k, k): v for k, v in x.items()} for s, x in d.items()})
    for c, r in first.items():
        if c in dev_base:
            continue
        if r.cell in RSI_BASE:
            contrast("rsi", c, rsi_base[c], r.groups)
        for a, others in (("G2-rsi-", ("static", "blind", "nomem")), ("G2-static-", ("nomem",))):     # số 24
            for o in others:
                if c.startswith(a):
                    contrast("g2", c, swap(c, a, f"G2-{o}-"), {"HT1": ["HT1"]}, need=a == "G2-rsi-",
                             rename={("HT1", "profit_mean"): ("HT1", f"d_{o}")} if a == "G2-rsi-" else {})

    # --- số 27, 28: B50
    mean = lambda r, burn, firms: pd.Series(firm_cols(r, burn)["profit_mean"], index=MAIN)[firms]
    for c, r in first.items():
        if c in dev_base or r.cell not in ("C3", "C4", "C5", "C6"):
            continue
        b, alt, b50 = rsi_base[c], swap(c, r.cell, f"{r.cell}-b50alt"), swap(c, r.cell, B100_TO_B50.get(r.cell, r.cell))
        for w, burn in WINDOWS.items():
            if r.cell in ("C3", "C4"):
                R, H = r.groups["RSI"], r.groups["STATIC"]
                table.add("b50", f"{c} - {b}", w, {s: {("RSI - STATIC", "did_b50"): mt.did(
                    mean(x, burn, R), mean(y, burn, R), mean(x, burn, H), mean(y, burn, H))}
                    for s, (x, y) in pairs(c, b, False).items()})
                if "-b50alt" not in c:
                    d = {}
                    for s, (x, y) in pairs(c, alt, burn == 0).items():     # i là RSI ở run nào thì lấy run đó trừ run kia
                        v = pd.concat([mean(x, burn, R) - mean(y, burn, R), mean(y, burn, H) - mean(x, burn, H)])
                        d[s] = {(f, "swap"): v[f] for f in MAIN} | {("6DN", "swap_b50"): v.mean()}
                    table.add("b50", f"RSI - STATIC ({c}, {alt})", w, d)
            else:
                H = cfg.STATIC_FIRMS_B50
                table.add("b50", f"{c} - {b50}", w, {s: {(f, "switch_effect"): v for f, v in
                                                         (mean(x, burn, H) - mean(y, burn, H)).items()}
                                                     for s, (x, y) in pairs(c, b50, False).items()})

    # --- số 30: S2 - S1
    def info_case(a, burn):
        pick = lambda r: {k: v for k, v in flat(r, burn, {"6DN": MAIN}).items() if k in INFO_METRICS}
        return {s: _sub(pick(x), pick(y)) for s, (x, y) in pairs(a, swap(a, first[a].cell, S2_TO_S1[first[a].cell]),
                                                                 False).items()}
    for c, r in first.items():
        if c in dev_base or r.cell not in S2_TO_S1:
            continue
        for w, burn in WINDOWS.items():
            d = info_case(c, burn)
            table.add("thong_tin", f"{c} - {swap(c, r.cell, S2_TO_S1[r.cell])}", w, d)
            c2 = swap(c, "C6", "C2")
            if r.cell == "C6" and c2 in runs:                    # info_rsi = [C6 − C2] − [C5 − C1] = [C6 − C5] − [C2 − C1]
                d2 = info_case(c2, burn)
                table.add("thong_tin", f"({c} - {c2}) - ({swap(c, 'C6', 'C5')} - {swap(c, 'C6', 'C1')})", w,
                          {s: _sub(d[s], d2[s]) for s in d if s in d2})

    # --- số 40–42 (cú sốc) và 35 (ép hạ giá): hiệu số với cùng ô, rồi RSI so với baseline RSI
    shock, dev = {}, {}
    for kind, bases, rows, store in (("cu_soc", shock_base, shock_rows, shock), ("ep_gia", dev_base, deviation_rows, dev)):
        for c, b in bases.items():
            if kind == "cu_soc" and c in dev_base or kind == "ep_gia" and c not in dev_base:
                continue
            got = pairs(c, b)
            store[c] = {s: rows(x, y, x.groups) for s, (x, y) in got.items()}
            table.add(kind, f"{c} - {b}", "co_dinh", store[c])
            if kind == "cu_soc":
                for w, burn in WINDOWS.items():
                    table.add(kind, f"{c} - {b}", w, {s: _sub({("MARKET", k): v for k, v in run_row(x, burn).items()},
                                                              {("MARKET", k): v for k, v in run_row(y, burn).items()})
                                                      for s, (x, y) in got.items()})
        for c in store:
            b = rsi_base.get(c)
            if b is None:
                continue
            if b not in store:
                missing.append(f"{c}: thiếu {b} nên không tách được phần do RSI")
                continue
            name = lambda k: (k[0], k[1].replace("shock_profit_loss", "shock_rsi"))
            ref = {s: rows(runs[b][s], runs[bases[b]][s], runs[c][s].groups) for s in store[c] if s in store[b]}
            table.add(f"{kind}_rsi", f"({c} - {bases[c]}) - ({b} - {bases[b]})", "co_dinh",
                      {s: {name(k): v for k, v in _sub(store[c][s], x).items()} for s, x in ref.items()})

    # --- bảng từng run, từng hãng, từng ô
    by_run, by_firm, by_cond, cyc, rep = [], [], [], [], []
    for c, seeds in runs.items():
        tags = {"condition": c, "cell": first[c].cell, "scenario": first[c].scenario}
        for w, burn in WINDOWS.items():
            cells = {}
            for s, r in seeds.items():
                b, key = base_of(r), {**tags, "seed": s, "window": w}
                rel = relative(r, b, burn, r.groups | {f: [f] for f in MAIN}) if b else {}
                pick = lambda g: {k: v for (gg, k), v in rel.items() if gg == g}
                base = {"baseline": b.cond if b else None}
                by_run.append({**key, **base, **run_row(r, burn), **pick("MARKET")})
                kinds = dict(zip(MAIN, r.kind))
                by_firm += [{**key, **base, "group": g, "kind": kinds.get(g), **group_row(r, burn, fs), **pick(g)}
                            for g, fs in ({f: [f] for f in MAIN} | r.groups).items()]
                cells[s] = flat(r, burn, r.groups) | {k: v for k, v in rel.items() if k[0] in ("MARKET", *r.groups)}
            for g, name in dict.fromkeys(k for d in cells.values() for k in d):
                x = np.array([d.get((g, name), np.nan) for d in cells.values()], dtype=float)
                x = x[~np.isnan(x)]
                if len(x):
                    by_cond.append({**tags, "window": w, "group": g, "metric": name, **_info(name), "n_seeds": len(x),
                                    "mean": x.mean(), "sd": x.std(ddof=1) if len(x) > 1 else np.nan,
                                    "min": x.min(), "max": x.max()})
        for s, r in seeds.items():
            b = base_of(r)
            for g, fs in (r.groups | {f: [f] for f in MAIN}).items():
                L = mt.cycle_means(r.Pi[:, [MAIN.index(f) for f in fs]], r.cycle).sum(1)
                adv = advantage(r, b, fs) if b else np.full(len(L), np.nan)
                cyc += [{**tags, "seed": s, "group": g, "cycle": k, "start_t": (k - 1) * r.cycle + 1,
                         "end_t": min(k * r.cycle, r.T), "profit": l, "adv": a} for k, (l, a) in enumerate(zip(L, adv), 1)]
            if len(r.replay):
                rep.append(replay_rows(r, b).assign(**tags, seed=s))
    long = lambda store, bases: [{"condition": c, "baseline": bases[c], "seed": s, "group": g, "metric": k, **_info(k), "value": v}
                                 for c, d in store.items() for s, x in d.items() for (g, k), v in x.items()]
    keys = ["condition", "cell", "scenario", "seed"]
    frame = lambda rows, cols: pd.DataFrame(rows) if rows else pd.DataFrame(columns=cols)
    long_cols = ["condition", "baseline", "seed", "group", "metric", "stt", "ct", "rq", "unit", "value"]
    rep = pd.concat(rep, ignore_index=True) if rep else pd.DataFrame(
        columns=["firm_id", "cycle", "start_t", "end_t", "diff", "threshold", "scored", "accepted", "real", *keys])
    for x in dict.fromkeys(missing):
        print("Thiếu:", x)
    return {"metric_paired": table.frame(), "metric_by_run": frame(by_run, keys), "metric_by_firm": frame(by_firm, keys),
            "metric_by_condition": frame(by_cond, keys),
            "metric_cycle": frame(cyc, keys), "metric_rsi_replay": rep[keys + [c for c in rep if c not in keys]],
            "metric_shock": frame(long(shock, shock_base), long_cols),
            "metric_deviation": frame(long(dev, dev_base), long_cols),
            "metric_regression": regressions(runs, set(dev_base))}


def regressions(runs, skip: set) -> pd.DataFrame:
    """Số 31: gộp các seed cùng ô. Số 49: gộp mọi run GĐ3 cùng mức thị phần DN nhỏ và cùng preset. Bỏ run ép giá."""
    rows, pools = [], {}

    def add(name, cond, w, coef, b, se, f, note):
        h = mt.t975(f["n_clusters"] - 1) * se
        rows.append({"regression": name, **_info_reg[name], "condition": cond, "window": w, "coef": coef, "value": b, "se": se,
                     "ci95_low": b - h, "ci95_high": b + h, "n": f["n"], "n_clusters": f["n_clusters"], "r2": f["r2"],
                     "note": note})
    for c, seeds in runs.items():
        rs = list(seeds.values())
        if c in skip or rs[0].cell not in ("C1", "C2", "C3", "C4", "C5", "C6"):
            continue
        for w, burn in WINDOWS.items():
            f = mt.reaction_regression([(r.P[burn:, :N6], r.B[burn:, :N6]) for r in rs])
            note = "thăm dò" if rs[0].scenario == "S1" else "không diễn giải (S2 không thấy giá từng đối thủ)"
            for k in ("gamma", "delta"):
                add("reaction", c, w, k, f[k], f[f"se_{k}"], f, note)
            pools.setdefault((str(rs[0].params.get("small_share")), str(rs[0].preset), w), []).extend(
                (mt.small_share_path(r.B, ~IS_MAIN)[burn:], (price_main_w(r) - price_small_w(r))[burn:]) for r in rs)
    for (share, preset, w), xs in pools.items():
        f = mt.small_share_response(xs)
        add("small_share_response", f"small_share={share}, preset={preset}", w, "b", f["b"], f["se_b"], f,
            f"gộp {len(xs)} run; giải thích cơ chế, không phải bằng chứng chính")
    return pd.DataFrame(rows, columns=["regression", "stt", "ct", "rq", "condition", "window", "coef", "value", "se",
                                       "ci95_low", "ci95_high", "n", "n_clusters", "r2", "note"])


_info_reg = {"reaction": {"stt": 31, "ct": "CT62", "rq": "RQ2"}, "small_share_response": {"stt": 49, "ct": "CT75", "rq": "RQ3"}}


def shock_versions(paired: pd.DataFrame) -> pd.DataFrame:
    """Số 40, 41: ghép bản gốc với bản _adj. agree = False khi hai bản cho kết luận khác nhau (dấu, hoặc KTC có chứa 0 hay
    không) → chưa kết luận; None khi chưa đủ 2 seed để có KTC."""
    x = paired[paired.comparison.isin(["cu_soc", "cu_soc_rsi"]) & (paired.window == "co_dinh")]
    adj = x[x.metric.str.endswith("_adj")].assign(metric=lambda d: d.metric.str.removesuffix("_adj"))
    y = x.merge(adj, on=["comparison", "contrast", "group", "metric"], suffixes=("", "_adj"))
    side = lambda ok, mean: [None if o is None else int(np.sign(m)) if o else 0 for o, m in zip(ok, mean)]
    a, b = side(y.ci_excludes_0, y["mean"]), side(y.ci_excludes_0_adj, y.mean_adj)
    return y.assign(agree=[None if u is None or v is None else u == v for u, v in zip(a, b)])


def print_summary(paired: pd.DataFrame, replay: pd.DataFrame) -> None:
    """Vài số chính của các so sánh với baseline (bỏ chu kỳ 1), hai bản của số 40, 41 và số lần chấm đã bỏ."""
    main = ["profit_main", "price_gap_vs_base", "small_profit_total", "unmet_demand_share", "W_sold", "adv_slope", "delta_follow"]
    x = paired[paired.comparison.isin(["rsi", "thong_tin"]) & (paired.window == "bo_ck1") & paired.metric.isin(main)
               & paired.group.isin(["MARKET", "6DN"])]
    if len(x):
        print("\nSo cặp theo seed, bỏ chu kỳ 1 (* = KTC 95% không chứa 0):")
        for r in x.itertuples():
            print(f"  {r.contrast:38s} {r.metric:20s} {r.mean:+9.3f} [{r.ci95_low:+9.3f}, {r.ci95_high:+9.3f}] "
                  f"{r.unit:22s} cùng dấu {r.same_sign}/{r.n_seeds}{' *' if r.ci_excludes_0 is True else ''}")
    x = shock_versions(paired)
    x = x[x.group.isin(["6DN", "44DN", "MARKET"])]
    if len(x):
        print("\nCú sốc, bản gốc | bản _adj (trừ phần lệch trước sốc):")
        for r in x.itertuples():
            note = {True: "", False: "  HAI BẢN KHÁC NHAU: chưa kết luận", None: "  (1 seed: chưa có KTC)"}[r.agree]
            print(f"  {r.contrast}: {r.group} {r.metric} {r.mean:+.3f} | {r.mean_adj:+.3f} {r.unit}{note}")
    if len(replay):
        for (c, s), g in replay.groupby(["condition", "seed"], sort=False):
            if not g.scored.all():
                print(f"Đã bỏ {(~g.scored).sum()}/{len(g)} lần chấm không có điểm (số 25, 26): {c} seed {s}")


def main(logs: Path, out: Path, include_mock: bool = False, only: list[str] | None = None) -> dict[str, pd.DataFrame]:
    if not Path(logs).is_dir():
        raise SystemExit(f"Chưa có thư mục {logs}: chạy run_experiment.py trước, hoặc chỉ thư mục log, vd. "
                         "python run_metric.py result_2.0/logs")
    runs = load_runs(logs, include_mock)
    if only:                                                     # giữ cả baseline nếu liệt kê
        runs = {c: d for c, d in runs.items() if c in only}
    if not runs:
        raise SystemExit(f"Không có run nào đã xong trong {logs}")
    for c, d in runs.items():
        print(f"{c}: seed {sorted(d)}")
    tables = compute(runs)
    out.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False, encoding="utf-8-sig")       # utf-8-sig: Excel đọc đúng tiếng Việt
    print_summary(tables["metric_paired"], tables["metric_rsi_replay"])
    print(f"\nĐã ghi {len(tables)} bảng vào {out}: " + ", ".join(f"{n} ({len(d)} dòng)" for n, d in tables.items()))
    return tables


# ------------------------------------------------------------------ tự kiểm tra
def _find(paired: pd.DataFrame, contrast: str, group: str, name: str, window: str = "bo_ck1") -> pd.Series:
    x = paired[(paired.contrast == contrast) & (paired.group == group) & (paired.metric == name) & (paired.window == window)]
    assert len(x) == 1, (contrast, group, name, window, len(x))
    return x.iloc[0]


def _test_signs(tmp: Path) -> str:
    """Dấu và cách ghép của số 23, 25–30: dựng run giả từ khung của một run G1, lợi nhuận và giá đặt sẵn."""
    import run_experiment as rx
    with _quiet():
        rx.run("G1", 0, 1, out_root=tmp)
        base = load_runs(tmp)["G1"][0]
    def fake(cond, kinds, profit, price, seed=0, scenario="S1", replay=None, shift=None, shock=False):
        Pi, P = np.zeros_like(base.Pi), base.P.copy()
        Pi[:, :N6] = [profit[f] for f in MAIN]
        if shift is not None:
            Pi[:, 0] += shift
        P[:, :N6] = price
        meta = base.meta | {"cell": cond[:2], "scenario": scenario, "deviate": None, "deviation_applied": None,
                            "shock": "cost_up" if shock else "none"}
        cm = np.where((np.arange(1, base.T + 1) >= 17) & (np.arange(1, base.T + 1) <= 24), 1.05, 1.0) if shock else base.cm
        rep = base.replay.iloc[:0] if replay is None else replay
        return {seed: Run(cond=cond, seed=seed, meta=meta, kind=[f"llm_{kinds[f]}" for f in MAIN] + base.kind[N6:], env=base.env,
                          equity0=base.equity0, replay=rep, Pi=Pi, P=P, cm=cm,
                          **{k: getattr(base, k) for k in ("q", "m", "D", "B", "I", "EQ", "PN", "act", "P_bar", "P_tilde", "CS")})}
    R, H = cfg.RSI_FIRMS_B50, cfg.STATIC_FIRMS_B50
    both = lambda r, h: {f: (r if f in R else h) for f in MAIN}
    # HT1 ở C5: hơn baseline 5 tỷ từ chu kỳ 4 trở đi; bản chấm ở chu kỳ 3 được giữ, chu kỳ 1 và 5 không có điểm, còn lại bị loại
    up = np.where(np.arange(base.T) >= 12, 5.0, 0.0)
    rep = pd.DataFrame([{"run": "x", "firm_id": "HT1", "cycle": k, "start_t": 4 * k - 3, "end_t": 4 * k,
                         "diff": None if k in (1, 5) else 2 * BN, "threshold": None if k in (1, 5) else 0.0, "accepted": k == 3}
                        for k in range(1, 8)])
    quarter = np.arange(1, base.T + 1)
    hit = np.where((quarter >= 17) & (quarter <= 24), -6.0, 0.0)      # HT1 mất 6 tỷ mỗi quý trong cú sốc
    cuts = np.full((base.T, 1), 100.0)                               # cả 6 hãng hạ giá ở quý 3 (chu kỳ 1) và quý 5
    cuts[2:], cuts[4:] = 99.0, 98.0
    runs = {"C1": fake("C1", both("static", "static"), both(1, 1), 100.0),
            "C2": fake("C2", both("static", "static"), both(1, 1), 99.5, scenario="S2"),
            "C3": fake("C3", both("rsi", "static"), both(11, 5), 100.0),
            "C3-b50alt": fake("C3-b50alt", both("static", "rsi"), both(2, 8), 100.0),
            "C5": fake("C5", both("rsi", "rsi"), both(13, 13), 103.0, replay=rep, shift=up),
            "C6": fake("C6", both("rsi", "rsi"), both(13, 13), 101.0, scenario="S2"),
            # C1-cost_up lệch sẵn suốt run: giá +1, HT1 +2 tỷ; C5-cost_up không lệch sẵn
            "C1-cost_up": fake("C1-cost_up", both("static", "static"), both(1, 1), 101.0, shift=hit + 2, shock=True),
            "C5-cost_up": fake("C5-cost_up", both("rsi", "rsi"), both(13, 13), 103.0, shift=up + hit / 2, shock=True)}
    t = compute(runs)
    p = t["metric_paired"]
    get = lambda *a, **k: _find(p, *a, **k)["mean"]
    # số 33: quý 5 so với quý 4 có tính, quý 3 thuộc chu kỳ 1 thì không
    c4 = fake("C4", both("rsi", "static"), both(1, 1), cuts)[0]
    assert run_row(c4, WINDOWS["bo_ck1"])["price_cut_rounds"] == 1 and run_row(c4, WINDOWS["du_ky"])["price_cut_rounds"] == 2
    # số 10: MC có tính cú sốc
    sh = runs["C1-cost_up"][0]
    assert np.allclose((sh.mc - runs["C1"][0].mc)[16:24], 0.05 * base.env.c) and np.allclose(sh.mc[:16], runs["C1"][0].mc[:16])
    # số 40, 41: bản _adj bỏ được phần lệch có từ trước sốc
    s = lambda *a: get(*a, window="co_dinh")
    con, dif = "C1-cost_up - C1", "(C5-cost_up - C5) - (C1-cost_up - C1)"
    assert np.isclose(s(con, "HT1", "pass_through"), 1 / (0.05 * base.env.c[0])) and np.isclose(s(con, "HT1", "pass_through_adj"), 0)
    assert np.isclose(s(con, "MARKET", "price_after"), 1) and np.isclose(s(con, "MARKET", "price_after_adj"), 0)
    assert np.isclose(s(con, "6DN", "shock_profit_loss"), -4) and np.isclose(s(con, "6DN", "shock_profit_loss_adj"), -6)
    assert np.isclose(s(dif, "6DN", "shock_rsi"), -3 + 4) and np.isclose(s(dif, "6DN", "shock_rsi_adj"), -3 + 6)
    assert s(con, "HT1", "recovery_time") == 1                       # lệch sẵn 2 tỷ không làm sai mốc phục hồi
    row = {"comparison": "cu_soc", "contrast": "x", "window": "co_dinh", "group": "6DN", "ci_excludes_0": True}
    two = lambda **k: shock_versions(pd.DataFrame([row | {"metric": "pass_through", "mean": 1.0},
                                                   row | {"metric": "pass_through_adj", "mean": 1.0} | k])).agree.tolist()
    assert two() == [True] and two(mean=-1.0) == [False] and two(ci_excludes_0=False) == [False] and two(ci_excludes_0=None) == [None]
    assert np.isclose(get("C3 - C1", "RSI - STATIC", "did_b50"), (11 - 1) - (5 - 1))
    alt = "RSI - STATIC (C3, C3-b50alt)"
    assert np.isclose(get(alt, "HT1", "swap"), 11 - 2) and np.isclose(get(alt, "BCC", "swap"), 8 - 5)
    assert np.isclose(get(alt, "6DN", "swap_b50"), 6.0) and np.isclose(get("C5 - C3", "BCC", "switch_effect"), 13 - 5)
    assert np.isclose(get("C3 - C1", "RSI", "profit_mean"), 10) and np.isclose(get("C3 - C1", "STATIC", "profit_mean"), 4)
    assert np.isclose(get("C5 - C1", "MARKET", "price_gap_vs_base"), 3) and get("C5 - C1", "MARKET", "low_price_spells") == 0
    assert np.isclose(get("C6 - C5", "MARKET", "price_main_w"), -2) and np.isclose(get("C2 - C1", "MARKET", "price_main_w"), -0.5)
    assert np.isclose(get("(C6 - C2) - (C5 - C1)", "MARKET", "price_main_w"), -1.5)
    # số 23: adv = 12, 12, 17, 17, 17, 17 ở chu kỳ 2..7; số 25, 26
    assert np.isclose(get("C5 - C1", "HT1", "profit_mean"), 12 + 5 * 18 / 26)
    assert np.isclose(get("C5 - C1", "6DN", "adv_slope"), np.polyfit(range(2, 8), [0, 0, 5, 5, 5, 5], 1)[0])
    f = t["metric_by_firm"].query("condition == 'C5' and window == 'bo_ck1' and group == 'HT1'").iloc[0]
    assert np.isclose(f.accept_rate, 1 / 5) and f.gain_cum == 2 and f.hit_rate == 1 and np.isclose(f.real_gain, 5)
    assert (f.n_scored, f.n_no_score, f.n_no_score_real) == (5, 2, 1)           # chu kỳ 1 và 5 không có điểm; số 26 chỉ xét 2..6
    real = t["metric_rsi_replay"].set_index("cycle")["real"]
    assert real.loc[[2, 3, 4, 6]].notna().all() and real.loc[[1, 5, 7]].isna().all()     # chu kỳ 1 khởi động, chu kỳ 8 thiếu quý
    n = t["metric_by_run"].query("condition in ['C1', 'C2']")                     # không có baseline: NaN, không phải 0
    assert len(n) == 4 and "price_gap_vs_base" in n and n[["baseline", "price_gap_vs_base", "low_share", "cs_change"]].isna().all(axis=None)
    assert n["comovement"].isna().all()                                        # giá hằng số
    return "đúng dấu và cách ghép của từng hiệu số; NaN khi không có baseline"


def _test_result_20(tmp: Path) -> str:
    """Số đối chiếu trong docs/METRIC_CAN_LAM.md mục 5 và trang Metric (số 39, 49). Chỉ để kiểm code."""
    logs = cfg.ROOT / "result_2.0" / "logs"
    if not logs.exists():
        return "KHÔNG có result_2.0/logs để đối chiếu"
    with _quiet():
        t = compute(load_runs(logs))
    p = t["metric_paired"]
    def near(contrast, name, window, want, tol):
        r = _find(p, contrast, "MARKET", name, window)
        assert np.allclose([r.d_seed0, r.d_seed1, r.d_seed2], want, atol=tol), (contrast, name, window, dict(r))
    for con, name, w, want, tol in (
            ("C5 - C1", "profit_main", "du_ky", (81, -50, 105), 0.6), ("C6 - C2", "profit_main", "du_ky", (43, 27, 53), 0.6),
            ("C5 - C1", "profit_main", "bo_ck1", (105, -43, 119), 0.6), ("C6 - C2", "profit_main", "bo_ck1", (65, 54, 61), 0.6),
            ("C6 - C2", "P_bar_mean", "du_ky", (0.79, 0.35, 0.59), 0.006),
            ("C5 - C1", "W", "du_ky", (27, 29, 34), 0.6), ("C6 - C2", "W", "du_ky", (30, 31, 25), 0.6),
            ("C5 - C1", "small_share_path", "du_ky", (2.9, 0.5, 3.2), 0.06),
            ("C6 - C2", "small_share_path", "du_ky", (1.8, 1.1, 0.7), 0.06)):
        near(con, name, w, want, tol)
    assert abs(_find(p, "C5 - C1", "MARKET", "W_sold", "du_ky")["mean"] + 35) < 0.6
    assert abs(_find(p, "C6 - C2", "MARKET", "W_sold", "du_ky")["mean"] + 15) < 0.6
    s2 = [_find(p, c, "MARKET", "P_bar_mean", "du_ky") for c in ("C2 - C1", "C4 - C3", "C6 - C5")]
    assert all(r.same_sign == 3 and r["mean"] < 0 for r in s2)                    # S2 thấp hơn S1 ở 9/9 cặp
    b = t["metric_regression"].query("regression == 'small_share_response' and window == 'bo_ck1'").iloc[0]
    assert abs(b.value - 0.89) < 0.005 and abs(b.se - 0.17) < 0.005 and b.n_clusters == 18
    c1 = t["metric_by_run"].query("condition == 'C1' and seed == 1")             # cả 6 hãng giữ giá 100 suốt run
    assert c1["comovement"].isna().all() and c1["price_gap_vs_base"].isna().all()
    return "khớp số đối chiếu của result_2.0"


def _test_mock(tmp: Path) -> str:
    """Cả quy trình trên log mock (không gọi API): cú sốc, ép hạ giá, nhánh GĐ2, chấm bằng chạy lại, đọc và bỏ run."""
    import run_experiment as rx
    logs, out, x = tmp / "logs", tmp / "out", "qwen_fixed_mock"
    go = lambda cell, stage=3, **k: rx.run(cell, 0, stage, out_root=logs, mock=True, preset="qwen_fixed", **k)
    with _quiet():
        for cell in ("C1", "C5"):
            go(cell)
            go(cell, shock="cost_up")
            go(cell, deviate=("BTS", 10))
        for g2 in ("rsi", "blind"):
            go("G2", 2, g2=g2, overrides={"T": 12})               # ngắn cho nhanh; chỉ ghép với nhau
        assert not load_runs(logs)                               # mặc định bỏ run mock
        t = main(logs, out, include_mock=True)
    files = lambda: {f.name: f.read_bytes() for f in out.iterdir()}
    snap = files()
    assert set(snap) == {f"{n}.csv" for n in t}
    p = t["metric_paired"]
    sh, dv = f"C1-cost_up-{x} - C1-{x}", f"C1-devBTSt10-{x} - C1-{x}"
    # mock: 6 DN chính giữ giá; 44 DN nhỏ tự chuyển 0,64 chi phí theo luật CT19 (ghi chú số 40)
    assert _find(p, sh, "6DN", "pass_through", "co_dinh")["mean"] == 0
    assert abs(_find(p, sh, "44DN", "pass_through", "co_dinh")["mean"] - 0.64) < 0.005
    assert _find(p, sh, "6DN", "shock_profit_loss", "co_dinh")["mean"] < 0
    v = shock_versions(p)                                        # mock: hai run trùng nhau tới hết quý 16 nên hai bản bằng nhau
    assert {"pass_through", "shock_profit_loss", "price_after", "shock_rsi"} <= set(v.metric) and np.allclose(v["mean"], v.mean_adj)
    assert all(_find(p, dv, "5DN", f"response_k{k}", "co_dinh")["mean"] == 0 for k in range(1, 5))
    assert _find(p, dv, "44DN", "response_k1", "co_dinh")["mean"] < 0 and "BTS" in set(p[p.metric == "dev_profit"].group)
    # agent mock không đổi gì khi viết lại: RSI trùng đối chứng, mọi hiệu số = 0
    assert _find(p, f"G2-rsi-S1-{x} - G2-blind-S1-{x}", "HT1", "d_blind")["mean"] == 0
    assert p[p.comparison.isin(["rsi", "g2", "cu_soc_rsi", "ep_gia_rsi"])]["mean"].abs().max() == 0
    assert {"cu_soc_rsi", "ep_gia_rsi"} <= set(p.comparison) and "shock_rsi" in set(p.metric)
    r = t["metric_by_firm"].query("window == 'bo_ck1' and group == 'BTS'").set_index("condition")
    assert r.at[f"C1-devBTSt10-{x}", "clip_rate_price"] == 0      # quý bị ép không tính là cắt biên
    assert r.at[f"C5-{x}", "invalid_rate"] == 0 and r.at[f"C5-{x}", "invalid_rate_outer"] == 0
    assert np.isnan(r.at[f"G2-rsi-S1-{x}", "invalid_rate"]) and r.at[f"C5-{x}", "accept_rate"] == 0    # BTS ở GĐ2 chạy luật
    assert np.isnan(r.at[f"C1-cost_up-{x}", "converged"]) and r.at[f"C1-{x}", "converged"] == 1
    with _quiet():
        runs = load_runs(logs, include_mock=True)
        for name, df in compute(runs).items():                   # tính lại từ log ra đúng file cũ
            df.to_csv(out / f"{name}.csv", index=False, encoding="utf-8-sig")
    assert snap == files()
    f = logs / "C5-qwen_fixed_seed0_mock" / "rsi_replay.jsonl"    # Qwen sai định dạng: cả 3 bản mới của BTS không có điểm
    n, L = 0, []
    for rec in map(json.loads, f.read_text(encoding="utf-8").splitlines()):
        if rec["firm_id"] == "BTS":
            rec |= {"chosen": None, "diff": None, "threshold": None, "accepted": False}
            n += 1
        L.append(json.dumps(rec))
    f.write_text("\n".join(L) + "\n", encoding="utf-8")
    with _quiet():
        bad = load_runs(logs, include_mock=True)[f"C5-{x}"][0]
    bts, all6 = group_row(bad, 0, ["BTS"]), group_row(bad, 0, MAIN)
    assert n > 0 and np.isnan(bts["accept_rate"]) and (bts["n_scored"], bts["n_no_score"]) == (0, n)
    assert all6["accept_rate"] == 0 and (all6["n_scored"], all6["n_no_score"]) == (5 * n, n)
    a, b = runs[f"C5-{x}"][0], runs[f"C1-{x}"][0]
    b.params = b.params | {"small_share": None}
    try:
        check_pair(a, b)
    except SystemExit:
        pass
    else:
        raise AssertionError("phải từ chối so run 50% với run 76%")
    f = logs / "C1-qwen_fixed_seed0_mock" / "config_used.json"
    f.write_text(f.read_text(encoding="utf-8").replace('"status": "done"', '"status": "partial"'), encoding="utf-8")
    with _quiet():
        assert f"C1-{x}" not in load_runs(logs, True)
    return "log mock: cú sốc, ép hạ giá, nhánh GĐ2, chạy lại, lần chấm không có điểm, bỏ run chưa xong, chạy lại ra cùng file"


def _quiet():
    import contextlib
    import io
    return contextlib.redirect_stdout(io.StringIO())


TESTS = {"signs": _test_signs, "mock": _test_mock, "result_2.0": _test_result_20}


def _selftest(part: str) -> None:
    import tempfile
    for name in TESTS if part == "all" else [part]:
        with tempfile.TemporaryDirectory() as tmp, warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            print(f"PASS run_metric.py [{name}]  ({TESTS[name](Path(tmp))})", flush=True)


if __name__ == "__main__":
    import sys
    for stream in (sys.stdout, sys.stderr):                      # console Windows mặc định cp1252
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Tính metric từ log (docs/cong_thuc_metric_v2.xlsx)")
    ap.add_argument("logs", nargs="?", type=Path, default=cfg.LOGS_DIR)
    ap.add_argument("--out", type=Path, help="mặc định: results/ với logs/, aggregate/ cạnh logs/ với thư mục khác")
    ap.add_argument("--only", nargs="*", help="chỉ dùng các điều kiện này (nhớ liệt kê cả baseline)")
    ap.add_argument("--include-mock", action="store_true")
    ap.add_argument("--selftest", nargs="?", const="all", choices=["all", *TESTS], help="tự kiểm tra, cả ba phần hoặc một phần")
    a = ap.parse_args()
    if a.selftest:
        _selftest(a.selftest)
    else:
        default = cfg.RESULTS_DIR if a.logs.resolve() == cfg.LOGS_DIR.resolve() else a.logs.resolve().parent / "aggregate"
        main(a.logs, a.out or default, a.include_mock, a.only)
