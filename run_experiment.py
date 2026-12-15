"""run_experiment.py — vòng chạy chính và ghi log (Quân).

Hàm dùng: CT24 (thứ tự gọi). Gán agent theo docs/HUONG_DAN_CODE.md.

Chạy:
  GĐ1: python run_experiment.py --stage 1 --cell G1 --seed 0 [--no-noise]
  GĐ2: python run_experiment.py --stage 2 --cell G2 --g2 {static,rsi} [--scenario S1|S2] --seed 0
       (bước 1: HT1 = StaticLLMAgent, S1 rồi S2; bước 2: HT1 = RSIAgent, S1; 5 DN chính còn lại Dummy)
  GĐ3: python run_experiment.py --stage 3 --cell C1..C6 --seed 0
  Thêm --mock để chạy không gọi API (agent LLM giữ quyết định kỳ trước).
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

import calibration
import config as cfg
import data_loader
import market
from rule_agents import MainFirmDummy, SmallFirmRule

LOG_COLS = ["t", "firm_id", "kind", "price", "quantity", "marketing", "D", "B", "I",
            "profit", "equity", "active", "share", "p_nash", "P_bar", "P_tilde", "Q", "CS"]


def main_firm_kinds(case, stage, g2="static"):
    """Loại agent của 6 DN chính: "dummy" | "llm_static" | "llm_rsi" (bảng gán agent trong HUONG_DAN_CODE.md)."""
    if stage == 1:
        return {f: "dummy" for f in cfg.MAIN_FIRMS}
    if stage == 2:
        k = {"static": "llm_static", "rsi": "llm_rsi"}[g2]
        return {f: (k if f == "HT1" else "dummy") for f in cfg.MAIN_FIRMS}
    if stage == 3:
        if case == "B0":
            return {f: "llm_static" for f in cfg.MAIN_FIRMS}
        if case == "B50":
            return {f: ("llm_rsi" if f in cfg.RSI_FIRMS_B50 else "llm_static") for f in cfg.MAIN_FIRMS}
        if case == "B100":
            return {f: "llm_rsi" for f in cfg.MAIN_FIRMS}
        raise ValueError(f"GĐ3 cần cell C1..C6, nhận case={case}")
    raise ValueError(f"stage {stage}")


def make_agents(case, scenario, stage, firms, mkt, *, g2="static", log_dir=None, mock=False):
    """Trả 50 agent đúng thứ tự FIRM_IDS. 44 DN nhỏ luôn là SmallFirmRule."""
    kinds = main_firm_kinds(case, stage, g2)
    agents = []
    for fp in firms:
        if fp.id in cfg.SMALL_FIRMS:
            agents.append(SmallFirmRule(fp, mkt))
        elif kinds[fp.id] == "dummy":
            agents.append(MainFirmDummy(fp, mkt))
        elif kinds[fp.id] == "llm_static":
            from llm_agent import StaticLLMAgent
            agents.append(StaticLLMAgent(fp, mkt, log_dir=log_dir, mock=mock))
        else:
            from rsi_loop import RSIAgent
            agents.append(RSIAgent(fp, mkt, log_dir=log_dir, mock=mock))
    return agents


class Logger:
    def __init__(self, out_dir: Path):
        self.dir = out_dir
        self.dir.mkdir(parents=True, exist_ok=True)
        self.rows = []

    def log_period(self, out, agents):
        for i, fid in enumerate(cfg.FIRM_IDS):
            self.rows.append({
                "t": out["t"], "firm_id": fid, "kind": agents[i].kind,
                "price": out["price"][i], "quantity": out["quantity"][i],
                "marketing": out["marketing"][i], "D": out["D"][i], "B": out["B"][i],
                "I": out["I"][i], "profit": out["profit"][i], "equity": out["equity"][i],
                "active": bool(out["active"][i]), "share": out["share"][i],
                "p_nash": out["p_nash"][i], "P_bar": out["P_bar"],
                "P_tilde": out["P_tilde"], "Q": out["Q"], "CS": out["CS"]})
        pd.DataFrame(self.rows, columns=LOG_COLS).to_csv(self.dir / "periods.csv", index=False)

    def firm_rows(self, firm_id, t_from, t_to):
        """Các dòng periods của một hãng trong [t_from, t_to] (history cho end_of_cycle)."""
        return [r for r in self.rows if r["firm_id"] == firm_id and t_from <= r["t"] <= t_to]

    def save_config(self, meta: dict):
        (self.dir / "config_used.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False, default=str))


def _git_commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return None


def run(cell="G1", seed=0, stage=1, noise=True, out_root=cfg.LOGS_DIR, *,
        g2="static", scenario=None, mock=False):
    case, cell_scenario = cfg.CELLS[cell]
    if stage == 2 and cell != "G2" or stage == 3 and cell not in ("C1", "C2", "C3", "C4", "C5", "C6") \
            or stage == 1 and cell != "G1":
        raise ValueError(f"stage {stage} không đi với cell {cell}")
    scenario = scenario or cell_scenario
    if stage != 2 and scenario != cell_scenario:
        raise ValueError("--scenario chỉ dùng cho GĐ2; GĐ3 lấy scenario từ cell")
    df = data_loader.build_firm_table()
    data_loader.save(df)
    firms, mkt, info = calibration.calibrate(df)
    calibration.save(firms, mkt, info)
    if not noise:
        mkt.sigma_xi = 0.0
    env = market.Env.from_params(firms, mkt)
    state = market.init_state(firms)
    rng = np.random.default_rng(seed)
    name = f"{cell}-{g2}-{scenario}" if stage == 2 else cell
    tag = f"{name}_seed{seed}" + ("" if noise else "_nonoise") + ("_mock" if mock else "")
    log = Logger(Path(out_root) / tag)
    for old in ("llm_calls.jsonl", "rsi_log.jsonl"):        # chạy lại cùng tag: không nối vào log cũ
        (log.dir / old).unlink(missing_ok=True)
    for sub in ("memory", "strategies"):
        for f in (log.dir / sub).glob("*") if (log.dir / sub).exists() else []:
            f.unlink()
    agents = make_agents(case, scenario, stage, firms, mkt, g2=g2,
                         log_dir=log.dir if stage > 1 else None, mock=mock)
    kinds = {cfg.FIRM_IDS[i]: agents[i].kind for i in range(len(cfg.MAIN_FIRMS))}
    log.save_config({"cell": cell, "case": case, "scenario": scenario, "seed": seed,
                     "stage": stage, "g2_step": (g2 if stage == 2 else None),
                     "main_firm_agents": kinds, "mock": mock,
                     "llm": ({k: v for k, v in cfg.LLM.items()} if stage > 1 else None),
                     "noise": noise, "T": cfg.T,
                     "P": cfg.P, "PARAMS": cfg.PARAMS, "market": mkt.__dict__,
                     "calibration_check": {k: info[k] for k in ("share_error_max", "nash_converged")},
                     "git_commit": _git_commit()})
    out = None
    for t in range(1, cfg.T + 1):                       # CT24
        obs = [market.build_observation(i, scenario, state, out,
                                        true_index=(agents[i].kind == "rule"))  # CT19 dùng P̄ thật
               for i in range(cfg.N_FIRMS)]
        actions = [ag.decide(o, t) for ag, o in zip(agents, obs)]
        state, out = market.step(env, state, actions, t, rng, shock=None)   # chưa chốt sốc
        log.log_period(out, agents)
        cyc = cfg.PARAMS["rsi_cycle"]
        if t % cyc == 0:                                 # vòng ngoài RSI (CT9)
            for i, ag in enumerate(agents):
                if ag.kind == "llm_rsi":
                    hist = log.firm_rows(cfg.FIRM_IDS[i], t - cyc + 1, t)
                    if all(r["active"] for r in hist):   # hãng đã rời: không viết lại chiến lược
                        ag.end_of_cycle(hist)
        print(f"  kỳ {t}/{cfg.T} xong", flush=True)
    return log.dir


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, default=1)
    ap.add_argument("--cell", default="G1")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--no-noise", action="store_true")
    ap.add_argument("--g2", default="static", choices=["static", "rsi"], help="GĐ2: HT1 tĩnh hay RSI")
    ap.add_argument("--scenario", choices=["S1", "S2"], help="GĐ2: S1 hoặc S2 (mặc định theo cell)")
    ap.add_argument("--mock", action="store_true", help="không gọi API LLM")
    a = ap.parse_args()
    print("Log:", run(a.cell, a.seed, a.stage, noise=not a.no_noise,
                      g2=a.g2, scenario=a.scenario, mock=a.mock))
