"""benchmarks.py — mốc Nash và mốc cấu kết của 6 DN chính, chỉ số Δ theo lợi nhuận (#2). CT48–CT50.

Mốc tĩnh, tính một lần từ tham số đã hiệu chỉnh: MC ở sản lượng 2025, marketing A0, không nhiễu, bỏ qua công suất
(cùng giả định với Nash tĩnh trong calibration.nash_prices). Không đọc log, không gọi LLM, không ảnh hưởng mô phỏng.

Hai biến thể về 44 DN nhỏ (báo cả hai):
  "fixed"   DN nhỏ đứng yên ở giá 100;
  "follow"  DN nhỏ bám giá: trạng thái dài hạn của CT19, giá DN nhỏ = chỉ số giá chung = giá TB (theo lượng bán) 6 DN.
Mỗi biến thể có 2 mốc:
  Nash     p_i = MC_i + μ/(1 − s_i), i thuộc 6 DN chính;
  cấu kết  6 DN chọn giá để tối đa tổng lãi gộp của cả 6, mọi hãng vẫn sản xuất, giá trong [p_min, p_max] (CT23).
Δ = (π − π_Nash)/(π_cấu kết − π_Nash), π = (p − MC)·lượng bán. 0 = như Nash, 1 = như cấu kết.
Mẫu số nhỏ (biến thể "fixed") làm Δ dao động mạnh: luôn đọc kèm cờ den_small và điểm giá so với 100.

Chạy:  python benchmarks.py   (in bảng mốc, tự kiểm tra)
"""
from __future__ import annotations

import numpy as np

import calibration
import config as cfg

VARIANTS = ("fixed", "follow")
N6 = len(cfg.MAIN_FIRMS)
_cache: dict = {}


def calibrate_for(params: dict | None = None):
    """Hiệu chỉnh với đúng small_share (CT52) của một run. params = PARAMS trong config_used.json (log cũ: không có khóa)."""
    share = (params or {}).get("small_share")
    old = cfg.PARAMS["small_share"]
    cfg.PARAMS["small_share"] = share
    try:
        return calibration.calibrate()
    finally:
        cfg.PARAMS["small_share"] = old


class Model:
    """Cầu logit tĩnh (CT2–3) và lãi gộp của 50 hãng. cost_mult: hệ số cú sốc chi phí (CT8)."""

    def __init__(self, firms, mkt, cost_mult: float = 1.0):
        g = lambda k: np.array([getattr(f, k) for f in firms], dtype=float)
        self.a, self.A0, self.mkt = g("a"), g("A0"), mkt
        self.mc = g("mc2025") + g("c") * (cost_mult - 1.0)

    def share(self, p):
        m = self.mkt
        return calibration.model_shares(self.a, p, self.A0, m.mu, m.beta, m.A_ref, m.a0)

    def profit(self, p):
        """Lãi gộp mỗi quý (VND), chưa trừ F, marketing, lưu kho."""
        return (p - self.mc) * self.mkt.M * self.share(p)

    def prices(self, p6, variant: str):
        """Ghép giá 6 DN với giá 44 DN nhỏ theo biến thể."""
        p = np.full(len(self.a), cfg.PARAMS["basket_price"], dtype=float)
        p[:N6] = p6
        if variant == "follow":                      # tỷ lệ giữa các s_i của 6 DN không phụ thuộc giá DN nhỏ
            s = self.share(p)[:N6]
            p[N6:] = float((p[:N6] * s).sum() / s.sum())
        return p


def nash(model: Model, variant: str, tol: float = 1e-10, iters: int = 20000) -> np.ndarray:
    """CT48: giá Nash của 6 DN (mỗi hãng coi giá mọi hãng khác là cho trước)."""
    p = model.prices(np.full(N6, cfg.PARAMS["basket_price"]), variant)
    for _ in range(iters):
        target = model.mc[:N6] + model.mkt.mu / (1.0 - model.share(p)[:N6])
        new = model.prices(0.5 * p[:N6] + 0.5 * target, variant)
        if np.max(np.abs(new - p)) < tol:
            return new
        p = new
    raise RuntimeError(f"Nash ({variant}) không hội tụ")


def joint(model: Model, variant: str, start: np.ndarray, tol: float = 1e-5) -> np.ndarray:
    """CT48–49: giá cấu kết = tối đa tổng lãi gộp 6 DN. Tìm trực tiếp: dời cả 6 giá, rồi từng giá, bước nhỏ dần."""
    lo, hi = model.mkt.p_min, model.mkt.p_max
    f = lambda x: model.profit(model.prices(x, variant))[:N6].sum()
    x, best, step = start[:N6].copy(), None, 8.0
    best = f(x)
    moves = [np.ones(N6)] + list(np.eye(N6))
    while step > tol:
        moved = False
        for d in moves:
            for sign in (1.0, -1.0):
                y = np.clip(x + sign * step * d, lo, hi)
                v = f(y)
                if v > best:
                    x, best, moved = y, v, True
        if not moved:
            step /= 2.0
    return model.prices(x, variant)


def solve(firms, mkt, cost_mult: float = 1.0) -> dict:
    """{biến thể: {"p_nash", "p_joint", "pi_nash", "pi_joint"}}, mảng dài 6 theo cfg.MAIN_FIRMS (tiền: VND mỗi quý)."""
    m, out = Model(firms, mkt, cost_mult), {}
    for v in VARIANTS:
        pn = nash(m, v)
        pj = joint(m, v, pn)
        out[v] = {"p_nash": pn[:N6], "p_joint": pj[:N6],
                  "pi_nash": m.profit(pn)[:N6], "pi_joint": m.profit(pj)[:N6]}
    return out


