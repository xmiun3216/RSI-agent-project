"""calibration.py — tính tham số mô hình từ bảng 50 hãng (Tâm).

BẢN TỐI GIẢN cho GĐ1 (Mi viết để chạy thử). Tâm kiểm tra và hoàn thiện.
Hàm dùng: CT8 (c_i), CT12–13 (μ, Nash), CT15 (s_i, a_i, M), CT22 (m0, F, A0),
A_ref theo tham số của CT2.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

import config as cfg
import data_loader


def q2025(df):                       # giỏ mỗi quý
    return (df["revenue"] / cfg.PARAMS["basket_price"]).to_numpy()


def cost_c(df, q, K, kappa):
    """CT8: c_i = 100·cogs/revenue − (κ/2)·(q2025/K)."""
    return (100 * df["cogs"] / df["revenue"]).to_numpy() - kappa / 2 * q / K


def marginal_cost(c, q, K, kappa):
    """CT13: MC_i = c_i + κ·q_i/K_i."""
    return c + kappa * q / K


def shares_2025(q, s0):
    """CT15: s_i = (1 − s0)·Q_i/ΣQ."""
    return (1 - s0) * q / q.sum()


def mu(mc, s, p=cfg.PARAMS["basket_price"]):
    """CT13: μ = trung bình_i[(100 − MC_i)·(1 − s_i)]."""
    return float(np.mean((p - mc) * (1 - s)))


def elasticity(p, s, mu_):
    """CT12: ε_ii = −(p/μ)(1 − s)."""
    return -(p / mu_) * (1 - s)


def init_marketing(df, theta, lam):
    """CT22: m0 = θ·selling/P (df đã theo quý), F = (admin + selling)/P − m0, A0 = m0/(1−λ)."""
    m0 = theta * df["selling_exp"].to_numpy()
    F = (df["admin_exp"] + df["selling_exp"]).to_numpy() - m0
    A0 = m0 / (1 - lam)
    return m0, F, A0


def a_ref(A0) -> float:
    """CT2: A_ref = trung bình A_i,0 của các hãng (VND/quý)."""
    return float(np.mean(A0))


def quality_a(s, s0, mu_, beta, A0, A_ref, p=cfg.PARAMS["basket_price"]):
    """CT15: a_i = p_i + μ·ln(s_i/s0) − μ·β·ln(1 + A_i,0/A_ref)."""
    return p + mu_ * np.log(s / s0) - mu_ * beta * np.log(1 + A0 / A_ref)


def market_size_M(q, s0):
    """CT15: M = ΣQ/(1 − s0) (mỗi quý)."""
    return float(q.sum() / (1 - s0))


def model_shares(a, p, A, mu_, beta, A_ref, a0=0.0):
    """CT2–3 (dùng để kiểm tra hiệu chỉnh và giải Nash)."""
    v = (a - p) / mu_ + beta * np.log(1 + A / A_ref)
    ev = np.exp(v)
    return ev / (ev.sum() + np.exp(a0 / mu_))


def nash_prices(a, mc, A, mu_, beta, A_ref, iters=1000, tol=1e-9):
    """CT13: giải lặp p_i = MC_i + μ/(1 − s_i)."""
    p = np.full_like(a, cfg.PARAMS["basket_price"])
    for _ in range(iters):
        s = model_shares(a, p, A, mu_, beta, A_ref)
        p_new = mc + mu_ / (1 - s)
        if np.max(np.abs(p_new - p)) < tol:
            return p_new, True
        p = p_new
    return p, False


def calibrate(df: pd.DataFrame | None = None, seasonality=None):
    if df is None:
        df = data_loader.build_firm_table()
    S = list(seasonality if seasonality is not None else data_loader.load_seasonality())
    pr = cfg.PARAMS
    q = q2025(df)
    K = df["capacity"].to_numpy()
    c = cost_c(df, q, K, pr["kappa"])
    mc = marginal_cost(c, q, K, pr["kappa"])
    s = shares_2025(q, pr["s0"])
    mu_ = mu(mc, s)
    m0, F, A0 = init_marketing(df, pr["theta"], pr["lam"])
    A_ref = a_ref(A0)                              # CT2
    a = quality_a(s, pr["s0"], mu_, pr["beta"], A0, A_ref)
    M = market_size_M(q, pr["s0"])
    revenue_q = df["revenue"].to_numpy()
    theta_j = m0 / revenue_q

    firms = [cfg.FirmParams(
        id=fid, kind=df["kind"].iloc[i], a=float(a[i]), c=float(c[i]), K=float(K[i]),
        F=float(F[i]), m0=float(m0[i]), A0=float(A0[i]),
        interest=float(df["interest_exp"].iloc[i]), equity0=float(df["equity_end"].iloc[i]),
        q2025=float(q[i]), mc2025=float(mc[i]), theta_j=float(theta_j[i]))
        for i, fid in enumerate(cfg.FIRM_IDS)]
    market = cfg.MarketParams(
        mu=mu_, s0=pr["s0"], M=M, S=S, beta=pr["beta"], A_ref=A_ref, a0=pr["a0"],
        lam=pr["lam"], rho=pr["rho"], delta=pr["delta"], kappa=pr["kappa"],
        h_ratio=pr["h_ratio"], sigma_xi=pr["sigma_xi"], sigma_obs=pr["sigma_obs"],
        tax_rate=pr["tax_rate"], N_exit=pr["N_exit"], p_min=pr["p_min"],
        p_max=pr["p_max"], m_max=pr["m_max"])

    s_check = model_shares(a, np.full(cfg.N_FIRMS, pr["basket_price"]), A0, mu_, pr["beta"], A_ref)
    p_nash, conv = nash_prices(a, mc, A0, mu_, pr["beta"], A_ref)
    s_nash = model_shares(a, p_nash, A0, mu_, pr["beta"], A_ref)
    profit_nash = (p_nash - mc) * M * s_nash
    info = {"share_error_max": float(np.max(np.abs(s_check - s))),
            "nash_converged": bool(conv),
            "p_nash": dict(zip(cfg.FIRM_IDS, p_nash.round(4).tolist())),
            "profit_nash": dict(zip(cfg.FIRM_IDS, profit_nash.round(0).tolist()))}
    return firms, market, info


def save(firms, market, info):
    out = {"market": market.__dict__, "firms": [f.__dict__ for f in firms],
           "nash": {"p": info["p_nash"], "profit": info["profit_nash"],
                    "converged": info["nash_converged"]},
           "check": {"share_error_max": info["share_error_max"]}}
    (cfg.DATA_DIR / "calibrated.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    firms, market, info = calibrate()
    save(firms, market, info)
    vals = [v for f in firms for v in (f.a, f.c, f.K, f.m0, f.A0)]
    assert info["share_error_max"] < 1e-6, info["share_error_max"]
    assert info["nash_converged"]
    assert all(np.isfinite(vals)) and all(f.K > 0 and f.c > 0 for f in firms)
    print(f"PASS calibration.py  mu={market.mu:.3f}  M={market.M:.3e}  "
          f"share_err={info['share_error_max']:.1e}")
