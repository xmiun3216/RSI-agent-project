"""data_loader.py — đọc data.xlsx, tạo bảng 50 hãng theo quý (Tâm).

BẢN TỐI GIẢN cho GĐ1 (Mi viết để chạy thử). Tâm thay bằng bản thật nếu cần.
Hàm dùng: CT19 (chia đều phần còn lại cho 44 DN), CT21 (đổi năm sang quý).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import config as cfg

FIELDS = ["revenue", "capacity", "cogs", "inventory_begin", "inventory_end",
          "inventory_provision", "interest_exp", "ads_promo_exp",
          "revenue_deductions", "selling_exp", "admin_exp", "cash_end", "equity_end"]


def _to_num(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return np.nan
    if isinstance(x, (int, float)):
        return float(x)
    try:
        return float(str(x).replace(",", ""))
    except ValueError:
        return np.nan


def read_xlsx(path=cfg.DATA_XLSX) -> tuple[pd.DataFrame, pd.DataFrame]:
    main = pd.read_excel(path, sheet_name="6 DN", header=0)
    ind = pd.read_excel(path, sheet_name="Ngành", header=0)
    return main, ind


def _var_name(v: str) -> str | None:
    v = str(v).strip()
    if v.endswith("_2025"):
        v = v[:-5]
    v = {"revenure": "revenue"}.get(v, v)          # phòng tên gõ sai
    return v if v in FIELDS else None


def load_main_firms(main: pd.DataFrame) -> pd.DataFrame:
    rows = {}
    for _, r in main.iterrows():
        name = _var_name(r["Tên biến"])
        if name:
            rows[name] = {fid: _to_num(r[fid]) for fid in cfg.MAIN_FIRMS}
    return pd.DataFrame(rows).reindex(index=cfg.MAIN_FIRMS)


def load_industry(ind: pd.DataFrame) -> pd.Series:
    """Cột 'Phần còn lại (cho 44 DN nhỏ)'."""
    col = [c for c in ind.columns if str(c).startswith("Phần còn lại")][0]
    out = {}
    for _, r in ind.iterrows():
        name = _var_name(r["Tên biến"])
        if name:
            out[name] = _to_num(r[col])
    return pd.Series(out)


def split_small_firms(rest: pd.Series, n: int = cfg.N_SMALL) -> pd.DataFrame:
    """CT19: mỗi DN nhỏ nhận 1/n phần còn lại."""
    return pd.DataFrame({fid: rest / n for fid in cfg.SMALL_FIRMS}).T


def annual_to_period(df: pd.DataFrame, P: int = cfg.P) -> pd.DataFrame:
    """CT21: chia các khoản dòng (flow) cho P. Khoản tồn (stock) giữ nguyên."""
    flows = ["revenue", "capacity", "cogs", "interest_exp", "ads_promo_exp",
             "revenue_deductions", "selling_exp", "admin_exp"]
    out = df.copy()
    for f in flows:
        if f in out:
            out[f] = out[f] / P
    return out


def load_seasonality(P: int = cfg.P) -> np.ndarray:
    """CT4/CT21: chưa có dữ liệu GSO -> S_t = 1."""
    return np.ones(P)


def build_firm_table(path=cfg.DATA_XLSX) -> pd.DataFrame:
    main, ind = read_xlsx(path)
    m = load_main_firms(main)
    s = split_small_firms(load_industry(ind))
    df = pd.concat([m, s]).reindex(index=cfg.FIRM_IDS)
    # capacity trống -> doanh thu / giá giỏ × hệ số (như data.xlsx)
    cap = df["revenue"] / cfg.PARAMS["basket_price"] * cfg.PARAMS["capacity_factor"]
    df["capacity"] = df["capacity"].fillna(cap)
    df = annual_to_period(df)
    df.insert(0, "kind", ["rule"] * cfg.N_FIRMS)
    df.index.name = "id"
    return df


def save(df: pd.DataFrame) -> None:
    cfg.DATA_DIR.mkdir(exist_ok=True)
    df.to_csv(cfg.DATA_DIR / "firms_2025_quarter.csv")
    pd.DataFrame({"quarter": range(1, cfg.P + 1), "S_t": load_seasonality()}).to_csv(
        cfg.DATA_DIR / "seasonality.csv", index=False)


if __name__ == "__main__":
    df = build_firm_table()
    save(df)
    _, ind = read_xlsx()
    tot = ind.set_index("Tên biến").loc["revenue_2025"].iloc[2]   # cột cả ngành
    err = abs(df["revenue"].sum() * cfg.P - _to_num(tot)) / _to_num(tot)
    assert len(df) == 50 and list(df.index) == cfg.FIRM_IDS
    assert err < 1e-3, err
    print(f"PASS data_loader.py (sai lệch tổng doanh thu {err:.2e})")
