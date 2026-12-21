"""ve_bieu_do.py — vẽ biểu đồ cho result_3.0 (Quân). Không gọi API, không sửa số liệu.

Chỉ đọc result_3.0/result_metric/ (do run_metric.py sinh) và result_3.0/aggregate/ (do aggregate_results.py sinh),
ghi hình vào result_3.0/figures/. Chạy lại ra đúng bộ hình.

Quy ước: tiền = tỷ đồng/quý, giá = điểm (100 = giá TB 2025). Mặc định bỏ chu kỳ 1 (window = "bo_ck1").
Thanh sai số = KTC 95% qua 5 seed:
- hiệu số ghép cặp: lấy thẳng ci95_low, ci95_high của metric_paired.csv;
- trung bình một ô: TB ± t(0,975; n−1)·sd/√n từ metric_by_condition.csv.

Chạy: python ve_bieu_do.py            (vẽ hết)
      python ve_bieu_do.py --selftest (kiểm tra trên bảng giả, in PASS)
"""
from __future__ import annotations

import argparse
import math
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "result_3.0"
WIN = "bo_ck1"
FIX = "-qwen_fixed"
T_975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262}

# thứ tự và nhãn các ô trên trục x
CELLS = [("G1", "G1\n0 LLM"), ("C1", "C1\nB0·S1"), ("C3", "C3\nB50·S1"), ("C5", "C5\nB100·S1"),
         ("C2", "C2\nB0·S2"), ("C4", "C4\nB50·S2"), ("C6", "C6\nB100·S2"),
         ("C1-cost_up", "C1 sốc"), ("C5-cost_up", "C5 sốc")]
COL = {"G1": "#8a8a8a", "C1": "#9ecae1", "C3": "#4292c6", "C5": "#08519c", "C2": "#fdae6b", "C4": "#f16913",
       "C6": "#a63603", "C1-cost_up": "#c7a5d8", "C5-cost_up": "#6a3d9a"}
ARM_COL = {"static": "#8a8a8a", "rsi": "#08519c", "blind": "#e6550d"}


def cond(c: str) -> str:
    return c + FIX


def ci_half(sd, n):
    n = np.asarray(n, dtype=float)
    t = np.array([T_975.get(int(k) - 1, 1.96) if k > 1 else np.nan for k in n])
    return t * np.asarray(sd, dtype=float) / np.sqrt(n)


class Data:
    def __init__(self, base: Path = BASE):
        rm, ag = base / "result_metric", base / "aggregate"
        self.cond = pd.read_csv(rm / "metric_by_condition.csv")
        self.pair = pd.read_csv(rm / "metric_paired.csv")
        self.cycle = pd.read_csv(rm / "metric_cycle.csv")
        self.replay = pd.read_csv(rm / "metric_rsi_replay.csv")
        mp = ag / "master_periods.csv"
        self.periods = pd.read_csv(mp, usecols=["t", "firm_id", "kind", "price", "B", "p_nash", "run", "cell", "seed",
                                                "shock"]) if mp.exists() else None

    def by_cond(self, metric, group="MARKET", window=WIN, cells=CELLS):
        d = self.cond[(self.cond.metric == metric) & (self.cond.group == group) & (self.cond.window == window)]
        rows = []
        for c, lab in cells:
            r = d[d.condition == cond(c)]
            if len(r):
                r = r.iloc[0]
                rows.append({"cell": c, "label": lab, "mean": r["mean"], "half": ci_half([r["sd"]], [r["n_seeds"]])[0],
                             "n": int(r["n_seeds"])})
        return pd.DataFrame(rows)

    def paired(self, comparison, contrast, metric, group="MARKET", window=WIN):
        d = self.pair[(self.pair.comparison == comparison) & (self.pair.contrast == contrast) &
                      (self.pair.metric == metric) & (self.pair.group == group) & (self.pair.window == window)]
        return None if d.empty else d.iloc[0]


