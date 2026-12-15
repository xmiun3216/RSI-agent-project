"""Đọc và làm sạch data.xlsx (sheet "6 DN", "Ngành")
-> data/firms_2025_quarter.csv, data/seasonality.csv

Chạy: python load_data.py [đường_dẫn_data.xlsx]   (mặc định: data/data.xlsx)
"""
import sys
from pathlib import Path
import pandas as pd

P = 4          # số quý trong năm
N_SMALL = 44
MAIN = ["HT1", "BCC", "BTS", "QNC", "HOM", "SCJ"]
FIRM_IDS = MAIN + [f"F{i:02d}" for i in range(1, N_SMALL + 1)]
# tên cột output -> tên biến trong data.xlsx
FLOW = {"revenue": "revenue_2025", "capacity": "capacity_2025", "cogs": "cogs_2025",
        "interest": "interest_exp_2025", "selling": "selling_exp_2025",
        "admin": "admin_exp_2025", "ads_promo": "ads_promo_exp_2025",
        "revenue_deductions": "revenue_deductions_2025"}              # chia P
STOCK = {"inventory_begin": "inventory_begin_2025", "inventory_end": "inventory_end_2025",
         "inventory_provision": "inventory_provision_2025",
         "cash_end": "cash_end_2025", "equity": "equity_end_2025"}    # không chia
COLS = ["id", "kind", "revenue", "capacity", "cogs", "inventory_begin", "inventory_end",
        "interest", "selling", "admin", "ads_promo", "equity",
        "inventory_provision", "revenue_deductions", "cash_end"]

def to_period(annual, p=P):
    """Công thức 21: M_kỳ = M / P, K_i,kỳ = K_i / P. Ô trống (NaN) giữ nguyên."""
    return annual / p

def season_factors(raw=None, p=P):
    """Công thức 21: hệ số mùa vụ S_t, chuẩn hóa để (1/P)·ΣS_t = 1.
    raw: P giá trị mùa vụ thô; None (chưa có dữ liệu) -> S_t = 1."""
    s = pd.Series(1.0 if raw is None else raw, index=range(1, p + 1), dtype=float)
    assert len(s) == p and s.notna().all() and (s >= 0).all() and s.sum() > 0
    return s / s.mean()

def read_sheet(path, sheet):
    raw = pd.read_excel(path, sheet_name=sheet, header=None)
    head = raw.index[raw.eq("Tên biến").any(axis=1)][0]
    df = raw.iloc[head + 1:].set_axis(raw.iloc[head].tolist(), axis=1)
    df = df.loc[:, df.columns.notna()]
    return df.dropna(subset=["Tên biến"]).set_index("Tên biến")

def build(path):
    six, ind = read_sheet(path, "6 DN"), read_sheet(path, "Ngành")
    total_col = next(c for c in ind.columns if str(c).startswith("Ngành VLXD"))
    rest_col = next(c for c in ind.columns if str(c).startswith("Phần còn lại"))
    num = lambda x: pd.to_numeric(x, errors="coerce")   # ô trống -> NaN, giữ nguyên
    rows = []
    for fid in FIRM_IDS:
        main = fid in MAIN
        row = {"id": fid, "kind": "llm" if main else "rule"}
        for out, var in {**FLOW, **STOCK}.items():
            v = num(six.at[var, fid]) if main else num(ind.at[var, rest_col]) / N_SMALL
            row[out] = to_period(v) if out in FLOW else v
        rows.append(row)
    firms = pd.DataFrame(rows)[COLS]
    check(firms, num(ind[total_col]))
    return firms

def check(firms, total):
    assert firms["id"].tolist() == FIRM_IDS
    for out, var in {**FLOW, **STOCK}.items():
        if pd.isna(total.get(var)):
            continue
        s = firms[out].sum() * (P if out in FLOW else 1)
        err = abs(s / total[var] - 1)
        print(f"{out:20s} lệch {err:.6%}")
        assert err < 0.001, out

if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "data/data.xlsx"
    out = Path("data"); out.mkdir(exist_ok=True)
    build(src).to_csv(out / "firms_2025_quarter.csv", index=False)
    season_factors().rename_axis("quarter").rename("S_t").to_csv(out / "seasonality.csv")
