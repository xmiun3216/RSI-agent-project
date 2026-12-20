"""run_experiment.py — vòng chạy chính và ghi log (Quân).

Hàm dùng: CT24 (thứ tự gọi). Gán agent theo docs/HUONG_DAN_CODE.md.

Chạy:
  GĐ1: python run_experiment.py --stage 1 --cell G1 --seed 0 [--no-noise]
  GĐ2: python run_experiment.py --stage 2 --cell G2 --g2 {static,rsi} [--scenario S1|S2] --seed 0
       (bước 1: HT1 = StaticLLMAgent, S1 rồi S2; bước 2: HT1 = RSIAgent, S1; 5 DN chính còn lại Dummy)
  GĐ3: python run_experiment.py --stage 3 --cell C1..C6 --seed 0
  Thêm --mock để chạy không gọi API (agent LLM giữ quyết định kỳ trước).
  Server LLM sập giữa chừng: config_used.json ghi status=partial; chạy lại đúng lệnh cũ thêm --resume.

Thêm 19/12/2026 theo PROBLEMS_ALL_QWEN.md (CHƯA CHỐT; không dùng cờ nào thì chạy y như cũ):
  --preset qwen_fixed       bộ sửa đủ, mọi bước đều Qwen (config.PRESETS); tên run thêm "-qwen_fixed"
  --set KHÓA=GIÁ_TRỊ        ghi đè 1 khóa của PARAMS / LLM / T cho run này (lặp lại được; giá trị đọc như JSON)
  --seeds 0-4 | 0,2,5       nhiều seed (#7); --cells C1,C3,C5: nhiều ô GĐ3; --g2 static,rsi,blind,nomem: nhiều nhánh
                            GĐ2. Các run chạy lần lượt, không song song (#14: server dùng chung)
  --g2 blind | nomem        đối chứng #6: RSI viết lại mù (rsi_blind) | tĩnh không bộ nhớ (llm_memory_periods = 0);
                            "static" chính là nhánh Frozen
  --b50-set alt             #21: ô B50 với RSI = BCC, QNC, SCJ (config.RSI_FIRMS_B50_ALT); tên ô thêm "-b50alt"
  --deviate HÃNG,t          #2b: kỳ t hãng đó bị ép hạ giá PARAMS["deviate_drop"] điểm; tên thêm "-devHÃNGt"
  --tag CHỮ                 thêm hậu tố vào tên run (để không ghi đè run khác cùng ô)
  --shock cost_up           lịch cú sốc của env_shocks.py (Quân; config.SHOCKS), mặc định none; tên run thêm
                            "-cost_up". Agent không được báo trước. Chấm bằng chạy lại cũng gặp đúng cú sốc này
  --out THƯ_MỤC             thư mục gốc chứa log (mặc định logs/)
  Server sập:
  --resume                  với 1 run: chạy tiếp từ checkpoint. Với nhiều run: run đã xong thì bỏ qua, run dở thì
                            chạy tiếp, run chưa có thì chạy mới -> gõ lại đúng lệnh cũ + --resume bao nhiêu lần cũng được
  --wait-minutes 10 --max-restarts 20
                            run dừng vì lỗi server (mất kết nối, timeout, 429, 5xx, đã hết net_retries) thì chờ
                            rồi tự chạy tiếp từ checkpoint, tối đa bấy nhiêu lần cho cả loạt. Lỗi code, thiếu khóa
                            vẫn dừng ngay
  Qwen sai định dạng 1 + max_retries lần (FormatError, lúc chơi thật hoặc viết lại): chạy tiếp ngay từ checkpoint
  (temperature 0,7 nên lần sau thường khác), tối đa fmt_retries lần cho mỗi run; vẫn lỗi thì bỏ qua run đó
  (status partial/failed), chạy run kế tiếp, cuối loạt in danh sách; gõ lại lệnh với --resume để chạy nốt
  rsi_grade = "replay" (#1): runner giữ trạng thái + hành động thật của rsi_replay_window kỳ gần nhất
  (replay.Buffer, lưu cả trong checkpoint) và truyền end_of_cycle(history, replay=Window).
  config_used.json ghi thêm (#15): started_at, preset, overrides, rewrite_model, server_models, b50_set, deviate,
  replay_calls (+ token).
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import datetime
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
import env_shocks
import market
import replay
from llm_agent import FormatError, _is_transient, run_parallel
from rule_agents import MainFirmDummy, SmallFirmRule

LOG_COLS = ["t", "firm_id", "kind", "price", "quantity", "marketing", "D", "B", "I",
            "profit", "equity", "active", "share", "p_nash", "P_bar", "P_tilde", "Q", "CS", "cost_mult"]


# #6: nhánh đối chứng GĐ2 -> (loại agent của HT1, khóa ghi đè)
G2_ARMS = {"static": ("llm_static", {}), "rsi": ("llm_rsi", {}),
           "blind": ("llm_rsi", {"rsi_blind": True}), "nomem": ("llm_static", {"llm_memory_periods": 0})}


def main_firm_kinds(case, stage, g2="static", b50_set="main"):
    """Loại agent của 6 DN chính: "dummy" | "llm_static" | "llm_rsi" (bảng gán agent trong HUONG_DAN_CODE.md)."""
    if stage == 1:
        return {f: "dummy" for f in cfg.MAIN_FIRMS}
    if stage == 2:
        k = G2_ARMS[g2][0]
        return {f: (k if f == "HT1" else "dummy") for f in cfg.MAIN_FIRMS}
    if stage == 3:
        if case == "B0":
            return {f: "llm_static" for f in cfg.MAIN_FIRMS}
        if case == "B50":
            rsi = {"main": cfg.RSI_FIRMS_B50, "alt": cfg.RSI_FIRMS_B50_ALT}[b50_set]     # #21
            return {f: ("llm_rsi" if f in rsi else "llm_static") for f in cfg.MAIN_FIRMS}
        if case == "B100":
            return {f: "llm_rsi" for f in cfg.MAIN_FIRMS}
        raise ValueError(f"GĐ3 cần cell C1..C6, nhận case={case}")
    raise ValueError(f"stage {stage}")


def make_agents(case, scenario, stage, firms, mkt, *, g2="static", log_dir=None, mock=False, b50_set="main"):
    """Trả 50 agent đúng thứ tự FIRM_IDS. 44 DN nhỏ luôn là SmallFirmRule."""
    kinds = main_firm_kinds(case, stage, g2, b50_set)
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
                "P_tilde": out["P_tilde"], "Q": out["Q"], "CS": out["CS"], "cost_mult": out["cost_mult"]})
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


def _save_checkpoint(d: Path, t, state, out, agents, rng, rows, buf=None):
    """A2: lưu trạng thái sau kỳ t để chạy tiếp khi server LLM sập. Client API không lưu (tạo lại khi gọi)."""
    saved = []
    for ag in agents:
        for k in ("client", "claude_client", "replay_client"):     # client API (hàm cục bộ) không pickle được
            if getattr(ag, k, None) is not None:
                saved.append((ag, k, getattr(ag, k)))
                setattr(ag, k, None)
    try:
        tmp = d / (CKPT + ".tmp")
        with open(tmp, "wb") as f:
            pickle.dump({"t": t, "state": state, "out": out, "agents": agents, "rng": rng, "rows": rows,
                         "buf": buf}, f)
        tmp.replace(d / CKPT)
    finally:
        for ag, k, v in saved:
            setattr(ag, k, v)


def _trim_jsonl(path: Path, keep):
    """Bỏ các dòng không còn đúng sau khi quay về checkpoint (kỳ chạy dở bị chạy lại)."""
    if path.exists():
        lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l and keep(json.loads(l))]
        path.write_text("".join(l + "\n" for l in lines), encoding="utf-8")


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l] if p.exists() else []


def _llm_totals(d: Path) -> dict:
    c, r = _jsonl(d / "llm_calls.jsonl"), _jsonl(d / "replay_calls.jsonl")
    return {"llm_calls": len(c), "parse_errors": sum(1 for x in c if x.get("error")),
            "tokens_in": sum(x.get("tokens_in") or 0 for x in c),
            "tokens_out": sum(x.get("tokens_out") or 0 for x in c),
            "replay_calls": len(r), "replay_tokens_in": sum(x.get("tokens_in") or 0 for x in r),
            "replay_tokens_out": sum(x.get("tokens_out") or 0 for x in r),
            "server_models": sorted({x["model"] for x in c + r if x.get("model")})}     # #15


@contextlib.contextmanager
def overridden(ov: dict):
    """Ghi đè tạm thời khóa của cfg.PARAMS / cfg.LLM / cfg.T (preset, --set, nhánh GĐ2); trả lại sau run."""
    old_p, old_l, old_t = dict(cfg.PARAMS), dict(cfg.LLM), cfg.T
    try:
        for k, v in ov.items():
            if k == "T":
                cfg.T = int(v)
            elif k in cfg.PARAMS:
                cfg.PARAMS[k] = v
            elif k in cfg.LLM:
                cfg.LLM[k] = v
            else:
                raise KeyError(f"khóa lạ (không có trong PARAMS, LLM, T): {k}")
        yield
    finally:
        cfg.PARAMS.clear(); cfg.PARAMS.update(old_p)
        cfg.LLM.clear(); cfg.LLM.update(old_l)
        cfg.T = old_t


def run_name(cell, stage, *, g2="static", scenario=None, preset=None, b50_set="main", deviate=None,
             tag=None, shock="none") -> str:
    """Tên run (không có seed). aggregate_results.py gộp các seed theo tên này."""
    scenario = scenario or cfg.CELLS[cell][1]
    name = f"{cell}-{g2}-{scenario}" if stage == 2 else cell
    if b50_set == "alt":
        name += "-b50alt"
    if shock and shock != "none":
        name += f"-{shock}"
    if deviate:
        name += f"-dev{deviate[0]}t{deviate[1]}"
    if preset:
        name += f"-{preset}"
    if tag:
        name += f"-{tag}"
    return name


def run_dir_name(cell, seed, stage, noise=True, mock=False, **kw) -> str:
    """Tên thư mục log của 1 run (kw: g2, scenario, preset, b50_set, deviate, tag)."""
    dev = kw.get("deviate")
    if dev is not None:
        kw = {**kw, "deviate": (str(dev[0]), int(dev[1]))}
    return f"{run_name(cell, stage, **kw)}_seed{seed}" + ("" if noise else "_nonoise") + ("_mock" if mock else "")


def run_status(d: Path) -> str:
    """"missing" | trạng thái trong config_used.json ("done", "partial", "failed", "running" = tiến trình bị tắt)."""
    p = Path(d) / "config_used.json"
    return json.loads(p.read_text(encoding="utf-8")).get("status", "partial") if p.exists() else "missing"


def run_batch(specs: list[dict], *, out_root=cfg.LOGS_DIR, resume=False, wait_minutes=0.0, max_restarts=0,
              sleep=time.sleep, fmt_retries=2) -> list[Path]:
    """Chạy lần lượt nhiều run. specs: list kwargs của run() (cell, seed, stage, ...; không gồm out_root, resume).
    resume: bỏ qua run đã xong, chạy tiếp run có checkpoint, chạy mới run chưa có.
    wait_minutes > 0: run dừng vì lỗi server (llm_agent._is_transient) thì chờ rồi chạy tiếp từ checkpoint,
    tối đa max_restarts lần cho cả loạt. FormatError (Qwen sai định dạng mọi lần gọi lại): chạy tiếp ngay từ checkpoint,
    tối đa fmt_retries lần mỗi run, rồi bỏ qua run đó và chạy run kế tiếp. Lỗi khác: dừng ngay."""
    out, restarts, skipped = [], 0, []
    for spec in specs:
        spec = dict(spec)
        cell, seed, stage = spec.pop("cell"), spec.pop("seed"), spec.pop("stage")
        d = Path(out_root) / run_dir_name(cell, seed, stage, spec.get("noise", True), spec.get("mock", False),
                                          **{k: spec.get(k) for k in ("g2", "scenario", "preset", "b50_set",
                                                                      "deviate", "tag", "shock") if k in spec})
        if resume and run_status(d) == "done":
            print(f"Bỏ qua (đã xong): {d.name}", flush=True)
            out.append(d)
            continue
        again = resume and (d / CKPT).exists()
        fmt_left = fmt_retries
        while True:
            try:
                out.append(run(cell, seed, stage, out_root=out_root, resume=again, **spec))
                break
            except FormatError as e:                     # lỗi của câu trả lời, không phải code: không dừng cả loạt
                again = (d / CKPT).exists()
                if fmt_left > 0:
                    fmt_left -= 1
                    print(f"Qwen sai định dạng ở {d.name}: chạy tiếp từ checkpoint (còn {fmt_left} lần)", flush=True)
                    continue
                print(f"BỎ QUA {d.name} ({e}). Chạy run kế tiếp; chạy nốt run này sau bằng --resume", flush=True)
                skipped.append(d)
                out.append(d)
                break
            except Exception as e:
                if not (wait_minutes > 0 and _is_transient(e) and restarts < max_restarts):
                    raise
                restarts += 1
                print(f"Lỗi server ({type(e).__name__}) ở {d.name}. Chờ {wait_minutes:g} phút rồi chạy tiếp "
                      f"(lần {restarts}/{max_restarts})", flush=True)
                sleep(wait_minutes * 60)
                again = (d / CKPT).exists()          # chưa xong kỳ 1 thì không có checkpoint: chạy mới
    if skipped:
        print(f"{len(skipped)} run chưa xong vì Qwen sai định dạng: " + ", ".join(x.name for x in skipped)
              + ". Gõ lại đúng lệnh cũ, thêm --resume.", flush=True)
    return out


def run(cell="G1", seed=0, stage=1, noise=True, out_root=cfg.LOGS_DIR, *,
        g2="static", scenario=None, mock=False, resume=False, preset=None, overrides=None,
        b50_set="main", deviate=None, tag=None, shock="none"):
    """Một run. preset / overrides / nhánh g2 ghi đè cấu hình chỉ trong run này (#6, preset, --set).
    deviate = (hãng, t) (#2b). b50_set = "main" | "alt" (#21). Chạy tiếp (--resume) dùng lại đúng phần ghi đè cũ."""
    if g2 not in G2_ARMS:
        raise ValueError(f"--g2 phải là một trong {list(G2_ARMS)}")
    if b50_set not in ("main", "alt") or b50_set == "alt" and (stage != 3 or cfg.CELLS[cell][0] != "B50"):
        raise ValueError("--b50-set alt chỉ dùng cho ô B50 (C3, C4)")
    if deviate is not None:
        deviate = (str(deviate[0]), int(deviate[1]))
        if deviate[0] not in cfg.FIRM_IDS:
            raise ValueError(f"--deviate: hãng lạ {deviate[0]}")
    if shock not in cfg.SHOCKS:
        raise ValueError(f"--shock lạ {shock}; có: {sorted(cfg.SHOCKS)}")
    if preset is not None and preset not in cfg.PRESETS:
        raise ValueError(f"preset lạ {preset}; có: {list(cfg.PRESETS)}")
    ov = {**(cfg.PRESETS[preset] if preset else {}), **(overrides or {})}
    if stage == 2:
        ov = {**ov, **G2_ARMS[g2][1]}
    tag_dir = run_dir_name(cell, seed, stage, noise, mock, g2=g2, scenario=scenario, preset=preset,
                           b50_set=b50_set, deviate=deviate, tag=tag, shock=shock)
    meta_path = Path(out_root) / tag_dir / "config_used.json"
    if resume and meta_path.exists():                    # chạy tiếp: đúng phần ghi đè đã dùng lúc đầu
        ov = json.loads(meta_path.read_text(encoding="utf-8")).get("overrides") or {}
    with overridden(ov):
        return _run(cell, seed, stage, noise, out_root, g2=g2, scenario=scenario, mock=mock, resume=resume,
                    run_dir=Path(out_root) / tag_dir, extra_meta={"preset": preset, "overrides": ov,
                                                                  "b50_set": b50_set, "deviate": deviate,
                                                                  "tag": tag, "shock": shock})


def _run(cell, seed, stage, noise, out_root, *, g2, scenario, mock, resume, run_dir, extra_meta):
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
    deviate = extra_meta["deviate"]
    schedule = env_shocks.make_schedule(extra_meta["shock"])     # sau ghi đè: đúng cfg.T của run
    shock_of = (lambda t: None) if extra_meta["shock"] == "none" else (lambda t: env_shocks.shock_at(schedule, t))
    if deviate is not None and not 1 <= deviate[1] <= cfg.T:
        raise ValueError(f"--deviate: kỳ {deviate[1]} ngoài 1..{cfg.T}")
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
        buf = ck.get("buf")
        log.rows = [{"cost_mult": 1.0, **r} for r in ck["rows"]]       # checkpoint cũ chưa có cột cost_mult
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["resumed_from_t"] = meta.get("resumed_from_t", []) + [t0 + 1]
        meta["git_commit_resume"] = _git_commit()
        prev_runtime = meta.get("runtime_s") or 0.0
        _trim_jsonl(run_dir / "rsi_log.jsonl", lambda r: r["end_t"] <= t0)
        _trim_jsonl(run_dir / "llm_calls.jsonl", lambda r: r["t"] <= t0)   # C1 (review): không đếm trùng lời gọi
        for f in ("rsi_replay.jsonl", "replay_calls.jsonl", "rsi_changes.jsonl", "rsi_reasoning.jsonl"):
            _trim_jsonl(run_dir / f, lambda r: r["end_t"] <= t0)          # ghi trong vòng ngoài của kỳ end_t
        for f in (run_dir / "memory").glob("*.jsonl"):
            _trim_jsonl(f, lambda r: r["t"] <= t0)
        print(f"  chạy tiếp từ kỳ {t0 + 1}", flush=True)
    else:
        t0, out, prev_runtime = 0, None, 0.0
        state = market.init_state(firms)
        rng = np.random.default_rng(seed)
        agents = make_agents(case, scenario, stage, firms, mkt, g2=g2,
                             log_dir=run_dir if stage > 1 else None, mock=mock, b50_set=extra_meta["b50_set"])
        kinds = {cfg.FIRM_IDS[i]: agents[i].kind for i in range(len(cfg.MAIN_FIRMS))}
        has_rsi = "llm_rsi" in kinds.values()
        buf = replay.Buffer(max(cfg.PARAMS["rsi_replay_window"], cfg.PARAMS["rsi_cycle"])) \
            if has_rsi and cfg.PARAMS["rsi_grade"] == "replay" else None
        L = cfg.LLM
        rewrite_model = None
        if has_rsi:
            rewrite_model = (f"qwen:{L['qwen_model']}" if L.get("rsi_outer_provider") == "qwen"
                             else f"claude:{L['claude_model']}")
        meta = {"cell": cell, "case": case, "scenario": scenario, "seed": seed,
                "stage": stage, "g2_step": (g2 if stage == 2 else None),
                "main_firm_agents": kinds,
                "rsi_firms": [f for f, k in kinds.items() if k == "llm_rsi"],
                "static_firms": [f for f, k in kinds.items() if k == "llm_static"],
                "mock": mock, "llm": (dict(cfg.LLM) if stage > 1 else None),
                "noise": noise, "T": cfg.T,
                "P": cfg.P, "PARAMS": cfg.PARAMS, "market": mkt.__dict__,
                "calibration_check": {k: info[k] for k in ("share_error_max", "nash_converged")},
                "git_commit": _git_commit(),
                # #15: ghi rõ model, thời điểm, cách ghi đè
                "started_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                "rewrite_model": rewrite_model, **extra_meta}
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
            # hãng LLM hỏi song song (cfg.LLM["llm_workers"]); log ghi theo thứ tự hãng như chạy lần lượt
            llm_i = [i for i, ag in enumerate(agents) if ag.kind in ("llm_static", "llm_rsi")]
            got = dict(zip(llm_i, run_parallel([lambda i=i: agents[i].decide(obs[i], t) for i in llm_i],
                                               cfg.LLM.get("llm_workers", 1))))
            actions = [got[i] if i in got else ag.decide(o, t) for i, (ag, o) in enumerate(zip(agents, obs))]
            if deviate is not None and t == deviate[1]:     # #2b: ép hạ giá 1 kỳ
                j = cfg.FIRM_IDS.index(deviate[0])
                a = actions[j]
                actions[j] = dataclasses.replace(a, price=max(mkt.p_min, a.price - cfg.PARAMS["deviate_drop"]))
                meta["deviation_applied"] = {"firm": deviate[0], "t": t, "chosen_price": a.price,
                                             "forced_price": actions[j].price}
            if buf is not None:                              # #1: trạng thái + hành động thật để chạy lại
                buf.push(t, state, out, actions, shock_of(t))
            state, out = market.step(env, state, actions, t, rng, shock=shock_of(t))   # env_shocks.py (Quân)
            small_mean[t] = float(np.mean(out["profit"][len(cfg.MAIN_FIRMS):]))   # TB 44 DN nhỏ (đã rời: LN 0)
            cyc = cfg.PARAMS["rsi_cycle"]
            if t % cyc == 0:                             # vòng ngoài RSI (CT9)
                jobs = []
                for i, ag in enumerate(agents):
                    if ag.kind == "llm_rsi":
                        hist = [r for r in log.rows if r["firm_id"] == cfg.FIRM_IDS[i] and r["t"] > t - cyc] \
                            + log.period_rows(out, agents, only=i)
                        hist = [dict(r, small_mean_profit=small_mean[r["t"]]) for r in hist]   # grade tương đối (A2)
                        if all(r["active"] for r in hist):   # hãng đã rời: không viết lại chiến lược
                            if buf is None:
                                jobs.append(lambda ag=ag, h=hist: ag.end_of_cycle(h))
                            else:
                                react = {j: a for j, a in enumerate(agents) if a.kind in ("rule", "dummy")} \
                                    if cfg.PARAMS.get("rsi_replay_small_react") else None     # DN nhỏ theo luật
                                win = buf.window(env, scenario, i, t, n=cfg.PARAMS["rsi_replay_window"], react=react)
                                jobs.append(lambda ag=ag, h=hist, w=win: ag.end_of_cycle(h, replay=w))
                run_parallel(jobs, cfg.LLM.get("llm_workers", 1))   # các hãng độc lập: chấm song song
            log.log_period(out, agents)                  # ghi sau vòng ngoài: kỳ t trong log <=> kỳ t xong hẳn
            if use_ckpt:
                _save_checkpoint(run_dir, t, state, out, agents, rng, log.rows, buf)
            print(f"  kỳ {t}/{cfg.T} xong", flush=True)
    except BaseException as e:
        finish("partial" if t - 1 > 0 else "failed", t - 1, f"{type(e).__name__}: {e}")
        print(f"DỪNG ở kỳ {t}: {type(e).__name__}. Log giữ tới kỳ {t - 1}; chạy tiếp bằng --resume", flush=True)
        raise
    finish("done", cfg.T)
    if use_ckpt:
        ckpt.unlink(missing_ok=True)
    return log.dir


def parse_seeds(text: str) -> list[int]:
    """ "3" -> [3]; "0-4" -> [0..4]; "0,2,5" -> [0, 2, 5]."""
    out = []
    for part in str(text).split(","):
        a, _, b = part.strip().partition("-")
        out += list(range(int(a), int(b) + 1)) if b else [int(a)]
    return out


def parse_set(items) -> dict:
    """["T=60", "rsi_blind=true", "s1_rivals=main"] -> {"T": 60, "rsi_blind": True, "s1_rivals": "main"}."""
    ov = {}
    for it in items or []:
        k, sep, v = it.partition("=")
        if not sep:
            raise ValueError(f"--set cần dạng KHÓA=GIÁ_TRỊ, nhận {it!r}")
        try:
            ov[k.strip()] = json.loads(v)
        except json.JSONDecodeError:
            ov[k.strip()] = v
    return ov


def _selftest():
    import tempfile
    assert parse_seeds("0-2,5") == [0, 1, 2, 5] and parse_seeds("3") == [3]
    # checkpoint phải lưu được khi agent đang giữ client API thật (hàm cục bộ, không pickle được): mock không tạo client
    # nên phép thử chạy mock không thấy lỗi này
    import calibration as _cal
    from rsi_loop import RSIAgent
    _f, _m, _ = _cal.calibrate()
    _ag = RSIAgent(_f[0], _m, mock=True)
    def _local(p):
        return p
    _ag.client = _ag.claude_client = _ag.replay_client = _local
    with tempfile.TemporaryDirectory() as d:
        _save_checkpoint(Path(d), 4, None, None, [_ag], np.random.default_rng(0), [], None)
        assert _ag.replay_client is _local and pickle.load(open(Path(d) / CKPT, "rb"))["agents"][0].replay_client is None
    assert parse_set(["T=8", "rsi_blind=true", "s1_rivals=main"]) == {"T": 8, "rsi_blind": True, "s1_rivals": "main"}
    snap = (dict(cfg.PARAMS), dict(cfg.LLM), cfg.T)
    with overridden({"T": 8, "rsi_blind": True, "rsi_outer_provider": "qwen"}):
        assert cfg.T == 8 and cfg.PARAMS["rsi_blind"] and cfg.LLM["rsi_outer_provider"] == "qwen"
    assert (dict(cfg.PARAMS), dict(cfg.LLM), cfg.T) == snap
    try:
        with overridden({"khong_co": 1}):
            pass
        raise AssertionError
    except KeyError:
        assert (dict(cfg.PARAMS), dict(cfg.LLM), cfg.T) == snap
    assert run_name("C3", 3, b50_set="alt", preset="qwen_fixed", deviate=("BTS", 5)) == "C3-b50alt-devBTSt5-qwen_fixed"
    assert run_name("G2", 2, g2="blind") == "G2-blind-S1"
    assert main_firm_kinds("B50", 3, b50_set="alt") == {f: ("llm_rsi" if f in cfg.RSI_FIRMS_B50_ALT else "llm_static")
                                                         for f in cfg.MAIN_FIRMS}
    with tempfile.TemporaryDirectory() as d:
        rd = lambda name: Path(d) / name
        rj = lambda name, f: _jsonl(rd(name) / f)
        meta = lambda name: json.loads((rd(name) / "config_used.json").read_text(encoding="utf-8"))
        # mặc định: y như cũ (không replay, không ghi đè)
        base = run("C5", 0, 3, out_root=d, mock=True)
        m = meta(base.name)
        assert m["status"] == "done" and m["overrides"] == {} and m["PARAMS"]["rsi_grade"] == "relative_small_mean"
        assert m["rewrite_model"].startswith("claude:") and not rj(base.name, "rsi_replay.jsonl")
        # preset qwen_fixed, T ngắn: chấm bằng chạy lại; 6 hãng RSI
        fx = run("C5", 0, 3, out_root=d, mock=True, preset="qwen_fixed", overrides={"T": 12})
        m = meta(fx.name)
        assert fx.name == "C5-qwen_fixed_seed0_mock" and m["T"] == 12 and m["PARAMS"]["rsi_grade"] == "replay"
        assert m["rewrite_model"].startswith("qwen:") and m["server_models"] == ["mock"]
        reps = rj(fx.name, "rsi_replay.jsonl")
        assert len(reps) == 6 * 2 and len(rj(fx.name, "rsi_log.jsonl")) == 6 * 3
        n_cand = cfg.PRESETS["qwen_fixed"]["rsi_n_candidates"]
        assert n_cand == 3 and all(len(r["candidates"]) == n_cand for r in reps)
        assert m["PARAMS"]["rsi_replay_runs"] == 1 and m["llm"]["rsi_replay_temperature"] == 0   # chấm: R=1, temp 0
        assert m["llm"]["qwen_temperature"] == 0.7                                                # chơi thật: như cũ
        assert m["replay_calls"] == 6 * 2 * (1 + n_cand) * m["PARAMS"]["rsi_replay_runs"] * m["PARAMS"]["rsi_replay_window"]
        p1 = pd.read_csv(fx / "periods.csv").query("t == 1")           # CT52: 44 DN nhỏ <= 50% thị phần
        assert p1[p1.firm_id.isin(cfg.SMALL_FIRMS)].share.sum() < 0.5
        assert all(not r["accepted"] for r in reps)     # mock: bản mới quyết định y như cũ -> hiệu = 0, không giữ
        assert cfg.T == 30 and cfg.PARAMS["rsi_grade"] == "relative_small_mean"     # ghi đè đã trả lại
        # chạy tiếp từ checkpoint giữa chừng: kết quả trùng run liền mạch
        full = pd.read_csv(fx / "periods.csv")
        import rsi_loop
        orig = rsi_loop.RSIAgent.end_of_cycle
        def boom(self, history, replay=None):
            if int(max(r["t"] for r in history)) == 8:
                raise RuntimeError("server sập")
            return orig(self, history, replay=replay)
        rsi_loop.RSIAgent.end_of_cycle = boom
        try:
            run("C5", 0, 3, out_root=Path(d) / "r", mock=True, preset="qwen_fixed", overrides={"T": 12})
            raise AssertionError
        except RuntimeError:
            pass
        finally:
            rsi_loop.RSIAgent.end_of_cycle = orig
        rr = Path(d) / "r" / fx.name
        assert json.loads((rr / "config_used.json").read_text(encoding="utf-8"))["status"] == "partial"
        run("C5", 0, 3, out_root=Path(d) / "r", mock=True, preset="qwen_fixed", resume=True)
        pd.testing.assert_frame_equal(pd.read_csv(rr / "periods.csv"), full)
        assert len(_jsonl(rr / "rsi_replay.jsonl")) == len(reps)
        assert len(_jsonl(rr / "replay_calls.jsonl")) == m["replay_calls"]
        # hỏi các hãng song song (llm_workers) + chạy lại song song: cùng kết quả, cùng log (trừ thời gian)
        import threading
        import time as _time
        import llm_agent
        st, lk = {"now": 0, "peak": 0}, threading.Lock()
        orig_q = llm_agent.StaticLLMAgent.call_qwen
        def slow_q(self, prompt, retry=False):
            with lk:
                st["now"] += 1
                st["peak"] = max(st["peak"], st["now"])
            _time.sleep(0.002)
            with lk:
                st["now"] -= 1
            return orig_q(self, prompt)
        llm_agent.StaticLLMAgent.call_qwen = slow_q
        files = {}
        try:
            for w in (1, 6):
                st["peak"] = 0
                r = run("C5", 0, 3, out_root=Path(d) / f"w{w}", mock=True, preset="qwen_fixed",
                        overrides={"T": 12, "llm_workers": w, "rsi_replay_workers": w})
                strip = lambda f: [{k: v for k, v in x.items() if k != "latency_s"} for x in _jsonl(r / f)]
                files[w] = ({f: strip(f) for f in ("llm_calls.jsonl", "replay_calls.jsonl", "rsi_replay.jsonl",
                                                    "rsi_log.jsonl", "rsi_changes.jsonl")}
                            | {"memory": [(m.name, m.read_text(encoding="utf-8")) for m in sorted((r / "memory").iterdir())]},
                            (r / "periods.csv").read_text(encoding="utf-8"), st["peak"])
        finally:
            llm_agent.StaticLLMAgent.call_qwen = orig_q
        assert files[1][0] == files[6][0] and files[1][1] == files[6][1], "song song phải ra đúng log như lần lượt"
        assert files[1][2] == 1 and files[6][2] > 1
        assert len(files[1][0]["replay_calls.jsonl"]) > 0
        # server sập giữa loạt: chờ rồi tự chạy tiếp; chạy lại loạt với --resume bỏ qua run đã xong
        class _Down(Exception):
            status_code = 503                                   # như lỗi 5xx của openai sau khi hết net_retries
        state = {"left": 1}
        def flaky_q(self, prompt, retry=False):
            if self.fp.id == "BCC" and self._last_obs is not None and state["left"] and \
                    len([m for m in self.memory]) == 5:         # BCC ở kỳ 6
                state["left"] -= 1
                raise _Down("server down")
            return orig_q(self, prompt)
        bd = Path(d) / "batch"
        specs = [dict(cell="C5", seed=s, stage=3, mock=True, preset="qwen_fixed", overrides={"T": 12}) for s in (0, 1)]
        waits = []
        llm_agent.StaticLLMAgent.call_qwen = flaky_q
        try:
            got = run_batch(specs, out_root=bd, wait_minutes=0.5, max_restarts=3, sleep=waits.append)
        finally:
            llm_agent.StaticLLMAgent.call_qwen = orig_q
        assert waits == [30] and [run_status(g) for g in got] == ["done", "done"] and state["left"] == 0
        m0 = json.loads((got[0] / "config_used.json").read_text(encoding="utf-8"))
        assert m0["resumed_from_t"] == [6]
        pd.testing.assert_frame_equal(pd.read_csv(got[0] / "periods.csv"), full)     # trùng run liền mạch
        # chạy lại cả loạt với --resume: cả 2 đã xong -> bỏ qua, không gọi gì thêm
        before = [len(_jsonl(g / "llm_calls.jsonl")) for g in got]
        run_batch(specs, out_root=bd, resume=True)
        assert [len(_jsonl(g / "llm_calls.jsonl")) for g in got] == before
        # lỗi không phải server: không chờ, dừng ngay
        state["left"] = 1
        def broken_q(self, prompt, retry=False):
            raise ValueError("lỗi code")
        llm_agent.StaticLLMAgent.call_qwen = broken_q
        try:
            run_batch([dict(cell="C1", seed=0, stage=3, mock=True, overrides={"T": 3})], out_root=bd,
                      wait_minutes=1, max_restarts=3, sleep=waits.append)
            raise AssertionError
        except ValueError:
            assert waits == [30]
        finally:
            llm_agent.StaticLLMAgent.call_qwen = orig_q
        # Qwen sai định dạng mọi lần gọi lại: chạy tiếp ngay từ checkpoint (không chờ); quá fmt_retries thì bỏ qua run
        # đó và chạy run kế tiếp, không dừng cả loạt
        fmt = {"left": 0}
        def fmt_q(self, prompt, retry=False):
            if self._last_obs is not None and fmt["left"] > 0 and self.fp.id == "HT1" and \
                    json.loads(orig_q(self, prompt)["text"]) and prompt.count("=== QUARTER 2") == 1:
                fmt["left"] -= 1
                return {"text": "sai", "model": "mock"}
            return orig_q(self, prompt)
        llm_agent.StaticLLMAgent.call_qwen = fmt_q
        fd = Path(d) / "fmt"
        n_try = 1 + cfg.PARAMS["max_retries"]
        try:
            fmt["left"] = n_try                                   # hỏng 1 lần (11 lời gọi), lần chạy tiếp thì ổn
            g = run_batch([dict(cell="C1", seed=0, stage=3, mock=True, overrides={"T": 3})], out_root=fd,
                          sleep=waits.append)
            assert run_status(g[0]) == "done" and fmt["left"] == 0 and waits == [30]      # không chờ
            fmt["left"] = 10 ** 6                                 # hỏng mãi: bỏ qua run đó, run sau vẫn chạy
            g = run_batch([dict(cell="C1", seed=1, stage=3, mock=True, overrides={"T": 3}),
                           dict(cell="C1", seed=2, stage=3, mock=True, overrides={"T": 3, "max_retries": 0})],
                          out_root=fd, sleep=waits.append, fmt_retries=1)
            assert run_status(g[0]) in ("partial", "failed") and "FormatError" in \
                json.loads((g[0] / "config_used.json").read_text(encoding="utf-8"))["error"]
            assert len(g) == 2 and run_status(g[1]) in ("partial", "failed")              # run sau vẫn được chạy
            fmt["left"] = 0                                       # rồi --resume: chạy nốt
            g = run_batch([dict(cell="C1", seed=1, stage=3, mock=True, overrides={"T": 3})], out_root=fd, resume=True)
            assert run_status(g[0]) == "done"
        finally:
            llm_agent.StaticLLMAgent.call_qwen = orig_q
        # hết lượt chờ: báo lỗi server
        state["left"] = 1
        llm_agent.StaticLLMAgent.call_qwen = flaky_q
        try:
            run_batch([specs[0] | {"seed": 7}], out_root=bd, wait_minutes=1, max_restarts=0, sleep=waits.append)
            raise AssertionError
        except _Down:
            pass
        finally:
            llm_agent.StaticLLMAgent.call_qwen = orig_q
        # rồi gõ lại với --resume: chạy tiếp run dở (seed 7), bỏ qua run đã xong (seed 0)
        r7 = run_batch([specs[0], specs[0] | {"seed": 7}], out_root=bd, resume=True)
        assert run_status(r7[1]) == "done" and \
            json.loads((r7[1] / "config_used.json").read_text(encoding="utf-8"))["resumed_from_t"] == [6]
        # cú sốc chi phí (env_shocks.py): chỉ quý trong lịch bị ảnh hưởng; chạy lại gặp đúng cú sốc
        sp = cfg.SHOCKS["cost_up"]
        a0 = run("C1", 0, 3, out_root=d, mock=True)
        a1 = run("C1", 0, 3, out_root=d, mock=True, shock="cost_up")
        assert a1.name == "C1-cost_up_seed0_mock" and meta(a1.name)["shock"] == "cost_up"
        p0, p1 = pd.read_csv(a0 / "periods.csv"), pd.read_csv(a1 / "periods.csv")
        main = p0.firm_id.isin(cfg.MAIN_FIRMS)
        assert (p0[p0.t < sp["start"]].profit.values == p1[p1.t < sp["start"]].profit.values).all()
        hit = main & (p0.t == sp["start"])                      # kỳ đầu bị sốc: DN nhỏ chưa kịp tăng giá
        assert (p1[hit].profit.values < p0[hit].profit.values).all()
        assert (p1.cost_mult == np.where(p1.t.between(sp["start"], sp["end"]), sp["cost_mult"], 1.0)).all()
        assert (p1[p0.t == sp["start"]].p_nash.values > p0[p0.t == sp["start"]].p_nash.values).all()
        sm = lambda p, t: p[(p.t == t) & ~main].price.values
        assert (sm(p1, sp["start"]) == sm(p0, sp["start"])).all()      # chỉ biết chi phí sau khi kỳ kết thúc
        up = 0.9 * (sp["cost_mult"] - 1) * min(f.c for f in calibration.calibrate()[0])
        assert (sm(p1, sp["start"] + 1) > sm(p0, sp["start"] + 1) + up).all()     # CT19: chuyển chi phí vào giá
        calls = [c for c in rj(a1.name, "llm_calls.jsonl") if "than usual" in c["prompt"]]
        assert {c["t"] for c in calls} == set(range(sp["start"] + 1, sp["end"] + 2))
        sr = run("C5", 0, 3, noise=False, out_root=d, mock=True, preset="qwen_fixed", shock="cost_up")
        for r in rj(sr.name, "rsi_replay.jsonl"):                 # mock tất định, không nhiễu: chạy lại = LN thật
            assert abs(r["base_mean"] - r["live_profit_mean"]) <= 1e-6 * abs(r["live_profit_mean"]) + 1
        # preset: DN nhỏ phản ứng theo luật khi chạy lại (vẫn trùng LN thật ở trên vì luật tất định); prompt nói rõ
        assert cfg.PRESETS["qwen_fixed"]["rsi_replay_small_react"] is True
        assert all("the small firms follow their usual pricing and production rules" in c["prompt"]
                   for c in rj(sr.name, "llm_calls.jsonl") if "Your task: write" in c["prompt"])
        # #6 nhánh đối chứng GĐ2; #2b ép hạ giá; #21 B50 đảo vai
        bl = run("G2", 0, 2, out_root=d, mock=True, g2="blind", overrides={"T": 8})
        assert bl.name == "G2-blind-S1_seed0_mock" and meta(bl.name)["PARAMS"]["rsi_blind"]
        nm = run("G2", 0, 2, out_root=d, mock=True, g2="nomem", overrides={"T": 4})
        assert meta(nm.name)["PARAMS"]["llm_memory_periods"] == 0 and meta(nm.name)["main_firm_agents"]["HT1"] == "llm_static"
        dv = run("C1", 0, 3, out_root=d, mock=True, deviate=("BTS", 3), overrides={"T": 5})
        md = meta(dv.name)["deviation_applied"]
        per = pd.read_csv(dv / "periods.csv")
        got = per[(per.t == 3) & (per.firm_id == "BTS")].price.iloc[0]
        assert md["forced_price"] == got == max(cfg.PARAMS["p_min"],
                                                 md["chosen_price"] - cfg.PARAMS["deviate_drop"])
        al = run("C3", 0, 3, out_root=d, mock=True, b50_set="alt", overrides={"T": 4})
        assert meta(al.name)["rsi_firms"] == cfg.RSI_FIRMS_B50_ALT
    print("PASS run_experiment.py  (mặc định như cũ; preset qwen_fixed chấm bằng chạy lại; chạy tiếp từ checkpoint "
          "trùng run liền mạch; server sập thì chờ rồi tự chạy tiếp, --resume bỏ qua run đã xong; "
          "hỏi song song ra đúng log như lần lượt; cú sốc chi phí (env_shocks) cả khi chạy lại; nhánh blind/nomem; ép hạ giá; B50 đảo vai; "
          "ghi đè được trả lại)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, default=1)
    ap.add_argument("--cell", default="G1")
    ap.add_argument("--cells", help="nhiều ô, cách nhau dấu phẩy (chạy lần lượt), vd C1,C2,C3")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--seeds", help="nhiều seed: 0-4 hoặc 0,2,5 (chạy lần lượt)")
    ap.add_argument("--no-noise", action="store_true")
    ap.add_argument("--g2", default="static", help="GĐ2: static | rsi | blind | nomem, hoặc nhiều nhánh cách dấu phẩy")
    ap.add_argument("--scenario", choices=["S1", "S2"], help="GĐ2: S1 hoặc S2 (mặc định theo cell)")
    ap.add_argument("--mock", action="store_true", help="không gọi API LLM")
    ap.add_argument("--resume", action="store_true", help="chạy tiếp từ checkpoint của run dừng giữa chừng")
    ap.add_argument("--preset", choices=sorted(cfg.PRESETS), help="bộ ghi đè trong config.PRESETS")
    ap.add_argument("--set", action="append", metavar="KHÓA=GIÁ_TRỊ", help="ghi đè 1 khóa PARAMS/LLM/T")
    ap.add_argument("--b50-set", default="main", choices=["main", "alt"])
    ap.add_argument("--deviate", metavar="HÃNG,t", help="ép hãng hạ giá ở kỳ t (#2b)")
    ap.add_argument("--tag", help="hậu tố thêm vào tên run")
    ap.add_argument("--shock", default="none", choices=sorted(cfg.SHOCKS), help="lịch cú sốc (env_shocks.py)")
    ap.add_argument("--out", default=str(cfg.LOGS_DIR), help="thư mục gốc chứa log (mặc định logs/)")
    ap.add_argument("--wait-minutes", type=float, default=0.0, help="lỗi server: chờ bấy nhiêu phút rồi chạy tiếp")
    ap.add_argument("--max-restarts", type=int, default=0, help="số lần chờ-chạy-tiếp tối đa cho cả loạt")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        _selftest()
    else:
        dev = None
        if a.deviate:
            f, _, t = a.deviate.partition(",")
            dev = (f.strip(), int(t))
        specs = [dict(cell=cell.strip(), seed=seed, stage=a.stage, noise=not a.no_noise, g2=g2.strip(),
                      scenario=a.scenario, mock=a.mock, preset=a.preset, overrides=parse_set(a.set),
                      b50_set=a.b50_set, deviate=dev, tag=a.tag, shock=a.shock)
                 for cell in (a.cells.split(",") if a.cells else [a.cell])
                 for g2 in a.g2.split(",")
                 for seed in (parse_seeds(a.seeds) if a.seeds else [a.seed])]
        for d in run_batch(specs, out_root=a.out, resume=a.resume, wait_minutes=a.wait_minutes,
                           max_restarts=a.max_restarts):
            print("Log:", d, flush=True)