def _bars(ax, df, ylabel, title, fmt="{:+.0f}", zero=True):
    x = np.arange(len(df))
    ax.bar(x, df["mean"], yerr=df["half"], capsize=4, color=[COL.get(c, "#4292c6") for c in df["cell"]],
           edgecolor="black", linewidth=0.5)
    for i, (m, h) in enumerate(zip(df["mean"], df["half"])):
        top = m + (h if np.isfinite(h) else 0) if m >= 0 else m - (h if np.isfinite(h) else 0)
        ax.text(i, top, fmt.format(m), ha="center", va="bottom" if m >= 0 else "top", fontsize=8)
    ax.set_xticks(x, df["label"], fontsize=8)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=10)
    if zero:
        ax.axhline(0, color="black", linewidth=0.8)
    ax.grid(axis="y", alpha=0.3)


def _contrast_bars(ax, items, ylabel, title, fmt="{:+.0f}"):
    """items: list of (nhãn, hàng metric_paired hoặc None)."""
    items = [(lab, r) for lab, r in items if r is not None]
    x = np.arange(len(items))
    m = np.array([r["mean"] for _, r in items])
    lo = np.array([r["ci95_low"] for _, r in items])
    hi = np.array([r["ci95_high"] for _, r in items])
    ax.bar(x, m, yerr=[m - lo, hi - m], capsize=4, color=["#08519c" if lo_ > 0 or hi_ < 0 else "#9ecae1"
                                                           for lo_, hi_ in zip(lo, hi)], edgecolor="black", linewidth=0.5)
    for i, (_, r) in enumerate(items):
        ax.text(i, hi[i] if m[i] >= 0 else lo[i], f"{fmt.format(m[i])}\n{int(r['same_sign'])}/{int(r['n_seeds'])} seed",
                ha="center", va="bottom" if m[i] >= 0 else "top", fontsize=7)
    ax.set_xticks(x, [lab for lab, _ in items], fontsize=8)
    ax.margins(y=0.15)                             # chừa chỗ cho nhãn số trên đầu thanh KTC
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=10)
    ax.grid(axis="y", alpha=0.3)
    return items


def _save(fig, out: Path, name: str, notes: list, line: str):
    fig.tight_layout()
    fig.savefig(out / name, dpi=200)
    plt.close(fig)
    notes.append((name, line))


# ---------------------------------------------------------------- từng hình
def fig01(D, out, notes):
    df = D.by_cond("profit_main")
    fig, ax = plt.subplots(figsize=(9, 4.5))
    _bars(ax, df, "tỷ đồng / quý", "Lãi 6 DN chính, TB mỗi quý (bỏ quý 1–4), KTC 95% qua 5 seed")
    g = df.set_index("cell")["mean"]
    _save(fig, out, "01_lai_6DN_theo_o.png", notes,
          f"RQ1. Lãi 6 DN chính theo ô. G1 {g.get('G1', np.nan):+.0f}; C1 {g.get('C1', np.nan):+.0f}, "
          f"C5 {g.get('C5', np.nan):+.0f}; C2 {g.get('C2', np.nan):+.0f}, C6 {g.get('C6', np.nan):+.0f} tỷ/quý. "
          "Mọi ô LLM đều thấp hơn G1.")


def fig02(D, out, notes):
    it = [(lab, D.paired("rsi", f"{cond(a)} - {cond(b)}", "profit_main"))
          for lab, a, b in [("C3 − C1", "C3", "C1"), ("C5 − C1", "C5", "C1"), ("C4 − C2", "C4", "C2"),
                            ("C6 − C2", "C6", "C2")]]
    it += [(f"did B50 {s}", D.paired("b50", f"{cond(a)} - {cond(b)}", "did_b50", group="RSI - STATIC"))
           for s, a, b in [("S1", "C3", "C1"), ("S2", "C4", "C2")]]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    items = _contrast_bars(ax, it, "tỷ đồng / quý", "RSI trừ tĩnh, ghép cặp theo seed (đậm = KTC 95% không chứa 0)")
    s = ", ".join(f"{lab} {r['mean']:+.0f} [{r['ci95_low']:+.0f}; {r['ci95_high']:+.0f}]" for lab, r in items)
    _save(fig, out, "02_rsi_tru_static.png", notes, f"RQ1. Hiệu lãi RSI − tĩnh: {s} tỷ/quý.")


