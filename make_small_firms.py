"""make_small_firms.py — sinh BCTC 2025 giả lập cho 44 DN nhỏ (CT19).

Quy mô = doanh thu, rút từ lognormal rồi co giãn cho tổng bằng cột "Phần còn lại (cho 44 DN nhỏ)"
của data/nganh.csv. Mọi khoản khác chia theo tỷ lệ doanh thu. Làm tròn số nguyên VND theo
largest remainder để tổng 44 DN của từng khoản khớp đúng nganh.csv.

SIGMA và trần R_max không chọn tay mà tính từ 6 DN chính (data/6DN.csv):
- SIGMA = độ lệch chuẩn mẫu (ddof=1) của ln(revenue_2025) 6 DN chính.
- R_max = revenue_2025 nhỏ nhất của 6 DN chính; nếu tổng phần còn lại / 44 >= mức đó (không khả thi)
  thì dùng trung vị revenue_2025 của 6 DN chính; vẫn không khả thi thì dừng và báo lỗi.

Chạy:  python make_small_firms.py   ->  data/44DN.csv, data/44DN_meta.json, rồi tự kiểm tra (PASS / lỗi).
"""
from __future__ import annotations

import csv
import io
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

SEED = 42            # cùng SEED -> cùng 44DN.csv
N = 44

ROOT = Path(__file__).resolve().parent
NGANH = ROOT / "data" / "nganh.csv"
MAIN = ROOT / "data" / "6DN.csv"
OUT = ROOT / "data" / "44DN.csv"
META = ROOT / "data" / "44DN_meta.json"
REST_COL = "Phần còn lại (cho 44 DN nhỏ)"
MAIN_IDS = ["HT1", "BCC", "BTS", "QNC", "HOM", "SCJ"]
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


def compute_sigma(main_revenues: list[int]) -> float:
    """SIGMA = độ lệch chuẩn mẫu (ddof=1) của ln(revenue_2025) 6 DN chính."""
    return float(np.std(np.log(np.array(main_revenues, dtype=float)), ddof=1))


def choose_cap(main_revenues: list[int], rest_total: int, n: int = N) -> tuple[int, str, dict]:
    """Trần R_max: min của 6 DN chính; không khả thi (tổng/n >= trần) thì trung vị; vẫn không thì dừng."""
    r_min = int(min(main_revenues))
    r_med = float(np.median(main_revenues))
    avg = rest_total / n
    cand = {"min_main": r_min, "median_main": r_med, "rest_per_firm": avg}
    if avg < r_min:
        return r_min, "min_main", cand
    if avg < r_med:
        # trung vị 6 số = trung bình 2 số giữa; làm tròn xuống để trần là số nguyên VND
        return int(np.floor(r_med)), "median_main", cand
    sys.exit(f"LỖI: không trần nào khả thi. Tổng phần còn lại / {n} = {avg:,.0f} VND; "
             f"min 6 DN chính = {r_min:,} VND; trung vị 6 DN chính = {r_med:,.0f} VND.")


def cap_revenue(rev: np.ndarray, cap: float) -> np.ndarray:
    """Cắt ở trần, chia phần dư cho DN chưa chạm trần theo tỷ lệ; lặp tới khi không DN nào vượt."""
    rev = rev.copy()
    while (rev > cap).any():
        over = rev > cap
        excess = (rev[over] - cap).sum()
        rev[over] = cap
        free = rev < cap
        rev[free] += excess * rev[free] / rev[free].sum()
    return rev


def load_inputs() -> dict:
    nganh = {r["Tên biến"]: r for r in read_rows(NGANH)}
    rest = {k: to_int(nganh[k][REST_COL]) for k in ITEMS}
    if rest["revenue_2025"] != EXPECTED_REVENUE:
        sys.exit(f"LỖI: revenue phần còn lại = {rest['revenue_2025']:,} khác {EXPECTED_REVENUE:,}")
    main_rows = read_rows(MAIN)
    rev_row = next(r for r in main_rows if r["Tên biến"] == "revenue_2025")
    main_rev = [to_int(rev_row[f]) for f in MAIN_IDS]
    names = [r["Tên biến"] for r in main_rows]
    columns = names[names.index("revenue_2025"):]     # thứ tự cột = thứ tự khoản trong 6DN.csv
    return {"rest": rest, "main_rev": main_rev, "columns": columns}


