"""calibration.py — tính tham số mô hình từ bảng 50 hãng theo quý (Tâm).

Công thức dùng (số CT theo sheet công thức):
  CT8  c_i              CT12 độ co giãn ε            CT13 MC, μ, giá Nash tĩnh
  CT15 s_i, a_i, M      CT22 m_0, F, A_0             CT2  A_ref và cầu logit
Đơn vị: mỗi kỳ = 1 quý; sản lượng/công suất tính bằng giỏ (1 giỏ = 100 đồng doanh thu theo giá 2025);
giá p theo chỉ số giỏ (100 = giá bình quân 2025); tiền (F, m_0, A_0, lãi, vốn) tính bằng VND.
Thứ tự hãng luôn là cfg.FIRM_IDS.
"""
from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd

import config as cfg
import data_loader
from data_loader import DataError

_P0: float = cfg.PARAMS["basket_price"]       # giá giỏ chuẩn, mặc định của các hàm bên dưới


def q2025(df: pd.DataFrame) -> np.ndarray:
    """Sản lượng 2025 mỗi quý (giỏ) = doanh thu quý / giá giỏ (CT8: q_2025 = revenue/100, CT21)."""
    return (df["revenue"] / cfg.PARAMS["basket_price"]).to_numpy(dtype=float)


def cost_c(df: pd.DataFrame, q: np.ndarray, K: np.ndarray, kappa: float) -> np.ndarray:
    """CT8: c_i = 100·cogs_i/revenue_i − (κ/2)·(q_2025,i/K_i).

    Hiệu chỉnh để chi phí trung bình ở sản lượng 2025 đúng bằng giá vốn BCTC.
    Tỉ số cogs/revenue và q/K không đổi khi đổi năm sang quý nên c_i như nhau.
    """
    return (100.0 * df["cogs"] / df["revenue"]).to_numpy(dtype=float) - kappa / 2.0 * q / K


def marginal_cost(c: np.ndarray, q: np.ndarray, K: np.ndarray, kappa: float) -> np.ndarray:
    """CT13: MC_i = c_i + κ·q_i/K_i."""
    return c + kappa * q / K


def shares_2025(q: np.ndarray, s0: float) -> np.ndarray:
    """CT15: s_i = (1 − s0)·Q_i / ΣQ (thị phần 2025 của 50 hãng; s0 = thị phần 'không mua')."""
    return (1.0 - s0) * q / q.sum()


def mu(mc: np.ndarray, s: np.ndarray, p: float = _P0) -> float:
    """CT13: μ = trung bình_i[(p − MC_i,2025)·(1 − s_i)], p = 100. Tính một lần, cố định suốt mô phỏng.

    Trung bình không trọng số trên 50 hãng (sheet ghi 'trung bình_i', không nói trọng số).
    """
    return float(np.mean((p - mc) * (1.0 - s)))


def elasticity(p: float | np.ndarray, s: np.ndarray, mu_: float) -> np.ndarray:
    """CT12: ε_ii = −(p/μ)·(1 − s_i) (co giãn của cầu hãng i theo giá chính nó)."""
    return -(p / mu_) * (1.0 - s)


def market_elasticity(p: float, s0: float, mu_: float) -> float:
    """CT12: ε_thị trường = −(p/μ)·s0 (cầu cả thị trường 'có mua' theo giá chung).

    Suy từ (3): d(1 − s_0)/dp = −(1/μ)·s_0·(1 − s_0), nên ε = −(p/μ)·s_0.
    """
    return -(p / mu_) * s0


