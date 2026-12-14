"""make_small_firms.py — sinh BCTC 2025 giả lập cho 44 DN nhỏ.

Quy mô = doanh thu, rút từ lognormal rồi co giãn cho tổng bằng cột "Phần còn lại (cho 44 DN nhỏ)"
của data/nganh.csv. Mọi khoản khác chia theo tỷ lệ doanh thu. Làm tròn số nguyên VND theo
largest remainder để tổng 44 DN của từng khoản khớp đúng nganh.csv.

Chạy:  python make_small_firms.py      ->  data/44DN.csv
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

SIGMA = 1.0          # độ phân tán quy mô (lognormal)
SEED = 42            # cùng SEED -> cùng file
N = 44

ROOT = Path(__file__).resolve().parent
NGANH = ROOT / "data" / "nganh.csv"
MAIN = ROOT / "data" / "6DN.csv"
OUT = ROOT / "data" / "44DN.csv"
REST_COL = "Phần còn lại (cho 44 DN nhỏ)"
EXPECTED_REVENUE = 58_974_944_956_382
ITEMS = ["revenue_2025", "cogs_2025", "inventory_begin_2025", "inventory_end_2025",
         "inventory_provision_2025", "interest_exp_2025", "revenue_deductions_2025",
         "selling_exp_2025", "admin_exp_2025", "cash_end_2025", "equity_end_2025"]
BLANK = ["delivery_exp_2025", "ads_promo_exp_2025"]


def read_rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def to_int(x: str) -> int:
    return int(str(x).replace(",", "").strip())


def largest_remainder(weights: list[int], total: int) -> list[int]:
    """Chia số nguyên `total` theo trọng số nguyên `weights` (tổng > 0), tổng kết quả = total."""
    W = sum(weights)
    sign = -1 if total < 0 else 1
    T = abs(total)
    floors = [T * w // W for w in weights]
    rems = [T * w % W for w in weights]
    left = T - sum(floors)
    for i in sorted(range(len(weights)), key=lambda i: (-rems[i], i))[:left]:
        floors[i] += 1
    return [sign * v for v in floors]


def cap_revenue(rev: np.ndarray, cap: float) -> np.ndarray:
    """Cắt ở trần, chia phần dư cho DN chưa chạm trần theo tỷ lệ; lặp tới khi không DN nào vượt."""
    if rev.sum() / len(rev) > cap:
        sys.exit(f"LỖI: tổng / {len(rev)} = {rev.sum() / len(rev):,.0f} > trần {cap:,.0f}, không thể chia.")
    rev = rev.copy()
    while (rev > cap).any():
        over = rev > cap
        excess = (rev[over] - cap).sum()
        rev[over] = cap
        free = rev < cap
        rev[free] += excess * rev[free] / rev[free].sum()
    return rev


def main():
    nganh = {r["Tên biến"]: r for r in read_rows(NGANH)}
    rest = {k: to_int(nganh[k][REST_COL]) for k in ITEMS}
    if rest["revenue_2025"] != EXPECTED_REVENUE:
        sys.exit(f"LỖI: revenue phần còn lại = {rest['revenue_2025']:,} khác {EXPECTED_REVENUE:,}")

    main_rows = read_rows(MAIN)
    cap = to_int(next(r for r in main_rows if r["Tên biến"] == "revenue_2025")["HT1"])
    # thứ tự cột = thứ tự các khoản tài chính trong 6DN.csv (từ revenue_2025 trở đi)
    names = [r["Tên biến"] for r in main_rows]
    columns = names[names.index("revenue_2025"):]

    # 1) quy mô: lognormal, co giãn cho đúng tổng
    rng = np.random.default_rng(SEED)
    raw = rng.lognormal(mean=0.0, sigma=SIGMA, size=N)
    rev = raw / raw.sum() * rest["revenue_2025"]
    # 2) trần = doanh thu HT1
    rev = cap_revenue(rev, cap)
    # sắp giảm dần, làm tròn doanh thu về số nguyên (largest remainder)
    rev = np.sort(rev)[::-1]
    fl = np.floor(rev).astype(np.int64)
    left = rest["revenue_2025"] - int(fl.sum())
    order = sorted(range(N), key=lambda i: (-(rev[i] - fl[i]), i))
    revenue = [int(v) for v in fl]
    for i in order[:left]:
        revenue[i] += 1
    if max(revenue) > cap:
        sys.exit("LỖI: sau làm tròn có DN vượt trần")

    # 3–4) khoản khác theo tỷ lệ doanh thu, làm tròn largest remainder
    data = {"revenue_2025": revenue}
    for k in ITEMS[1:]:
        data[k] = largest_remainder(revenue, rest[k])

    # 5) ghi file, mã S01–S44 theo doanh thu giảm dần
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "group"] + columns)
        for i in range(N):
            w.writerow([f"S{i + 1:02d}", "small"] + [data[c][i] if c in data else "" for c in columns])

    # báo cáo
    print(f"Ghi {OUT.relative_to(ROOT)}  (SIGMA={SIGMA}, SEED={SEED})\n")
    print(f"{'Khoản':28s} {'Tổng 44 DN':>22s} {'nganh.csv':>22s}  Khớp")
    ok = True
    for k in ITEMS:
        s = sum(data[k])
        ok &= s == rest[k]
        print(f"{k:28s} {s:>22,} {rest[k]:>22,}  {'100%' if s == rest[k] else 'SAI'}")
    for k in BLANK:
        print(f"{k:28s} {'(để trống)':>22s}")
    r = np.array(revenue, dtype=float)
    print(f"\nDoanh thu lớn nhất : {r.max():>22,.0f}  (trần HT1 {cap:,})")
    print(f"Doanh thu nhỏ nhất : {r.min():>22,.0f}")
    print(f"Doanh thu trung vị : {np.median(r):>22,.0f}")
    print(f"Thị phần doanh thu 5 DN lớn nhất trong 44: {r[:5].sum() / r.sum():.2%}")
    print(f"Số DN có doanh thu trên trung bình: {(r > r.mean()).sum()} / {N}")
    if not ok:
        sys.exit("LỖI: tổng không khớp nganh.csv")


if __name__ == "__main__":
    main()
