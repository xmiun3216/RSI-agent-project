"""calibration.py — tính tham số mô hình từ bảng 50 hãng.

KHUNG RỖNG. Người phụ trách: Tâm. Yêu cầu đầy đủ: docs/HUONG_DAN_CODE.md, mục calibration.py.
Hàm dùng: CT8 (c_i), CT12–13 (μ, Nash), CT15 (s_i, a_i, M), CT22 (m0, F, A0), A_ref theo CT2.

Đầu vào : bảng từ data_loader.build_firm_table(), cfg.PARAMS
Đầu ra  : list[cfg.FirmParams] (50, đúng thứ tự cfg.FIRM_IDS), cfg.MarketParams, info; data/calibrated.json
Ai dùng : run_experiment.py; self-test của market.py và rule_agents.py gọi calibrate() KHÔNG tham số.
Tiêu chí: xem khối __main__.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import config as cfg
import data_loader

# Mảng numpy dài 50 theo thứ tự cfg.FIRM_IDS. Mọi số theo quý (bảng đã chia P).


def q2025(df: pd.DataFrame) -> np.ndarray:
    """Sản lượng 2025 mỗi quý (giỏ) = revenue / basket_price."""
    raise NotImplementedError("TODO(Tâm)")


def cost_c(df: pd.DataFrame, q: np.ndarray, K: np.ndarray, kappa: float) -> np.ndarray:
    """CT8: c_i = 100·cogs/revenue − (κ/2)·(q2025/K)."""
    raise NotImplementedError("TODO(Tâm)")


def marginal_cost(c, q, K, kappa) -> np.ndarray:
    """CT13: MC_i = c_i + κ·q_i/K_i (ở sản lượng q truyền vào)."""
    raise NotImplementedError("TODO(Tâm)")


def shares_2025(q: np.ndarray, s0: float) -> np.ndarray:
    """CT15: s_i = (1 − s0)·Q_i/ΣQ. Tổng = 1 − s0."""
    raise NotImplementedError("TODO(Tâm)")


def mu(mc2025: np.ndarray, s: np.ndarray, p: float = cfg.PARAMS["basket_price"]) -> float:
    """CT13: μ = trung bình_i[(100 − MC_i,2025)·(1 − s_i)]. μ cố định suốt mô phỏng."""
    raise NotImplementedError("TODO(Tâm)")


def elasticity(p, s, mu_) -> np.ndarray:
    """CT12: ε_ii = −(p/μ)(1 − s)."""
    raise NotImplementedError("TODO(Tâm)")


def init_marketing(df: pd.DataFrame, theta: float, lam: float):
    """CT22 (df đã theo quý): m0 = θ·selling; F = admin + selling − m0; A0 = m0/(1 − λ).
    Trả (m0, F, A0), mỗi cái là mảng dài 50, VND/quý."""
    raise NotImplementedError("TODO(Tâm)")


def a_ref(A0: np.ndarray) -> float:
    """CT2: A_ref = trung bình A_i,0 của 50 hãng."""
    raise NotImplementedError("TODO(Tâm)")


def quality_a(s, s0, mu_, beta, A0, A_ref, p: float = cfg.PARAMS["basket_price"]) -> np.ndarray:
    """CT15: a_i = p + μ·ln(s_i/s0) − μ·β·ln(1 + A_i,0/A_ref)."""
    raise NotImplementedError("TODO(Tâm)")


def market_size_M(q: np.ndarray, s0: float) -> float:
    """CT15: M = ΣQ/(1 − s0), giỏ mỗi quý."""
    raise NotImplementedError("TODO(Tâm)")


def nash_prices(a, mc, A, mu_, beta, A_ref, iters=1000, tol=1e-9) -> tuple[np.ndarray, bool]:
    """CT13: giải lặp p_i = MC_i + μ/(1 − s_i) ở trạng thái kỳ 0 (A = A0). Trả (giá, đã hội tụ?).
    Đây là mốc kỳ 0; mốc Nash theo từng kỳ do market.nash_reference tính trong mô phỏng."""
    raise NotImplementedError("TODO(Tâm)")


def calibrate(df: pd.DataFrame | None = None, seasonality=None
              ) -> tuple[list[cfg.FirmParams], cfg.MarketParams, dict]:
    """Hiệu chỉnh toàn bộ. df=None thì tự gọi data_loader.build_firm_table().

    Trả:
    - firms: 50 cfg.FirmParams đúng thứ tự cfg.FIRM_IDS, đủ mọi trường
      (id, kind, a, c, K, F, m0, A0, interest, equity0, q2025, mc2025, theta_j).
      theta_j = m0 / revenue (mỗi quý). interest = interest_exp mỗi quý; equity0 = equity_end.
    - market: cfg.MarketParams, μ và M tính ở trên, S = seasonality (dài P), còn lại lấy cfg.PARAMS.
    - info: dict có ít nhất "share_error_max" (float), "nash_converged" (bool),
      "p_nash" và "profit_nash" (dict firm_id -> số).
    """
    raise NotImplementedError("TODO(Tâm)")


def save(firms, market, info) -> None:
    """Ghi data/calibrated.json với 4 khóa:
    "market" (market.__dict__), "firms" (list FirmParams.__dict__),
    "nash" {"p", "profit", "converged"}, "check" {"share_error_max"}. ensure_ascii=False, indent=2."""
    raise NotImplementedError("TODO(Tâm)")


if __name__ == "__main__":
    try:
        firms, market, info = calibrate()
    except NotImplementedError:
        print("TODO calibration.py (khung rỗng, chưa viết)")
        raise SystemExit(0)
    save(firms, market, info)
    assert [f.id for f in firms] == cfg.FIRM_IDS
    assert info["share_error_max"] < 1e-6, info["share_error_max"]   # p = 100, A = A0 -> thị phần = 2025
    assert info["nash_converged"]
    vals = [v for f in firms for v in (f.a, f.c, f.K, f.F, f.m0, f.A0, f.mc2025, f.theta_j)]
    assert all(np.isfinite(vals)) and all(f.K > 0 and f.c > 0 and f.m0 >= 0 for f in firms)
    assert len(market.S) == cfg.P and market.mu > 0 and market.M > 0
    assert (cfg.DATA_DIR / "calibrated.json").exists()
    print(f"PASS calibration.py  mu={market.mu:.3f}  M={market.M:.3e}")
