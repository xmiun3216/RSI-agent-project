"""data_loader.py — đọc BCTC 2025, kiểm tra dữ liệu và tạo bảng 50 hãng theo quý (Tâm).

Công thức dùng: CT21 (đổi số liệu năm sang kỳ/quý), CT5 (K = doanh thu/100 × hệ số).

Nguồn đường chạy chính:
  data/6DN.csv   6 DN chính: mỗi khoản 1 dòng, mỗi DN 1 cột
  data/44DN.csv  44 DN nhỏ (make_small_firms.py sinh): mỗi DN 1 dòng, mã S01–S44
  data/nganh.csv cả ngành / 6 DN chính / phần còn lại (dùng để đối chiếu tổng)
data/raw/data.xlsx chỉ để đối chiếu (check_gd1.py), không đọc trong đường chạy chính.

Mọi lỗi dữ liệu được báo bằng DataError, gom hết các lỗi tìm được vào một thông báo.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

import config as cfg


class DataError(ValueError):
    """Dữ liệu đầu vào sai hoặc không khớp: thiếu khoản, số âm vô lý, tổng không khớp..."""


# Thứ tự cột của bảng đầu ra (hợp đồng với calibration.py và các file khác).
FIELDS: list[str] = ["revenue", "capacity", "cogs", "inventory_begin", "inventory_end",
                     "inventory_provision", "interest_exp", "ads_promo_exp",
                     "revenue_deductions", "selling_exp", "admin_exp", "cash_end", "equity_end"]

# CT21: khoản dòng (flow) chia cho P; khoản tồn (stock) giữ nguyên.
FLOW_FIELDS: list[str] = ["revenue", "capacity", "cogs", "interest_exp", "ads_promo_exp",
                          "revenue_deductions", "selling_exp", "admin_exp"]
# inventory_provision = dòng mã 149 (dự phòng giảm giá hàng tồn kho) trên bảng cân đối: số dư, không chia P.
# BCTC ghi ≤ 0 (khoản giảm trừ); 0 nghĩa là DN không có dòng này. Mô hình không dùng khoản này (I0 = 0).
STOCK_FIELDS: list[str] = ["inventory_begin", "inventory_end", "inventory_provision",
                          "cash_end", "equity_end"]

# Không được âm. Ngoại lệ được phép âm:
#   equity_end          (CT10: vốn chủ âm là điều kiện rời thị trường);
#   inventory_provision (dòng mã 149 trên bảng cân đối, ghi âm theo quy ước; giữ nguyên dấu gốc).
NONNEG_FIELDS: list[str] = [f for f in FIELDS if f not in ("equity_end", "inventory_provision")]
POSITIVE_FIELDS: list[str] = ["revenue", "cogs"]     # nằm ở mẫu số của c_i (CT8) và q_2025
# Khoản BCTC có trong file nhưng mô hình không dùng (vd. delivery_exp): bỏ qua, không báo lỗi.

_BLANK = {"", "-", "–", "—", "nan", "n/a", "na", "none", "null"}


# ------------------------------------------------------------------ đọc số
def _to_num(x, where: str = "") -> float:
    """Chuyển ô CSV thành số. Ô trống / '-' → NaN; '(123)' → −123; chuỗi lạ → DataError."""
    if x is None:
        return np.nan
    if isinstance(x, (int, float, np.integer, np.floating)):
        return float(x)
    s = str(x).strip().replace(",", "").replace(" ", "").replace("\u00a0", "")
    if s.lower() in _BLANK:
        return np.nan
    neg = s.startswith("(") and s.endswith(")")
    if neg:
        s = s[1:-1]
    try:
        v = float(s)
    except ValueError:
        raise DataError(f"{where}: không đọc được số {x!r}") from None
    return -v if neg else v


def _var_name(v) -> str | None:
    """Tên biến trong CSV → tên cột chuẩn trong FIELDS; None nếu mô hình không dùng khoản đó."""
    v = str(v).strip()
    if v.endswith("_2025"):
        v = v[:-5]
    v = {"revenure": "revenue"}.get(v, v)          # phòng tên gõ sai
    return v if v in FIELDS else None


def _ids(idx, k: int = 8) -> str:
    idx = list(idx)
    return ", ".join(map(str, idx[:k])) + (f" … (+{len(idx) - k})" if len(idx) > k else "")


def _require_columns(df: pd.DataFrame, cols: list[str], source: str) -> None:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise DataError(f"{source}: thiếu cột {missing}")


def _clean(df: pd.DataFrame, source: str) -> pd.DataFrame:
    """Chuẩn hóa một bảng vừa đọc: đủ cột theo FIELDS, xử lý khoản trống và dấu.

    - ads_promo_exp trống (BCTC không tách quảng cáo/khuyến mãi) → 0.
    - inventory_provision: dòng mã 149 trên bảng cân đối, số dư ≤ 0 (0 = không có dòng này).
      GIỮ NGUYÊN DẤU GỐC; chỉ cảnh báo nếu có số dương (trái quy ước của mã 149).
    - Các khoản khác để nguyên (NaN sẽ bị validate_firm_table báo).
    """
    out = df.reindex(columns=FIELDS).copy()
    blank = out["ads_promo_exp"].isna()
    if blank.any():
        warnings.warn(f"{source}: ads_promo_exp trống ở {int(blank.sum())} hãng "
                      f"({_ids(out.index[blank])}) → coi là 0", UserWarning, stacklevel=2)
        out["ads_promo_exp"] = out["ads_promo_exp"].fillna(0.0)
    prov = out["inventory_provision"].dropna()
    if (prov > 0).any():
        warnings.warn(f"{source}: inventory_provision dương ở {_ids(prov.index[prov > 0])}; "
                      "mã 149 thường ≤ 0, kiểm tra dòng BCTC và quy ước dấu", UserWarning, stacklevel=2)
    return out


# ------------------------------------------------------------------ đọc file
def read_xlsx(path=cfg.DATA_XLSX) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chỉ để đối chiếu với CSV (check_gd1.py)."""
    main = pd.read_excel(path, sheet_name="6 DN", header=0)
    ind = pd.read_excel(path, sheet_name="Ngành", header=0)
    return main, ind


