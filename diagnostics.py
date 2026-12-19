"""diagnostics.py — nhận xét tính sẵn cho prompt vòng ngoài RSI (Nguyên). Mục #9, #17 trong PROBLEMS_ALL_QWEN.md.

Model nhỏ hay tính sai khi tự làm phép tính trên bảng kết quả, nên các phép tính đơn giản được làm sẵn ở đây.
Chỉ dùng số liệu hãng tự thấy được: kết quả của chính hãng (giá, sản lượng, cầu, lượng bán, tồn kho,
marketing, lợi nhuận), chỉ số giá chung, giá đối thủ (chỉ S1), công suất K và trần marketing m_max.
KHÔNG dùng tham số ẩn của mô hình (μ, β, A_ref, p_nash), để vòng ngoài không biết hơn một doanh nghiệp thật.
Hàm thuần: không đọc file, không gọi LLM, không đổi đầu vào.

Dùng: diagnose(rows, K, m_max, idx_key, rival_avg) -> list[str] (mỗi phần tử là 1 câu tiếng Anh).
  rows:      các dòng periods.csv của hãng trong chu kỳ (cần price, quantity, D, B, I, marketing, profit, idx_key).
  idx_key:   "P_bar" (S1) hoặc "P_tilde" (S2): đúng chỉ số giá agent thấy (CT20).
  rival_avg: {kỳ: giá TB của các DN chính khác} (chỉ S1), hoặc None.
"""
from __future__ import annotations

import math


def _num(x, nd=0) -> str:
    """Số không dấu phân cách hàng nghìn (như prompt vòng trong)."""
    return f"{x:.{nd}f}"


def _vals(rows, key):
    out = []
    for r in rows:
        v = r.get(key)
        if v is not None and isinstance(v, (int, float)) and math.isfinite(v):
            out.append(float(v))
    return out


def diagnose(rows, K, m_max, idx_key="P_bar", rival_avg=None) -> list[str]:
    """CT9 (vòng ngoài): các nhận xét tính sẵn từ 1 chu kỳ của 1 hãng."""
    rows = list(rows)
    if not rows:
        return []
    facts = []
    t0, t1 = int(min(r["t"] for r in rows)), int(max(r["t"] for r in rows))
    prices, idx = _vals(rows, "price"), _vals(rows, idx_key)
    if prices and idx:
        p, P = sum(prices) / len(prices), sum(idx) / len(idx)
        facts.append(f"Your average price was {_num(p, 2)}; the market price index averaged {_num(P, 2)} "
                     f"({p - P:+.2f} points).")
    if rival_avg:
        qs = [int(r["t"]) for r in rows if int(r["t"]) in rival_avg]
        if qs:
            mine = [float(r["price"]) for r in rows if int(r["t"]) in rival_avg]
            their = [rival_avg[q] for q in qs]
            mp, tp = sum(mine) / len(mine), sum(their) / len(their)
            facts.append(f"In quarters {min(qs)} to {max(qs)} the other main firms charged {_num(tp, 2)} on average; "
                         f"you charged {_num(mp, 2)} ({mp - tp:+.2f} points).")
    q = _vals(rows, "quantity")
    if q and K > 0:
        facts.append(f"You produced on average {sum(q) / len(q) / K:.0%} of your capacity K.")
    D, B = _vals(rows, "D"), _vals(rows, "B")
    if D and B and len(D) == len(B) and sum(D) > 0:
        unmet = sum(max(d - b, 0.0) for d, b in zip(D, B)) / sum(D)
        facts.append("You served all the demand for your baskets." if unmet == 0 else
                     f"You could not serve {unmet:.0%} of the demand for your baskets because you had none left.")
    I = _vals(rows, "I")
    if I and B and sum(B) > 0:
        facts.append(f"Inventory at the end of quarter {t1} was {I[-1] / (sum(B) / len(B)):.0%} "
                     f"of an average quarter's sales.")
    m = _vals(rows, "marketing")
    rev = sum(float(r["price"]) * float(r["B"]) for r in rows
              if all(isinstance(r.get(k), (int, float)) and math.isfinite(r[k]) for k in ("price", "B")))
    if m and rev > 0:
        facts.append(f"Marketing spending was {sum(m) / rev:.1%} of sales revenue "
                     f"(the limit is {m_max * 100:g}% of the previous quarter's revenue).")
    profit = _vals(rows, "profit")
    if len(profit) == len(rows) and len(rows) >= 2:
        facts.append(f"Profit went from {_num(profit[0])} VND in quarter {t0} to {_num(profit[-1])} VND "
                     f"in quarter {t1}.")
    return facts


if __name__ == "__main__":
    rows = [{"t": t, "price": 100.0 + t, "quantity": 50.0, "D": 60.0, "B": 50.0, "I": 10.0 * t,
             "marketing": 50.0, "profit": 1000.0 * t, "P_bar": 100.0, "P_tilde": 99.0} for t in range(1, 5)]
    f = diagnose(rows, K=100.0, m_max=0.03, idx_key="P_bar", rival_avg={1: 104.0, 2: 104.0, 3: 104.0})
    assert f[0] == "Your average price was 102.50; the market price index averaged 100.00 (+2.50 points)."
    assert f[1] == "In quarters 1 to 3 the other main firms charged 104.00 on average; you charged 102.00 (-2.00 points)."
    assert "50% of your capacity K" in f[2]
    assert "could not serve 17% of the demand" in f[3]                     # (60 − 50) / 60
    assert "end of quarter 4 was 80% of an average quarter's sales" in f[4]   # 40 / 50
    assert "Marketing spending was 1.0% of sales revenue (the limit is 3%" in f[5]   # 200 / (410 × 50)
    assert f[6] == "Profit went from 1000 VND in quarter 1 to 4000 VND in quarter 4."
    assert "99.00" in diagnose(rows, 100.0, 0.03, idx_key="P_tilde")[0]         # S2: P_tilde
    assert not any("other main firms" in x for x in diagnose(rows, 100.0, 0.03))   # S2 không có đối thủ
    full = [dict(r, D=50.0) for r in rows]
    assert "You served all the demand" in diagnose(full, 100.0, 0.03)[2]
    assert diagnose([], 100.0, 0.03) == []
    nan_rows = [dict(r, price=float("nan")) for r in rows]
    diagnose(nan_rows, 100.0, 0.03)                                          # NaN (hãng đã rời) không làm lỗi
    for x in diagnose(rows, 100.0, 0.03, rival_avg={1: 1.0}):
        for w in ("collu", "compet", "cartel", "cooperat", "nash", "mu ", "elastic"):
            assert w not in x.lower(), w
    print("PASS diagnostics.py  (giá so với chỉ số, đối thủ S1, công suất, cầu hụt, tồn kho, marketing, lợi nhuận)")
