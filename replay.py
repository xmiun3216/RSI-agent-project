"""replay.py — chạy lại thị trường cho một hãng từ trạng thái đã lưu (Nguyên). #1 (PROBLEMS_ALL_QWEN.md, CHƯA CHỐT).

Dùng cho rsi_grade = "replay" của RSI: grade 1 bản chiến lược = LN của chính hãng khi chạy lại các kỳ vừa qua,
- từ đúng trạng thái thị trường đầu cửa sổ (đã lưu trong Buffer),
- hãng LLM khác giữ đúng hành động thật đã làm; hãng chạy theo luật (44 DN nhỏ, CT19; DN chính giả lập ở GĐ2) cũng giữ
  hành động thật (cách cũ), hoặc, nếu runner truyền react (PARAMS["rsi_replay_small_react"]), quyết định lại theo luật
  của chúng trên chính thị trường đang chạy lại. Giữ cứng DN nhỏ làm mọi lần tăng giá bị chấm thấp hơn thực tế
  (ngoài thị trường thật DN nhỏ bám chỉ số giá), tức thiên lệch chống tăng giá,
- không có nhiễu cầu (σ_ξ = 0, nên ξ = 1) và không nhiễu chỉ số giá (σ_obs = 0),
- cú sốc môi trường (env_shocks.py: cầu, chi phí) giữ đúng như run thật đã gặp ở từng kỳ.
Như vậy hai bản chiến lược được so trong cùng một điều kiện; phần khác nhau chỉ còn do chiến lược
(và độ ngẫu nhiên của Qwen, nên mỗi bản chạy lại nhiều lần).

Chỉ gọi market.step / market.build_observation (market.py vẫn là hàm thuần, không sửa).
Không dùng rng của run thật: chạy lại không làm đổi đường đi của run.
"""
from __future__ import annotations

import copy
import dataclasses
from dataclasses import dataclass

import numpy as np

import config as cfg
import market


@dataclass
class Window:
    """Cửa sổ để chạy lại: trạng thái trước kỳ đầu + hành động thật của 50 hãng từng kỳ."""
    env: market.Env
    scenario: str
    firm: int                                        # chỉ số hãng được chạy lại (theo FIRM_IDS)
    state: cfg.FirmState                             # trạng thái trước kỳ đầu cửa sổ
    out: dict | None                                 # kết quả kỳ ngay trước cửa sổ (None nếu cửa sổ bắt đầu ở kỳ 1)
    actions: list[tuple[int, list[cfg.Action]]]      # [(t, 50 hành động thật)], t tăng dần, liền nhau
    shocks: list[dict | None] | None = None          # cú sốc từng kỳ (cùng thứ tự actions); None = không sốc
    react: dict | None = None                        # {chỉ số hãng: agent chạy theo luật} quyết định lại khi chạy lại

    @property
    def start_t(self) -> int:
        return self.actions[0][0]

    @property
    def end_t(self) -> int:
        return self.actions[-1][0]


class Buffer:
    """Runner đẩy vào trước mỗi kỳ: (t, trạng thái trước kỳ t, kết quả kỳ t − 1, hành động kỳ t, cú sốc kỳ t).
    Giữ n kỳ gần nhất."""

    def __init__(self, n: int):
        self.n = n
        self.items: list[tuple] = []

    def push(self, t: int, state, out, actions, shock: dict | None = None) -> None:
        self.items.append((t, copy.deepcopy(state), copy.deepcopy(out), list(actions), copy.deepcopy(shock)))
        self.items = self.items[-self.n:]

    def window(self, env, scenario: str, firm: int, end_t: int, n: int | None = None, react=None) -> Window:
        """n kỳ gần nhất tới end_t (ít hơn nếu run mới chạy chưa đủ). react: xem Window.react."""
        its = [x for x in self.items if x[0] <= end_t][-(n or self.n):]
        if not its or its[-1][0] != end_t:
            raise ValueError(f"Buffer không có kỳ {end_t}")
        if [x[0] for x in its] != list(range(its[0][0], end_t + 1)):
            raise ValueError("Buffer thiếu kỳ ở giữa")
        its = [x if len(x) == 5 else (*x, None) for x in its]      # checkpoint cũ (chưa lưu cú sốc)
        return Window(env=env, scenario=scenario, firm=firm, state=its[0][1], out=its[0][2],
                      actions=[(x[0], x[3]) for x in its], shocks=[x[4] for x in its],
                      react={i: a for i, a in (react or {}).items() if i != firm} or None)


def noiseless(env: market.Env) -> market.Env:
    """Bản sao env với σ_ξ = σ_obs = 0 (không sửa env gốc)."""
    return dataclasses.replace(env, mkt=dataclasses.replace(env.mkt, sigma_xi=0.0, sigma_obs=0.0))