def load_main_firms(path=cfg.MAIN_CSV) -> pd.DataFrame:
    """6DN.csv: mỗi khoản 1 dòng, mỗi DN 1 cột. Trả bảng 6 hãng × FIELDS (năm 2025)."""
    if not path.exists():
        raise DataError(f"Không thấy {path}")
    raw = pd.read_csv(path, dtype=str)
    _require_columns(raw, ["Tên biến"] + cfg.MAIN_FIRMS, path.name)
    rows: dict[str, dict[str, float]] = {}
    for _, r in raw.iterrows():
        name = _var_name(r["Tên biến"])
        if name is None:
            continue
        if name in rows:
            raise DataError(f"{path.name}: khoản {name} xuất hiện nhiều lần")
        rows[name] = {fid: _to_num(r[fid], f"{path.name} [{name}/{fid}]") for fid in cfg.MAIN_FIRMS}
    df = pd.DataFrame(rows).reindex(index=cfg.MAIN_FIRMS)
    missing = [f for f in FIELDS if f not in df.columns and f != "capacity"]
    if missing:
        raise DataError(f"{path.name}: thiếu khoản {missing}")
    return _clean(df, path.name)


def load_small_firms(path=cfg.SMALL_CSV) -> pd.DataFrame:
    """44DN.csv: mỗi DN 1 dòng (id S01–S44). Trả bảng 44 hãng × FIELDS (năm 2025)."""
    if not path.exists():
        raise DataError(f"Chưa có {path.name}: chạy python make_small_firms.py trước")
    sm = pd.read_csv(path, dtype=str)
    _require_columns(sm, ["id"], path.name)
    sm = sm.set_index("id")
    if list(sm.index) != cfg.SMALL_FIRMS:
        raise DataError(f"{path.name}: cột id phải là đúng S01–S44 theo thứ tự")
    cols: dict[str, pd.Series] = {}
    for c in sm.columns:
        name = _var_name(c)
        if name is None:
            continue
        if name in cols:
            raise DataError(f"{path.name}: khoản {name} xuất hiện nhiều lần (cột {c!r})")
        cols[name] = pd.Series([_to_num(v, f"{path.name} [{name}/{i}]") for i, v in sm[c].items()],
                               index=sm.index)
    df = pd.DataFrame(cols)
    missing = [f for f in FIELDS if f not in df.columns and f != "capacity"]
    if missing:
        raise DataError(f"{path.name}: thiếu khoản {missing}")
    return _clean(df, path.name)


