"""env_shocks.py — lịch biến động thị trường (Quân).

BẢN TỐI GIẢN cho GĐ1 (Mi viết để chạy thử). Hàm dùng: CT4 (cầu, nhiễu), CT8 (chi phí).
market.py không import file này; run_experiment.py truyền `shock` vào market.step().
"""
from __future__ import annotations

import json

import config as cfg


def make_schedule(name: str, T: int = cfg.T) -> list[dict]:
    spec = cfg.SHOCKS[name]
    out = []
    for t in range(1, T + 1):
        row = {"t": t, "demand_mult": 1.0, "cost_mult": 1.0, "noise_mult": 1.0}
        end = spec.get("end") or T
        if spec and spec["start"] <= t <= end:
            for k in ("demand_mult", "cost_mult", "noise_mult"):
                row[k] = spec.get(k, 1.0)
        out.append(row)
    return out


def shock_at(schedule: list[dict], t: int) -> dict:
    r = schedule[t - 1]
    return {k: r[k] for k in ("demand_mult", "cost_mult", "noise_mult")}


def save_all() -> None:
    d = cfg.DATA_DIR / "shocks"
    d.mkdir(parents=True, exist_ok=True)
    for name in cfg.SHOCKS:
        (d / f"{name}.json").write_text(json.dumps(make_schedule(name), indent=1))


if __name__ == "__main__":
    save_all()
    assert all(r["demand_mult"] == r["cost_mult"] == r["noise_mult"] == 1.0
               for r in make_schedule("none"))
    print("PASS env_shocks.py")
