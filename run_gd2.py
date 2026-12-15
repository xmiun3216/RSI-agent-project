"""Run GĐ2: 6 market configurations (C1-C6), 50 firms, 20 quarters.

Examples:
  python run_gd2.py --cell C1 --seed 0
  python run_gd2.py --cell C3 --seed 0
  python run_gd2.py --all --seed 0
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
from llm_agent import QwenClient, ClaudeClient, QwenFirmAgent, RSIFirmAgent

LOG_COLS = [
    "t", "firm_id", "kind", "price", "quantity", "marketing", "D", "B", "I",
    "profit", "equity", "active", "share", "p_nash", "P_bar", "P_tilde", "Q", "CS"
]


def _git_commit():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL, text=True
        ).strip()
    except Exception:
        return None


def _agent_types(case: str) -> dict[str, str]:
    if case == "B0":
        return {fid: "static" for fid in cfg.MAIN_FIRMS}
    if case == "B50":
        return {
            fid: ("rsi" if fid in cfg.RSI_FIRMS_B50 else "static")
            for fid in cfg.MAIN_FIRMS
        }
    if case == "B100":
        return {fid: "rsi" for fid in cfg.MAIN_FIRMS}
    raise ValueError(f"Unknown case: {case}")


def make_agents(case, scenario, firms, mkt, log_dir: Path):
    types = _agent_types(case)
    qwen = QwenClient()
    claude = ClaudeClient() if "rsi" in types.values() else None
    agents = []
    for fp in firms:
        if fp.id in cfg.SMALL_FIRMS:
            agents.append(SmallFirmRule(fp, mkt))
        elif types[fp.id] == "static":
            agents.append(QwenFirmAgent(fp, mkt, scenario, qwen, log_dir / fp.id))
        else:
            agents.append(RSIFirmAgent(fp, mkt, scenario, qwen, claude, log_dir / fp.id))
    return agents


def run_cell(cell: str, seed: int = 0, no_noise: bool = False,
             out_root: Path | None = None) -> Path:
    if cell not in [f"C{i}" for i in range(1, 7)]:
        raise ValueError("GĐ2 cell must be C1, C2, C3, C4, C5 or C6.")
    case, scenario = cfg.CELLS[cell]
    out_root = Path(out_root or cfg.LOGS_DIR)
    run_name = f"{cell}_seed{seed}" + ("_nonoise" if no_noise else "")
    run_dir = out_root / run_name
    run_dir.mkdir(parents=True, exist_ok=True)

    # Build and calibrate the exact same 50-firm market used by GĐ1.
    df = data_loader.build_firm_table()
    firms, mkt, info = calibration.calibrate(df)
    if no_noise:
        mkt.sigma_xi = 0.0
    env = market.Env.from_params(firms, mkt)
    state = market.init_state(firms)
    agents = make_agents(case, scenario, firms, mkt, run_dir / "agent_logs")
    rng = np.random.default_rng(seed)

    meta = {
        "stage": 2, "cell": cell, "case": case, "scenario": scenario,
        "seed": seed, "T": cfg.T, "P": cfg.P, "noise": not no_noise,
        "firm_ids": cfg.FIRM_IDS, "agent_types": {a.fp.id: a.kind for a in agents},
        "rsi_cycle": cfg.PARAMS["rsi_cycle"],
        "rsi_grade": cfg.PARAMS["rsi_grade"],
        "rsi_rule": cfg.PARAMS["rsi_rule"],
        "qwen_model": __import__("os").getenv("QWEN_MODEL", "Qwen4-35B-A3B"),
        "claude_model": __import__("os").getenv("CLAUDE_MODEL", "claude-opus-4-6"),
        "calibration_check": {
            k: info[k] for k in ("share_error_max", "nash_converged") if k in info
        },
        "git_commit": _git_commit(),
    }
    (run_dir / "config_used.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )

    rows = []
    out = None
    cycle_len = int(cfg.PARAMS["rsi_cycle"])
    for t in range(1, cfg.T + 1):
        observations = [
            market.build_observation(
                i, scenario, state, out,
                true_index=(agents[i].kind == "rule")
            )
            for i in range(cfg.N_FIRMS)
        ]
        actions = [agent.decide(obs, t) for agent, obs in zip(agents, observations)]
        state, out = market.step(
            env, state, actions, t, rng,
            {"demand_mult": 1.0, "cost_mult": 1.0, "noise_mult": 1.0}
        )

        for i, (fid, agent) in enumerate(zip(cfg.FIRM_IDS, agents)):
            rows.append({
                "t": t, "firm_id": fid, "kind": agent.kind,
                "price": out["price"][i], "quantity": out["quantity"][i],
                "marketing": out["marketing"][i], "D": out["D"][i],
                "B": out["B"][i], "I": out["I"][i], "profit": out["profit"][i],
                "equity": out["equity"][i], "active": bool(out["active"][i]),
                "share": out["share"][i], "p_nash": out["p_nash"][i],
                "P_bar": out["P_bar"], "P_tilde": out["P_tilde"],
                "Q": out["Q"], "CS": out["CS"],
            })
            if isinstance(agent, RSIFirmAgent):
                agent.observe_outcome(t, out, i)

        # RSI strategy review after every 4 completed quarters.
        if t % cycle_len == 0:
            for agent in agents:
                if isinstance(agent, RSIFirmAgent):
                    agent.finish_cycle()

        # Save incrementally so an interrupted run still has usable periods.
        pd.DataFrame(rows, columns=LOG_COLS).to_csv(
            run_dir / "periods.csv", index=False, encoding="utf-8-sig"
        )

    # Final machine-readable summary.
    df_log = pd.DataFrame(rows)
    summary = {
        "cell": cell, "case": case, "scenario": scenario, "seed": seed,
        "periods": int(df_log["t"].nunique()),
        "main_firm_profit_total": float(df_log[df_log.firm_id.isin(cfg.MAIN_FIRMS)]["profit"].sum()),
        "small_firm_profit_total": float(df_log[df_log.firm_id.isin(cfg.SMALL_FIRMS)]["profit"].sum()),
        "final_market_price_index": float(df_log[df_log.t == cfg.T]["P_bar"].iloc[0]),
        "final_consumer_surplus": float(df_log[df_log.t == cfg.T]["CS"].iloc[0]),
    }
    (run_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return run_dir


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--cell", choices=[f"C{i}" for i in range(1, 7)])
    group.add_argument("--all", action="store_true")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--no-noise", action="store_true")
    args = parser.parse_args()

    cells = [f"C{i}" for i in range(1, 7)] if args.all else [args.cell]
    for cell in cells:
        print(f"\n===== Running {cell} =====", flush=True)
        path = run_cell(cell, args.seed, args.no_noise)
        print(f"Completed: {path}", flush=True)


if __name__ == "__main__":
    main()