def load_industry(path=cfg.INDUSTRY_CSV) -> pd.DataFrame:
    """nganh.csv: cột 'all' (cả ngành), 'main' (6 DN chính), 'rest' (phần còn lại), index = tên khoản."""
    if not path.exists():
        raise DataError(f"Không thấy {path}")
    ind = pd.read_csv(path, dtype=str)
    _require_columns(ind, ["Tên biến"], path.name)
    if ind.shape[1] < 6:
        raise DataError(f"{path.name}: cần ít nhất 6 cột (cột 4–6 là cả ngành / 6 DN / phần còn lại)")
    ind = ind[ind["Tên biến"].map(lambda v: _var_name(v) is not None)]
    names = ind["Tên biến"].map(_var_name)
    dup = names[names.duplicated()].unique()
    if len(dup):
        raise DataError(f"{path.name}: khoản trùng lặp {list(dup)}")
    cols = {"all": ind.columns[3], "main": ind.columns[4], "rest": ind.columns[5]}
    return pd.DataFrame(
        {k: [_to_num(v, f"{path.name} [{n}/{k}]") for v, n in zip(ind[c], names)]
         for k, c in cols.items()},
        index=names.values)


# ------------------------------------------------------------------ kiểm tra
def check_totals(df: pd.DataFrame, ind: pd.DataFrame, rtol: float = 1e-9) -> list[str]:
    """Đối chiếu số năm của 50 hãng với nganh.csv; trả danh sách lỗi (rỗng = khớp).

    6 DN chính = cột 'main'; 44 DN nhỏ = cột 'rest'; 50 hãng = cột 'all'; và all = main + rest.
    capacity bỏ qua (tính lại theo hệ số 1,1). Sai lệch nhỏ thường do số bị làm tròn.
    """
    errs: list[str] = []

    def bad(a: float, b: float) -> bool:
        return abs(a - b) > rtol * max(abs(b), 1.0)

    for f in FIELDS:
        if f == "capacity" or f not in ind.index:
            continue
        ref = {k: ind.loc[f, k] for k in ("all", "main", "rest")}
        mine = {"main": df.loc[cfg.MAIN_FIRMS, f].sum(),
                "rest": df.loc[cfg.SMALL_FIRMS, f].sum(),
                "all": df[f].sum()}
        label = {"main": "tổng 6 DN chính", "rest": "tổng 44 DN nhỏ", "all": "tổng 50 hãng"}
        for k in ("main", "rest", "all"):
            if np.isnan(ref[k]):
                continue
            if bad(mine[k], ref[k]):
                errs.append(f"{f}: {label[k]} = {mine[k]:,.2f} ≠ {ref[k]:,.2f} trong nganh.csv "
                            f"(lệch {abs(mine[k] - ref[k]) / max(abs(ref[k]), 1.0):.2e}; kiểm tra làm tròn)")
        if not np.isnan(ref["all"] + ref["main"] + ref["rest"]) and bad(ref["main"] + ref["rest"], ref["all"]):
            errs.append(f"{f}: trong nganh.csv, 6 DN + phần còn lại ≠ cả ngành")
    return errs


def validate_firm_table(df: pd.DataFrame, ind: pd.DataFrame | None = None, rtol: float = 1e-9) -> None:
    """Kiểm tra bảng 50 hãng (số liệu NĂM, trước CT21). Raise DataError nếu có lỗi."""
    _require_columns(df, FIELDS, "bảng 50 hãng")
    errs: list[str] = []
    if list(df.index) != cfg.FIRM_IDS:
        errs.append("thứ tự/ mã hãng khác cfg.FIRM_IDS")
    for f in FIELDS:
        nan = df.index[df[f].isna()]
        if len(nan):
            errs.append(f"{f}: thiếu số liệu ở {_ids(nan)}")
        inf = df.index[np.isinf(df[f].to_numpy(dtype=float))]
        if len(inf):
            errs.append(f"{f}: giá trị vô hạn ở {_ids(inf)}")
    for f in NONNEG_FIELDS:
        neg = df.index[df[f] < 0]
        if len(neg):
            errs.append(f"{f}: số âm vô lý ở {_ids(neg)}")
    for f in POSITIVE_FIELDS:
        zero = df.index[df[f] <= 0]
        if len(zero):
            errs.append(f"{f}: phải > 0 nhưng ≤ 0 ở {_ids(zero)}")
    ratio = (df["cogs"] / df["revenue"]).replace([np.inf, -np.inf], np.nan)
    over = ratio.index[ratio > 1]
    if len(over):
        warnings.warn(f"cogs > revenue (giá vốn vượt doanh thu) ở {_ids(over)}", UserWarning, stacklevel=2)
    if ind is not None:
        errs += check_totals(df, ind, rtol)
    if errs:
        raise DataError("Dữ liệu đầu vào không hợp lệ:\n  - " + "\n  - ".join(errs))


