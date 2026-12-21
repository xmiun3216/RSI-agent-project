"""metric.py — công thức metric của bài, theo docs/cong_thuc_metric_v2.xlsx (Tâm).

"số n" = STT ở trang "Metric" của file đó, (CTm) = số công thức trong sheet của nhóm. Mọi metric mới đều là ĐỀ XUẤT,
chờ nhóm chốt. Ngưỡng lấy từ config.METRIC. Δ theo lợi nhuận (số 46–48, CT48–50) nằm ở benchmarks.py; điểm chạy lại
và luật giữ bản (số 44–45, CT46–47) ở replay.py, rsi_loop.py. Các số ở phần Phụ lục của file công thức (7, 12–14, 17,
21) không có ở đây; code cũ của chúng vẫn ở metric_thu.py.

Hàm thuần numpy: không đọc file, không gọi LLM. run_metric.py đọc log, ghép baseline rồi gọi các hàm này.
Quy ước đầu vào:
  - mảng theo hãng có dạng T×n, hàng = quý; giá = NaN khi hãng đã rời thị trường;
  - hậu tố _prev: giá trị quý trước của đúng ô đó (lấy từ log, kể cả khi quý trước nằm ngoài cửa sổ đang tính);
  - start, end, t0 là số thứ tự quý (từ 1), đúng như cột t của periods.csv;
  - tiền: cùng đơn vị với đầu vào (run_metric.py đổi sang tỷ/quý).

Chạy:  python metric.py   (tự kiểm tra bằng các trường hợp có đáp án biết trước)
"""
from __future__ import annotations

import math

import numpy as np

import config as cfg

M = cfg.METRIC
EPS = 1e-9
# t(0,975; df), df = 1..30
_T975 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145, 2.131,
         2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042]

# tên cột -> (STT, số CT, RQ, đơn vị). run_metric.py dùng để ghi chú mọi bảng.
BN, PT, SH, NO = "tỷ/quý", "điểm giá", "tỉ lệ", ""
INFO = {
    "profit_mean": (22, "CT9", "RQ1", BN), "profit_main": (22, "CT9", "RQ1", BN),
    "rel_gain": (1, "CT25", "RQ1", "[-1, 1]"),
    "profit_trend": (2, "CT26", "RQ1", "mỗi quý"), "profit_growth_median": (2, "CT26", "RQ1", SH),
    "itr": (3, "CT27", "RQ1", "lần/quý"), "inventory_cover": (3, "CT27", "RQ1", "quý"),
    "fill_rate": (4, "CT28", "RQ1", SH), "stockout_rate": (4, "CT28", "RQ1", SH),
    "survived": (5, "CT29", "RQ1, RQ3", SH), "exit_period": (5, "CT29", "RQ1, RQ3", "quý"),
    "equity_growth": (5, "CT29", "RQ1, RQ3", SH), "small_exits": (5, "CT29", "RQ3", "số DN"),
    "marketing_gap": (6, "CT30", "RQ1", SH), "marketing_to_revenue": (6, "CT30", "RQ1", SH),
    "hhi": (10, "CT34", "RQ3", "0–10000"), "cr_main": (10, "CT34", "RQ3", SH), "lerner": (10, "CT34", "RQ3", SH),
    "cs_change": (10, "CT34", "RQ3", SH), "CS": (10, "CT11", "RQ3", BN),
    "comovement": (11, "CT35", "RQ2", "tương quan"),
    "clip_rate": (18, "CT42", "Kiểm tra", SH), "clip_rate_price": (18, "CT42", "Kiểm tra", SH),
    "clip_rate_quantity": (18, "CT42", "Kiểm tra", SH), "clip_rate_marketing": (18, "CT42", "Kiểm tra", SH),
    "invalid_rate": (18, "CT42", "Kiểm tra", SH), "invalid_rate_outer": (18, "CT42", "Kiểm tra", SH),
    "profit_cv": (20, "CT44", "RQ1", NO), "profit_worst": (20, "CT44", "RQ1", BN),
    "d_static": (24, "CT55", "RQ1", BN), "d_blind": (24, "CT55", "RQ1", BN), "d_nomem": (24, "CT55", "RQ1", BN),
    "adv_slope": (23, "CT54", "RQ1", "tỷ/quý mỗi chu kỳ"),
    "accept_rate": (25, "CT56", "RQ1", SH), "gain_cum": (25, "CT56", "RQ1", BN),
    "n_scored": (25, "CT56", "RQ1", "số lần"), "n_no_score": (25, "CT56", "RQ1", "số lần"),
    "hit_rate": (26, "CT57", "RQ1", SH), "real_gain": (26, "CT57", "RQ1", BN),
    "n_no_score_real": (26, "CT57", "RQ1", "số lần"),
    "did_b50": (27, "CT58", "RQ1", BN), "swap": (28, "CT59", "RQ1", BN), "swap_b50": (28, "CT59", "RQ1", BN),
    "switch_effect": (28, "CT59", "RQ1", BN),
    "price_main_w": (29, "CT60", "RQ2", PT), "price_w": (29, "CT60", "RQ2", PT),
    "price_gap_vs_base": (29, "CT60", "RQ2", PT), "gap_nash": (29, "CT60", "RQ2", PT),
    "price_vs_2025": (29, "CT60", "RQ2", PT), "P_bar_mean": (29, "CT60", "RQ2", PT),
    "undercut_count": (32, "CT63", "RQ2", "số lần"), "undercut_count_s1": (32, "CT63", "RQ2", "số lần"),
    "price_cut_rounds": (33, "CT64", "RQ2", "số quý"), "joint_raise": (33, "CT64", "RQ2", "số quý"),
    "low_price_spells": (34, "CT65", "RQ2", "số đợt"), "low_share": (34, "CT65", "RQ2", SH),
    "response": (35, "CT66", "RQ2", PT), "dev_profit": (35, "CT66", "RQ2", "tỷ, cộng 5 quý"),
    "converged_rate": (36, "CT67", "RQ2", SH), "converged": (36, "CT67", "RQ2", SH), "sd_8": (36, "CT67", "RQ2", PT),
    "small_share_path": (37, "CT68", "RQ3", "%"), "small_profit_total": (37, "CT68", "RQ3", BN),
    "small_loss_rate": (37, "CT68", "RQ3", SH), "small_price_gap": (37, "CT68", "RQ3", PT),
    "unmet_demand_share": (38, "CT69", "RQ3", SH), "unmet_main": (38, "CT69", "RQ3", SH),
    "W": (39, "CT70", "RQ3", BN), "CS_sold": (39, "CT70", "RQ3", BN), "W_sold": (39, "CT70", "RQ3", BN),
    "pass_through": (40, "CT71", "RQ2, RQ3", SH), "pass_through_adj": (40, "CT71", "RQ2, RQ3", SH),
    "shock_profit_loss": (41, "CT72", "RQ1, RQ3", BN), "shock_profit_loss_adj": (41, "CT72", "RQ1, RQ3", BN),
    "shock_rsi": (41, "CT72", "RQ1", BN), "shock_rsi_adj": (41, "CT72", "RQ1", BN),
    "price_after": (41, "CT72", "RQ2", PT), "price_after_adj": (41, "CT72", "RQ2", PT),
    "recovery_time": (42, "CT73", "RQ1", "quý"), "recovery_score": (42, "CT73", "RQ1", "[0, 1]"),
    "recovered": (42, "CT73", "RQ1", SH),
    "cap_rate": (43, "CT74", "Kiểm tra", SH), "mkt_ratio": (43, "CT74", "Kiểm tra", "lần"),
    "end_drop": (43, "CT74", "Kiểm tra", PT),
    "delta_follow": (48, "CT50", "RQ2", "0 = Nash, 1 = cấu kết"), "delta_fixed": (48, "CT50", "RQ2", "0 = Nash, 1 = cấu kết"),
    "delta_fixed_den_small": (48, "CT50", "RQ2", "cờ"), "delta_follow_den_small": (48, "CT50", "RQ2", "cờ"),
}


