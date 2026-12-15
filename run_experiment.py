"""run_experiment.py — vòng chạy chính và ghi log (Quân).

BẢN TỐI GIẢN cho GĐ1 (Mi viết để chạy thử): chỉ có --stage 1 (0 LLM).
Quân thêm C1–C6, agent LLM/RSI và log LLM ở GĐ2. Hàm dùng: CT24 (thứ tự gọi).

Chạy:  python run_experiment.py --stage 1 --cell G1 --seed 0 [--shock none] [--no-noise]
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
import env_shocks
import market
from rule_agents import MainFirmDummy, SmallFirmRule

LOG_COLS = ["t", "firm_id", "kind", "price", "quantity", "marketing", "D", "B", "I",
            "profit", "equity", "active", "share", "p_nash", "P_bar", "P_tilde", "Q", "CS"]


def make_agents(case, scenario, stage, firms, mkt):
    if stage != 1:
        raise NotImplementedError("GĐ2–3: TODO(Quân)")
    return [SmallFirmRule(fp, mkt) if fp.id in cfg.SMALL_FIRMS else MainFirmDummy(fp, mkt)
            for fp in firms]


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

    def save_config(self, meta: dict):
        (self.dir / "config_used.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False, default=str))


def _git_commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return None


def run(cell="G1", seed=0, stage=1, shock_name="none", noise=True, out_root=cfg.LOGS_DIR):
    case, scenario = cfg.CELLS[cell]
    df = data_loader.build_firm_table()
    data_loader.save(df)
    firms, mkt, info = calibration.calibrate(df)
    calibration.save(firms, mkt, info)
    if not noise:
        mkt.sigma_xi = 0.0
    env = market.Env.from_params(firms, mkt)
    state = market.init_state(firms)
    agents = make_agents(case, scenario, stage, firms, mkt)
    schedule = env_shocks.make_schedule(shock_name)
    rng = np.random.default_rng(seed)
    tag = f"{cell}_seed{seed}" + ("" if shock_name == "none" else f"_{shock_name}") \
        + ("" if noise else "_nonoise")
    log = Logger(Path(out_root) / tag)
    log.save_config({"cell": cell, "case": case, "scenario": scenario, "seed": seed,
                     "stage": stage, "shock": shock_name, "noise": noise, "T": cfg.T,
                     "P": cfg.P, "PARAMS": cfg.PARAMS, "market": mkt.__dict__,
                     "calibration_check": {k: info[k] for k in ("share_error_max", "nash_converged")},
                     "git_commit": _git_commit()})
    out = None
    for t in range(1, cfg.T + 1):                       # CT24
        obs = [market.build_observation(i, scenario, state, out,
                                        true_index=(agents[i].kind == "rule"))  # CT19 dùng P̄ thật
               for i in range(cfg.N_FIRMS)]
        actions = [ag.decide(o, t) for ag, o in zip(agents, obs)]
        state, out = market.step(env, state, actions, t, rng,
                                 env_shocks.shock_at(schedule, t))
        log.log_period(out, agents)
    return log.dir


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, default=1)
    ap.add_argument("--cell", default="G1")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--shock", default="none", choices=list(cfg.SHOCKS))
    ap.add_argument("--no-noise", action="store_true")
    a = ap.parse_args()
    print("Log:", run(a.cell, a.seed, a.stage, a.shock, noise=not a.no_noise))