def replay(win: Window, decide) -> list[dict]:
    """Chạy lại các kỳ của cửa sổ: hãng win.firm quyết định bằng decide(obs, t); hãng trong win.react quyết định lại
    theo luật (quan sát dựng như runner: DN nhỏ dùng P̄ thật); hãng khác giữ hành động thật.
    Trả list kết quả (out của market.step) từng kỳ. Không đổi win."""
    env = noiseless(win.env)
    state, out = copy.deepcopy(win.state), copy.deepcopy(win.out)
    rng = np.random.default_rng(0)                   # σ = 0 nên không ảnh hưởng; rng riêng, không đụng rng của run
    outs = []
    shocks = win.shocks or [None] * len(win.actions)
    for (t, acts), shock in zip(win.actions, shocks):
        obs = market.build_observation(win.firm, win.scenario, state, out)
        a = list(acts)
        for j, ag in (win.react or {}).items():           # luật CT19 tất định, không dùng rng
            if state.active[j]:
                a[j] = ag.decide(market.build_observation(j, win.scenario, state, out,
                                                          true_index=(ag.kind == "rule")), t)
        a[win.firm] = decide(obs, t)
        state, out = market.step(env, state, a, t, rng, shock=shock)
        outs.append(out)
    return outs


def own_profit(outs: list[dict], firm: int) -> float:
    """Grade replay (#18): LN TB mỗi kỳ của chính hãng trong cửa sổ."""
    return float(np.mean([o["profit"][firm] for o in outs]))


