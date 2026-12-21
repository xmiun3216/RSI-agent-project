"""run_experiment.py — vòng chạy chính và ghi log (Quân).

Hàm dùng: CT24 (thứ tự gọi). Gán agent theo docs/HUONG_DAN_CODE.md.

Chạy:
  GĐ1: python run_experiment.py --stage 1 --cell G1 --seed 0 [--no-noise]
  GĐ2: python run_experiment.py --stage 2 --cell G2 --g2 {static,rsi} [--scenario S1|S2] --seed 0
       (bước 1: HT1 = StaticLLMAgent, S1 rồi S2; bước 2: HT1 = RSIAgent, S1; 5 DN chính còn lại Dummy)
  GĐ3: python run_experiment.py --stage 3 --cell C1..C6 --seed 0
  Thêm --mock để chạy không gọi API (agent LLM giữ quyết định kỳ trước).
  Server LLM sập giữa chừng: config_used.json ghi status=partial; chạy lại đúng lệnh cũ thêm --resume.
"""
from __future__ import annotations

import argparse
import json
import pickle
import shutil
import subprocess
import time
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
        self.rows += self.period_rows(out, agents)
        pd.DataFrame(self.rows, columns=LOG_COLS).to_csv(self.dir / "periods.csv", index=False)

    def period_rows(self, out, agents, only=None):
        rows = []
        for i, fid in enumerate(cfg.FIRM_IDS):
            if only is not None and i != only:
                continue
            rows.append({
                "t": out["t"], "firm_id": fid, "kind": agents[i].kind,
                "price": out["price"][i], "quantity": out["quantity"][i],
                "marketing": out["marketing"][i], "D": out["D"][i], "B": out["B"][i],
                "I": out["I"][i], "profit": out["profit"][i], "equity": out["equity"][i],
                "active": bool(out["active"][i]), "share": out["share"][i],
                "p_nash": out["p_nash"][i], "P_bar": out["P_bar"],
                "P_tilde": out["P_tilde"], "Q": out["Q"], "CS": out["CS"]})
        return rows

    def save_config(self, meta: dict):
        (self.dir / "config_used.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def _git_commit():
    """Commit đang chạy; thêm "+dirty" nếu có file .py/prompt chưa commit (log khi đó không tái lập từ commit)."""
    try:
        h = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=cfg.ROOT,
                                    stderr=subprocess.DEVNULL, text=True).strip()
        dirty = subprocess.check_output(["git", "status", "--porcelain", "--", "*.py", "prompts", "data"],
                                        cwd=cfg.ROOT, stderr=subprocess.DEVNULL, text=True).strip()
        return h + ("+dirty" if dirty else "")
    except Exception:
        return None


CKPT = "checkpoint.pkl"


def _save_checkpoint(d: Path, t, state, out, agents, rng, rows):
    """A2: lưu trạng thái sau kỳ t để chạy tiếp khi server LLM sập. Client API không lưu (tạo lại khi gọi)."""
    saved = []
    for ag in agents:
        for k in ("client", "claude_client"):
            if getattr(ag, k, None) is not None:
                saved.append((ag, k, getattr(ag, k)))
                setattr(ag, k, None)
    try:
        tmp = d / (CKPT + ".tmp")
        with open(tmp, "wb") as f:
            pickle.dump({"t": t, "state": state, "out": out, "agents": agents, "rng": rng, "rows": rows}, f)
        tmp.replace(d / CKPT)
    finally:
        for ag, k, v in saved:
            setattr(ag, k, v)


def _trim_jsonl(path: Path, keep):
    """Bỏ các dòng không còn đúng sau khi quay về checkpoint (kỳ chạy dở bị chạy lại)."""
    if path.exists():
        lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l and keep(json.loads(l))]
        path.write_text("".join(l + "\n" for l in lines), encoding="utf-8")


def _llm_totals(d: Path) -> dict:
    p = d / "llm_calls.jsonl"
    if not p.exists():
        return {"llm_calls": 0, "parse_errors": 0, "tokens_in": 0, "tokens_out": 0}
    c = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l]
    return {"llm_calls": len(c), "parse_errors": sum(1 for x in c if x.get("error")),
            "tokens_in": sum(x.get("tokens_in") or 0 for x in c),
            "tokens_out": sum(x.get("tokens_out") or 0 for x in c)}