def init_marketing(df: pd.DataFrame, theta: float, lam: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """CT22 (df đã theo quý, tức đã chia P theo CT21):

    m_0 = θ·selling_exp/P;  F = (admin_exp + selling_exp)/P − m_0;  A_0 = m_0/(1 − λ).
    Trả (m0, F, A0), đều VND/quý.
    """
    selling = df["selling_exp"].to_numpy(dtype=float)
    m0 = theta * selling
    F = df["admin_exp"].to_numpy(dtype=float) + selling - m0
    A0 = m0 / (1.0 - lam)
    return m0, F, A0


def a_ref(A0: np.ndarray) -> float:
    """CT2: A_ref = trung bình A_i,0 của 50 hãng (VND/quý)."""
    return float(np.mean(A0))


def quality_a(s: np.ndarray, s0: float, mu_: float, beta: float, A0: np.ndarray, A_ref: float,
              p: float = _P0, a0: float = 0.0) -> np.ndarray:
    """CT15: a_i = p + μ·ln(s_i/s0) − μ·β·ln(1 + A_i,0/A_ref) + a0 (sheet viết với a0 = 0).

    Suy từ ln(s_i/s_0) = v_i − v_0 với v_0 = a0/μ (CT2–3), nên khi a0 ≠ 0 có thêm +a0.
    """
    return p + mu_ * np.log(s / s0) - mu_ * beta * np.log1p(A0 / A_ref) + a0


def market_size_M(q: np.ndarray, s0: float) -> float:
    """CT15 + CT21: M = ΣQ/(1 − s0), tính trên sản lượng quý nên M là quy mô thị trường mỗi quý (giỏ)."""
    return float(q.sum() / (1.0 - s0))


def model_shares(a: np.ndarray, p: np.ndarray | float, A: np.ndarray, mu_: float, beta: float,
                 A_ref: float, a0: float = 0.0) -> np.ndarray:
    """CT2–3: v_i = (a_i − p_i)/μ + β·ln(1 + A_i/A_ref); s_i = e^{v_i} / (Σ_j e^{v_j} + e^{a0/μ}).

    Dùng để kiểm tra hiệu chỉnh và giải Nash.
    """
    v = (a - p) / mu_ + beta * np.log1p(A / A_ref)
    ev = np.exp(v)
    return ev / (ev.sum() + np.exp(a0 / mu_))


def nash_prices(a: np.ndarray, mc: np.ndarray, A: np.ndarray, mu_: float, beta: float, A_ref: float,
                iters: int = 1000, tol: float = 1e-9, a0: float = 0.0) -> tuple[np.ndarray, bool]:
    """CT13: giải lặp cho cả nhóm p_i = MC_i + μ/(1 − s_i), với s_i = s_i(p) theo CT2–3.

    Nash tĩnh tham chiếu: MC cố định (sản lượng 2025), marketing A cố định, không nhiễu, bỏ qua công suất.
    Trả (p_nash, đã hội tụ?). Mốc Nash động từng kỳ do market.nash_reference tính, không ở đây.
    """
    p = np.full_like(a, _P0, dtype=float)
    for _ in range(iters):
        s = model_shares(a, p, A, mu_, beta, A_ref, a0)
        p_new = mc + mu_ / (1.0 - s)
        if np.max(np.abs(p_new - p)) < tol:
            return p_new, True
        p = p_new
    return p, False


def _check_table(df: pd.DataFrame) -> None:
    need = ["revenue", "capacity", "cogs", "interest_exp", "selling_exp", "admin_exp", "equity_end"]
    miss = [c for c in need if c not in df.columns]
    if miss:
        raise DataError(f"bảng hãng thiếu cột {miss}")
    if list(df.index) != cfg.FIRM_IDS:
        raise DataError("bảng hãng phải đúng 50 dòng theo thứ tự cfg.FIRM_IDS")
    if df[need].isna().any().any():
        raise DataError("bảng hãng còn NaN ở các cột dùng để hiệu chỉnh")
    if (df["revenue"] <= 0).any() or (df["cogs"] <= 0).any() or (df["capacity"] <= 0).any():
        raise DataError("revenue, cogs, capacity phải > 0")


def calibrate(df: pd.DataFrame | None = None, seasonality=None):
    """Hiệu chỉnh toàn bộ mô hình. Gọi được không tham số.

    Trả (firms, market, info):
      firms  50 FirmParams đúng thứ tự cfg.FIRM_IDS;
      market MarketParams (μ, M, A_ref, S, ... );
      info   share_error_max, nash_converged, p_nash, profit_nash (+ mu, mc_ge_price).
    profit_nash = (p_nash − MC_2025)·M·s_nash: lãi gộp tham chiếu, chưa trừ F, marketing, kho (không phải CT9).
    """
    if df is None:
        df = data_loader.build_firm_table()
    _check_table(df)
    S = list(seasonality if seasonality is not None else data_loader.load_seasonality())
    if len(S) != cfg.P or not np.isclose(np.mean(S), 1.0):
        raise DataError(f"S_t phải dài {cfg.P} và có trung bình 1 (CT21)")
    pr = cfg.PARAMS

    q = q2025(df)
    K = df["capacity"].to_numpy(dtype=float)
    c = cost_c(df, q, K, pr["kappa"])                              # CT8
    mc = marginal_cost(c, q, K, pr["kappa"])                       # CT13
    s = shares_2025(q, pr["s0"])                                   # CT15
    mu_ = mu(mc, s)                                                # CT13
    if not mu_ > 0:
        raise DataError(f"μ = {mu_:.4g} ≤ 0: chi phí biên 2025 quá cao so với giá 100")
    high = [fid for fid, m in zip(cfg.FIRM_IDS, mc) if m >= _P0]
    if high:
        warnings.warn(f"MC_2025 ≥ giá 100 ở {high}: biên lợi nhuận âm, kéo μ xuống", UserWarning, stacklevel=2)
    m0, F, A0 = init_marketing(df, pr["theta"], pr["lam"])         # CT22
    A_ref = a_ref(A0)                                              # CT2
    a = quality_a(s, pr["s0"], mu_, pr["beta"], A0, A_ref, a0=pr["a0"])   # CT15
    M = market_size_M(q, pr["s0"])                                 # CT15
    theta_j = m0 / df["revenue"].to_numpy(dtype=float)             # CT19: m_0,j / doanh thu quý

    firms = [cfg.FirmParams(
        id=fid, kind=str(df["kind"].iloc[i]) if "kind" in df else "rule",
        a=float(a[i]), c=float(c[i]), K=float(K[i]), F=float(F[i]), m0=float(m0[i]), A0=float(A0[i]),
        interest=float(df["interest_exp"].iloc[i]), equity0=float(df["equity_end"].iloc[i]),
        q2025=float(q[i]), mc2025=float(mc[i]), theta_j=float(theta_j[i]))
        for i, fid in enumerate(cfg.FIRM_IDS)]
    market = cfg.MarketParams(
        mu=mu_, s0=pr["s0"], M=M, S=S, beta=pr["beta"], A_ref=A_ref, a0=pr["a0"],
        lam=pr["lam"], rho=pr["rho"], delta=pr["delta"], kappa=pr["kappa"],
        h_ratio=pr["h_ratio"], sigma_xi=pr["sigma_xi"], sigma_obs=pr["sigma_obs"],
        tax_rate=pr["tax_rate"], N_exit=pr["N_exit"], p_min=pr["p_min"],
        p_max=pr["p_max"], m_max=pr["m_max"])

    s_check = model_shares(a, np.full(cfg.N_FIRMS, _P0), A0, mu_, pr["beta"], A_ref, pr["a0"])
    p_nash, conv = nash_prices(a, mc, A0, mu_, pr["beta"], A_ref, a0=pr["a0"])
    s_nash = model_shares(a, p_nash, A0, mu_, pr["beta"], A_ref, pr["a0"])
    profit_nash = (p_nash - mc) * M * s_nash
    info = {"share_error_max": float(np.max(np.abs(s_check - s))),
            "nash_converged": bool(conv),
            "p_nash": dict(zip(cfg.FIRM_IDS, p_nash.round(4).tolist())),
            "profit_nash": dict(zip(cfg.FIRM_IDS, profit_nash.round(0).tolist())),
            "mu": mu_, "mc_ge_price": high}
    return firms, market, info


def save(firms, market, info) -> None:
    """Ghi data/calibrated.json: khóa market, firms, nash {p, profit, converged}, check {share_error_max}."""
    out = {"market": market.__dict__, "firms": [f.__dict__ for f in firms],
           "nash": {"p": info["p_nash"], "profit": info["profit_nash"],
                    "converged": info["nash_converged"]},
           "check": {"share_error_max": info["share_error_max"]}}
    cfg.DATA_DIR.mkdir(exist_ok=True)
    (cfg.DATA_DIR / "calibrated.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    firms, market, info = calibrate()
    save(firms, market, info)
    errs = []
    if not info["share_error_max"] < 1e-6:
        errs.append(f"thị phần mô hình lệch 2025: {info['share_error_max']:.2e}")
    if not info["nash_converged"]:
        errs.append("Nash không hội tụ")
    for f in firms:
        vals = [f.a, f.c, f.K, f.F, f.m0, f.A0, f.q2025, f.mc2025]
        if not all(np.isfinite(vals)):
            errs.append(f"{f.id}: tham số NaN/vô hạn")
        if min(f.c, f.K, f.F, f.m0, f.A0, f.q2025) < 0 or f.c <= 0 or f.K <= 0:
            errs.append(f"{f.id}: tham số âm hoặc c, K ≤ 0")
        if f.a < 0:
            warnings.warn(f"{f.id}: chất lượng nền a = {f.a:.2f} < 0", UserWarning)
    if errs:
        raise DataError("Hiệu chỉnh không đạt:\n  - " + "\n  - ".join(errs))
    print(f"PASS calibration.py  mu={market.mu:.3f}  M={market.M:.3e}  "
          f"share_err={info['share_error_max']:.1e}")
