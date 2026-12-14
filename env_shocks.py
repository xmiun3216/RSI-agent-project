"""env_shocks.py — lịch biến động thị trường.

KHUNG RỖNG. Người phụ trách: Quân. Yêu cầu đầy đủ: docs/HUONG_DAN_CODE.md, mục env_shocks.py.
Hàm dùng: CT4 (cầu, nhiễu), CT8 (chi phí).

Đầu vào : cfg.SHOCKS (tên lịch -> start, end, hệ số), cfg.T
Đầu ra  : data/shocks/{tên}.json; shock_at() trả dict truyền vào market.step(..., shock=...)
Quy định: market.py KHÔNG import file này. Chỉ run_experiment.py gọi.
"""
from __future__ import annotations

import config as cfg

KEYS = ("demand_mult", "cost_mult", "noise_mult")   # đúng 3 khóa market.step đọc


def make_schedule(name: str, T: int = cfg.T) -> list[dict]:
    """Trả list dài T, phần tử t-1 = {"t": t, "demand_mult", "cost_mult", "noise_mult"}.
    Ngoài [start, end] (end = None nghĩa là tới hết T) mọi hệ số = 1.0. "none" thì mọi kỳ = 1.0."""
    raise NotImplementedError("TODO(Quân)")


def shock_at(schedule: list[dict], t: int) -> dict:
    """Trả {"demand_mult", "cost_mult", "noise_mult"} của kỳ t (t bắt đầu từ 1)."""
    raise NotImplementedError("TODO(Quân)")


def save_all() -> None:
    """Ghi data/shocks/{tên}.json cho mọi tên trong cfg.SHOCKS (nội dung = make_schedule(tên))."""
    raise NotImplementedError("TODO(Quân)")


if __name__ == "__main__":
    try:
        save_all()
    except NotImplementedError:
        print("TODO env_shocks.py (khung rỗng, chưa viết)")
        raise SystemExit(0)
    for name, spec in cfg.SHOCKS.items():
        sch = make_schedule(name)
        assert len(sch) == cfg.T and [r["t"] for r in sch] == list(range(1, cfg.T + 1))
        assert set(shock_at(sch, 1)) == set(KEYS)
        assert (cfg.DATA_DIR / "shocks" / f"{name}.json").exists()
    assert all(r[k] == 1.0 for r in make_schedule("none") for k in KEYS)
    print("PASS env_shocks.py")