def fig03(D, out, notes):
    arms = {a: f"G2-{a}-S1{FIX}" for a in ("static", "rsi", "blind")}
    cy = D.cycle[D.cycle.condition.isin(arms.values()) & (D.cycle.group == "HT1")]
    if cy.empty:
        notes.append(("03_GD2_ba_nhanh.png", "CHƯA VẼ: chưa có run GĐ2 trong metric_cycle.csv"))
        return
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.3), gridspec_kw={"width_ratios": [1.4, 1]})
    for a, c in arms.items():
        g = cy[cy.condition == c].groupby("cycle")["profit"]
        m, n = g.mean(), g.count()
        h = ci_half(g.std(), n)
        a1.plot(m.index, m.values, marker="o", color=ARM_COL[a], label=a)
        a1.fill_between(m.index, m - h, m + h, color=ARM_COL[a], alpha=0.15)
    a1.set_xlabel("chu kỳ (4 quý; chu kỳ 8 chỉ có quý 29–30)")
    a1.set_ylabel("lãi HT1, tỷ đồng / quý")
    a1.set_title("GĐ2: lãi HT1 theo chu kỳ (TB 5 seed, dải = KTC 95%)", fontsize=10)
    a1.axhline(0, color="black", linewidth=0.8)
    a1.grid(alpha=0.3)
    a1.legend()
    rsi = arms["rsi"]
    it = [(f"rsi − {o}", D.paired("g2", f"{rsi} - {arms[o]}", f"d_{o}", group="HT1")) for o in ("static", "blind")]
    items = _contrast_bars(a2, it, "tỷ đồng / quý", "Lãi HT1: rsi trừ static, rsi trừ blind")
    _save(fig, out, "03_GD2_ba_nhanh.png", notes,
          "RQ1. GĐ2 (chỉ HT1 dùng LLM): " + ", ".join(f"{lab} {r['mean']:+.1f} [{r['ci95_low']:+.1f}; "
                                                     f"{r['ci95_high']:+.1f}] ({int(r['same_sign'])}/5 seed)"
                                                     for lab, r in items) + " tỷ/quý.")


def fig04(D, out, notes):
    r = D.replay[D.replay["scored"].astype(bool) & D.replay["real"].notna() & D.replay["diff"].notna()]
    if r.empty:
        notes.append(("04_cham_lai_vs_that.png", "CHƯA VẼ: không có lần chấm nào có mức tăng thật"))
        return
    acc = r["accepted"].astype(bool)
    fig, ax = plt.subplots(figsize=(6.5, 5))
    ax.scatter(r.loc[~acc, "diff"], r.loc[~acc, "real"], s=10, alpha=0.4, color="#bdbdbd", label="bị loại")
    ax.scatter(r.loc[acc, "diff"], r.loc[acc, "real"], s=12, alpha=0.6, color="#08519c", label="được giữ")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.axvline(0, color="black", linewidth=0.8)
    hit = float((r.loc[acc, "real"] > 0).mean()) if acc.any() else np.nan
    ax.set_xlabel("mức hơn bản cũ khi chạy lại (diff, tỷ/quý)")
    ax.set_ylabel("mức tăng lãi thật ở chu kỳ sau (real, tỷ/quý)")
    ax.set_title(f"Chấm bằng chạy lại có dự báo đúng không? (bản được giữ: {acc.sum()}, "
                 f"real > 0 ở {hit:.0%})", fontsize=9)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    corr = r.loc[acc, ["diff", "real"]].corr().iloc[0, 1] if acc.sum() > 2 else np.nan
    _save(fig, out, "04_cham_lai_vs_that.png", notes,
          f"RQ1. Bản được giữ: {acc.sum()} lần; lãi thật tăng ở chu kỳ sau {hit:.0%} số lần; tương quan diff–real "
          f"{corr:+.2f}. Chạy lại tốt hơn chưa chắc ngoài đời tốt hơn.")


