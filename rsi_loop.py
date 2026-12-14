"""rsi_loop.py — agent RSI: vòng trong Qwen, vòng ngoài Claude (Nguyên).

KHUNG RỖNG cho GĐ1: giai đoạn 1 không dùng file này. Nguyên viết ở GĐ2.
Hàm dùng: CT9 (lợi nhuận làm grade).
"""
from __future__ import annotations

from llm_agent import StaticLLMAgent


class RSIAgent(StaticLLMAgent):
    kind = "llm_rsi"

    def end_of_cycle(self, history) -> None:
        raise NotImplementedError  # TODO(Nguyên)

    def grade(self, history) -> float:
        raise NotImplementedError  # TODO(Nguyên)

    def call_claude(self, log, strategy: str) -> str:
        raise NotImplementedError  # TODO(Nguyên)

    def accept_or_rollback(self) -> None:
        raise NotImplementedError  # TODO(Nguyên)


if __name__ == "__main__":
    print("SKIP rsi_loop.py (khung rỗng, GĐ2)")
