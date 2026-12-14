"""llm_agent.py — agent tĩnh dùng Qwen (Nguyên).

KHUNG RỖNG cho GĐ1: giai đoạn 1 không dùng file này. Nguyên viết ở GĐ2.
Hàm dùng: CT20 (nội dung quan sát), CT23 (biên, gọi lại tối đa 10 lần).
"""
from __future__ import annotations

import config as cfg
from rule_agents import Agent


class StaticLLMAgent(Agent):
    kind = "llm_static"

    def __init__(self, fp, mkt, strategy_path=cfg.PROMPTS_DIR / "base_strategy.txt", mock=False):
        super().__init__(fp, mkt)
        self.strategy_path, self.mock = strategy_path, mock
        self.memory = {"PLANS": "", "INSIGHTS": ""}

    def build_prompt(self, obs: dict, memory: dict, strategy: str) -> str:
        raise NotImplementedError  # TODO(Nguyên)

    def call_qwen(self, prompt: str) -> str:
        raise NotImplementedError  # TODO(Nguyên): retry ≤ cfg.PARAMS["max_retries"], ghi llm_calls.jsonl

    def parse(self, response: str) -> tuple[cfg.Action, dict]:
        raise NotImplementedError  # TODO(Nguyên)

    def decide(self, obs: dict, t: int) -> cfg.Action:
        raise NotImplementedError  # TODO(Nguyên)


if __name__ == "__main__":
    print("SKIP llm_agent.py (khung rỗng, GĐ2)")