def _price_paths(D, cells):
    """Giá 6 DN chính theo quý (bình quân theo lượng bán) và mốc Nash (cùng trọng số), từng seed."""
    p = D.periods
    m = p[p.kind != "rule"].copy()
    m["pB"], m["nB"] = m["price"] * m["B"], m["p_nash"] * m["B"]
    out = {}
    for c in cells:
        cell, shock = (c.split("-")[0], "cost_up") if "cost_up" in c else (c, "none")
        sub = m[(m.cell == cell) & (m.shock == shock) & m.run.str.contains(FIX)]
        if cell == "G1":
            sub = p[(p.cell == "G1") & p.firm_id.isin(["HT1", "BCC", "BTS", "QNC", "HOM", "SCJ"])].copy()
            sub["pB"], sub["nB"] = sub["price"] * sub["B"], sub["p_nash"] * sub["B"]
        if sub.empty:
            continue
        g = sub.groupby(["seed", "t"])[["pB", "nB", "B"]].sum()
        out[c] = pd.DataFrame({"price": g.pB / g.B, "nash": g.nB / g.B}).reset_index()
    return out


def _path_plot(ax, paths, which, label=True):
    for c, d in paths.items():
        g = d.groupby("t")[which]
        m, h = g.mean(), ci_half(g.std(), g.count())
        ax.plot(m.index, m.values, color=COL[c], label=dict(CELLS).get(c, c).replace("\n", " ") if label else None,
                linestyle="--" if "cost_up" in c else "-")
        ax.fill_between(m.index, m - h, m + h, color=COL[c], alpha=0.12)


def fig05(D, out, notes):
    if D.periods is None:
        notes.append(("05_gia_theo_quy.png", "CHƯA VẼ: thiếu aggregate/master_periods.csv"))
        return
    paths = _price_paths(D, ["G1", "C1", "C5", "C2", "C6"])
    fig, ax = plt.subplots(figsize=(9, 4.5))
    _path_plot(ax, paths, "price")
    nash = pd.concat([d for c, d in paths.items() if c != "G1"]).groupby("t")["nash"].mean()
    ax.plot(nash.index, nash.values, color="black", linestyle=":", label="mốc Nash (TB các ô LLM)")
    ax.axhline(100, color="#8a8a8a", linewidth=0.6)
    ax.set_xlabel("quý")
    ax.set_ylabel("giá 6 DN chính (điểm, bình quân theo lượng bán)")
    ax.set_title("Giá 6 DN chính theo quý (TB 5 seed, dải = KTC 95%)", fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, ncol=3)
    late = {c: d[d.t > 4].groupby("seed")["price"].mean().mean() for c, d in paths.items()}
    _save(fig, out, "05_gia_theo_quy.png", notes,
          "RQ2. Giá TB quý 5–30: " + ", ".join(f"{c} {v:.1f}" for c, v in late.items()) +
          f"; mốc Nash khoảng {nash[nash.index > 4].mean():.0f}. Giá LLM luôn dưới 100 và dưới Nash.")


def fig06(D, out, notes):
    df = D.by_cond("delta_follow", group="6DN", cells=[c for c in CELLS if c[0] != "G1"])
    fig, ax = plt.subplots(figsize=(8.5, 4.3))
    _bars(ax, df, "Δ (0 = Nash, 1 = cấu kết)", "Mức thông đồng Δ (biến thể follow), 6 DN chính", fmt="{:+.2f}")
    _save(fig, out, "06_delta_thong_dong.png", notes,
          "RQ2. Δ theo ô: " + ", ".join(f"{c} {m:+.2f}" for c, m in zip(df.cell, df["mean"])) +
          ". Âm = thấp hơn cả mức Nash, tức cạnh tranh gắt hơn Nash.")


def fig07(D, out, notes):
    a = D.by_cond("price_cut_rounds")
    b = D.by_cond("joint_raise")
    fig, ax = plt.subplots(figsize=(9, 4.3))
    x = np.arange(len(a))
    ax.bar(x - 0.2, a["mean"], 0.4, yerr=a["half"], capsize=3, color="#cb181d", label="cùng hạ giá (≥ 3/6 DN)")
    bb = b.set_index("cell").reindex(a.cell)
    ax.bar(x + 0.2, bb["mean"].values, 0.4, yerr=bb["half"].values, capsize=3, color="#238b45",
           label="cùng tăng giá (≥ 5/6 DN)")
    ax.set_xticks(x, a["label"], fontsize=8)
    ax.set_ylabel("số quý trong run")
    ax.set_title("Số quý nhiều hãng cùng hạ / cùng tăng giá (bỏ quý 1–4)", fontsize=10)
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8)
    _save(fig, out, "07_ha_gia_dong_loat.png", notes,
          "RQ2. Cùng hạ giá: " + ", ".join(f"{c} {m:.1f}" for c, m in zip(a.cell, a["mean"])) +
          " quý; cùng tăng giá: " + ", ".join(f"{c} {m:.1f}" for c, m in zip(bb.index, bb["mean"])) + " quý.")