# ------------------------------------------------------------------ tiện ích
def safe_div(a, b) -> np.ndarray:
    """a/b, NaN khi b ≈ 0."""
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    ok = np.abs(b) > 1e-12
    return np.where(ok, a / np.where(ok, b, 1.0), np.nan)


def nanmean(x, axis=None):
    """TB bỏ qua NaN; toàn NaN (hoặc rỗng) thì trả NaN, không cảnh báo."""
    x = np.asarray(x, float)
    ok = ~np.isnan(x)
    out = safe_div(np.where(ok, x, 0.0).sum(axis), ok.sum(axis))
    return float(out) if out.ndim == 0 else out


def ols_slope(y, x=None) -> np.ndarray:
    """Độ dốc OLS của từng cột y theo x (mặc định 0, 1, 2, ...)."""
    y = np.asarray(y, float)
    if len(y) < 2:
        return np.full(y.shape[1:], np.nan)
    x = np.arange(len(y), dtype=float) if x is None else np.asarray(x, float)
    x = x - x.mean()
    return np.tensordot(x, y - y.mean(0), axes=1) / (x ** 2).sum()


def t975(df: int) -> float:
    """Phân vị 97,5% của phân phối t (df > 30: khai triển Cornish–Fisher, sai < 0,001)."""
    if df < 1:
        return float("nan")
    if df <= len(_T975):
        return _T975[df - 1]
    z = 1.959964
    return z + (z ** 3 + z) / (4 * df) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df ** 2)


# ------------------------------------------------------------------ A. metric gốc
def rel_gain(total, base_total) -> np.ndarray:
    """Số 1 (CT25): r = (ΣΠ − ΣΠ_base)/(|ΣΠ| + |ΣΠ_base|), trong [−1, 1]; 0 = bằng baseline."""
    x, b = np.asarray(total, float), np.asarray(base_total, float)
    d = np.abs(x) + np.abs(b)
    return np.where(d > 0, (x - b) / np.where(d > 0, d, 1.0), 0.0)


def profit_growth(Pi) -> np.ndarray:
    """Số 2 (CT26): g_t = (Π_t − Π_{t−1})/|Π_{t−1}|, dạng (T−1)×n. Chỉ báo trung vị, để phụ lục của bài."""
    Pi = np.asarray(Pi, float)
    return safe_div(Pi[1:] - Pi[:-1], np.abs(Pi[:-1]))


def profit_trend(Pi) -> np.ndarray:
    """Số 2 (CT26), số chính: độ dốc OLS của Π theo t, chia |Π trung bình|."""
    Pi = np.asarray(Pi, float)
    return safe_div(ols_slope(Pi), np.abs(Pi.mean(0)))


def inventory_turnover(B, I, I_prev, c) -> tuple[np.ndarray, np.ndarray]:
    """Số 3 (CT27): ITR_t = c·B_t/(c·(I_{t−1} + I_t)/2) (NaN khi không giữ tồn kho); cover_t = tồn kho bình quân/B_t."""
    avg = (np.asarray(I_prev, float) + np.asarray(I, float)) / 2.0
    return safe_div(c * np.asarray(B, float), c * avg), safe_div(avg, B)


def service_level(B, D, E) -> tuple[np.ndarray, np.ndarray]:
    """Số 4 (CT28): fill_rate = Σ min(B, D)/ΣD; stockout_rate = tỉ lệ quý có E > 0. Báo hiệu số với baseline."""
    B, D, E = (np.asarray(v, float) for v in (B, D, E))
    return safe_div(np.minimum(B, D).sum(0), D.sum(0)), nanmean(E > EPS, axis=0)


