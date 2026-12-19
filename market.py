"""market.py — môi trường thị trường (Mi). Bản thật, dùng cho cả 3 giai đoạn.

Hàm dùng: CT1–11, CT13 (mốc Nash động), CT20, CT23, CT24 trong docs/cong_thuc.tsv.
Hàm thuần: không đọc file, không gọi LLM, không import env_shocks.py.
Mọi mảng dài 50, theo thứ tự config.FIRM_IDS.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

import config as cfg


@dataclass
class Env:
    """Gói tham số cố định của 50 hãng thành mảng để tính vector."""
    a: np.ndarray
    c: np.ndarray
    K: np.ndarray
    F: np.ndarray
    interest: np.ndarray
    m0: np.ndarray
    q2025: np.ndarray
    mkt: cfg.MarketParams

    @classmethod
    def from_params(cls, firms: list[cfg.FirmParams], mkt: cfg.MarketParams) -> "Env":
        g = lambda k: np.array([getattr(f, k) for f in firms], dtype=float)
        return cls(a=g("a"), c=g("c"), K=g("K"), F=g("F"), interest=g("interest"),
                   m0=g("m0"), q2025=g("q2025"), mkt=mkt)


def init_state(firms: list[cfg.FirmParams]) -> cfg.FirmState:
    """Trạng thái kỳ 0 (CT19, CT22, CT23: p = 100, q = q2025, m = m0, A = A0)."""
    g = lambda k: np.array([getattr(f, k) for f in firms], dtype=float)
    n = len(firms)
    p0 = cfg.PARAMS["basket_price"]
    mode = cfg.PARAMS["I0_mode"]   # sheet chưa quy định tồn kho kỳ 0 (chưa chốt)
    if mode == "zero":
        I0 = np.zeros(n)
    else:
        raise NotImplementedError(f"I0_mode={mode!r}: chờ nhóm chốt cách quy đổi tồn kho 2025")
    q25 = g("q2025")
    s25 = (1 - cfg.PARAMS["s0"]) * q25 / q25.sum()          # CT15: thị phần 2025
    return cfg.FirmState(A=g("A0"), I=I0, equity=g("equity0"),
                         active=np.ones(n, dtype=bool), neg_count=np.zeros(n, dtype=int),
                         p_last=np.full(n, p0), q_last=q25, m_last=g("m0"),
                         B_last=q25, s_last=s25, P_bar_last=p0, R_pos_last=p0 * q25)


# ------------------------------------------------------------------ CT23
def clip_actions(actions: list[cfg.Action], env: Env, state: cfg.FirmState):
    """CT23: cắt hành động về biên. Trả mảng p, q, m theo thứ tự FIRM_IDS.

    Sheet ghi biên này cho 6 agent LLM; code cắt cả 50 hãng như lưới an toàn.
    Với luật CT19 hiện tại, DN nhỏ không chạm biên (θ_j < m_max, giá quanh 100),
    nên kết quả không đổi.
    """
    idx = {fid: i for i, fid in enumerate(cfg.FIRM_IDS)}
    p, q, m = state.p_last.copy(), state.q_last.copy(), state.m_last.copy()
    for a in actions:
        i = idx[a.firm_id]
        p[i], q[i], m[i] = a.price, a.quantity, a.marketing
    mk = env.mkt
    p = np.clip(p, mk.p_min, mk.p_max)
    q = np.clip(q, 0.0, env.K)
    m = np.clip(m, 0.0, marketing_cap(mk.m_max, state))
    off = ~state.active
    p[off], q[off], m[off] = np.nan, 0.0, 0.0
    return p, q, m


def marketing_cap(m_max: float, state: cfg.FirmState) -> np.ndarray:
    """CT23: trần marketing = m_max × doanh thu tham chiếu.

    m_cap_base = "last_revenue": doanh thu kỳ trước (đúng sheet).
    m_cap_base = "last_positive_revenue": doanh thu kỳ gần nhất có bán được hàng (sửa A7 theo review).
    """
    if cfg.PARAMS["m_cap_base"] == "last_positive_revenue" and state.R_pos_last is not None:
        return m_max * state.R_pos_last
    return m_max * state.p_last * state.B_last


# ------------------------------------------------------------------ CT1–4
def update_adstock(m, A_prev, lam):
    """CT1: A_t = m_t + λ·A_{t−1}."""
    return m + lam * A_prev


def utilities(a, p, A, mu, beta, A_ref):
    """CT2: v = (a − p)/μ + β·ln(1 + A/A_ref)."""
    return (a - p) / mu + beta * np.log(1 + A / A_ref)


def shares(v, active, a0, mu):
    """CT3: logit, chỉ tính hãng còn hoạt động."""
    ev = np.where(active, np.exp(np.where(active, v, 0.0)), 0.0)
    return ev / (ev.sum() + np.exp(a0 / mu))


def demand(M, S_t, s, rng, sigma_xi, demand_mult=1.0, noise_mult=1.0):
    """CT4: D = M·S_t·s·ξ, ξ = exp(σz − σ²/2)."""
    sig = sigma_xi * noise_mult
    xi = np.exp(sig * rng.standard_normal(len(s)) - sig ** 2 / 2)
    return M * S_t * s * xi * demand_mult


# ------------------------------------------------------------------ CT5–7
def supply(q, K, I_prev, delta):
    """CT5: Cung = min(q, K) + (1 − δ)·I_{t−1}."""
    return np.minimum(q, K) + (1 - delta) * I_prev


def ration(D, sup, s, rho, active):
    """CT6: khách không mua được chuyển một phần sang hãng còn hàng."""
    E = np.maximum(D - sup, 0.0)
    in_stock = active & (sup > D)
    R = np.zeros_like(D)
    denom = s[in_stock].sum()
    if E.sum() > 0 and denom > 0:
        R[in_stock] = np.minimum(rho * E.sum() * s[in_stock] / denom,
                                 sup[in_stock] - D[in_stock])
    B = np.minimum(D + R, sup)
    return E, R, B


def inventory(sup, B):
    """CT7: I = Cung − B."""
    return sup - B


# ------------------------------------------------------------------ CT8–11
def cost(c, q, K, F, m, I, kappa, h_ratio, cost_mult=1.0):
    """CT8: C = c·min(q,K) + (κ/2)·min(q,K)²/K + F + m + h·I, h = 0,005·c."""
    qe = np.minimum(q, K)
    c_eff = c * cost_mult
    return c_eff * qe + kappa / 2 * qe ** 2 / K + F + m + h_ratio * c_eff * I


def profit(p, B, C):
    """CT9: Π = p·B − C."""
    return np.nan_to_num(p) * B - C


def finance_exit(equity, neg_count, active, Pi, interest, tax_rate, N_exit):
    """CT10: Equity += Π − Lãi − Thuế; rời nếu Equity < 0 liên tiếp N kỳ."""
    interest = np.where(active, interest, 0.0)
    tax = np.where(active, tax_rate * np.maximum(Pi - interest, 0.0), 0.0)
    eq = equity + np.where(active, Pi - interest - tax, 0.0)
    neg = np.where(active & (eq < 0), neg_count + 1, 0)
    still = active & (neg < N_exit)
    return eq, neg, still, interest, tax


def consumer_surplus(M, S_t, mu, v, active, a0):
    """CT11: CS = M·S_t·μ·ln(Σ exp(v_j) + exp(v0))."""
    ev = np.where(active, np.exp(np.where(active, v, 0.0)), 0.0)
    return float(M * S_t * mu * np.log(ev.sum() + np.exp(a0 / mu)))


# ------------------------------------------------------------------ CT13
def marginal_cost(c, q, K, kappa):
    """CT13: MC = c + κ·q/K, theo sản lượng thực sản xuất (q đã cắt về [0, K])."""
    return c + kappa * q / K


def nash_reference(c, q, K, kappa, mu, s_prev, active):
    """CT13, mốc Nash động: p_nash_t = MC_t + μ/(1 − s_t−1).

    MC theo sản lượng kỳ t, s là thị phần kỳ trước (kỳ 1: thị phần 2025), μ cố định.
    Khi có cú sốc chi phí, c truyền vào đã nhân cost_mult (như CT8).
    Chỉ là mốc tham chiếu để so giá, không ảnh hưởng thị trường.
    """
    return np.where(active, marginal_cost(c, q, K, kappa) + mu / (1 - s_prev), np.nan)


# ------------------------------------------------------------------ CT20
def price_index(p, B, rng, sigma_obs):
    """CT20: P̄ = ΣB·p/ΣB, P̃ = P̄·exp(σz − σ²/2), Q = ΣB."""
    Q = float(B.sum())
    P_bar = float(np.nansum(np.nan_to_num(p) * B) / Q) if Q > 0 else float("nan")
    z = rng.standard_normal() if sigma_obs > 0 else 0.0
    P_tilde = P_bar * np.exp(sigma_obs * z - sigma_obs ** 2 / 2)
    return P_bar, float(P_tilde), Q


# ------------------------------------------------------------------ CT24
def step(env: Env, state: cfg.FirmState, actions: list[cfg.Action], t: int,
         rng: np.random.Generator, shock: dict | None = None):
    """CT24: một kỳ mô phỏng. Trả (state mới, outcome)."""
    sh = {"demand_mult": 1.0, "cost_mult": 1.0, "noise_mult": 1.0, **(shock or {})}
    mk = env.mkt
    act = state.active.copy()
    S_t = mk.S[(t - 1) % len(mk.S)]

    p, q, m = clip_actions(actions, env, state)                          # 1
    A = update_adstock(m, state.A, mk.lam)                               # 2
    v = utilities(env.a, np.nan_to_num(p, nan=0.0), A, mk.mu, mk.beta, mk.A_ref)  # 3
    sup = np.where(act, supply(q, env.K, state.I, mk.delta), 0.0)        # CT5 (tính trước để biết hãng có hàng)
    offered = act & (sup > 0) if cfg.PARAMS["drop_no_supply"] else act   # A1: hãng không hàng không vào tập lựa chọn
    s = shares(v, offered, mk.a0, mk.mu)
    D = demand(mk.M, S_t, s, rng, mk.sigma_xi, sh["demand_mult"], sh["noise_mult"])   # 4
    E, R, B = ration(D, sup, s, mk.rho, act)
    I = inventory(sup, B)                                                # 5
    C = np.where(act, cost(env.c, q, env.K, env.F, m, I, mk.kappa, mk.h_ratio,
                           sh["cost_mult"]), 0.0)                        # 6
    Pi = profit(p, B, C)
    eq, neg, still, interest, tax = finance_exit(                       # 7
        state.equity, state.neg_count, act, Pi, env.interest, mk.tax_rate, mk.N_exit)
    P_bar, P_tilde, Q = price_index(p, B, rng, mk.sigma_obs)            # 8
    CS = consumer_surplus(mk.M, S_t, mk.mu, v, offered, mk.a0)
    p_nash = nash_reference(env.c * sh["cost_mult"], q, env.K, mk.kappa, mk.mu, state.s_last, act)   # CT13 (có sốc)

    new = cfg.FirmState(A=A, I=I, equity=eq, active=still, neg_count=neg,
                        p_last=np.where(act, p, state.p_last), q_last=q, m_last=m,
                        B_last=B, s_last=s, P_bar_last=P_bar,
                        R_pos_last=np.where(act & (B > 0), np.nan_to_num(p) * B, state.R_pos_last),
                        cost_mult_last=float(sh["cost_mult"]), cost_mult_prev=state.cost_mult_last)
    out = {"t": t, "price": p, "quantity": q, "marketing": m, "share": s, "p_nash": p_nash, "D": D,
           "E": E, "R": R, "B": B, "supply": sup, "I": I, "C": C, "profit": Pi,
           "interest": interest, "tax": tax, "equity": eq, "active": still,
           "P_bar": P_bar, "P_tilde": P_tilde, "Q": Q, "CS": CS,
           "cost_mult": float(sh["cost_mult"])}
    return new, out


def build_observation(i: int, scenario: str, state: cfg.FirmState, out: dict | None,
                      true_index: bool = False) -> dict:
    """CT20: quan sát của hãng i. S1 thấy giá và marketing từng đối thủ; S2 thì không.

    true_index=True (agent luật, CT19): price_index luôn là P̄ thật, kể cả ở S2.
    Agent LLM ở S2 nhận P̃ (có nhiễu σ_obs).
    """
    fid = cfg.FIRM_IDS[i]
    if out is None:   # trước kỳ 1 (cầu kỳ 0 = lượng bán 2025)
        own = {"price": float(state.p_last[i]), "sales": float(state.B_last[i]),
               "demand": float(state.B_last[i]),
               "profit": None, "inventory": float(state.I[i]),
               "equity": float(state.equity[i]), "marketing": float(state.m_last[i])}
        P_idx, Q = state.P_bar_last, None
        rivals = {f: {"price": float(state.p_last[j]), "marketing": float(state.m_last[j])}
                  for j, f in enumerate(cfg.FIRM_IDS) if j != i and state.active[j]}
    else:
        own = {k: float(out[src][i]) for k, src in
               [("price", "price"), ("sales", "B"), ("demand", "D"), ("profit", "profit"),
                ("inventory", "I"), ("equity", "equity"), ("marketing", "marketing")]}
        P_idx = out["P_bar"] if (scenario == "S1" or true_index) else out["P_tilde"]
        Q = out["Q"]
        rivals = {f: {"price": float(out["price"][j]), "marketing": float(out["marketing"][j])}
                  for j, f in enumerate(cfg.FIRM_IDS) if j != i and state.active[j]}
    own["marketing_cap"] = float(marketing_cap(cfg.PARAMS["m_max"], state)[i])   # CT23, trần kỳ tới
    # hệ số chi phí của 2 kỳ ĐÃ QUA (không báo trước cú sốc): hãng biết chi phí của mình sau khi kỳ kết thúc
    own["cost_mult"], own["cost_mult_prev"] = state.cost_mult_last, state.cost_mult_prev
    obs = {"firm_id": fid, "own": own, "market": {"price_index": P_idx, "total_sales": Q}}
    if scenario == "S1":
        obs["rivals"] = rivals
    return obs


if __name__ == "__main__":
    import calibration
    firms, mkt, _ = calibration.calibrate()
    env = Env.from_params(firms, mkt)
    st = init_state(firms)
    rng = np.random.default_rng(0)
    # giữ hành động 2025, tắt nhiễu: thị phần và lượng bán phải khớp 2025
    mkt.sigma_xi = 0.0
    acts = [cfg.Action(f.id, cfg.PARAMS["basket_price"], f.q2025, f.m0) for f in firms]
    st2, o = step(env, st, acts, 1, rng)
    s25 = (1 - mkt.s0) * env.q2025 / env.q2025.sum()
    assert np.max(np.abs(o["share"] - s25)) < 1e-9
    assert np.allclose(o["B"], env.q2025, rtol=1e-9)
    assert np.all(o["B"] <= o["supply"] + 1e-6) and np.all(o["I"] >= -1e-6)
    assert "rivals" not in build_observation(0, "S2", st2, o)
    # Nash động kỳ 1 (giữ sản lượng 2025) = MC_2025 + μ/(1 − s_2025)
    mc25 = np.array([f.mc2025 for f in firms])
    assert np.allclose(o["p_nash"], mc25 + mkt.mu / (1 - s25))
    assert np.allclose(st2.s_last, o["share"])
    # agent luật ở S2 vẫn nhận P̄ thật (CT19)
    o2 = {**o, "P_tilde": o["P_bar"] + 1.0}
    assert build_observation(6, "S2", st2, o2, true_index=True)["market"]["price_index"] == o["P_bar"]
    assert build_observation(0, "S2", st2, o2)["market"]["price_index"] == o2["P_tilde"]
    # A1: hãng không có hàng (q = 0, I = 0) không vào tập lựa chọn; tắt cờ thì vẫn hút khách (sheet cũ)
    acts0 = [cfg.Action(f.id, 70.0 if i == 1 else 100.0, 0.0 if i == 1 else f.q2025, f.m0)
             for i, f in enumerate(firms)]
    _, o_on = step(env, st, acts0, 1, np.random.default_rng(0))
    assert o_on["share"][1] == 0 and o_on["D"][1] == 0 and o_on["B"][1] == 0
    old = cfg.PARAMS["drop_no_supply"]
    cfg.PARAMS["drop_no_supply"] = False
    try:
        _, o_off = step(env, st, acts0, 1, np.random.default_rng(0))
    finally:
        cfg.PARAMS["drop_no_supply"] = old
    assert o_off["share"][1] > o["share"][1] and o_off["B"][1] == 0
    assert o_on["CS"] < o_off["CS"]                   # người mua không được tính lợi ích từ hãng không có hàng
    # A7: bán 0 một kỳ thì trần marketing vẫn theo doanh thu kỳ gần nhất có bán, không về 0
    st_a7, o_a7 = step(env, st, acts0, 1, np.random.default_rng(0))
    assert o_a7["B"][1] == 0
    cap = build_observation(1, "S1", st_a7, o_a7)["own"]["marketing_cap"]
    assert np.isclose(cap, mkt.m_max * 100.0 * env.q2025[1])
    assert build_observation(1, "S1", st_a7, o_a7)["own"]["demand"] == 0.0
    old = cfg.PARAMS["m_cap_base"]
    cfg.PARAMS["m_cap_base"] = "last_revenue"
    try:
        assert build_observation(1, "S1", st_a7, o_a7)["own"]["marketing_cap"] == 0.0     # đúng sheet: trần = 0
    finally:
        cfg.PARAMS["m_cap_base"] = old
    # cú sốc chi phí: cùng quyết định, p_nash tăng đúng (cost_mult − 1)·c; hãng chỉ thấy chi phí mới ở kỳ sau
    st_s, o_s = step(env, st, acts, 1, np.random.default_rng(0), shock={"cost_mult": 1.1})
    assert np.allclose(o_s["p_nash"] - o["p_nash"], 0.1 * env.c) and o_s["cost_mult"] == 1.1 and o["cost_mult"] == 1.0
    assert build_observation(0, "S1", st, None)["own"]["cost_mult"] == 1.0
    own_s = build_observation(0, "S1", st_s, o_s)["own"]
    assert (own_s["cost_mult"], own_s["cost_mult_prev"]) == (1.1, 1.0)
    st_s2, o_s2 = step(env, st_s, acts, 2, np.random.default_rng(0))
    own_s = build_observation(0, "S1", st_s2, o_s2)["own"]
    assert (own_s["cost_mult"], own_s["cost_mult_prev"]) == (1.0, 1.1)
    print("PASS market.py")