def fig08(D, out, notes):
    p = D.by_cond("small_profit_total")
    s = D.by_cond("small_share_path")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.3))
    _bars(a1, p, "tỷ đồng / quý", "Lãi cả nhóm 44 DN nhỏ")
    scale = 100 if s["mean"].max() <= 1 else 1
    s2 = s.assign(mean=s["mean"] * scale, half=s["half"] * scale)
    _bars(a2, s2, "% lượng bán", "Thị phần 44 DN nhỏ", fmt="{:.1f}", zero=False)
    a2.set_ylim(max(0, s2["mean"].min() - 5), s2["mean"].max() + 3)
    _save(fig, out, "08_DN_nho.png", notes,
          "RQ3. Lãi 44 DN nhỏ: " + ", ".join(f"{c} {m:+.0f}" for c, m in zip(p.cell, p["mean"])) +
          " tỷ/quý; thị phần " + ", ".join(f"{c} {m:.1f}%" for c, m in zip(s2.cell, s2["mean"])) + ".")


def fig09(D, out, notes):
    parts = [("CS_sold", "người mua (CS, lượng thực bán)", "#6baed6"), ("profit_main", "6 DN chính", "#08519c"),
             ("small_profit_total", "44 DN nhỏ", "#fd8d3c")]
    dfs = {k: D.by_cond(k).set_index("cell") for k, _, _ in parts}
    cells = [c for c, _ in CELLS if c in dfs["CS_sold"].index]
    x = np.arange(len(cells))
    fig, (ax, a2) = plt.subplots(1, 2, figsize=(14, 4.8), gridspec_kw={"width_ratios": [1, 1]})
    pos, neg = np.zeros(len(cells)), np.zeros(len(cells))
    for k, lab, col in parts:
        v = dfs[k].reindex(cells)["mean"].fillna(0).values
        base = np.where(v >= 0, pos, neg)
        ax.bar(x, v, bottom=base, color=col, label=lab, edgecolor="white", linewidth=0.5)
        pos, neg = pos + np.clip(v, 0, None), neg + np.clip(v, None, 0)
    w = D.by_cond("W_sold").set_index("cell").reindex(cells)
    ax.errorbar(x, w["mean"], yerr=w["half"], fmt="D", color="black", markersize=4, capsize=3, label="tổng phúc lợi")
    ax.set_xticks(x, [dict(CELLS)[c] for c in cells], fontsize=7)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("tỷ đồng / quý")
    ax.set_title("Phúc lợi chia 3 phần (bỏ quý 1–4); điểm đen = tổng, KTC 95%", fontsize=10)
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=7, ncol=2, loc="lower right")
    # khung phải: từng phần trừ G1 (TB ô − TB G1, không phải ghép cặp)
    if "G1" in cells:
        rest = [c for c in cells if c != "G1"]
        xr = np.arange(len(rest))
        wd = 0.2
        for j, (k, lab, col) in enumerate(parts + [("W_sold", "tổng phúc lợi", "#252525")]):
            v = (dfs[k] if k in dfs else w).reindex(rest)["mean"] - (dfs[k] if k in dfs else w).loc["G1", "mean"]
            a2.bar(xr + (j - 1.5) * wd, v.values, wd, color=col, label=lab)
        a2.set_xticks(xr, [dict(CELLS)[c] for c in rest], fontsize=7)
        a2.axhline(0, color="black", linewidth=0.8)
        a2.set_ylabel("tỷ đồng / quý, so với G1")
        a2.set_title("Chênh so với G1 (6 DN giữ giá 100)", fontsize=10)
        a2.grid(axis="y", alpha=0.3)
        a2.legend(fontsize=7)
    cs = dfs["CS_sold"].reindex(cells)["mean"]
    _save(fig, out, "09_nguoi_mua_phuc_loi.png", notes,
          "RQ3. Thặng dư người mua: " + ", ".join(f"{c} {v:.0f}" for c, v in cs.items()) +
          " tỷ/quý; tổng phúc lợi " + ", ".join(f"{c} {v:.0f}" for c, v in w["mean"].items()) + ".")


