"""run_experiment.py — vòng chạy chính và ghi log.

KHUNG RỖNG. Người phụ trách: Quân. Yêu cầu đầy đủ: docs/HUONG_DAN_CODE.md, mục run_experiment.py.
Hàm dùng: CT24 (thứ tự gọi trong một kỳ do market.step lo; file này lo vòng T kỳ).

Chạy:  python run_experiment.py --stage {1,2,3} --cell {G1,G2,C1..C6} --seed N [--shock TÊN] [--no-noise]
Đầu ra: logs/{tag}/periods.csv, logs/{tag}/config_used.json; từ GĐ2 thêm llm_calls.jsonl, rsi_log.jsonl,
        strategies/. tag = "{cell}_seed{seed}" + ("_{shock}" nếu shock khác none) + ("_nonoise" nếu tắt nhiễu).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import config as cfg

# Cột periods.csv: đúng tên, đúng thứ tự. Mỗi kỳ 50 dòng theo thứ tự cfg.FIRM_IDS.
LOG_COLS = ["t", "firm_id", "kind", "price", "quantity", "marketing", "D", "B", "I",
            "profit", "equity", "active", "share", "p_nash", "P_bar", "P_tilde", "Q", "CS"]
# Giá trị hợp lệ của cột kind (= thuộc tính .kind của agent)
KINDS = {"rule", "dummy", "llm_static", "llm_rsi"}


def make_agents(case: str | None, scenario: str, stage: int, firms: list[cfg.FirmParams],
                mkt: cfg.MarketParams) -> list:
    """Trả list 50 agent đúng thứ tự cfg.FIRM_IDS. 44 DN nhỏ luôn là rule_agents.SmallFirmRule.

    6 DN chính:
    - stage 1 (G1): rule_agents.MainFirmDummy cả 6.
    - stage 2 (G2): HT1 là agent LLM, 5 DN chính còn lại MainFirmDummy. Theo PLAN: bước 1 HT1 là
      StaticLLMAgent (chạy S1 rồi S2), bước 2 HT1 là RSIAgent (S1). Cách chọn bước (thêm cell vào
      cfg.CELLS hoặc thêm tham số CLI) do Quân quyết, và phải ghi vào config_used.json.
    - stage 3: case B0 = 6 StaticLLMAgent; B100 = 6 RSIAgent;
      B50 = RSIAgent cho cfg.RSI_FIRMS_B50, StaticLLMAgent cho cfg.STATIC_FIRMS_B50.
    """
    raise NotImplementedError("TODO(Quân)")


class Logger:
    """Ghi log của 1 run vào out_dir.

    - log_period(out, agents): thêm 50 dòng theo LOG_COLS từ `out` của market.step
      (khóa: price, quantity, marketing, D, B, I, profit, equity, active, share, p_nash, P_bar,
      P_tilde, Q, CS) và ghi lại periods.csv NGAY mỗi kỳ (chạy dở vẫn còn log).
    - save_config(meta): ghi config_used.json (cell, case, scenario, seed, stage, shock, noise, T, P,
      PARAMS, market, calibration_check, git_commit).
    """

    def __init__(self, out_dir: Path):
        raise NotImplementedError("TODO(Quân)")

    def log_period(self, out: dict, agents: list) -> None:
        raise NotImplementedError("TODO(Quân)")

    def save_config(self, meta: dict) -> None:
        raise NotImplementedError("TODO(Quân)")


def run(cell: str = "G1", seed: int = 0, stage: int = 1, shock_name: str = "none",
        noise: bool = True, out_root: Path = cfg.LOGS_DIR) -> Path:
    """Chạy 1 run, trả thư mục log. Trình tự bắt buộc:
    1. data_loader.build_firm_table() + save(); calibration.calibrate() + save().
    2. noise=False thì mkt.sigma_xi = 0.
    3. env = market.Env.from_params(firms, mkt); state = market.init_state(firms);
       agents = make_agents(...); schedule = env_shocks.make_schedule(shock_name);
       rng = np.random.default_rng(seed)  (MỘT rng duy nhất cho cả run).
    4. Với t = 1..cfg.T: obs = market.build_observation(i, scenario, state, out,
       true_index=(agents[i].kind == "rule")) cho từng i; actions = [ag.decide(obs_i, t)];
       state, out = market.step(env, state, actions, t, rng, env_shocks.shock_at(schedule, t));
       logger.log_period(out, agents). Agent RSI: gọi end_of_cycle sau mỗi cfg.PARAMS["rsi_cycle"] kỳ.
    """
    raise NotImplementedError("TODO(Quân)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, default=1)
    ap.add_argument("--cell", default="G1")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--shock", default="none", choices=list(cfg.SHOCKS))
    ap.add_argument("--no-noise", action="store_true")
    a = ap.parse_args()
    try:
        print("Log:", run(a.cell, a.seed, a.stage, a.shock, noise=not a.no_noise))
    except NotImplementedError:
        print("TODO run_experiment.py (khung rỗng, chưa viết)")
