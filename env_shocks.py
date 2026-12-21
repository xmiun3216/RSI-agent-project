"""env_shocks.py — lịch cú sốc bên ngoài (Quân). CT4 (cầu, nhiễu), CT8 (chi phí).

Lịch lấy từ cfg.SHOCKS. Mỗi lịch dài cfg.T, mỗi kỳ một dict {t, demand_mult, cost_mult, noise_mult};
hệ số = 1 nghĩa là bình thường. run_experiment.py đưa shock_at(schedule, t) vào market.step(..., shock=...).

Hiện có:
- none:    không sốc.
- cost_up: chi phí đầu vào tăng (cfg.SHOCKS["cost_up"]) trong 8 quý 17-24, cho cả 50 hãng, rồi trở lại bình thường.

Agent không được báo trước về cú sốc. File này không dùng số ngẫu nhiên nên không làm lệch rng của run:
hai run cùng seed, có và không có sốc, gặp cùng nhiễu cầu.

Chạy: python env_shocks.py   (tự kiểm tra, ghi data/shocks/*.json)
"""
from __future__ import annotations

import json
from pathlib import Path

import config as cfg

MULTS = ("demand_mult", "cost_mult", "noise_mult")      # đúng 3 khóa market.step đọc
SHOCK_DIR = cfg.DATA_DIR / "shocks"


def make_schedule(name: str = "none") -> list[dict]:
    """Lịch sốc dài cfg.T; phần tử thứ t − 1 là kỳ t."""
    if name not in cfg.SHOCKS:
        raise ValueError(f"không có lịch sốc {name!r}; có: {sorted(cfg.SHOCKS)}")
    spec = dict(cfg.SHOCKS[name] or {})
    start, end = spec.pop("start", None), spec.pop("end", None)
    if set(spec) - set(MULTS):
        raise ValueError(f"lịch {name}: khóa lạ {sorted(set(spec) - set(MULTS))}")
    if any(not v > 0 for v in spec.values()):
        raise ValueError(f"lịch {name}: hệ số phải > 0")
    if spec and (start is None or end is None or not 1 <= start <= end <= cfg.T):
        raise ValueError(f"lịch {name}: cần 1 <= start <= end <= T = {cfg.T}")
    return [{"t": t, **{k: float(spec.get(k, 1.0)) if spec and start <= t <= end else 1.0 for k in MULTS}}
            for t in range(1, cfg.T + 1)]


def shock_at(schedule: list[dict], t: int) -> dict:
    """3 hệ số của kỳ t (t từ 1), đúng dạng market.step nhận."""
    if not 1 <= t <= len(schedule):
        raise IndexError(f"kỳ {t} ngoài lịch 1..{len(schedule)}")
    return {k: schedule[t - 1][k] for k in MULTS}


def save_all(out_dir: Path = SHOCK_DIR) -> list[Path]:
    """Ghi mọi lịch trong cfg.SHOCKS ra {out_dir}/{tên}.json."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in cfg.SHOCKS:
        p = out_dir / f"{name}.json"
        p.write_text(json.dumps(make_schedule(name), indent=1), encoding="utf-8")
        paths.append(p)
    return paths


def _selftest():
    import tempfile

    import numpy as np

    import calibration
    import market

    one = {k: 1.0 for k in MULTS}
    none, up = make_schedule("none"), make_schedule("cost_up")
    assert len(none) == len(up) == cfg.T and [r["t"] for r in up] == list(range(1, cfg.T + 1))
    assert all(shock_at(none, t) == one for t in range(1, cfg.T + 1))
    sp = cfg.SHOCKS["cost_up"]
    on = [t for t in range(1, cfg.T + 1) if shock_at(up, t) != one]
    assert on == list(range(sp["start"], sp["end"] + 1)) and len(on) == 8
    assert all(shock_at(up, t) == {**one, "cost_mult": sp["cost_mult"]} for t in on)
    for bad in (lambda: make_schedule("khong_co"), lambda: shock_at(up, 0), lambda: shock_at(up, cfg.T + 1)):
        try:
            bad()
        except (ValueError, IndexError):
            continue
        raise AssertionError("phải báo lỗi")
    with tempfile.TemporaryDirectory() as d:
        for p in save_all(Path(d)):
            assert json.loads(p.read_text(encoding="utf-8")) == make_schedule(p.stem)

    # nối với market.step: cùng quyết định, cùng seed, chỉ chi phí khác
    firms, mkt, _ = calibration.calibrate()
    env, st = market.Env.from_params(firms, mkt), market.init_state(firms)
    acts = [cfg.Action(f.id, cfg.PARAMS["basket_price"], f.q2025, f.m0) for f in firms]
    go = lambda sched, t: market.step(env, st, acts, t, np.random.default_rng(0), shock=shock_at(sched, t))[1]
    a, b = go(none, sp["start"]), go(up, sp["start"])
    assert np.array_equal(a["D"], b["D"]) and np.array_equal(a["B"], b["B"])
    extra = (sp["cost_mult"] - 1) * env.c * (np.minimum(a["quantity"], env.K) + mkt.h_ratio * a["I"])
    assert np.allclose(b["C"] - a["C"], extra) and (extra > 0).all()
    assert np.array_equal(go(none, sp["start"] - 1)["profit"], go(up, sp["start"] - 1)["profit"])
    save_all()
    print(f"PASS env_shocks.py  (cost_up: chi phí x{sp['cost_mult']:g}, quý {sp['start']}-{sp['end']}; "
          f"cầu và nhiễu không đổi)")


if __name__ == "__main__":
    _selftest()