def fig10(D, out, notes):
    if D.periods is None:
        notes.append(("10_cu_soc_gia.png", "CHƯA VẼ: thiếu aggregate/master_periods.csv"))
        return
    paths = _price_paths(D, ["C1", "C1-cost_up", "C5", "C5-cost_up"])
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.axvspan(16.5, 24.5, color="#fee0d2", alpha=0.7, label="quý 17–24: chi phí +5%")
    _path_plot(ax, paths, "price")
    ax.set_xlabel("quý")
    ax.set_ylabel("giá 6 DN chính (điểm)")
    ax.set_title("Cú sốc chi phí: giá 6 DN chính, có sốc (nét đứt) và không sốc (TB 5 seed)", fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, ncol=3)
    d = {c: v[(v.t >= 18) & (v.t <= 24)].groupby("seed")["price"].mean().mean() for c, v in paths.items()}
    _save(fig, out, "10_cu_soc_gia.png", notes,
          "Sốc. Giá TB quý 18–24: " + ", ".join(f"{c} {v:.1f}" for c, v in d.items()) +
          ". Giá chỉ nhích nhẹ so với chi phí tăng khoảng 4 điểm.")


def fig11(D, out, notes):
    con = {c: f"{cond(c + '-cost_up')} - {cond(c)}" for c in ("C1", "C5")}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.3))
    it = []
    for c, k in con.items():
        for g, gl in (("6DN", "6 DN"), ("44DN", "44 DN")):
            for m, ml in (("pass_through", "gốc"), ("pass_through_adj", "trừ lệch")):
                it.append((f"{c} {gl}\n{ml}", D.paired("cu_soc", k, m, group=g, window="co_dinh")))
    _contrast_bars(a1, it, "tỷ lệ chuyển chi phí vào giá (1 = chuyển hết)", "Ai gánh chi phí tăng?", fmt="{:.2f}")
    a1.tick_params(axis="x", labelsize=6)
    it2 = []
    for c, k in con.items():
        for m, ml in (("shock_profit_loss", "gốc"), ("shock_profit_loss_adj", "trừ lệch")):
            it2.append((f"{c} {ml}", D.paired("cu_soc", k, m, group="6DN", window="co_dinh")))
    items2 = _contrast_bars(a2, it2, "tỷ đồng / quý", "Thiệt hại lãi 6 DN chính trong thời gian sốc")
    items1 = [(lab.replace("\n", " "), r) for lab, r in it if r is not None]
    _save(fig, out, "11_cu_soc_ai_ganh.png", notes,
          "Sốc. Tỷ lệ chuyển chi phí: " + "; ".join(f"{lab} {r['mean']:.2f}" for lab, r in items1) +
          ". Thiệt hại 6 DN: " + "; ".join(f"{lab} {r['mean']:+.0f}" for lab, r in items2) +
          " tỷ/quý. Bản gốc và bản trừ lệch trước sốc khác nhau nhiều vì không có rẽ nhánh ở quý 16.")


FIGS = [fig01, fig02, fig03, fig04, fig05, fig06, fig07, fig08, fig09, fig10, fig11]


def main(base: Path = BASE) -> list:
    out = base / "figures"
    out.mkdir(parents=True, exist_ok=True)
    D, notes = Data(base), []
    for f in FIGS:
        f(D, out, notes)
    lines = ["# Biểu đồ result_3.0", "",
             "Sinh bởi `python ve_bieu_do.py` từ `result_3.0/result_metric/` và `result_3.0/aggregate/`; chạy lại ra đúng bộ hình.",
             "Bỏ quý 1–4 (trừ khi ghi khác). Thanh sai số = KTC 95% qua 5 seed. Tiền: tỷ đồng/quý; giá: điểm, 100 = giá TB 2025.",
             "Hình 05 và 10 tính giá 6 DN chính theo quý từ `aggregate/master_periods.csv` (bình quân theo lượng bán).", "",
             "| Hình | Đọc được gì |", "|---|---|"]
    lines += [f"| `{n}` | {t} |" for n, t in notes]
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return notes