def _warn_if_rounded(main: pd.DataFrame) -> None:
    """Cảnh báo (không dừng) nếu số của 6 DN chính tròn đến triệu đồng: dấu hiệu bị làm tròn."""
    for f in FIELDS:
        v = main[f].dropna()
        v = v[v != 0]
        if f != "capacity" and len(v) >= 3 and np.all(np.mod(v.to_numpy(), 1e6) == 0):
            warnings.warn(f"6DN.csv: mọi giá trị của {f} đều chia hết cho 1.000.000, "
                          "có thể đã bị làm tròn", UserWarning, stacklevel=2)


# ------------------------------------------------------------------ biến đổi
def small_scale(ind: pd.DataFrame | None = None) -> float:
    """CT52 (#3): hệ số nhân mọi khoản của 44 DN nhỏ để chúng chiếm PARAMS["small_share"] lượng bán 2025.

    f = [σ/(1 − σ)]·(doanh thu 6 DN chính)/(doanh thu 44 DN), σ = small_share. None → 1 (đúng 44DN.csv).
    Nhân đều nên dạng phân phối và mọi tỷ lệ trên doanh thu của 44 DN giữ nguyên.
    """
    sh = cfg.PARAMS.get("small_share")
    if sh is None:
        return 1.0
    if not 0 < sh < 1:
        raise DataError(f"small_share phải trong (0, 1), nhận {sh}")
    ind = load_industry() if ind is None else ind
    return float(sh / (1 - sh) * ind.loc["revenue", "main"] / ind.loc["revenue", "rest"])


def annual_to_period(df: pd.DataFrame, P: int = cfg.P) -> pd.DataFrame:
    """CT21: chia các khoản dòng (FLOW_FIELDS) cho P; khoản tồn (STOCK_FIELDS) giữ nguyên."""
    if P <= 0:
        raise DataError(f"P phải > 0, nhận {P}")
    out = df.copy()
    for f in FLOW_FIELDS:
        if f in out:
            out[f] = out[f] / P
    return out


def load_seasonality(P: int = cfg.P) -> np.ndarray:
    """CT4/CT21: không có dữ liệu GSO → S_t = 1 (nhóm đã chốt). Trung bình năm bằng 1."""
    S = np.ones(P)
    assert np.isclose(S.mean(), 1.0)
    return S


def build_firm_table() -> pd.DataFrame:
    """Bảng 50 hãng theo QUÝ: index `id` = FIRM_IDS, cột = ['kind'] + FIELDS.

    K (CT5) = doanh thu / giá giỏ × capacity_factor cho cả 50 hãng, tính trên số năm rồi chia P (CT21);
    cột capacity có sẵn trong CSV (theo hệ số cũ 1,2) bị bỏ. Kiểm tra dữ liệu và đối chiếu tổng
    với nganh.csv trước khi đổi sang quý.
    """
    pr = cfg.PARAMS
    main, small, ind = load_main_firms(), load_small_firms(), load_industry()
    df = pd.concat([main, small]).reindex(index=cfg.FIRM_IDS)[FIELDS]
    _warn_if_rounded(df.loc[cfg.MAIN_FIRMS])
    df["capacity"] = df["revenue"] / pr["basket_price"] * pr["capacity_factor"]
    validate_firm_table(df, ind)
    df.loc[cfg.SMALL_FIRMS, FIELDS] *= small_scale(ind)            # CT52: sau khi đã đối chiếu tổng với nganh.csv
    out = annual_to_period(df)
    out.insert(0, "kind", ["rule"] * cfg.N_FIRMS)
    out.index.name = "id"
    return out


def check_output(df: pd.DataFrame, S: np.ndarray | None = None) -> None:
    """Tự kiểm tra bảng quý đầu ra (điều kiện 'Đạt' của HUONG_DAN_CODE.md). Raise DataError nếu sai."""
    errs: list[str] = []
    if list(df.columns) != ["kind"] + FIELDS:
        errs.append(f"thứ tự cột sai: {list(df.columns)}")
    if len(df) != 50 or list(df.index) != cfg.FIRM_IDS:
        errs.append("phải đúng 50 dòng theo thứ tự FIRM_IDS")
    if df[FIELDS].isna().any().any():
        errs.append("còn NaN trong bảng")
    k_ratio = df["capacity"] / (df["revenue"] / cfg.PARAMS["basket_price"])
    if not np.allclose(k_ratio, cfg.PARAMS["capacity_factor"], rtol=1e-12):
        errs.append(f"K/(DT/100) ≠ {cfg.PARAMS['capacity_factor']}")
    ann = df[FIELDS].copy()
    for f in FLOW_FIELDS:
        ann[f] = ann[f] * cfg.P
    ind = load_industry()
    ann.loc[cfg.SMALL_FIRMS] /= small_scale(ind)                   # bỏ hệ số CT52 rồi mới đối chiếu
    errs += check_totals(ann, ind)
    S = load_seasonality() if S is None else S
    if not np.isclose(np.mean(S), 1.0):
        errs.append("S_t không có trung bình 1")
    if errs:
        raise DataError("Bảng đầu ra không đạt:\n  - " + "\n  - ".join(errs))


