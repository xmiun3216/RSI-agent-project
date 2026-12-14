"""data_loader.py — đọc BCTC 2025, tạo bảng 50 hãng theo quý.

KHUNG RỖNG. Người phụ trách: Tâm. Yêu cầu đầy đủ: docs/HUONG_DAN_CODE.md, mục data_loader.py.
Hàm dùng: CT21 (đổi năm sang quý), CT5 (K = doanh thu/100 × capacity_factor).

Đầu vào : data/6DN.csv (cfg.MAIN_CSV), data/44DN.csv (cfg.SMALL_CSV), data/nganh.csv (cfg.INDUSTRY_CSV)
Đầu ra  : data/firms_2025_quarter.csv, data/seasonality.csv
Tiêu chí: xem khối __main__ (chạy python data_loader.py phải in PASS).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import config as cfg

# Cột của bảng 50 hãng, đúng thứ tự này (trừ cột index "id"). Đơn vị: VND (hoặc giỏ với capacity).
# Khoản dòng (flow) đã chia P; khoản tồn (stock) giữ nguyên số cuối năm 2025.
COLUMNS = ["kind", "revenue", "capacity", "cogs", "inventory_begin", "inventory_end",
           "inventory_provision", "interest_exp", "ads_promo_exp", "revenue_deductions",
           "selling_exp", "admin_exp", "cash_end", "equity_end"]
FLOWS = ["revenue", "capacity", "cogs", "interest_exp", "ads_promo_exp",
         "revenue_deductions", "selling_exp", "admin_exp"]


def load_main_firms(path=cfg.MAIN_CSV) -> pd.DataFrame:
    """Đọc 6DN.csv (mỗi khoản 1 dòng, mỗi DN 1 cột).

    Trả DataFrame: index = cfg.MAIN_FIRMS (đúng thứ tự), cột = tên khoản bỏ đuôi "_2025"
    (revenue, cogs, ...), giá trị số năm 2025 (VND, float). Ô trống -> NaN.
    """
    raise NotImplementedError("TODO(Tâm)")


def load_small_firms(path=cfg.SMALL_CSV) -> pd.DataFrame:
    """Đọc 44DN.csv (mỗi DN 1 dòng, cột id, group, revenue_2025, ...).

    Trả DataFrame cùng dạng load_main_firms: index = cfg.SMALL_FIRMS (S01–S44), cột bỏ đuôi "_2025".
    Chưa có file thì báo lỗi rõ: "chạy python make_small_firms.py trước".
    """
    raise NotImplementedError("TODO(Tâm)")


def load_industry(path=cfg.INDUSTRY_CSV) -> pd.DataFrame:
    """Đọc nganh.csv. Trả DataFrame index = tên khoản bỏ đuôi "_2025",
    cột "all" (cả ngành), "main" (tổng 6 DN chính), "rest" (phần còn lại cho 44 DN), số năm, VND."""
    raise NotImplementedError("TODO(Tâm)")


def annual_to_period(df: pd.DataFrame, P: int = cfg.P) -> pd.DataFrame:
    """CT21: chia các cột trong FLOWS cho P; cột khác giữ nguyên. Không sửa df gốc."""
    raise NotImplementedError("TODO(Tâm)")


def load_seasonality(P: int = cfg.P) -> np.ndarray:
    """CT4/CT21: mảng S_t dài P, trung bình = 1. Nhóm đã chốt: chưa có dữ liệu GSO -> toàn 1."""
    raise NotImplementedError("TODO(Tâm)")


def build_firm_table() -> pd.DataFrame:
    """Bảng 50 hãng theo quý.

    - index tên "id" = cfg.FIRM_IDS (6 DN chính trước, rồi S01–S44); cột = COLUMNS.
    - capacity = revenue / cfg.PARAMS["basket_price"] × cfg.PARAMS["capacity_factor"] cho CẢ 50 hãng,
      bỏ cột capacity_2025 có sẵn trong CSV (đang theo hệ số cũ 1,2). Tính trên số năm rồi mới chia P.
    - kind = "rule" cho mọi hãng (run_experiment.py tự gán loại agent, không đọc cột này).
    - Gọi annual_to_period đúng 1 lần.
    """
    raise NotImplementedError("TODO(Tâm)")


def save(df: pd.DataFrame) -> None:
    """Ghi data/firms_2025_quarter.csv (index id + COLUMNS) và
    data/seasonality.csv (cột quarter = 1..P, S_t)."""
    raise NotImplementedError("TODO(Tâm)")


if __name__ == "__main__":
    try:
        df = build_firm_table()
    except NotImplementedError:
        print("TODO data_loader.py (khung rỗng, chưa viết)")
        raise SystemExit(0)
    save(df)
    ind = load_industry()
    assert list(df.index) == cfg.FIRM_IDS and df.index.name == "id"
    assert list(df.columns) == COLUMNS
    for f in ["revenue", "cogs", "selling_exp", "admin_exp", "interest_exp", "equity_end"]:
        k = cfg.P if f in FLOWS else 1
        assert abs(df[f].sum() * k - ind.loc[f, "all"]) <= 1e-9 * abs(ind.loc[f, "all"]), f
    ratio = df["capacity"] / (df["revenue"] / cfg.PARAMS["basket_price"])
    assert np.allclose(ratio, cfg.PARAMS["capacity_factor"])
    S = load_seasonality()
    assert len(S) == cfg.P and abs(S.mean() - 1) < 1e-12
    assert (cfg.DATA_DIR / "firms_2025_quarter.csv").exists() and (cfg.DATA_DIR / "seasonality.csv").exists()
    print("PASS data_loader.py")
