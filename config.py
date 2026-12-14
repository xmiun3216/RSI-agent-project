"""config.py — tham số, hằng số và kiểu dữ liệu dùng chung (Mi).

Mọi giá trị chép từ cột "Tham số cố định ban đầu" của sheet công thức
(docs/cong_thuc.tsv). Mỗi dòng ghi số hàm (CT) tương ứng.
File này không import file nào khác của dự án.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------- đường dẫn
ROOT = Path(__file__).resolve().parent
DATA_XLSX = ROOT / "data" / "raw" / "data.xlsx"
DATA_DIR = ROOT / "data"
LOGS_DIR = ROOT / "logs"
RESULTS_DIR = ROOT / "results"
PROMPTS_DIR = ROOT / "prompts"

# ---------------------------------------------------------------- thời gian
P = 4          # CT10, CT21: số kỳ mỗi năm (1 kỳ = 1 quý)
T = 20         # số kỳ mỗi lần chạy (5 năm)

# ---------------------------------------------------------------- hãng
MAIN_FIRMS = ["HT1", "BCC", "BTS", "QNC", "HOM", "SCJ"]
N_SMALL = 44
SMALL_FIRMS = [f"F{i:02d}" for i in range(1, N_SMALL + 1)]
FIRM_IDS = MAIN_FIRMS + SMALL_FIRMS        # thứ tự cố định của mọi mảng
N_FIRMS = len(FIRM_IDS)

# ---------------------------------------------------------------- thiết kế thí nghiệm
CASES = ["B0", "B50", "B100"]
SCENARIOS = ["S1", "S2"]
CELLS = {
    "C1": ("B0", "S1"), "C2": ("B0", "S2"),
    "C3": ("B50", "S1"), "C4": ("B50", "S2"),
    "C5": ("B100", "S1"), "C6": ("B100", "S2"),
    "G1": (None, "S1"),   # giai đoạn 1: 0 LLM
    "G2": (None, "S1"),   # giai đoạn 2: 1 LLM
}
RSI_FIRMS_B50: list[str] = []   # chưa chốt: 3 mã dùng RSI ở B50

# ---------------------------------------------------------------- tham số mô hình
PARAMS = {
    "basket_price": 100.0,     # giá giỏ chuẩn (data.xlsx)
    "capacity_factor": 1.2,    # hệ số công suất (data.xlsx)
    "lam": 0.80,               # CT1  λ: tốc độ giữ lại marketing
    "beta": 0.05,              # CT2  β: hiệu quả marketing
    "a0": 0.0,                 # CT2  a₀: sức hấp dẫn của "không mua"
    # CT2  A_ref = trung bình A_i,0 của các hãng -> tính trong calibration.py
    "sigma_xi": 0.10,          # CT4  độ lệch chuẩn nhiễu cầu
    "delta": 0.03,             # CT5  hao hụt tồn kho mỗi quý
    "rho": 0.50,               # CT6  tỉ lệ khách chuyển hãng khi thiếu hàng
    "kappa": 5.0,              # CT8  độ dốc chi phí
    "h_ratio": 0.005,          # CT8  h = 0,005 × c
    "N_exit": 4,               # CT10 số kỳ liên tiếp Equity < 0 thì rời thị trường
    "tax_rate": 0.20,          # CT10 thuế TNDN
    "s0": 0.05,                # CT15 thị phần "không mua"
    "alpha": 0.30,             # CT19 tốc độ DN nhỏ bám giá chung
    "phi": 0.05,               # CT19 tỷ lệ sản xuất dự phòng của DN nhỏ
    "sigma_obs": 0.0,          # CT20 nhiễu quan sát chỉ số giá (S2)
    "theta": 0.122,            # CT22 tỷ lệ chi phí bán hàng coi là marketing (dòng 26)
    "p_min": 70.0,             # CT23
    "p_max": 150.0,            # CT23
    "m_max": 0.03,             # CT23 marketing tối đa / doanh thu kỳ trước
    "max_retries": 10,         # CT23 gọi lại LLM tối đa
    "I0_mode": "zero",         # tồn kho đầu kỳ 0: chưa có trong sheet -> tạm = 0 (cần nhóm chốt)
}

# Lịch biến động (env_shocks.py). Mức độ là ◇.
SHOCKS = {
    "none": {},
    "demand_drop": {"start": 9, "end": 10, "demand_mult": 0.8},
    "cost_up": {"start": 9, "end": None, "cost_mult": 1.1},
    "high_noise": {"start": 9, "end": None, "noise_mult": 2.0},
}


# ---------------------------------------------------------------- kiểu dữ liệu
@dataclass
class FirmParams:
    """Tham số cố định của một hãng (calibration.py tạo, mỗi kỳ = 1 quý)."""
    id: str
    kind: str          # "rule" | "llm_static" | "llm_rsi"
    a: float           # CT15 chất lượng nền
    c: float           # CT8  chi phí biến đổi mỗi giỏ
    K: float           # công suất mỗi quý (giỏ)
    F: float           # CT22 chi phí cố định mỗi quý (VND)
    m0: float          # CT22 marketing ban đầu mỗi quý (VND)
    A0: float          # CT22 marketing tích lũy ban đầu
    interest: float    # CT10 lãi vay mỗi quý (VND)
    equity0: float     # CT10 vốn chủ kỳ 0 (VND)
    q2025: float       # sản lượng 2025 mỗi quý (giỏ)
    mc2025: float      # CT13 chi phí biên ở sản lượng 2025
    theta_j: float     # CT19 tỷ lệ marketing / doanh thu (dùng cho DN nhỏ)


@dataclass
class MarketParams:
    """Tham số thị trường (calibration.py tạo)."""
    mu: float
    s0: float
    M: float                 # quy mô thị trường mỗi quý (giỏ)
    S: list[float]           # hệ số mùa vụ, dài P, trung bình 1
    beta: float
    A_ref: float
    a0: float
    lam: float
    rho: float
    delta: float
    kappa: float
    h_ratio: float
    sigma_xi: float
    sigma_obs: float
    tax_rate: float
    N_exit: int
    p_min: float
    p_max: float
    m_max: float


@dataclass
class FirmState:
    """Trạng thái động của 50 hãng, mỗi trường là mảng dài N_FIRMS."""
    A: np.ndarray
    I: np.ndarray
    equity: np.ndarray
    active: np.ndarray
    neg_count: np.ndarray
    p_last: np.ndarray
    q_last: np.ndarray
    m_last: np.ndarray
    B_last: np.ndarray
    P_bar_last: float = 100.0


@dataclass
class Action:
    firm_id: str
    price: float
    quantity: float
    marketing: float


if __name__ == "__main__":
    assert len(FIRM_IDS) == 50 and len(set(FIRM_IDS)) == 50
    assert P == 4 and T == 20
    print("PASS config.py")
