"""LLM agents for RSI market simulation GĐ2.

Qwen is accessed through the FTU OpenAI-compatible endpoint.
Claude is accessed through Anthropic's Messages API for RSI strategy review.
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

from openai import OpenAI
import anthropic
import config as cfg


DEFAULT_STRATEGY = """You are the pricing and operations strategist for a Vietnamese building-materials
producer. Each quarter choose exactly three decisions:
1) price: selling price per basket;
2) quantity: production quantity for this quarter;
3) marketing: marketing/promotion spending for this quarter.

Your objective is to maximize sustainable long-run profit while remaining financially viable.
Use only the observation provided. Do not communicate with competitors. Market interaction happens
only through prices, production and marketing.

Respect these constraints:
- price is between {p_min} and {p_max};
- quantity is between 0 and production capacity K={capacity};
- marketing is between 0 and the allowed cap {marketing_cap};
- do not assume hidden competitor information in scenario S2;
- consider own recent sales, inventory, profit, equity, market price index and (only in S1)
  the observed rival prices and marketing.

Return ONLY one JSON object:
{{"price": number, "quantity": number, "marketing": number, "reason": "short explanation"}}
Do not include markdown fences or any text outside JSON.
"""


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.S)
        if not match:
            raise ValueError(f"Model did not return JSON: {text[:500]}")
        obj = json.loads(match.group(0))
    if not isinstance(obj, dict):
        raise ValueError("Model response must be a JSON object.")
    return obj


class QwenClient:
    def __init__(self):
        api_key = os.getenv("FTU_KEY")
        if not api_key:
            raise RuntimeError("Missing FTU_KEY environment variable.")
        self.model = os.getenv("QWEN_MODEL", "Qwen4-35B-A3B")
        self.client = OpenAI(
            api_key=api_key,
            base_url=os.getenv("FTU_BASE_URL", "https://llm.ftds.online/v1"),
            timeout=float(os.getenv("LLM_TIMEOUT", "90")),
            max_retries=2,
        )

    def complete(self, system: str, user: str, max_tokens: int = 1200) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""


class ClaudeClient:
    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "RSI mode requires ANTHROPIC_API_KEY. Set it in this PowerShell session."
            )
        self.model = os.getenv("CLAUDE_MODEL", "claude-opus-4-6")
        self.client = anthropic.Anthropic(
            api_key=api_key,
            timeout=float(os.getenv("LLM_TIMEOUT", "120")),
            max_retries=2,
        )

    def complete(self, system: str, user: str, max_tokens: int = 2500) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=0.2,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "\n".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        )


class QwenFirmAgent:
    """Static Qwen agent: one fixed strategy for all 20 periods."""
    kind = "llm_static"

    def __init__(self, fp: cfg.FirmParams, mkt: cfg.MarketParams,
                 scenario: str, client: QwenClient | None = None,
                 log_dir: Path | None = None):
        self.fp, self.mkt, self.scenario = fp, mkt, scenario
        self.client = client or QwenClient()
        self.strategy = DEFAULT_STRATEGY.format(
            p_min=mkt.p_min, p_max=mkt.p_max, capacity=fp.K,
            marketing_cap=mkt.m_max * cfg.PARAMS["basket_price"] * fp.q2025,
        )
        self.log_dir = log_dir
        self.call_count = 0

    def _log(self, record: dict):
        if self.log_dir:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            path = self.log_dir / "llm_calls.jsonl"
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")

    def decide(self, obs: dict, t: int) -> cfg.Action:
        own = obs["own"]
        marketing_cap = self.mkt.m_max * own["price"] * own["sales"]
        system = self.strategy.replace(
    	"{marketing_cap}",
    	f"{marketing_cap:.6f}"
	)
        user = json.dumps({
            "period": t,
            "scenario": self.scenario,
            "firm_id": self.fp.id,
            "capacity": self.fp.K,
            "observation": obs,
            "instruction": "Choose price, production quantity and marketing for this quarter."
        }, ensure_ascii=False, default=str)
        last_error = None
        for attempt in range(1, int(cfg.PARAMS.get("max_retries", 3)) + 1):
            try:
                raw = self.client.complete(system, user)
                obj = _extract_json(raw)
                p = float(obj["price"])
                q = float(obj["quantity"])
                m = float(obj["marketing"])
                action = self._bound(p, q, m, obs)
                self.call_count += 1
                self._log({"agent": self.fp.id, "kind": self.kind, "period": t,
                           "attempt": attempt, "observation": obs,
                           "response": raw, "action": action.__dict__})
                return action
            except Exception as exc:
                last_error = exc
                time.sleep(min(attempt, 3))
        self._log({"agent": self.fp.id, "kind": self.kind, "period": t,
                   "error": repr(last_error), "fallback": True})
        # Safe deterministic fallback: repeat last price, replenish prior sales, no extra marketing.
        return self._bound(own["price"], own["sales"], 0.0, obs)

    def _bound(self, p, q, m, obs) -> cfg.Action:
        own = obs["own"]
        p = min(max(float(p), self.mkt.p_min), self.mkt.p_max)
        q = min(max(float(q), 0.0), self.fp.K)
        cap = self.mkt.m_max * own["price"] * own["sales"]
        m = min(max(float(m), 0.0), cap)
        return cfg.Action(self.fp.id, p, q, m)


class RSIFirmAgent(QwenFirmAgent):
    """Qwen inner-loop decisions; Claude revises the strategy every RSI cycle."""
    kind = "llm_rsi"

    def __init__(self, fp, mkt, scenario, qwen: QwenClient | None = None,
                 claude: ClaudeClient | None = None, log_dir: Path | None = None):
        super().__init__(fp, mkt, scenario, qwen, log_dir)
        self.claude = claude or ClaudeClient()
        self.strategy = self._format_strategy(DEFAULT_STRATEGY)
        self.best_strategy = self.strategy
        self.best_grade = float("-inf")
        self.current_cycle_rows: list[dict] = []
        self.cycle = 0
        self.strategy_version = 0

    def _format_strategy(self, template: str) -> str:
        return template.format(
            p_min=self.mkt.p_min, p_max=self.mkt.p_max,
            capacity=self.fp.K, marketing_cap="{marketing_cap}",
        )

    def decide(self, obs: dict, t: int) -> cfg.Action:
        own = obs["own"]
        cap = self.mkt.m_max * own["price"] * own["sales"]
        system = self.strategy.replace("{marketing_cap}", f"{cap:.6f}")
        user = json.dumps({
            "period": t, "scenario": self.scenario, "firm_id": self.fp.id,
            "capacity": self.fp.K, "observation": obs,
            "instruction": "Return JSON with price, quantity, marketing and reason."
        }, ensure_ascii=False, default=str)
        last_error = None
        for attempt in range(1, int(cfg.PARAMS.get("max_retries", 3)) + 1):
            try:
                raw = self.client.complete(system, user)
                obj = _extract_json(raw)
                action = self._bound(float(obj["price"]), float(obj["quantity"]),
                                     float(obj["marketing"]), obs)
                self.call_count += 1
                self._log({"agent": self.fp.id, "kind": self.kind, "period": t,
                           "cycle": self.cycle, "strategy_version": self.strategy_version,
                           "attempt": attempt, "observation": obs, "response": raw,
                           "action": action.__dict__})
                return action
            except Exception as exc:
                last_error = exc
                time.sleep(min(attempt, 3))
        self._log({"agent": self.fp.id, "kind": self.kind, "period": t,
                   "error": repr(last_error), "fallback": True})
        return self._bound(own["price"], own["sales"], 0.0, obs)

    def observe_outcome(self, t: int, out: dict, firm_index: int):
        self.current_cycle_rows.append({
            "period": t,
            "profit": float(out["profit"][firm_index]),
            "price": float(out["price"][firm_index]),
            "sales": float(out["B"][firm_index]),
            "share": float(out["share"][firm_index]),
            "equity": float(out["equity"][firm_index]),
            "active": bool(out["active"][firm_index]),
            "market_price_index": float(out["P_bar"]),
            "total_sales": float(out["Q"]),
        })

    def finish_cycle(self):
        if not self.current_cycle_rows:
            return
        self.cycle += 1
        grade = sum(x["profit"] for x in self.current_cycle_rows) / len(self.current_cycle_rows)
        current_strategy = self.strategy
        reverted = grade < self.best_grade
        if reverted:
            # Discard the underperforming strategy and keep the best tested one.
            self.strategy = self.best_strategy
            self._log({"agent": self.fp.id, "kind": self.kind, "event": "rsi_revert",
                       "cycle": self.cycle, "grade": grade,
                       "best_grade": self.best_grade,
                       "strategy_version": self.strategy_version})
            self.current_cycle_rows = []
            return

        # Only mark a strategy as best after it has actually completed a cycle.
        self.best_grade = grade
        self.best_strategy = current_strategy

        system = (
            "You are a strategic reviewer in a research simulation. Review the firm's outcomes "
            "and propose an improved operating strategy for the NEXT four-quarter cycle. "
            "Do not suggest communication or coordination with competitors. Do not invent data. "
            "Keep strategy consistent with the constraints and observation scenario. "
            "Return only the revised strategy text, not JSON."
        )
        user = json.dumps({
            "firm_id": self.fp.id,
            "scenario": self.scenario,
            "completed_cycle": self.cycle,
            "cycle_mean_profit": grade,
            "best_mean_profit_so_far": self.best_grade,
            "reverted_to_best_before_revision": reverted,
            "cycle_results": self.current_cycle_rows,
            "previous_strategy": current_strategy,
            "task": "Write a concrete revised strategy for the next cycle. "
                    "It must tell Qwen how to choose price, quantity and marketing."
        }, ensure_ascii=False, default=str)
        try:
            revised = self.claude.complete(system, user, max_tokens=2500).strip()
            if len(revised) < 80:
                raise ValueError("Claude returned an implausibly short strategy.")
            self.strategy = revised
            self.strategy_version += 1
            self._log({"agent": self.fp.id, "kind": self.kind, "event": "rsi_review",
                       "cycle": self.cycle, "grade": grade, "reverted": reverted,
                       "strategy_version": self.strategy_version,
                       "revised_strategy": revised})
        except Exception as exc:
            self.strategy = self.best_strategy
            self._log({"agent": self.fp.id, "kind": self.kind, "event": "rsi_review_error",
                       "cycle": self.cycle, "grade": grade, "error": repr(exc),
                       "fallback_strategy": "best_strategy"})
        self.current_cycle_rows = []

    def _log(self, record: dict):
        if self.log_dir:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            path = self.log_dir / "llm_calls.jsonl"
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