def check_saved(df: pd.DataFrame | None = None) -> None:
    """Đọc lại hai file đã ghi trong data/ và kiểm tra thứ tự cột, thứ tự hãng, NaN, S_t.

    firms_2025_quarter.csv: tiêu đề đúng ['id', 'kind'] + FIELDS; cột id đúng FIRM_IDS (50 dòng);
    không NaN; nếu truyền df thì số liệu đọc lại phải trùng df.
    seasonality.csv: tiêu đề ['quarter', 'S_t'], quarter = 1..P, S_t trung bình 1.
    """
    p1, p2 = cfg.DATA_DIR / "firms_2025_quarter.csv", cfg.DATA_DIR / "seasonality.csv"
    for p in (p1, p2):
        if not p.exists():
            raise DataError(f"Không thấy {p}")
    errs: list[str] = []
    head = pd.read_csv(p1, nrows=0).columns.tolist()
    want = ["id", "kind"] + FIELDS
    if head != want:
        errs.append(f"{p1.name}: thứ tự cột sai.\n      hiện có: {head}\n      cần có:  {want}")
    else:
        f = pd.read_csv(p1, index_col="id")
        if list(f.index) != cfg.FIRM_IDS:
            errs.append(f"{p1.name}: cột id phải đúng 50 hãng theo thứ tự FIRM_IDS")
        if f[FIELDS].isna().any().any():
            errs.append(f"{p1.name}: còn NaN")
        if df is not None and list(df.index) == list(f.index) and \
                not np.allclose(f[FIELDS].to_numpy(float), df[FIELDS].to_numpy(float), rtol=1e-9, atol=0):
            errs.append(f"{p1.name}: số liệu đọc lại khác bảng trong bộ nhớ")
    s = pd.read_csv(p2)
    if s.columns.tolist() != ["quarter", "S_t"]:
        errs.append(f"{p2.name}: tiêu đề phải là ['quarter', 'S_t'], hiện là {s.columns.tolist()}")
    else:
        if s["quarter"].tolist() != list(range(1, cfg.P + 1)):
            errs.append(f"{p2.name}: quarter phải là 1..{cfg.P}")
        if not np.isclose(s["S_t"].mean(), 1.0):
            errs.append(f"{p2.name}: S_t không có trung bình 1")
    if errs:
        raise DataError("File đã ghi không đạt:\n  - " + "\n  - ".join(errs))


def save(df: pd.DataFrame) -> None:
    """Ghi data/firms_2025_quarter.csv (index id) và data/seasonality.csv (quarter, S_t)."""
    cfg.DATA_DIR.mkdir(exist_ok=True)
    df.to_csv(cfg.DATA_DIR / "firms_2025_quarter.csv")
    pd.DataFrame({"quarter": range(1, cfg.P + 1), "S_t": load_seasonality()}).to_csv(
        cfg.DATA_DIR / "seasonality.csv", index=False)


if __name__ == "__main__":
    table = build_firm_table()
    check_output(table)
    save(table)
    check_saved(table)
    old = cfg.PARAMS["small_share"]                                # CT52: thu nhỏ 44 DN, 6 DN chính giữ nguyên
    try:
        cfg.PARAMS["small_share"] = None
        full = build_firm_table()
        cfg.PARAMS["small_share"] = 0.5
        half = build_firm_table()
        check_output(half)
    finally:
        cfg.PARAMS["small_share"] = old
    rs = half.loc[cfg.SMALL_FIRMS, "revenue"]
    assert abs(rs.sum() / half["revenue"].sum() - 0.5) < 1e-12
    assert half.loc[cfg.MAIN_FIRMS].equals(full.loc[cfg.MAIN_FIRMS])
    assert np.allclose(half["cogs"] / half["revenue"], full["cogs"] / full["revenue"], rtol=1e-12)
    assert np.isclose(np.log(rs).std(), np.log(full.loc[cfg.SMALL_FIRMS, "revenue"]).std())
    print("PASS data_loader.py (50 hãng đúng thứ tự; cột đúng thứ tự; tổng khớp cả ngành; "
          f"K = DT/100 × {cfg.PARAMS['capacity_factor']}; S_t trung bình 1)")
