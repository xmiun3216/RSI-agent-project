"""llm_agent.py — agent tĩnh: Qwen ra quyết định mỗi kỳ theo prompt cố định.

KHUNG RỖNG. Người phụ trách: Nguyên. Yêu cầu đầy đủ: docs/HUONG_DAN_CODE.md, mục llm_agent.py.
Hàm dùng: CT20 (nội dung quan sát), CT23 (biên; gọi lại tối đa cfg.PARAMS["max_retries"] lần).

Đầu vào : obs từ market.build_observation (cấu trúc S1/S2 ghi trong HUONG_DAN_CODE.md), prompts/base_strategy.txt
Đầu ra  : cfg.Action mỗi kỳ; logs/{tag}/llm_calls.jsonl; logs/{tag}/memory/{firm_id}.jsonl
Quy định: thay được MainFirmDummy mà không sửa market.py/run_experiment.py; mock=True chạy không cần API.
"""
from __future__ import annotations

import config as cfg
from rule_agents import Agent

# Trả lời của LLM phải là đúng 1 object JSON có các khóa này (parse() kiểm tra):
RESPONSE_KEYS = ("price", "quantity", "marketing", "PLANS", "INSIGHTS")
# Mỗi dòng llm_calls.jsonl là 1 lần gọi, các trường:
LLM_CALL_FIELDS = ("t", "firm_id", "attempt", "prompt", "response", "parsed", "error",
                   "tokens_in", "tokens_out", "latency_s", "model")


class StaticLLMAgent(Agent):
    kind = "llm_static"

    def __init__(self, fp: cfg.FirmParams, mkt: cfg.MarketParams,
                 strategy_path=cfg.PROMPTS_DIR / "base_strategy.txt", mock: bool = False):
        super().__init__(fp, mkt)
        self.strategy_path, self.mock = strategy_path, mock
        self.memory = {"PLANS": "", "INSIGHTS": ""}

    def build_prompt(self, obs: dict, memory: dict, strategy: str) -> str:
        """Ghép chiến lược + obs (chỉ những gì obs có; S2 không có rivals) + memory thành prompt."""
        raise NotImplementedError("TODO(Nguyên)")

    def call_qwen(self, prompt: str) -> str:
        """Gọi Qwen, trả chuỗi trả lời. mock=True: trả JSON hợp lệ cố định (giữ giá 100, q = sales, m = m0)."""
        raise NotImplementedError("TODO(Nguyên)")

    def parse(self, response: str) -> tuple[cfg.Action, dict]:
        """Đọc JSON có đủ RESPONSE_KEYS -> (Action, {"PLANS", "INSIGHTS"}). Sai định dạng thì raise ValueError."""
        raise NotImplementedError("TODO(Nguyên)")

    def decide(self, obs: dict, t: int) -> cfg.Action:
        """build_prompt -> call_qwen -> parse; lỗi thì gọi lại, tối đa cfg.PARAMS["max_retries"] lần,
        quá thì raise RuntimeError (run dừng, log lỗi). Ghi mỗi lần gọi vào llm_calls.jsonl.
        Trả self._bound(p, q, m, obs) để giữ trong biên CT23."""
        raise NotImplementedError("TODO(Nguyên)")


if __name__ == "__main__":
    import calibration
    import market
    try:
        firms, mkt, _ = calibration.calibrate()
        st = market.init_state(firms)
        ag = StaticLLMAgent(firms[0], mkt, mock=True)
        a = ag.decide(market.build_observation(0, "S1", st, None), 1)
    except NotImplementedError:
        print("TODO llm_agent.py (khung rỗng, chưa viết)")
        raise SystemExit(0)
    assert isinstance(a, cfg.Action) and a.firm_id == firms[0].id
    assert mkt.p_min <= a.price <= mkt.p_max and 0 <= a.quantity <= firms[0].K and a.marketing >= 0
    print("PASS llm_agent.py (mock)")