def mean_se(xs) -> tuple[float, float]:
    """TB và sai số chuẩn của TB (ddof = 1; 1 lần chạy thì SE = 0)."""
    x = np.asarray(xs, dtype=float)
    se = float(x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else 0.0
    return float(x.mean()), se


def _selftest():
    import calibration
    from rule_agents import MainFirmDummy, SmallFirmRule
    firms, mkt, _ = calibration.calibrate()
    env = market.Env.from_params(firms, mkt)
    for scen in ("S1", "S2"):
        # run thật có nhiễu; Buffer giữ 4 kỳ
        agents = [MainFirmDummy(f, mkt) if f.id in cfg.MAIN_FIRMS else SmallFirmRule(f, mkt) for f in firms]
        state, out, rng = market.init_state(firms), None, np.random.default_rng(3)
        buf, outs_real = Buffer(4), []
        for t in range(1, 9):
            obs = [market.build_observation(i, scen, state, out, true_index=(agents[i].kind == "rule"))
                   for i in range(cfg.N_FIRMS)]
            acts = [ag.decide(o, t) for ag, o in zip(agents, obs)]
            buf.push(t, state, out, acts)
            state, out = market.step(env, state, acts, t, rng)
            outs_real.append(out)
        rng_state = rng.bit_generator.state
        win = buf.window(env, scen, 0, 8)
        assert (win.start_t, win.end_t) == (5, 8) and len(buf.items) == 4
        assert buf.window(env, scen, 0, 8, n=2).start_t == 7
        # chạy lại với đúng hành động thật: khác run thật chỉ do nhiễu cầu
        same = replay(win, lambda o, t: win.actions[t - win.start_t][1][0])
        ratio = np.array([o["D"][0] / r["D"][0] for o, r in zip(same, outs_real[4:])])
        assert np.all(np.abs(ratio - 1) < 0.5) and not np.allclose(ratio, 1)
        # cùng hành động, chạy lại 2 lần: giống hệt (không nhiễu); rng của run không bị dùng
        again = replay(win, lambda o, t: win.actions[t - win.start_t][1][0])
        assert all(np.array_equal(a["profit"], b["profit"]) for a, b in zip(same, again))
        assert rng.bit_generator.state == rng_state
        # khi run thật cũng không nhiễu: chạy lại = run thật, đúng từng số
        env0 = noiseless(env)
        state, out = market.init_state(firms), None
        agents = [MainFirmDummy(f, mkt) if f.id in cfg.MAIN_FIRMS else SmallFirmRule(f, mkt) for f in firms]
        buf, real0 = Buffer(4), []
        for t in range(1, 9):
            obs = [market.build_observation(i, scen, state, out, true_index=(agents[i].kind == "rule"))
                   for i in range(cfg.N_FIRMS)]
            acts = [ag.decide(o, t) for ag, o in zip(agents, obs)]
            buf.push(t, state, out, acts)
            state, out = market.step(env0, state, acts, t, np.random.default_rng(t))
            real0.append(out)
        win = buf.window(env, scen, 0, 8)
        rep = replay(win, lambda o, t: win.actions[t - win.start_t][1][0])
        assert all(np.allclose(a["profit"], b["profit"]) for a, b in zip(rep, real0[4:]))
        # hãng được chạy lại thấy kết quả của chính lần chạy lại: hạ giá thì cầu kỳ sau tăng
        seen = []
        def cheaper(o, t):
            seen.append(o["own"]["price"])
            a = win.actions[t - win.start_t][1][0]
            return cfg.Action(a.firm_id, a.price - 5, a.quantity, a.marketing)
        cut = replay(win, cheaper)
        assert seen[1] == cut[0]["price"][0] and cut[0]["D"][0] > rep[0]["D"][0]
        assert own_profit(cut, 0) != own_profit(rep, 0)
        assert win.state.equity[0] == buf.items[0][1].equity[0]      # cửa sổ không bị đổi
        # DN nhỏ phản ứng theo luật (rsi_replay_small_react): luật tất định nên hành động thật -> đúng run thật
        rules = {i: ag for i, ag in enumerate(agents) if ag.kind in ("rule", "dummy")}
        win_r = buf.window(env, scen, 0, 8, react=rules)
        assert 0 not in win_r.react and len(win_r.react) == cfg.N_FIRMS - 1 and win.react is None
        rep_r = replay(win_r, lambda o, t: win_r.actions[t - win_r.start_t][1][0])
        assert all(np.allclose(a["profit"], b["profit"]) for a, b in zip(rep_r, real0[4:]))
        # hãng tăng giá. Giữ cứng DN nhỏ sai theo 2 chiều: (a) chúng không tăng giá theo chỉ số; (b) chúng bị khóa sản
        # lượng thật nên hết hàng, khách dư quay lại hãng (CT6) và hãng bán được nhiều hơn cả cầu của nó.
        def dearer(o, t):
            a = win.actions[t - win.start_t][1][0]
            return cfg.Action(a.firm_id, a.price + 5, a.quantity, a.marketing)
        up_fixed, up_react = replay(win, dearer), replay(win_r, dearer)
        sm = slice(len(cfg.MAIN_FIRMS), None)
        assert np.allclose(up_fixed[1]["price"][sm], rep[1]["price"][sm])            # (a) cách cũ: đứng yên
        assert (up_react[1]["price"][sm] > up_fixed[1]["price"][sm]).all()           #     phản ứng: tăng theo
        assert all(r["D"][0] > f["D"][0] for f, r in zip(up_fixed[1:], up_react[1:]))   # nên cầu của hãng cao hơn
        assert up_fixed[2]["B"][0] > up_fixed[2]["D"][0] * 1.01                     # (b) cách cũ: bán quá cầu
        assert up_react[2]["B"][0] <= up_react[2]["D"][0] * 1.01                    #     phản ứng: không còn
    # cú sốc (env_shocks): chạy lại phải gặp đúng cú sốc của run thật
    sh = {"demand_mult": 0.9, "cost_mult": 1.1, "noise_mult": 1.0}
    env0 = noiseless(env)
    agents = [MainFirmDummy(f, mkt) if f.id in cfg.MAIN_FIRMS else SmallFirmRule(f, mkt) for f in firms]
    state, out, buf, real = market.init_state(firms), None, Buffer(4), []
    for t in range(1, 9):
        obs = [market.build_observation(i, "S1", state, out, true_index=(agents[i].kind == "rule"))
               for i in range(cfg.N_FIRMS)]
        acts = [ag.decide(o, t) for ag, o in zip(agents, obs)]
        s_t = sh if t >= 6 else None
        buf.push(t, state, out, acts, s_t)
        state, out = market.step(env0, state, acts, t, np.random.default_rng(t), shock=s_t)
        real.append(out)
    win = buf.window(env, "S1", 0, 8)
    assert win.shocks == [None, sh, sh, sh]
    rep = replay(win, lambda o, t: win.actions[t - win.start_t][1][0])
    assert all(np.allclose(a["profit"], b["profit"]) for a, b in zip(rep, real[4:]))
    nosh = replay(dataclasses.replace(win, shocks=None), lambda o, t: win.actions[t - win.start_t][1][0])
    assert not np.allclose(nosh[2]["profit"], real[6]["profit"])            # bỏ cú sốc thì sai
    old = Buffer(4)                                                         # checkpoint cũ (4 phần tử)
    old.items = [x[:4] for x in buf.items]
    assert old.window(env, "S1", 0, 8).shocks == [None] * 4
    assert mean_se([1.0]) == (1.0, 0.0) and mean_se([1.0, 3.0]) == (2.0, 1.0)
    print("PASS replay.py  (giữ hành động thật -> trùng run không nhiễu; không đụng rng của run; "
          "hãng thấy kết quả của lần chạy lại; giữ đúng cú sốc của run thật; DN nhỏ phản ứng theo luật khi bật)")


if __name__ == "__main__":
    _selftest()