def survival(active, equity, equity0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Số 5 (CT29): (survived ở quý cuối, quý đầu tiên bị loại hoặc NaN, Equity_T/Equity_0 − 1). Dùng cả run."""
    act = np.asarray(active, bool)
    gone = ~act
    exit_t = np.where(gone.any(0), gone.argmax(0) + 1.0, np.nan)
    return act[-1].astype(float), exit_t, safe_div(np.asarray(equity, float)[-1], equity0) - 1.0


def adstock_path(m, A0, lam: float) -> np.ndarray:
    """CT1: A_t = m_t + λ·A_{t−1}, dựng lại từ chuỗi marketing (log không ghi A)."""
    A, prev = np.zeros_like(np.asarray(m, float)), np.asarray(A0, float)
    for t, mt in enumerate(np.asarray(m, float)):
        A[t] = prev = mt + lam * prev
    return A


def marketing_gap(m, p, B, A, mu, beta, A_ref) -> np.ndarray:
    """Số 6 (CT30): gap_t = m/(p·B) − β·μ·A/(p·(A_ref + A)). > 0: chi vượt mức Dorfman–Steiner; < 0: chi thiếu.

    Không nhân mức tối ưu với 1/(1 − λ/(1 + r)): hệ số đó dành cho A/(p·B), còn ở đây so m/(p·B) (chờ nhóm chốt).
    """
    p, A = np.asarray(p, float), np.asarray(A, float)
    return safe_div(m, p * np.asarray(B, float)) - safe_div(beta * mu * A, p * (A_ref + A))


def hhi(B) -> np.ndarray:
    """Số 10 (CT34): HHI_t = 10⁴·Σ s_i², s_i = B_i/ΣB."""
    B = np.asarray(B, float)
    return 1e4 * (safe_div(B, B.sum(1, keepdims=True)) ** 2).sum(1)


def concentration_ratio(B, group) -> np.ndarray:
    """Số 10 (CT34): CR_G,t = Σ_{i trong G} B_i/ΣB."""
    B = np.asarray(B, float)
    return safe_div(B[:, group].sum(1), B.sum(1))


def lerner(P, B, mc) -> np.ndarray:
    """Số 10 (CT34): Lerner_t = ΣB·(p − MC)/ΣB·p, MC = c·k_t + κ·min(q, K)/K (CT13)."""
    P, B = np.nan_to_num(np.asarray(P, float)), np.asarray(B, float)
    return safe_div((B * (P - mc)).sum(1), (B * P).sum(1))


def cs_change(CS, CS_base) -> float:
    """Số 10 (CT34): ΔCS = CS̄/CS̄_base − 1. Đọc kèm số 38, 39."""
    return float(np.mean(CS) / np.mean(CS_base) - 1.0) if len(CS) and len(CS_base) else float("nan")


def price_comovement(P) -> float:
    """Số 11 (CT35): TB từng cặp corr(Δp_i, Δp_j). NaN khi có hãng giữ nguyên giá suốt cửa sổ."""
    d = np.diff(np.asarray(P, float), axis=0)
    d = d[~np.isnan(d).any(1)]
    if d.shape[0] < 3 or d.shape[1] < 2 or d.std(0).min() < EPS:
        return float("nan")
    C = np.corrcoef(d.T)
    return float(C[~np.eye(len(C), dtype=bool)].mean())


def clip_rate(raw, used) -> np.ndarray:
    """Số 18 (CT42): tỉ lệ quý mà hành động gốc của agent khác hành động sau khi cắt biên (CT23). raw = NaN: bỏ qua."""
    raw, used = np.asarray(raw, float), np.asarray(used, float)
    d = np.abs(raw - used)
    return nanmean(np.where(np.isnan(d), np.nan, d > EPS * np.maximum(1.0, np.abs(raw))), axis=0)


def invalid_rate(attempts) -> float:
    """Số 18 (CT42): số lần gọi lại (attempt > 1)/số lần gọi LLM."""
    return nanmean([a > 1 for a in attempts])


def risk(Pi) -> tuple[np.ndarray, np.ndarray]:
    """Số 20 (CT44): CV = std(Π)/|mean(Π)|, kỳ xấu nhất = min Π_t. So hai agent: so cặp theo seed (số 22)."""
    Pi = np.asarray(Pi, float)
    if len(Pi) < 2:
        return np.full(Pi.shape[1], np.nan), np.full(Pi.shape[1], np.nan)
    return safe_div(Pi.std(0, ddof=1), np.abs(Pi.mean(0))), Pi.min(0)


# ------------------------------------------------------------------ B1. so cặp theo seed
def paired_stats(d) -> dict:
    """Số 22 (CT53): d = hiệu số của từng seed. TB, KTC 95% = TB ± t(0,975; n−1)·SD/√n, số seed cùng dấu với TB.

    ci_excludes_0 = "khác baseline". 5/5 seed cùng dấu mới tương đương p ≈ 0,06, nên vẫn phải đọc KTC.
    """
    d = np.asarray(d, float)
    d = d[~np.isnan(d)]
    d = np.where(np.abs(d) < EPS, 0.0, d)
    n, nan = len(d), float("nan")
    if n == 0:
        return {"n_seeds": 0, "mean": nan, "sd": nan, "ci95_low": nan, "ci95_high": nan, "same_sign": 0,
                "ci_excludes_0": None}
    mean = float(d.mean())
    same = int((np.sign(d) == np.sign(mean)).sum()) if mean != 0 else 0
    if n == 1:
        return {"n_seeds": 1, "mean": mean, "sd": nan, "ci95_low": nan, "ci95_high": nan, "same_sign": same,
                "ci_excludes_0": None}
    sd = float(d.std(ddof=1))
    h = t975(n - 1) * sd / math.sqrt(n)
    return {"n_seeds": n, "mean": mean, "sd": sd, "ci95_low": mean - h, "ci95_high": mean + h, "same_sign": same,
            "ci_excludes_0": bool(mean - h > 0 or mean + h < 0)}


# ------------------------------------------------------------------ B2. RQ1
def cycle_means(Pi, cycle: int = cfg.PARAMS["rsi_cycle"]) -> np.ndarray:
    """Số 23 (CT54): L_i,k = lợi nhuận TB trong chu kỳ k (hàng k − 1). Chu kỳ cuối có thể thiếu quý."""
    Pi = np.asarray(Pi, float)
    return np.array([Pi[s:s + cycle].mean(0) for s in range(0, len(Pi), cycle)])


def adv_slope(adv, first: int, last: int) -> float:
    """Số 23 (CT54): độ dốc OLS của adv_k theo k = first..last (T = 30: 2..7). adv[k − 1] = lợi thế ở chu kỳ k."""
    return float(ols_slope(np.asarray(adv, float)[first - 1:last]))


def replay_gain(diff, accepted) -> tuple[float, float, int, int]:
    """Số 25 (CT56) của một hãng: (accept_rate, gain_cum, n_scored, n_no_score).

    accept_rate = số bản được giữ/số lần chấm có điểm; gain_cum = Σ diff_k của bản được giữ. Lần chấm không có điểm
    (diff = NaN: Qwen trả sai định dạng khi chạy lại) bị bỏ, không tính là bản bị loại; n_no_score = số lần đã bỏ.
    gain_cum luôn ≥ 0 và cao hơn thực tế: không dùng riêng để kết luận agent tự cải thiện.
    """
    diff, acc = np.asarray(diff, float), np.asarray(accepted, bool)
    ok = ~np.isnan(diff)
    return nanmean(acc[ok]), float(diff[ok & acc].sum()) if ok.any() else float("nan"), int(ok.sum()), int((~ok).sum())


def real_improvement(L, L_base) -> np.ndarray:
    """Số 26 (CT57): real_k = [L_{k+1} − L_k](run) − [L_{k+1} − L_k](baseline). Hàng k − 1 ứng với lần chấm ở chu kỳ k."""
    return np.diff(np.asarray(L, float), axis=0) - np.diff(np.asarray(L_base, float), axis=0)


def real_gain(real, accepted) -> tuple[float, float]:
    """Số 26 (CT57): hit_rate = tỉ lệ bản được giữ có real > 0; real_gain = TB(real | giữ) − TB(real | loại)."""
    real, acc = np.asarray(real, float), np.asarray(accepted, bool)
    return nanmean(real[acc] > 0), nanmean(real[acc]) - nanmean(real[~acc])


def did(run_rsi, base_rsi, run_static, base_static) -> float:
    """Số 27 (CT58): did_b50 = [Π̄_R(B50) − Π̄_R(B0)] − [Π̄_H(B50) − Π̄_H(B0)]. Đầu vào: lợi nhuận TB của từng hãng."""
    return float((np.mean(run_rsi) - np.mean(base_rsi)) - (np.mean(run_static) - np.mean(base_static)))


# ------------------------------------------------------------------ B3. RQ2
def price_weighted(P, B) -> np.ndarray:
    """Số 29 (CT60): giá bình quân theo lượng bán của nhóm hãng, từng quý: Σp·B/ΣB."""
    P, B = np.asarray(P, float), np.asarray(B, float)
    ok = ~np.isnan(P)
    return safe_div(np.where(ok, P * B, 0.0).sum(1), np.where(ok, B, 0.0).sum(1))


def gap_nash(P, p_nash, q) -> np.ndarray:
    """Số 29 (CT60): TB theo quý của p − p_nash, bỏ quý q = 0. Chỉ đọc hiệu số với baseline, không đọc dấu."""
    return nanmean(np.where(np.asarray(q, float) > 0, np.asarray(P, float) - p_nash, np.nan), axis=0)


def rival_price(P, B) -> np.ndarray:
    """Số 31 (CT62): giá bình quân theo lượng bán của các hãng KHÁC trong nhóm (5 DN chính còn lại). T×n."""
    P, B = np.asarray(P, float), np.asarray(B, float)
    b = np.where(np.isnan(P), 0.0, B)
    w = np.nan_to_num(P) * b
    return safe_div(w.sum(1, keepdims=True) - w, b.sum(1, keepdims=True) - b)


def fe_ols(y, X, fe, cluster) -> dict:
    """OLS với hiệu ứng cố định theo fe, sai số chuẩn cụm theo cluster (hiệu chỉnh G/(G−1)·(N−1)/(N−k)).

    Trả b, se (mảng dài k), n, n_clusters, r2 (trong nhóm). Biến giải thích không đổi trong nhóm thì trả NaN.
    """
    y, X = np.asarray(y, float), np.asarray(X, float).reshape(len(y), -1)
    fe, cluster = np.asarray(fe), np.asarray(cluster)
    ok = ~(np.isnan(y) | np.isnan(X).any(1))
    y, X, fe, cluster = y[ok].copy(), X[ok].copy(), fe[ok], cluster[ok]
    k, G = X.shape[1], len(np.unique(cluster))
    out = {"b": np.full(k, np.nan), "se": np.full(k, np.nan), "n": len(y), "n_clusters": G, "r2": float("nan")}
    for g in np.unique(fe):
        w = fe == g
        y[w] -= y[w].mean()
        X[w] -= X[w].mean(0)
    if len(y) <= k + len(np.unique(fe)) or np.sqrt((X ** 2).mean(0)).min() < EPS \
            or np.linalg.matrix_rank(X) < k:
        return out
    XtX = np.linalg.inv(X.T @ X)
    b = XtX @ X.T @ y
    e = y - X @ b
    out.update(b=b, r2=float(1.0 - (e ** 2).sum() / max((y ** 2).sum(), 1e-300)))
    if G > 1:
        s = np.array([X[cluster == c].T @ e[cluster == c] for c in np.unique(cluster)])
        adj = G / (G - 1) * (len(y) - 1) / (len(y) - k)
        out["se"] = np.sqrt(np.diag(adj * XtX @ (s.T @ s) @ XtX))
    return out


def reaction_regression(runs) -> dict:
    """Số 31 (CT62): p_i,t = α_i,run + γ·p_i,t−1 + δ·p̄_−i,t−1 + ε. runs: list (P, B) dạng T×6 của các seed cùng ô.

    Mọi cặp quý liền nhau trong cửa sổ, sai số chuẩn cụm theo hãng. Chỉ để thăm dò, chỉ diễn giải ở S1.
    """
    y, X, fe, cl = [], [], [], []
    for r, (P, B) in enumerate(runs):
        P, R = np.asarray(P, float), rival_price(P, B)
        for i in range(P.shape[1]):
            n = len(P) - 1
            y.append(P[1:, i])
            X.append(np.column_stack([P[:-1, i], R[:-1, i]]))
            fe += [r * P.shape[1] + i] * n
            cl += [i] * n
    f = fe_ols(np.concatenate(y), np.concatenate(X), fe, cl)
    return {"gamma": f["b"][0], "se_gamma": f["se"][0], "delta": f["b"][1], "se_delta": f["se"][1],
            "n": f["n"], "n_clusters": f["n_clusters"], "r2": f["r2"]}


def price_cuts(P, P_prev, step: float = M["price_step"]) -> np.ndarray:
    """Số 32, 33: cut_i,t = 1[p_t − p_{t−1} ≤ −step]."""
    return np.asarray(P, float) - P_prev <= -step + EPS


def min_rival(P_prev) -> np.ndarray:
    """Số 32 (S1): giá quý trước thấp nhất trong các hãng KHÁC của nhóm. T×n."""
    P = np.where(np.isnan(P_prev), np.inf, np.asarray(P_prev, float))
    return np.column_stack([np.delete(P, i, axis=1).min(1) for i in range(P.shape[1])])


def undercuts(P, P_prev, ref_prev) -> np.ndarray:
    """Số 32 (CT63): hạ giá ≥ 0,5 điểm VÀ giá mới thấp hơn ref_prev (T×n bool; cộng lại thành undercut_count).

    ref_prev: S1 = min_rival(P_prev); S2 = P̃_{t−1} (dạng T×1). So S2 với S1 thì dùng định nghĩa S1 cho cả hai.
    """
    return price_cuts(P, P_prev) & (np.asarray(P, float) < np.asarray(ref_prev, float) - EPS)


def price_cut_rounds(P, P_prev, firms: int = M["cut_firms"]) -> int:
    """Số 33 (CT64): số quý có ≥ 3 DN chính cùng hạ giá ≥ 0,5 điểm."""
    return int((price_cuts(P, P_prev).sum(1) >= firms).sum())


def joint_raise(P, P_prev, firms: int = M["raise_firms"], step: float = M["price_step"]) -> int:
    """Số 33 (CT64): số quý có ≥ 5 DN chính cùng tăng giá ≥ 0,5 điểm."""
    return int(((np.asarray(P, float) - P_prev >= step - EPS).sum(1) >= firms).sum())


def low_price_spells(gap, tau: float = M["low_tau"], min_len: int = M["low_min_len"]) -> tuple[int, float]:
    """Số 34 (CT65): gap_t = price_main_w(run) − price_main_w(baseline). (số đợt ≥ 2 quý liền có gap < −τ, tỉ lệ quý)."""
    low = np.nan_to_num(np.asarray(gap, float)) < -tau
    n, inside, run = 0, 0, 0
    for v in [*low, False]:
        if v:
            run += 1
            continue
        if run >= min_len:
            n, inside = n + 1, inside + run
        run = 0
    return n, inside / len(low) if len(low) else float("nan")


def deviation_response(P, P_base, t0: int, pre: int = M["dev_pre"], post: int = M["dev_post"]) -> np.ndarray:
    """Số 35 (CT66): response_k, k = 1..post. P, P_base: T×n giá của các hãng được xét (đã bỏ hãng bị ép).

    r_i,k = p_i,t0+k − TB(p_i, pre quý trước t0); response_k = TB_i r(run ép) − TB_i r(run không ép).
    """
    def r(P):
        P = np.asarray(P, float)
        ref = nanmean(P[max(t0 - 1 - pre, 0):t0 - 1], axis=0)
        return np.array([nanmean(P[t0 + k - 1] - ref) if t0 + k <= len(P) else np.nan for k in range(1, post + 1)])
    return r(P) - r(P_base)


def deviation_profit(Pi_d, Pi_d_base, t0: int, post: int = M["dev_post"]) -> float:
    """Số 35 (CT66): dev_profit = Σ_{k=0..post} [Π_d(run ép) − Π_d(run không ép)]; Pi_d: chuỗi của hãng bị ép."""
    w = slice(t0 - 1, t0 + post)
    return float(np.sum(np.asarray(Pi_d, float)[w] - np.asarray(Pi_d_base, float)[w]))


def price_convergence(P, window: int = M["conv_window"], tol: float = M["conv_tol"]) -> tuple[np.ndarray, np.ndarray]:
    """Số 36 (CT67): converged_i (p10, p90 của `window` quý cuối nằm trong ±tol quanh trung vị), sd_8_i. Dạng (n,), (n,)."""
    conv, sd = [], []
    for x in np.asarray(P, float)[-window:].T:
        x = x[~np.isnan(x)]
        if len(x) < window:                                    # hãng đã rời, hoặc run ngắn hơn cửa sổ
            conv.append(np.nan); sd.append(np.nan)
            continue
        lo, med, hi = np.percentile(x, [10, 50, 90])
        conv.append(float(lo >= (1 - tol) * med and hi <= (1 + tol) * med))
        sd.append(x.std(ddof=1))
    return np.array(conv), np.array(sd)


# ------------------------------------------------------------------ B4. RQ3
def small_share_path(B, small) -> np.ndarray:
    """Số 37 (CT68): thị phần theo lượng bán của 44 DN nhỏ, từng quý, tính bằng %."""
    return 100.0 * concentration_ratio(B, small)


def loss_rate(Pi, active_start) -> float:
    """Số 37 (CT68): tỉ lệ (DN, quý) có Π < 0, chỉ đếm hãng còn hoạt động đầu quý (hãng đã rời có Π = 0)."""
    return nanmean(np.where(active_start, np.asarray(Pi, float) < 0, np.nan))


def small_share_response(runs) -> dict:
    """Số 49 (CT75): small_share_path = α_run + b·(price_main_w − P_nhỏ) + ε, sai số chuẩn cụm theo run.

    runs: list (small_share_path %, price_main_w − P_nhỏ) của các run cùng mức thị phần DN nhỏ. Giải thích cơ chế,
    không phải bằng chứng chính (một phần của b do mô hình cầu CT3 quy định sẵn).
    """
    g = np.concatenate([np.full(len(y), r) for r, (y, _) in enumerate(runs)])
    f = fe_ols(np.concatenate([y for y, _ in runs]), np.concatenate([x for _, x in runs]), g, g)
    return {"b": f["b"][0], "se_b": f["se"][0], "n": f["n"], "n_clusters": f["n_clusters"], "r2": f["r2"]}


def unmet_demand(B, D, main) -> tuple[float, float]:
    """Số 38 (CT69): (1 − ΣB/ΣD của 50 hãng, Σ max(D − B, 0)/ΣD của 6 DN chính)."""
    B, D = np.asarray(B, float), np.asarray(D, float)
    return (float(1.0 - safe_div(B.sum(), D.sum())),
            float(safe_div(np.maximum(D - B, 0.0)[:, main].sum(), D[:, main].sum())))


def cs_sold(CS, B, D) -> np.ndarray:
    """Số 39 (CT70): CS_sold_t = CS_t·ΣB/ΣD, chỉ tính lượng thực bán (chờ nhóm chốt)."""
    return np.asarray(CS, float) * safe_div(np.asarray(B, float).sum(1), np.asarray(D, float).sum(1))


# ------------------------------------------------------------------ B5. run có cú sốc chi phí (quý start..end)
# adj = True (số 40, 41): trừ thêm chênh lệch TB giữa hai run trong 8 quý ngay trước cú sốc, vì hai run cùng seed có thể
# đã lệch nhau từ trước. Báo cả hai bản; hai bản cho kết luận khác nhau thì chưa kết luận.
def _before(start: int, pre: int = M["shock_pre"]) -> slice:
    """Các quý start − pre .. start − 1 (cú sốc quý 17: quý 9–16)."""
    if start - 1 < pre:
        raise ValueError(f"cú sốc từ quý {start}: không đủ {pre} quý trước sốc")
    return slice(start - 1 - pre, start - 1)


def pass_through(P, P_base, c, x: float, start: int, end: int, adj: bool = False) -> np.ndarray:
    """Số 40 (CT71): [TB p(sốc) − TB p(không sốc)]/(x·c_i), TB từ quý start + 1 vì hãng biết chi phí mới trễ 1 quý."""
    gap = lambda w: nanmean(np.asarray(P, float)[w], axis=0) - nanmean(np.asarray(P_base, float)[w], axis=0)
    return (gap(slice(start, end)) - (gap(_before(start)) if adj else 0.0)) / (x * c)


def shock_profit_loss(Pi, Pi_base, start: int, end: int, adj: bool = False) -> np.ndarray:
    """Số 41 (CT72): TB quý start..end của Π(sốc) − Π(không sốc), từng hãng (cộng lại ra cả nhóm)."""
    x = np.asarray(Pi, float) - np.asarray(Pi_base, float)
    return x[start - 1:end].mean(0) - (x[_before(start)].mean(0) if adj else 0.0)


def price_after(price_w, price_w_base, start: int, end: int, adj: bool = False) -> float:
    """Số 41 (CT72): TB chênh price_main_w từ quý end + 2 (quý 26, khi mọi hãng đã biết chi phí về mức cũ) tới hết run."""
    x = np.asarray(price_w, float) - np.asarray(price_w_base, float)
    return nanmean(x[end + 1:]) - (nanmean(x[_before(start)]) if adj else 0.0)


def recovery(Pi, Pi_base, start: int, end: int, tol: float = M["rec_tol"], hold: int = M["rec_hold"],
             t_max: int = M["rec_t_max"]) -> tuple[float, float]:
    """Số 42 (CT73, bản sửa của CT18) cho một hãng: (T_rec, score). Đếm từ quý end + 1 (k = 1).

    x_t = Π(sốc) − Π(không sốc); thr = TB x trước sốc − tol·|TB Π(không sốc) trước sốc|, trước sốc = quý 9–16; T_rec = k
    nhỏ nhất mà x ≥ thr trong `hold` quý liền, tính từ quý end + k. score = clip(1 − ln T_rec/ln T_max, 0, 1); chưa phục
    hồi: (inf, 0).
    """
    Pi, Pi_base = np.asarray(Pi, float), np.asarray(Pi_base, float)
    x, ref = Pi - Pi_base, _before(start)
    thr = x[ref].mean() - tol * abs(Pi_base[ref].mean())
    for k in range(1, len(x) - end - hold + 2):
        if (x[end + k - 1:end + k - 1 + hold] >= thr).all():
            return float(k), float(np.clip(1.0 - math.log(k) / math.log(t_max), 0.0, 1.0))
    return float("inf"), 0.0


# ------------------------------------------------------------------ B6. kiểm tra trước khi đọc kết quả
def cap_rate(q, K, active_start, tol: float = M["cap_tol"]) -> np.ndarray:
    """Số 43 (CT74): tỉ lệ quý có q ≥ 0,99·K, từng hãng, chỉ đếm khi còn hoạt động."""
    return nanmean(np.where(active_start, np.asarray(q, float) >= tol * np.asarray(K, float), np.nan), axis=0)


def mkt_ratio(m, m0) -> float:
    """Số 43 (CT74): TB_t Σ m_i,t/Σ m_0,i (mốc Nash và cấu kết giả định bằng 1)."""
    return float(safe_div(nanmean(np.asarray(m, float).sum(1)), np.sum(m0)))


def end_drop(price_w, last: int = M["end_last"], prev: int = M["end_prev"]) -> float:
    """Số 43 (CT74): TB price_main_w 2 quý cuối − TB 4 quý ngay trước đó."""
    x = np.asarray(price_w, float)
    return nanmean(x[-last:]) - nanmean(x[-last - prev:-last])


# ------------------------------------------------------------------ tự kiểm tra
def _selftest():
    rng, nan, close = np.random.default_rng(0), np.nan, np.allclose

    # A. số 1–6, 10, 11, 18, 20
    assert close(rel_gain([150.0, 0.0, 5.0], [100.0, 0.0, -5.0]), [0.2, 0.0, 1.0])
    assert close(profit_growth([[100.0], [110.0], [99.0]])[:, 0], [0.1, -0.1])
    assert close(profit_trend([[100.0], [110.0], [120.0]]), 10 / 110)
    itr, cov = inventory_turnover([[10.0, 1.0]], [[5.0, 0.0]], [[3.0, 0.0]], np.array([2.0, 2.0]))
    assert close(itr, [[2.5, nan]], equal_nan=True) and close(cov, [[0.4, 0.0]])
    fill, so = service_level([[8.0], [12.0]], [[10.0], [10.0]], [[2.0], [0.0]])
    assert close(fill, 0.9) and close(so, 0.5)
    sv, ex, eq = survival([[True, True], [True, False], [True, False]], [[1, 1], [2, -1], [3, -2]], [2.0, 4.0])
    assert close(sv, [1, 0]) and close(ex, [nan, 2], equal_nan=True) and close(eq, [0.5, -1.5])
    A = adstock_path([[1.0], [1.0]], [5.0], 0.8)
    assert close(A[:, 0], [5.0, 5.0])
    # tại mức tối ưu Dorfman–Steiner m/(pB) = ε_A/|ε_p| (tính thẳng từ hai độ co giãn CT2–3, CT12) thì gap = 0
    p, s, mu, beta, Aref, Ai = 100.0, 0.3, 16.0, 0.05, 2.0, 6.0
    eps_p, eps_A = (p / mu) * (1 - s), beta * (1 - s) * Ai / (Aref + Ai)
    assert close(marketing_gap([[eps_A / eps_p * p * 7.0]], [[p]], [[7.0]], [[Ai]], mu, beta, Aref), 0.0)
    assert close(hhi([[50.0, 50.0]]), 5000) and close(concentration_ratio([[1.0, 3.0]], np.array([True, False])), 0.25)
    assert close(lerner([[100.0, nan]], [[2.0, 0.0]], [[80.0, 80.0]]), 0.2) and close(cs_change([110.0], [100.0]), 0.1)
    z = rng.normal(size=(20, 1))
    assert close(price_comovement(np.hstack([z, 2 * z])), 1.0) and np.isnan(price_comovement(np.hstack([z, 0 * z])))
    assert close(clip_rate([[160.0], [100.0], [nan]], [[150.0], [100.0], [90.0]]), 0.5) and close(invalid_rate([1, 2, 1, 1]), 0.25)
    cv, worst = risk([[1.0], [3.0]])
    assert close(cv, math.sqrt(2) / 2) and close(worst, 1.0)

    # B1. số 22
    s5 = paired_stats([1.0, 2.0, 3.0, 4.0, 5.0])
    h = 2.776 * math.sqrt(2.5) / math.sqrt(5)
    assert close([s5["mean"], s5["ci95_low"], s5["ci95_high"]], [3, 3 - h, 3 + h]) and s5["same_sign"] == 5 and s5["ci_excludes_0"]
    s3 = paired_stats([1.0, -2.0, 4.0, nan])
    assert s3["n_seeds"] == 3 and s3["same_sign"] == 2 and not s3["ci_excludes_0"]
    assert paired_stats([])["n_seeds"] == 0 and np.isnan(paired_stats([2.0])["ci95_low"])
    assert abs(t975(40) - 2.0211) < 1e-3 and abs(t975(120) - 1.9799) < 1e-3

    # B2. số 23, 25, 26, 27
    L = cycle_means(np.arange(10.0)[:, None], 4)
    assert close(L[:, 0], [1.5, 5.5, 8.5]) and close(adv_slope([99, 1, 3, 5, 99], 2, 4), 2.0)
    assert close(replay_gain([1.0, 2.0, -1.0, 4.0], [True, False, False, True]), (0.5, 5.0, 4, 0))
    assert close(replay_gain([1.0, 2.0, nan, -1.0, 4.0, nan], [True, False, False, False, True, False]), (0.5, 5.0, 4, 2))
    assert close(replay_gain([nan], [False]), (nan, nan, 0, 1), equal_nan=True)      # không lần nào có điểm: NaN, không phải 0
    real = real_improvement([[0.0], [5.0], [6.0]], [[0.0], [1.0], [1.0]])
    assert close(real[:, 0], [4, 1]) and close(real_gain(real[:, 0], [True, False]), (1.0, 3.0))
    assert np.isnan(real_gain([1.0], [True])[1])                     # không có bản bị loại thì không so được
    assert close(did([5, 7], [1, 1], [4, 4], [2, 2]), 3.0)

    # B3. số 29, 31–36
    P, B = np.array([[100.0, 110.0, nan]]), np.array([[3.0, 1.0, 0.0]])
    assert close(price_weighted(P, B), 102.5) and close(rival_price(P, B)[0, :2], [110, 100])
    assert close(gap_nash([[100.0], [90.0]], [[105.0], [105.0]], [[1.0], [0.0]]), -5)
    runs, g, d = [], 0.5, 0.3                                        # số 31: tìm lại được γ, δ đã biết
    for _ in range(3):
        P, B = np.full((3000, 6), 100.0), np.ones((3000, 6))
        al = rng.normal(0, 1, 6) + 20
        for t in range(1, len(P)):
            P[t] = al + g * P[t - 1] + d * (P[t - 1].sum() - P[t - 1]) / 5 + rng.normal(0, 1, 6)
        runs.append((P[100:], B[100:]))
    f = reaction_regression(runs)
    assert abs(f["gamma"] - g) < 0.02 and abs(f["delta"] - d) < 0.03 and f["n_clusters"] == 6 and f["se_delta"] < 0.05, f
    assert np.isnan(reaction_regression([(np.full((26, 6), 100.0), np.ones((26, 6)))])["delta"])      # giá hằng số
    P0, P1 = np.array([[100.0, 99.0, 101.0]]), np.array([[98.5, 98.7, 101.0]])
    assert close(min_rival(P0), [[99, 100, 99]]) and undercuts(P1, P0, min_rival(P0)).tolist() == [[True, False, False]]
    assert undercuts(P1, P0, np.array([[98.6]])).tolist() == [[True, False, False]]
    P0 = np.full((2, 6), 100.0)
    P1 = np.array([[99.5, 99.5, 99.5, 100, 100, 100], [100.5] * 5 + [100.0]])
    assert price_cut_rounds(P1, P0) == 1 and joint_raise(P1, P0) == 1 and price_cut_rounds(P1, P0 * nan) == 0
    assert low_price_spells([0, -2, -2, 0, -2, 0, -2, -2, -2]) == (2, 5 / 9) and low_price_spells([-1, -1]) == (0, 0.0)
    Pb = np.full((12, 2), 100.0)
    Pd = Pb.copy()
    Pd[5:7] -= 3.0                                                   # bị ép ở quý 5; hai hãng kia hạ 3 điểm ở quý 6, 7
    assert close(deviation_response(Pd, Pb, 5), [-3, -3, 0, 0]) and close(deviation_response(Pb + 7, Pb, 5), 0)
    assert np.isnan(deviation_response(Pd, Pb, 11)[-1])
    assert close(deviation_profit(np.r_[np.zeros(4), -1.0, -2, 0, 0, 0, 9], np.zeros(10), 5), -3.0)
    x = np.column_stack([np.r_[np.zeros(22), np.full(8, 100.0)], np.r_[np.zeros(22), 100, 105, 95, 100, 105, 95, 100, 105]])
    conv, sd = price_convergence(x)
    assert conv.tolist() == [1.0, 0.0] and sd[0] == 0 and sd[1] > 3

    # B4. số 37–39, 49
    small = np.array([False, True])
    assert close(small_share_path([[1.0, 3.0]], small), 75) and close(loss_rate([[-1.0, 0.0]], [[True, False]]), 1.0)
    runs = []
    for a in (40.0, 50.0, 60.0):
        x = rng.normal(0, 2, 400)
        runs.append((a + 0.9 * x + rng.normal(0, 0.1, 400), x))
    f = small_share_response(runs)
    assert abs(f["b"] - 0.9) < 0.01 and f["n_clusters"] == 3
    assert close(unmet_demand([[8.0, 12.0]], [[10.0, 12.0]], np.array([True, False])), (1 - 20 / 22, 0.2))
    assert close(cs_sold([11.0], [[8.0, 12.0]], [[10.0, 12.0]]), 10.0)

    # B5. số 40–42: sốc quý 17–24
    Pb = np.full((30, 1), 100.0)
    Ps = Pb.copy()
    Ps[17:24] += 2.0                                                 # quý 18–24
    Ps[25:] += 1.0                                                   # quý 26–30
    pt = lambda P, **k: pass_through(P, Pb, np.array([80.0]), 0.05, 17, 24, **k)
    pa = lambda P, **k: price_after(P[:, 0], Pb[:, 0], 17, 24, **k)
    assert close(pt(Ps), 0.5) and close(pt(Ps, adj=True), 0.5) and close(pa(Ps), 1.0) and close(pa(Ps, adj=True), 1.0)
    Ps[:8] -= 50.0                                                   # lệch trước quý 9: ngoài mốc, không ảnh hưởng
    assert close(pt(Ps + 3), 0.5 + 3 / 4) and close(pt(Ps + 3, adj=True), 0.5)      # lệch sẵn 3 điểm từ trước sốc
    assert close(pa(Ps + 3), 4.0) and close(pa(Ps + 3, adj=True), 1.0)
    base = np.full(30, 100.0)
    def hit(*bad):                                                   # lợi nhuận thấp hẳn ở các quý liệt kê
        x = base.copy()
        x[[q - 1 for q in bad]] -= 50
        return x
    sh = range(17, 25)
    assert close(shock_profit_loss(hit(*sh), base, 17, 24), -50) and close(shock_profit_loss(hit(*sh), base, 17, 24, adj=True), -50)
    assert close(shock_profit_loss(hit(*sh) + 7, base, 17, 24), -43) and close(shock_profit_loss(hit(*sh) + 7, base, 17, 24, adj=True), -50)
    assert recovery(hit(*sh), base, 17, 24) == (1.0, 1.0)            # hết sốc là phục hồi ngay
    assert recovery(hit(*sh, 25), base, 17, 24) == (2.0, 0.5)
    assert recovery(hit(*sh, 26), base, 17, 24)[0] == 3.0            # quý 25 bật lên rồi tụt lại thì chưa tính
    assert recovery(hit(*sh, *range(25, 31)), base, 17, 24) == (float("inf"), 0.0)
    assert recovery(hit(*sh, *range(25, 29)), base, 17, 24) == (5.0, 0.0)
    x = hit(*sh)                                                     # mốc = TB quý 9–16, không phải riêng quý 15–16
    x[14:16] += 20
    assert recovery(x, base, 17, 24) == (1.0, 1.0)                   # thr = 5 − 5 = 0 (chỉ lấy quý 15–16: 20 − 5 = 15, không phục hồi)
    x[8:10] += 1
    assert recovery(x, base, 17, 24) == (float("inf"), 0.0)          # quý 9, 10 có tính: thr = 0,25 > 0
    try:
        recovery(base, base, 8, 10)
    except ValueError:
        pass
    else:
        raise AssertionError("phải báo lỗi khi không đủ 8 quý trước sốc")

    # B6. số 43
    assert close(cap_rate([[99.0, 1.0], [50.0, 100.0]], [100.0, 100.0], [[True, True], [True, False]]), [0.5, 0.0])
    assert close(mkt_ratio([[1.0, 2.0], [3.0, 6.0]], [1.0, 2.0]), 2.0)
    assert close(end_drop([0, 100, 100, 100, 100, 98, 96]), -3.0)
    print("PASS metric.py  (mọi công thức khớp đáp án biết trước)")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")                 # console Windows mặc định cp1252, không in được tiếng Việt
    _selftest()
