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
    p = max(p_prev + α(P̄_prev − p_prev), MC),  MC = c + κ·q/K (CT13, theo sản lượng kỳ này)
    m = θ_j·p_prev·B_prev
    """

    def __init__(self, fp, mkt, alpha=cfg.PARAMS["alpha"], phi=cfg.PARAMS["phi"]):
        super().__init__(fp, mkt)
        self.alpha, self.phi = alpha, phi

    def decide(self, obs, t):
        own, P_idx = obs["own"], obs["market"]["price_index"]
        p_prev, B_prev, I_prev = own["price"], own["sales"], own["inventory"]
        q = min(max(B_prev * (1 + self.phi) - I_prev, 0.0), self.fp.K)
        mc = self.fp.c + self.mkt.kappa * q / self.fp.K
        p = max(p_prev + self.alpha * (P_idx - p_prev), mc)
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
    print("PASS rule_agents.py")