def run(cell="G1", seed=0, stage=1, noise=True, out_root=cfg.LOGS_DIR, *,
        g2="static", scenario=None, mock=False, resume=False):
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
    name = f"{cell}-{g2}-{scenario}" if stage == 2 else cell
    tag = f"{name}_seed{seed}" + ("" if noise else "_nonoise") + ("_mock" if mock else "")
    run_dir = Path(out_root) / tag
    ckpt = run_dir / CKPT
    if resume and not ckpt.exists():
        raise FileNotFoundError(f"không có {ckpt} để chạy tiếp")
    if not resume and run_dir.exists():
        shutil.rmtree(run_dir)                           # chạy mới: xóa sạch log cũ cùng tag (A4)
    log = Logger(run_dir)
    meta_path = run_dir / "config_used.json"
    if resume:
        with open(ckpt, "rb") as f:
            ck = pickle.load(f)
        t0, state, out, agents, rng = ck["t"], ck["state"], ck["out"], ck["agents"], ck["rng"]
        log.rows = ck["rows"]
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["resumed_from_t"] = meta.get("resumed_from_t", []) + [t0 + 1]
        meta["git_commit_resume"] = _git_commit()
        prev_runtime = meta.get("runtime_s") or 0.0
        _trim_jsonl(run_dir / "rsi_log.jsonl", lambda r: r["end_t"] <= t0)
        _trim_jsonl(run_dir / "llm_calls.jsonl", lambda r: r["t"] <= t0)   # C1 (review): không đếm trùng lời gọi
        for f in (run_dir / "memory").glob("*.jsonl"):
            _trim_jsonl(f, lambda r: r["t"] <= t0)
        print(f"  chạy tiếp từ kỳ {t0 + 1}", flush=True)
    else:
        t0, out, prev_runtime = 0, None, 0.0
        state = market.init_state(firms)
        rng = np.random.default_rng(seed)
        agents = make_agents(case, scenario, stage, firms, mkt, g2=g2,
                             log_dir=run_dir if stage > 1 else None, mock=mock)
        kinds = {cfg.FIRM_IDS[i]: agents[i].kind for i in range(len(cfg.MAIN_FIRMS))}
        meta = {"cell": cell, "case": case, "scenario": scenario, "seed": seed,
                "stage": stage, "g2_step": (g2 if stage == 2 else None),
                "main_firm_agents": kinds,
                "rsi_firms": [f for f, k in kinds.items() if k == "llm_rsi"],
                "static_firms": [f for f, k in kinds.items() if k == "llm_static"],
                "mock": mock, "llm": (dict(cfg.LLM) if stage > 1 else None),
                "noise": noise, "T": cfg.T,
                "P": cfg.P, "PARAMS": cfg.PARAMS, "market": mkt.__dict__,
                "calibration_check": {k: info[k] for k in ("share_error_max", "nash_converged")},
                "git_commit": _git_commit()}
    meta.update({"status": "running", "periods_done": t0, "error": None})
    log.save_config(meta)
    use_ckpt = stage > 1                                 # GĐ1 không gọi LLM: không cần checkpoint
    t_start = time.perf_counter()

    def finish(status, t_done, error=None):
        meta.update({"status": status, "periods_done": t_done, "error": error,
                     "runtime_s": round(prev_runtime + time.perf_counter() - t_start, 1),
                     **_llm_totals(run_dir)})
        log.save_config(meta)

    t = t0
    small_mean = {}                                      # LN TB 1 DN nhỏ theo kỳ (grade tương đối, A2)
    for r in log.rows:
        if r["firm_id"] in cfg.SMALL_FIRMS:
            small_mean.setdefault(r["t"], []).append(r["profit"])
    small_mean = {k: float(np.mean(v)) for k, v in small_mean.items()}
    try:
        for t in range(t0 + 1, cfg.T + 1):              # CT24
            obs = [market.build_observation(i, scenario, state, out,
                                            true_index=(agents[i].kind == "rule"))  # CT19 dùng P̄ thật
                   for i in range(cfg.N_FIRMS)]
            actions = [ag.decide(o, t) for ag, o in zip(agents, obs)]
            state, out = market.step(env, state, actions, t, rng, shock=None)   # chưa chốt sốc
            small_mean[t] = float(np.mean(out["profit"][len(cfg.MAIN_FIRMS):]))   # TB 44 DN nhỏ (đã rời: LN 0)
            cyc = cfg.PARAMS["rsi_cycle"]
            if t % cyc == 0:                             # vòng ngoài RSI (CT9)
                for i, ag in enumerate(agents):
                    if ag.kind == "llm_rsi":
                        hist = [r for r in log.rows if r["firm_id"] == cfg.FIRM_IDS[i] and r["t"] > t - cyc] \
                            + log.period_rows(out, agents, only=i)
                        hist = [dict(r, small_mean_profit=small_mean[r["t"]]) for r in hist]   # grade tương đối (A2)
                        if all(r["active"] for r in hist):   # hãng đã rời: không viết lại chiến lược
                            ag.end_of_cycle(hist)
            log.log_period(out, agents)                  # ghi sau vòng ngoài: kỳ t trong log <=> kỳ t xong hẳn
            if use_ckpt:
                _save_checkpoint(run_dir, t, state, out, agents, rng, log.rows)
            print(f"  kỳ {t}/{cfg.T} xong", flush=True)
    except BaseException as e:
        finish("partial" if t - 1 > 0 else "failed", t - 1, f"{type(e).__name__}: {e}")
        print(f"DỪNG ở kỳ {t}: {type(e).__name__}. Log giữ tới kỳ {t - 1}; chạy tiếp bằng --resume", flush=True)
        raise
    finish("done", cfg.T)
    if use_ckpt:
        ckpt.unlink(missing_ok=True)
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
    ap.add_argument("--resume", action="store_true", help="chạy tiếp từ checkpoint của run dừng giữa chừng")
    a = ap.parse_args()
    print("Log:", run(a.cell, a.seed, a.stage, noise=not a.no_noise,
                      g2=a.g2, scenario=a.scenario, mock=a.mock, resume=a.resume))
