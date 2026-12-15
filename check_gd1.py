"""Kiểm tra chỉ đọc: data.xlsx vs CSV, log GĐ1 vs tiêu chí PLAN.

Chạy từ gốc repo:
    python check_gd1.py                    # kiểm tra log vừa chạy trong logs/
    python check_gd1.py result_1.2/logs    # kiểm tra log đã lưu của lần chạy hiện tại
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parent             # gốc repo
sys.path.insert(0, str(R))
import config as cfg
import data_loader, calibration

LOGS = Path(sys.argv[1]) if len(sys.argv) > 1 else cfg.LOGS_DIR
RUNS = ["G1_seed0", "G1_seed0_nonoise"]
missing = [r for r in RUNS if not (LOGS / r / "periods.csv").exists()]
if missing:
    sys.exit(f"Thiếu log {missing} trong {LOGS}. Chạy run_experiment.py (có và không --no-noise) trước.")

# 1) data.xlsx khớp 2 file CSV?
main_x, ind_x = data_loader.read_xlsx()
main_c = pd.read_csv(cfg.MAIN_CSV)
ind_c = pd.read_csv(cfg.INDUSTRY_CSV)
def cmp(x, c, cols):
    xi = x.set_index("Tên biến"); ci = c.set_index("Tên biến")
    bad = []
    for v in ci.index.dropna():
        if v not in xi.index: bad.append((v, "thiếu trong xlsx")); continue
        for col in cols:
            a = data_loader._to_num(xi.loc[v, col] if not isinstance(xi.loc[v, col], pd.Series) else xi.loc[v, col].iloc[0])
            b = data_loader._to_num(ci.loc[v, col] if not isinstance(ci.loc[v, col], pd.Series) else ci.loc[v, col].iloc[0])
            if not (np.isnan(a) and np.isnan(b)) and not (np.isfinite(a) and np.isfinite(b) and abs(a-b) <= 1e-6*max(1,abs(b))):
                if not (isinstance(xi.loc[v, col], str) or isinstance(ci.loc[v, col], str)):
                    bad.append((v, col, a, b))
    return bad
print("6DN diff:", cmp(main_x, main_c, cfg.MAIN_FIRMS))
col = [c for c in ind_c.columns if c.startswith("Phần còn lại")][0]
colx = [c for c in ind_x.columns if str(c).startswith("Phần còn lại")][0]
ind_x2 = ind_x.rename(columns={colx: col})
print("Nganh diff:", cmp(ind_x2, ind_c, [col]))

# 2) 44DN.csv: tổng 44 DN = cột "Phần còn lại" của nganh.csv, đúng từng đồng
sm = pd.read_csv(cfg.SMALL_CSV, dtype=str).set_index("id")
ind = data_loader.load_industry()
bad44 = []
for c in sm.columns:
    f = data_loader._var_name(c)
    if f is None or f == "capacity" or np.isnan(ind.loc[f, "rest"]):
        continue
    if sum(int(v) for v in sm[c]) != int(ind.loc[f, "rest"]):
        bad44.append(f)
rev44 = sm["revenue_2025"].astype("int64")
meta = json.loads((cfg.DATA_DIR / "44DN_meta.json").read_text(encoding="utf-8"))
cap = int(meta["r_max"])
print("44DN khớp nganh.csv (sai số 0), khoản lệch:", bad44,
      f"| trần R_max = {cap:,} ({meta['cap_rule']}), σ = {meta['sigma']:.4f}",
      "| DN vượt trần:", int((rev44 > cap).sum()))
assert not bad44 and (rev44 <= cap).all()

# 3) B50: hạng 1,3,5 theo revenue_2025 dùng RSI, hạng 2,4,6 tĩnh
rev6 = main_c.set_index("Tên biến").loc["revenue_2025", cfg.MAIN_FIRMS].astype("int64")
rank = list(rev6.sort_values(ascending=False).index)
print("Thứ hạng doanh thu:", rank, "| RSI B50:", cfg.RSI_FIRMS_B50, "| tĩnh:", cfg.STATIC_FIRMS_B50)
assert cfg.RSI_FIRMS_B50 == rank[0::2] and cfg.STATIC_FIRMS_B50 == rank[1::2]

# 4) bảng 50 hãng: tổng = cả ngành cho mọi trường; K = DT/100 × capacity_factor
df = data_loader.build_firm_table()
for f in ["revenue", "cogs", "selling_exp", "admin_exp", "interest_exp", "equity_end"]:
    tot = ind.loc[f, "all"]
    flow = f not in ("equity_end",)
    s = df[f].sum() * (cfg.P if flow else 1)
    print(f"  {f}: sai lệch tổng {abs(s-tot)/tot:.2e}")
print("  K / (DT/100):", sorted(set((df.capacity / (df.revenue / 100)).round(9))))

# 5) calibration
firms, mkt, info = calibration.calibrate(df)
print("mu", mkt.mu, "M", mkt.M, "A_ref", mkt.A_ref, info["share_error_max"], info["nash_converged"])
print("c main", [round(f.c,2) for f in firms[:6]], "c small", round(firms[6].c,2))
print("mc main", [round(f.mc2025,2) for f in firms[:6]], "mc small", round(firms[6].mc2025,2))
print("theta_j main", [round(f.theta_j,4) for f in firms[:6]], "small", round(firms[6].theta_j,4))

# 6) log GĐ1
print(f"\nĐọc log từ: {LOGS}")
for run in RUNS:
    p = pd.read_csv(LOGS / run / "periods.csv")
    print(f"\n== {run}: rows={len(p)} NaN={int(p.isna().sum().sum())} neg(D,B,I)={(p[['D','B','I']]<-1e-6).sum().to_dict()}")
    g = p.groupby("t")
    print("  P_bar range", p.P_bar.min(), p.P_bar.max())
    print("  Q/M range", (g.B.sum()/mkt.M).min(), (g.B.sum()/mkt.M).max(), "target", 1-mkt.s0)
    sm = p[p.firm_id.isin(cfg.SMALL_FIRMS)]
    print("  small price min/max", sm.price.min(), sm.price.max())
    print("  small I/B last period", (sm[sm.t==20].I / sm[sm.t==20].B).mean())
    mn = p[p.firm_id.isin(cfg.MAIN_FIRMS)]
    print("  main profit t1 (bn)", (mn[mn.t==1].set_index("firm_id").profit/1e9).round(1).to_dict())
    print("  main profit t20 (bn)", (mn[mn.t==20].set_index("firm_id").profit/1e9).round(1).to_dict())
    print("  small profit t1 vs t20 (bn, mean)", sm[sm.t==1].profit.mean()/1e9, sm[sm.t==20].profit.mean()/1e9)
    short = p[p.D > p.B + 1e-6].groupby("t").size()
    print("  shortage firms per t", short.to_dict())
    print("  exits", int((~p.active.astype(bool)).sum()))
    # thị phần kỳ 1 = 2025
    s25 = np.array([f.q2025 for f in firms]); s25 = (1-mkt.s0)*s25/s25.sum()
    d1 = p[p.t==1].set_index("firm_id").reindex(cfg.FIRM_IDS)
    print("  share t1 max rel err (B/M vs s25)", np.max(np.abs(d1.B.values/mkt.M - s25)/s25))
    if "p_nash" in p:
        act = p[p.active.astype(bool)]
        print("  p_nash NaN (hãng còn hoạt động):", int(act.p_nash.isna().sum()),
              "| main p_nash t1/t20:", mn[mn.t==1].p_nash.round(1).tolist(), mn[mn.t==20].p_nash.round(1).tolist())

# 7) lợi nhuận 2025/4 kế toán của 6 DN
for i, fid in enumerate(cfg.MAIN_FIRMS):
    r = df.loc[fid]
    print(fid, "acct profit/4 (bn)", round((r.revenue - r.cogs - r.selling_exp - r.admin_exp)/1e9, 1))
