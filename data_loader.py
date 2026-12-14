"""data_loader.py — đọc BCTC 2025, tạo bảng 50 hãng theo quý (Tâm).

BẢN TỐI GIẢN cho GĐ1 (Mi viết để chạy thử). Tâm thay bằng bản thật nếu cần.
Hàm dùng: CT21 (đổi năm sang quý).

Nguồn: data/6DN.csv (6 DN chính) và data/44DN.csv (44 DN nhỏ, do make_small_firms.py sinh).
Công suất K luôn tính lại = doanh thu / giá giỏ × capacity_factor cho cả 50 hãng; cột capacity_2025
có sẵn trong 6DN.csv / data.xlsx (theo hệ số cũ 1,2) không được dùng.
data/raw/data.xlsx chỉ dùng để đối chiếu (check_gd1.py).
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
    if isinstance(x, (int, float, np.integer, np.floating)):
        return float(x)
    try:
        return float(str(x).replace(",", ""))
    except ValueError:
        return np.nan


def read_xlsx(path=cfg.DATA_XLSX) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chỉ để đối chiếu với CSV."""
    main = pd.read_excel(path, sheet_name="6 DN", header=0)
    ind = pd.read_excel(path, sheet_name="Ngành", header=0)
    return main, ind


def _var_name(v: str) -> str | None:
    v = str(v).strip()
    if v.endswith("_2025"):
        v = v[:-5]
    v = {"revenure": "revenue"}.get(v, v)          # phòng tên gõ sai
    return v if v in FIELDS else None


def load_main_firms(path=cfg.MAIN_CSV) -> pd.DataFrame:
    """6DN.csv: mỗi khoản 1 dòng, mỗi DN 1 cột."""
    main = pd.read_csv(path, dtype=str)
    rows = {}
    for _, r in main.iterrows():
        name = _var_name(r["Tên biến"])
        if name:
            rows[name] = {fid: _to_num(r[fid]) for fid in cfg.MAIN_FIRMS}
    return pd.DataFrame(rows).reindex(index=cfg.MAIN_FIRMS)


def load_small_firms(path=cfg.SMALL_CSV) -> pd.DataFrame:
    """44DN.csv: mỗi DN 1 dòng (id S01–S44)."""
    if not path.exists():
        raise FileNotFoundError(f"Chưa có {path.name}: chạy python make_small_firms.py trước")
    sm = pd.read_csv(path, dtype=str).set_index("id")
    out = pd.DataFrame({_var_name(c): sm[c].map(_to_num) for c in sm.columns if _var_name(c)})
    assert list(out.index) == cfg.SMALL_FIRMS, "44DN.csv phải có đúng mã S01–S44 theo thứ tự"
    return out


def load_industry(path=cfg.INDUSTRY_CSV) -> pd.DataFrame:
    """nganh.csv: các cột cả ngành / 6 DN chính / phần còn lại, theo tên khoản (bỏ đuôi _2025)."""
    ind = pd.read_csv(path, dtype=str)
    ind = ind[ind["Tên biến"].map(lambda v: _var_name(v) is not None)]
    cols = {"all": ind.columns[3], "main": ind.columns[4], "rest": ind.columns[5]}
    return pd.DataFrame({k: ind[c].map(_to_num).values for k, c in cols.items()},
                        index=ind["Tên biến"].map(_var_name).values)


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
    """CT4/CT21: không có dữ liệu GSO -> S_t = 1 (nhóm đã chốt)."""
    return np.ones(P)


def build_firm_table() -> pd.DataFrame:
    df = pd.concat([load_main_firms(), load_small_firms()]).reindex(index=cfg.FIRM_IDS)
    # K = doanh thu / giá giỏ × hệ số, cho cả 50 hãng (bỏ cột capacity có sẵn)
    df["capacity"] = df["revenue"] / cfg.PARAMS["basket_price"] * cfg.PARAMS["capacity_factor"]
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
    ind = load_industry()
    for f in ["revenue", "cogs", "selling_exp", "admin_exp", "interest_exp", "equity_end"]:
        flow = f != "equity_end"
        err = abs(df[f].sum() * (cfg.P if flow else 1) - ind.loc[f, "all"]) / ind.loc[f, "all"]
        assert err < 1e-9, (f, err)
    assert len(df) == 50 and list(df.index) == cfg.FIRM_IDS
    assert np.allclose(df["capacity"] / (df["revenue"] / cfg.PARAMS["basket_price"]),
                       cfg.PARAMS["capacity_factor"])
    print("PASS data_loader.py (tổng 50 hãng = cả ngành; K = DT/100 × "
          f"{cfg.PARAMS['capacity_factor']})")
