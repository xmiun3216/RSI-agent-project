"""config.py — tham số, hằng số và kiểu dữ liệu dùng chung (Mi).

Mọi giá trị trong PARAMS chép từ cột "Tham số cố định ban đầu" của sheet công thức
(docs/cong_thuc.tsv). Mỗi dòng ghi số hàm (CT) tương ứng. Khối LLM (cài đặt gọi API)
không thuộc công thức nào. File này không import file nào khác của dự án.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------- đường dẫn
ROOT = Path(__file__).resolve().parent
DATA_XLSX = ROOT / "data" / "raw" / "data.xlsx"
DATA_DIR = ROOT / "data"
MAIN_CSV = DATA_DIR / "6DN.csv"
INDUSTRY_CSV = DATA_DIR / "nganh.csv"
SMALL_CSV = DATA_DIR / "44DN.csv"
LOGS_DIR = ROOT / "logs"
RESULTS_DIR = ROOT / "results"
PROMPTS_DIR = ROOT / "prompts"

# ---------------------------------------------------------------- thời gian
P = 4          # CT10, CT21: số kỳ mỗi năm (1 kỳ = 1 quý)
T = 20         # số kỳ mỗi lần chạy (5 năm)

# ---------------------------------------------------------------- hãng
MAIN_FIRMS = ["HT1", "BCC", "BTS", "QNC", "HOM", "SCJ"]
N_SMALL = 44
SMALL_FIRMS = [f"S{i:02d}" for i in range(1, N_SMALL + 1)]
FIRM_IDS = MAIN_FIRMS + SMALL_FIRMS
N_FIRMS = len(FIRM_IDS)

# ---------------------------------------------------------------- thiết kế thí nghiệm
CASES = ["B0", "B50", "B100"]
SCENARIOS = ["S1", "S2"]
CELLS = {
    "C1": ("B0", "S1"), "C2": ("B0", "S2"),
    "C3": ("B50", "S1"), "C4": ("B50", "S2"),
    "C5": ("B100", "S1"), "C6": ("B100", "S2"),
    "G1": (None, "S1"),
    "G2": (None, "S1"),
}
RSI_FIRMS_B50 = ["HT1", "BTS", "HOM"]
STATIC_FIRMS_B50 = ["BCC", "QNC", "SCJ"]

# ---------------------------------------------------------------- tham số mô hình
PARAMS = {
    "basket_price": 100.0,
    "capacity_factor": 1.1,
    "lam": 0.80,
    "beta": 0.05,
    "a0": 0.0,
    "sigma_xi": 0.10,
    "delta": 0.03,
    "rho": 0.50,
    "kappa": 5.0,
    "h_ratio": 0.005,
    "N_exit": 4,
    "tax_rate": 0.20,
    "s0": 0.05,
    "alpha": 0.30,
    "phi": 0.05,
    "sigma_obs": 0.0,
    "theta": 0.122,
    "p_min": 70.0,
    "p_max": 150.0,
    "m_max": 0.03,
    "max_retries": 10,         # CT23 gọi lại LLM tối đa
    "llm_memory_periods": 4,   # số kỳ PLANS/INSIGHTS đưa lại vào prompt (chưa chốt)
    "I0_mode": "zero",
    "rsi_cycle": 4,
    "rsi_grade": "mean_profit_cycle",
    "rsi_rule": "revert_to_best",
}

# ---------------------------------------------------------------- cài đặt gọi API (không thuộc CT; chưa chốt)
# Khóa API KHÔNG ghi ở đây: chỉ ghi tên biến môi trường.
LLM = {
    "qwen_model": "Qwen4-35B-A3B",              # kiểm lại bằng: python llm_agent.py --live
    "qwen_base_url": "https://llm.ftds.online/v1",
    "qwen_key_env": "FTU_KEY",
    "qwen_temperature": 0.7,                    # chưa chốt; > 0 thì mất tính tái lập
    "qwen_max_tokens": 2048,                    # server giới hạn output 8192
    "qwen_extra_body": None,                    # cách tắt thinking tùy server
    "claude_provider": "bedrock",               # "bedrock" (Amazon Bedrock, bedrock-runtime) | "anthropic" (API Anthropic)
    "claude_model": "global.anthropic.claude-opus-4-6-v1",   # chưa chốt; ID Bedrock (với "anthropic": "claude-opus-4-6")
    "bedrock_region": "us-east-1",              # chưa chốt, hỏi chủ khóa; ID "global." tự định tuyến vùng
    "claude_key_env": "AWS_BEARER_TOKEN_BEDROCK",   # Bedrock API key (ABSK...); với "anthropic": "ANTHROPIC_API_KEY"
    "claude_temperature": None,                 # None = không gửi tham số
    "claude_max_tokens": 4000,
    "timeout_s": 120,
    "net_retries": 5,                           # lỗi mạng / rate limit / 5xx (tách khỏi max_retries)
    "backoff_max_s": 30,                        # thời gian chờ tối đa giữa hai lần thử lại (giây)
}


@dataclass
class FirmParams:
    id: str
    kind: str
    a: float
    c: float
    K: float
    F: float
    m0: float
    A0: float
    interest: float
    equity0: float
    q2025: float
    mc2025: float
    theta_j: float


@dataclass
class MarketParams:
    mu: float
    s0: float
    M: float
    S: list[float]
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
    A: np.ndarray
    I: np.ndarray
    equity: np.ndarray
    active: np.ndarray
    neg_count: np.ndarray
    p_last: np.ndarray
    q_last: np.ndarray
    m_last: np.ndarray
    B_last: np.ndarray
    s_last: np.ndarray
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
    assert sorted(RSI_FIRMS_B50 + STATIC_FIRMS_B50) == sorted(MAIN_FIRMS)
    assert PARAMS["llm_memory_periods"] >= 0
    print("PASS config.py")