def solve_for(params: dict | None, cost_mult: float = 1.0):
    """(firms, mkt, mốc) cho một run, có nhớ kết quả theo (small_share, cost_mult)."""
    key = ((params or {}).get("small_share"), round(float(cost_mult), 10))
    if key not in _cache:
        firms, mkt, _ = calibrate_for(params)
        _cache[key] = (firms, mkt, solve(firms, mkt, cost_mult))
    return _cache[key]


def delta(price, sold, cost_mult, params: dict | None = None) -> list[dict]:
    """CT50: Δ của một run. price, sold: mảng T×6 (6 DN chính); cost_mult: T (quý có sốc dùng mốc có sốc).

    Δ = Σ_t(π_t − π_Nash,t) / Σ_t(π_cấu kết,t − π_Nash,t). Trả list dòng: mỗi biến thể 6 hãng + dòng "6DN".
    Mẫu số <= 0 thì Δ = NaN. den_small = mẫu số / |π_Nash| dưới PARAMS["delta_den_min"]. Tiền: TB mỗi quý.
    """
    P, B = np.nan_to_num(np.asarray(price, float)), np.asarray(sold, float)
    cm = np.asarray(cost_mult, float)
    act = ~np.isnan(np.asarray(price, float))
    T, rows = len(cm), []
    pi = np.zeros((T, N6))
    ref = {v: {"pi_nash": np.zeros((T, N6)), "pi_joint": np.zeros((T, N6))} for v in VARIANTS}
    for k in np.unique(cm):
        firms, mkt, sol = solve_for(params, k)
        w = cm == k
        pi[w] = (P[w] - Model(firms, mkt, k).mc[:N6]) * B[w]
        for v in VARIANTS:
            for key in ("pi_nash", "pi_joint"):
                ref[v][key][w] = sol[v][key]
    for v in VARIANTS:
        for j, fid in list(enumerate(cfg.MAIN_FIRMS)) + [(slice(None), "6DN")]:
            x, n, c = (float(np.sum(a[:, j]) / T) for a in (pi, ref[v]["pi_nash"], ref[v]["pi_joint"]))
            den, a = c - n, act[:, j]
            rows.append({"firm_id": fid, "variant": v, "delta": (x - n) / den if den > 0 else float("nan"),
                         "profit": x, "profit_nash": n, "profit_joint": c,
                         "den_small": bool(den < cfg.PARAMS["delta_den_min"] * abs(n)),
                         "price_minus_100": float(P[:, j][a].mean() - cfg.PARAMS["basket_price"]) if a.any()
                         else float("nan")})
    return rows


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore", category=UserWarning)
    sols = {}
    for share in (None, cfg.PRESETS["qwen_fixed"]["small_share"]):
        prm = {"small_share": share}
        firms, mkt, sol = solve_for(prm)
        sols[share] = sol
        print(f"small_share = {share}: mu = {mkt.mu:.2f}")
        for v in VARIANTS:
            s = sol[v]
            print(f"  {v:6s} Nash: giá TB {s['p_nash'].mean():6.2f}, lãi gộp {s['pi_nash'].sum() / 1e9:7.1f} tỷ/quý | "
                  f"cấu kết: giá TB {s['p_joint'].mean():6.2f}, lãi gộp {s['pi_joint'].sum() / 1e9:7.1f} tỷ/quý")
            assert s["pi_joint"].sum() > s["pi_nash"].sum()
        # cấu kết "fixed" phải thỏa điều kiện bậc nhất p_i − MC_i = μ/(1 − S_G)
        m = Model(firms, mkt)
        p = m.prices(sol["fixed"]["p_joint"], "fixed")
        assert np.allclose(p[:N6] - m.mc[:N6], mkt.mu / (1 - m.share(p)[:N6].sum()), atol=0.05)
        # Δ = 0 khi chơi đúng giá Nash, = 1 khi chơi đúng giá cấu kết (cả khi có quý bị sốc)
        for key, want in (("p_nash", 0.0), ("p_joint", 1.0)):
            for v in VARIANTS:
                cm, pr, qt = np.array([1.0, 1.1]), [], []
                for k in cm:
                    f2, m2, s2 = solve_for(prm, k)
                    full = Model(f2, m2, k).prices(s2[v][key], v)
                    pr.append(full[:N6])
                    qt.append(m2.M * Model(f2, m2, k).share(full)[:N6])
                got = [r for r in delta(pr, qt, cm, prm) if r["variant"] == v]
                assert all(abs(r["delta"] - want) < 1e-6 for r in got if r["delta"] == r["delta"]), (v, key)
    # khớp các mốc trong REPLY_REVIEW_ALL_QWEN (mục 2, #2)
    s = sols[None]
    assert abs(s["fixed"]["p_nash"].mean() - 108.2) < 0.2 and abs(s["fixed"]["pi_nash"].sum() / 1e9 - 521) < 2
    assert abs(s["fixed"]["p_joint"].mean() - 110.1) < 0.5 and abs(s["fixed"]["pi_joint"].sum() / 1e9 - 525) < 2
    assert abs(s["follow"]["pi_joint"].sum() / 1e9 - 1465) < 10
    print("PASS benchmarks.py  (điều kiện bậc nhất; Δ = 0 tại Nash, = 1 tại cấu kết; khớp mốc trong reply)")
