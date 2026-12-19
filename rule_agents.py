"""rule_agents.py — agent chạy luật (Mi). Bản thật, dùng cho cả 3 giai đoạn.

Hàm dùng: CT19 (luật 44 DN nhỏ), CT13 (MC_j), CT23 (biên).
Mọi agent có cùng interface decide(obs, t) -> Action; chỉ đọc dữ liệu từ obs.
"""
from __future__ import annotations

import config as cfg


class Agent:
    """Interface chung cho agent luật, LLM tĩnh và RSI."""
    kind = "rule"

    def __init__(self, fp: cfg.FirmParams, mkt: cfg.MarketParams):
        self.fp, self.mkt = fp, mkt

    def decide(self, obs: dict, t: int) -> cfg.Action:
        raise NotImplementedError

    def _bound(self, p, q, m, obs) -> cfg.Action:
        """CT23: giữ hành động trong biên."""
        own = obs["own"]
        p = min(max(p, self.mkt.p_min), self.mkt.p_max)
        q = min(max(q, 0.0), self.fp.K)
        m_cap = own.get("marketing_cap")                       # CT23: trần do market.py tính (A7)
        if m_cap is None:
            m_cap = self.mkt.m_max * own["price"] * own["sales"]
        m = min(max(m, 0.0), m_cap)
        return cfg.Action(self.fp.id, p, q, m)


class SmallFirmRule(Agent):
    """CT19:
    q = min(max(B_prev·(1+φ) − I_prev, 0), K)       sản xuất bù phần thiếu, trừ tồn kho đang có
    p = max(p_prev + α(P̄_prev − p_prev) + ΔMC, MC),  MC = c·k_{t−1} + κ·q/K (CT13, theo sản lượng kỳ này)
    m = θ_j·p_prev·B_prev
    ΔMC = c·(k_{t−1} − k_{t−2}), k = hệ số cú sốc chi phí: DN nhỏ chuyển phần chi phí tăng (giảm) vào giá, trễ 1 kỳ vì
    chỉ biết chi phí sau khi kỳ kết thúc. Không có cú sốc thì ΔMC = 0, đúng luật cũ.
    """

    def __init__(self, fp, mkt, alpha=cfg.PARAMS["alpha"], phi=cfg.PARAMS["phi"]):
        super().__init__(fp, mkt)
        self.alpha, self.phi = alpha, phi

    def decide(self, obs, t):
        own, P_idx = obs["own"], obs["market"]["price_index"]
        p_prev, B_prev, I_prev = own["price"], own["sales"], own["inventory"]
        q = min(max(B_prev * (1 + self.phi) - I_prev, 0.0), self.fp.K)
        k1, k2 = own.get("cost_mult", 1.0), own.get("cost_mult_prev", 1.0)
        mc = self.fp.c * k1 + self.mkt.kappa * q / self.fp.K
        p = max(p_prev + self.alpha * (P_idx - p_prev) + self.fp.c * (k1 - k2), mc)
        m = self.fp.theta_j * p_prev * B_prev
        return self._bound(p, q, m, obs)


class MainFirmDummy(Agent):
    """GĐ1: 6 DN chính giữ p = 100, m = m0, sản xuất theo lượng bán kỳ trước."""
    kind = "dummy"

    def decide(self, obs, t):
        return self._bound(cfg.PARAMS["basket_price"], obs["own"]["sales"], self.fp.m0, obs)


if __name__ == "__main__":
    import calibration
    import market
    firms, mkt, _ = calibration.calibrate()
    st = market.init_state(firms)
    for i, fp in enumerate(firms):
        ag = SmallFirmRule(fp, mkt) if fp.id in cfg.SMALL_FIRMS else MainFirmDummy(fp, mkt)
        a = ag.decide(market.build_observation(i, "S1", st, None, true_index=True), 1)
        assert mkt.p_min <= a.price <= mkt.p_max and 0 <= a.quantity <= fp.K and a.marketing >= 0
    # cú sốc chi phí: DN nhỏ tăng giá đúng phần chi phí tăng ở kỳ sau, giữ nguyên khi chi phí không đổi, giảm lại khi hết
    ag, obs = SmallFirmRule(firms[10], mkt), market.build_observation(10, "S1", st, None, true_index=True)
    price = lambda k1, k2: ag.decide({**obs, "own": {**obs["own"], "cost_mult": k1, "cost_mult_prev": k2}}, 1).price
    base = price(1.0, 1.0)
    assert abs(price(1.1, 1.0) - base - 0.1 * firms[10].c) < 1e-9 and abs(price(1.1, 1.1) - base) < 1e-9
    assert price(1.0, 1.1) < base
    print("PASS rule_agents.py")