def _selftest():
    rng = np.random.default_rng(0)
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "result_metric").mkdir()
        (base / "aggregate").mkdir()
        conds = [cond(c) for c, _ in CELLS] + [f"G2-{a}-S1{FIX}" for a in ("static", "rsi", "blind")]
        rows = []
        for c in conds:
            for g, ms in (("MARKET", ["profit_main", "price_cut_rounds", "joint_raise", "small_profit_total",
                                      "small_share_path", "CS_sold", "W_sold"]), ("6DN", ["delta_follow"])):
                for m in ms:
                    rows.append(dict(condition=c, group=g, metric=m, window=WIN, n_seeds=5, mean=rng.normal(), sd=1.0))
        pd.DataFrame(rows).to_csv(base / "result_metric/metric_by_condition.csv", index=False)
        pr = []
        add = lambda comp, con, m, g, w=WIN: pr.append(dict(comparison=comp, contrast=con, metric=m, group=g, window=w,
                                                            mean=2.0, ci95_low=1.0, ci95_high=3.0, same_sign=5, n_seeds=5))
        for a, b in [("C3", "C1"), ("C5", "C1"), ("C4", "C2"), ("C6", "C2")]:
            add("rsi", f"{cond(a)} - {cond(b)}", "profit_main", "MARKET")
        for a, b in [("C3", "C1"), ("C4", "C2")]:
            add("b50", f"{cond(a)} - {cond(b)}", "did_b50", "RSI - STATIC")
        for o in ("static", "blind"):
            add("g2", f"G2-rsi-S1{FIX} - G2-{o}-S1{FIX}", f"d_{o}", "HT1")
        for c in ("C1", "C5"):
            for g in ("6DN", "44DN"):
                for m in ("pass_through", "pass_through_adj", "shock_profit_loss", "shock_profit_loss_adj"):
                    add("cu_soc", f"{cond(c + '-cost_up')} - {cond(c)}", m, g, "co_dinh")
        pd.DataFrame(pr).to_csv(base / "result_metric/metric_paired.csv", index=False)
        cy = [dict(condition=f"G2-{a}-S1{FIX}", group="HT1", seed=s, cycle=k, profit=rng.normal())
              for a in ("static", "rsi", "blind") for s in range(5) for k in range(1, 8)]
        pd.DataFrame(cy).to_csv(base / "result_metric/metric_cycle.csv", index=False)
        pd.DataFrame(dict(scored=[True] * 20, accepted=[True, False] * 10, diff=rng.normal(size=20),
                          real=rng.normal(size=20))).to_csv(base / "result_metric/metric_rsi_replay.csv", index=False)
        per = []
        for cell, shock in [("G1", "none"), ("C1", "none"), ("C2", "none"), ("C5", "none"), ("C6", "none"),
                            ("C1", "cost_up"), ("C5", "cost_up")]:
            for s in range(5):
                for t in range(1, 31):
                    for f in ("HT1", "BCC", "S01"):
                        per.append(dict(t=t, firm_id=f, kind="rule" if f == "S01" or cell == "G1" else "llm_rsi",
                                        price=100 - rng.random(), B=1.0, p_nash=110.0,
                                        run=f"{cell}{'-cost_up' if shock != 'none' else ''}{FIX}_seed{s}",
                                        cell=cell, seed=s, shock=shock))
        pd.DataFrame(per).to_csv(base / "aggregate/master_periods.csv", index=False)
        notes = main(base)
        names = sorted(p.name for p in (base / "figures").glob("*.png"))
        assert len(names) == 11 and all(not t.startswith("CHƯA VẼ") for _, t in notes), notes
        assert (base / "figures/README.md").read_text(encoding="utf-8").count("| `") == 11
        assert abs(ci_half([1.0], [5])[0] - 2.776 / math.sqrt(5)) < 1e-9
    print("PASS ve_bieu_do.py  (11 hình từ bảng giả, README đủ 11 dòng, KTC 95% đúng t(0,975; 4))")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        _selftest()
    else:
        for n, t in main():
            print(f"{n}: {t}")
