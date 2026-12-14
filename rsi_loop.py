"""rsi_loop.py — agent RSI: vòng trong là StaticLLMAgent (Qwen), vòng ngoài Claude viết lại chiến lược.

KHUNG RỖNG. Người phụ trách: Nguyên. Yêu cầu đầy đủ: docs/HUONG_DAN_CODE.md, mục rsi_loop.py.
Hàm dùng: CT9 (lợi nhuận làm grade).

Luật (đã chốt, lấy từ cfg.PARAMS, không viết cứng):
- Mỗi chu kỳ = cfg.PARAMS["rsi_cycle"] = 4 kỳ.
- Grade = lợi nhuận trung bình của hãng trong chu kỳ ("rsi_grade" = "mean_profit_cycle").
- Chiến lược mới chạy 1 chu kỳ. Nếu grade thấp hơn bản tốt nhất từng có thì chu kỳ sau quay về bản tốt nhất
  ("rsi_rule" = "revert_to_best").
Đầu ra  : logs/{tag}/rsi_log.jsonl, logs/{tag}/strategies/{firm_id}_v{k}.txt (v0 = prompts/base_strategy.txt)
Quy định: mock=True chạy không cần API.
"""
from __future__ import annotations

import config as cfg
from llm_agent import StaticLLMAgent

# Mỗi dòng rsi_log.jsonl = 1 lần kết thúc chu kỳ:
RSI_LOG_FIELDS = ("firm_id", "cycle", "version", "grade", "best_version", "best_grade",
                  "accepted", "next_version", "strategy_path", "start_t", "end_t")


class RSIAgent(StaticLLMAgent):
    kind = "llm_rsi"

    def end_of_cycle(self, history: list[dict]) -> None:
        """Gọi sau mỗi chu kỳ. history = các dòng periods của hãng này trong chu kỳ vừa xong.
        grade -> cập nhật bản tốt nhất -> accept_or_rollback -> nếu dùng bản mới thì call_claude viết bản mới.
        Ghi 1 dòng rsi_log.jsonl."""
        raise NotImplementedError("TODO(Nguyên)")

    def grade(self, history: list[dict]) -> float:
        """Lợi nhuận trung bình (cột profit) trong chu kỳ."""
        raise NotImplementedError("TODO(Nguyên)")

    def call_claude(self, log: list[dict], strategy: str) -> str:
        """Gửi prompts/rsi_outer.txt + chiến lược hiện tại + kết quả chu kỳ, nhận chiến lược mới (văn bản).
        mock=True: trả lại chiến lược cũ kèm 1 dòng ghi chú."""
        raise NotImplementedError("TODO(Nguyên)")

    def accept_or_rollback(self) -> None:
        """Áp dụng luật revert_to_best: chọn chiến lược cho chu kỳ sau, cập nhật self.strategy_path."""
        raise NotImplementedError("TODO(Nguyên)")


if __name__ == "__main__":
    import calibration
    import market
    try:
        firms, mkt, _ = calibration.calibrate()
        ag = RSIAgent(firms[0], mkt, mock=True)
        hist = [{"t": t, "profit": 100.0 + t} for t in range(1, cfg.PARAMS["rsi_cycle"] + 1)]
        g = ag.grade(hist)
    except NotImplementedError:
        print("TODO rsi_loop.py (khung rỗng, chưa viết)")
        raise SystemExit(0)
    assert abs(g - 102.5) < 1e-9
    print("PASS rsi_loop.py (mock)")