def generate(inp: dict, sigma: float, r_max: int, seed: int = SEED) -> tuple[bytes, dict]:
    """Sinh 44 DN. Trả (nội dung 44DN.csv dạng bytes, data theo khoản). Không ghi file."""
    rest = inp["rest"]
    rng = np.random.default_rng(seed)
    raw = rng.lognormal(mean=0.0, sigma=sigma, size=N)
    rev = raw / raw.sum() * rest["revenue_2025"]
    rev = cap_revenue(rev, r_max)
    rev = np.sort(rev)[::-1]
    fl = np.floor(rev).astype(np.int64)
    left = rest["revenue_2025"] - int(fl.sum())
    order = sorted(range(N), key=lambda i: (-(rev[i] - fl[i]), i))
    revenue = [int(v) for v in fl]
    for i in order[:left]:
        revenue[i] += 1

    data = {"revenue_2025": revenue}
    for k in ITEMS[1:]:
        data[k] = largest_remainder(revenue, rest[k])

    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["id", "group"] + inp["columns"])
    for i in range(N):
        w.writerow([f"S{i + 1:02d}", "small"] + [data[c][i] if c in data else "" for c in inp["columns"]])
    return buf.getvalue().encode("utf-8"), data


def report(data: dict, rest: dict, r_max: int) -> None:
    print(f"\n{'Khoản':28s} {'Tổng 44 DN':>22s} {'nganh.csv':>22s}  Khớp")
    for k in ITEMS:
        s = sum(data[k])
        print(f"{k:28s} {s:>22,} {rest[k]:>22,}  {'100%' if s == rest[k] else 'SAI'}")
    for k in BLANK:
        print(f"{k:28s} {'(để trống)':>22s}")
    r = np.array(data["revenue_2025"], dtype=float)
    print(f"\nDoanh thu 44 DN (VND/năm): nhỏ nhất {r.min():,.0f} | trung vị {np.median(r):,.0f} | "
          f"lớn nhất {r.max():,.0f}")
    print(f"Số DN chạm trần R_max: {int((r >= r_max).sum())}")
    print(f"Thị phần doanh thu 5 DN lớn nhất trong 44: {r[:5].sum() / r.sum():.2%}")
    print(f"Số DN có doanh thu trên trung bình: {(r > r.mean()).sum()} / {N}")


def main() -> None:
    inp = load_inputs()
    rest = inp["rest"]
    sigma = compute_sigma(inp["main_rev"])
    r_max, cap_rule, cand = choose_cap(inp["main_rev"], rest["revenue_2025"])

    print(f"SIGMA    = {sigma:.6f}  (độ lệch chuẩn mẫu ln revenue_2025 của 6 DN chính)")
    print(f"R_max    = {r_max:,} VND/năm")
    if cap_rule == "min_main":
        print("Phương án trần: min_main (doanh thu nhỏ nhất 6 DN chính)")
    else:
        print(f"Phương án trần: median_main (trung vị 6 DN chính). Không dùng min_main vì tổng/44 = "
              f"{cand['rest_per_firm']:,.0f} >= min 6 DN chính = {cand['min_main']:,}")
    print(f"SEED     = {SEED}")

    csv1, data = generate(inp, sigma, r_max)
    csv2, _ = generate(inp, sigma, r_max)
    OUT.write_bytes(csv1)
    META.write_text(json.dumps({
        "sigma": sigma, "r_max": r_max, "cap_rule": cap_rule, "seed": SEED,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "sigma_source": "std(ln revenue_2025 of 6 main firms, ddof=1)",
        "cap_candidates": cand, "n_firms": N,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nGhi {OUT.relative_to(ROOT)}, {META.relative_to(ROOT)}")
    report(data, rest, r_max)

    # tự kiểm tra
    errors = []
    bad = [k for k in ITEMS if sum(data[k]) != rest[k]]
    if bad:
        errors.append(f"tổng không khớp nganh.csv ở: {bad}")
    over = [f"S{i + 1:02d}" for i, v in enumerate(data["revenue_2025"]) if v > r_max]
    if over:
        errors.append(f"DN vượt R_max: {over}")
    if csv1 != csv2:
        errors.append("2 lần sinh cùng seed ra nội dung khác nhau")
    if OUT.read_bytes() != csv1:
        errors.append("44DN.csv ghi ra khác nội dung đã sinh")
    if errors:
        sys.exit("LỖI make_small_firms.py: " + "; ".join(errors))
    print("\nPASS make_small_firms.py (tổng 11 khoản khớp 100%, không DN nào vượt R_max, "
          "cùng seed ra file giống hệt)")


if __name__ == "__main__":
    main()
