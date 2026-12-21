"""rsi_loop.py — agent tự cải thiện RSI, vòng ngoài (Nguyên). GĐ2.

Hàm dùng: CT9 (lợi nhuận kỳ, dùng làm grade), CT20 (thông tin agent thấy), CT23 (gọi lại tối đa max_retries).

Luật (lấy từ cfg.PARAMS, không viết cứng): chu kỳ rsi_cycle kỳ; grade = lợi nhuận trung bình chu kỳ;
chiến lược mới chạy 1 chu kỳ; nếu grade thấp hơn bản tốt nhất từng có thì chu kỳ sau quay về bản tốt nhất.

Cách cài đặt luật:
- Sau mỗi chu kỳ, bản vừa chạy (version) được đánh giá bằng grade.
- Bản mới viết mà grade thấp hơn best_grade: bị loại; chu kỳ sau chạy lại best_version, KHÔNG gọi Claude.
- Bản đã là best_version (chạy lại) không bị loại; bản mới viết có grade >= best_grade thì thành best.
- Bản được giữ (accepted) thì Claude viết lại từ chính bản đó; bản viết lại chạy chu kỳ sau.
- Sau chu kỳ cuối (end_t >= T) chỉ ghi grade, không gọi Claude (bản viết lại không còn kỳ nào để chạy).

Luật mới (nhóm chốt 16/12/2026 theo REVIEW_GD23_RUN.md, mục A2; cfg.PARAMS):
- rsi_grade = "relative_small_mean": grade = LN TB của hãng − LN TB của 1 DN nhỏ cùng chu kỳ, trong cùng run
  (runner ghi cột small_mean_profit vào history). Bỏ được cú sốc chung (mùa vụ, nhiễu cầu cả thị trường).
- rsi_rule = "rewrite_from_best": best_grade = TB grade các lần chạy của bản tốt nhất (không lấy max);
  bản mới có grade < best_grade thì bị loại và Claude viết NGAY bản khác từ bản tốt nhất (không có chu kỳ
  chạy lại); bản mới có grade >= best_grade thì thành bản tốt nhất và Claude viết tiếp từ nó.
  Cách cũ ("mean_profit_cycle", "revert_to_best") vẫn giữ để so sánh.

Khởi tạo: RSIAgent(fp, mkt, *, log_dir=None, mock=False, client=None, claude_client=None).
  claude_client(prompt) -> {"text", "tokens_in", "tokens_out", "model"}; thay cho API Claude thật (dùng khi test).
  None và mock=False: tự tạo client Claude từ cfg.LLM (khóa lấy từ biến môi trường cfg.LLM["claude_key_env"]).
Runner gọi end_of_cycle(history) sau mỗi rsi_cycle kỳ; history = list dict các dòng periods.csv của hãng này
trong chu kỳ (DataFrame cũng được).
"""
from __future__ import annotations

import re
import time
from pathlib import Path

import config as cfg
from llm_agent import StaticLLMAgent, _fmt, append_jsonl, make_claude_client

OUTER_TOKENS = {"<<VERSION>>", "<<STRATEGY>>", "<<START_T>>", "<<END_T>>", "<<RESULTS>>",
                "<<GRADE>>", "<<BEST_VERSION>>", "<<BEST_GRADE>>", "<<GRADE_DEF>>", "<<NOTE>>"}
GRADES = ("mean_profit_cycle", "relative_small_mean")
RULES = ("revert_to_best", "rewrite_from_best")
REQUIRED_IN_STRATEGY = ("price", "quantity", "marketing", "PLANS", "INSIGHTS", "JSON")
BAD_STOP = ("max_tokens", "refusal")       # stop_reason của Claude khiến chiến lược không dùng được
LOG_FIELDS = ("firm_id", "cycle", "version", "grade", "best_version", "best_grade",
              "accepted", "next_version", "rewrite_base", "strategy_path", "start_t", "end_t")


def _as_rows(history) -> list[dict]:
    return history.to_dict("records") if hasattr(history, "to_dict") else list(history)


def _clean_strategy(text) -> str:
    """Bỏ rào ``` bao quanh nếu có."""
    s = text.strip() if isinstance(text, str) else ""
    m = re.fullmatch(r"```[a-zA-Z]*\n(.*)\n```", s, flags=re.S)
    return (m.group(1) if m else s).strip()


def check_strategy(text: str, mkt=None) -> str | None:
    """Lý do chiến lược mới không hợp lệ (None nếu hợp lệ): phải còn nói đủ định dạng trả lời
    và (nếu có mkt) còn giữ nguyên biên CT23 (p_min, p_max, m_max)."""
    if not text:
        return "chiến lược rỗng"
    missing = [k for k in REQUIRED_IN_STRATEGY if k not in text]
    if missing:
        return f"thiếu các từ khóa định dạng: {missing}"
    if mkt is not None:
        bounds = [f"{mkt.p_min:g}", f"{mkt.p_max:g}", f"{mkt.m_max * 100:g}%"]
        lost = [b for b in bounds if b not in text]
        if lost:
            return f"thiếu hoặc đổi biên CT23: {lost}"
    return None


class RSIAgent(StaticLLMAgent):
    """Agent RSI: vòng trong như StaticLLMAgent (Qwen), vòng ngoài viết lại chiến lược (Claude). CT9."""
    kind = "llm_rsi"

    def __init__(self, fp, mkt, *, log_dir=None, mock: bool = False, client=None, claude_client=None):
        if cfg.PARAMS["rsi_grade"] not in GRADES or cfg.PARAMS["rsi_rule"] not in RULES:
            raise NotImplementedError(f"RSIAgent chỉ cài rsi_grade trong {GRADES}, rsi_rule trong {RULES}")
        super().__init__(fp, mkt, log_dir=log_dir, mock=mock, client=client)
        self.claude_client = claude_client
        self.versions: dict[int, str] = {0: self.strategy}      # v0 = base_strategy.txt (đã điền biên)
        self.version = 0                                         # bản đang chạy
        self.best_version: int | None = None
        self.best_grade: float | None = None
        self.grades: dict[int, list[float]] = {}                 # mọi grade của từng bản (rewrite_from_best lấy TB)
        self.cycle = 0
        self.rsi_log: list[dict] = []
        self._s1 = False                                         # đã thấy đối thủ trong obs => S1
        self._outer_base = 0                                     # bản làm gốc cho lần viết lại gần nhất
        self._write_strategy(0)

    # ---- tệp chiến lược
    def _strategy_path(self, k: int) -> str:
        return f"strategies/{self.fp.id}_v{k}.txt"

    def _write_strategy(self, k: int) -> None:
        if self.log_dir is not None:
            p = self.log_dir / self._strategy_path(k)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(self.versions[k], encoding="utf-8")

    # ---- vòng trong
    def decide(self, obs, t):
        self._s1 = self._s1 or ("rivals" in obs)
        return super().decide(obs, t)

    # ---- vòng ngoài
    def grade(self, history) -> float:
        """CT9: grade = lợi nhuận TB của chu kỳ (mean_profit_cycle), trừ thêm LN TB của 1 DN nhỏ cùng chu kỳ
        nếu rsi_grade = relative_small_mean (cột small_mean_profit do runner ghi)."""
        rows = _as_rows(history)
        if not rows:
            raise ValueError("history rỗng")
        g = sum(float(r["profit"]) for r in rows) / len(rows)
        if cfg.PARAMS["rsi_grade"] == "relative_small_mean":
            if any("small_mean_profit" not in r for r in rows):
                raise KeyError("rsi_grade = relative_small_mean cần cột small_mean_profit trong history")
            g -= sum(float(r["small_mean_profit"]) for r in rows) / len(rows)
        return float(g)

    def accept_or_rollback(self, version: int, grade: float) -> bool:
        """CT9: cập nhật bản tốt nhất. True = giữ; False = loại.
        revert_to_best: chạy lại bản tốt nhất lấy max; rewrite_from_best: lấy TB các lần chạy."""
        self.grades.setdefault(version, []).append(grade)
        if cfg.PARAMS["rsi_rule"] == "rewrite_from_best":
            if self.best_version is None or version == self.best_version:
                self.best_version = version
                self.best_grade = sum(self.grades[version]) / len(self.grades[version])
                return True
            if grade >= self.best_grade:
                self.best_version, self.best_grade = version, grade
                return True
            return False
        if self.best_version is None:
            self.best_version, self.best_grade = version, grade
            return True
        if version == self.best_version:                # chạy lại bản tốt nhất: không bị loại
            self.best_grade = max(self.best_grade, grade)
            return True
        if grade >= self.best_grade:                    # chỉ "thấp hơn" mới bị loại
            self.best_version, self.best_grade = version, grade
            return True
        return False

    def _build_outer_prompt(self, rows, version, grade, start_t, end_t, base=None) -> str:
        """base = bản đưa cho Claude viết lại (mặc định = bản vừa chạy). Khác bản vừa chạy khi bản đó bị loại
        (rewrite_from_best): Claude thấy bản tốt nhất, kèm kết quả và grade của bản vừa thua."""
        tpl = (Path(cfg.PROMPTS_DIR) / "rsi_outer.txt").read_text(encoding="utf-8")
        assert set(re.findall(r"<<[A-Z_]+>>", tpl)) <= OUTER_TOKENS, "rsi_outer.txt có token lạ"
        idx_key = "P_bar" if self._s1 else "P_tilde"        # đúng chỉ số giá agent thấy (CT20)
        base = version if base is None else base
        lines = [f"Quarter {int(r['t'])}: price {_fmt(r['price'], 2)}; produced {_fmt(r['quantity'])}; "
                 f"marketing {_fmt(r['marketing'])}; demand {_fmt(r.get('D'))}; sold {_fmt(r['B'])}; "
                 f"inventory {_fmt(r['I'])}; "
                 f"profit {_fmt(r['profit'])}; equity {_fmt(r['equity'])}; "
                 f"market price index {_fmt(r.get(idx_key), 2)}; total market sales {_fmt(r.get('Q'))}"
                 for r in rows]
        if cfg.PARAMS["rsi_grade"] == "relative_small_mean":
            gdef = ("average profit per quarter of your firm minus the average profit per quarter of one "
                    "typical small firm in the same market and the same quarters (VND); this removes market-wide "
                    "ups and downs such as seasons")
        else:
            gdef = "average profit per quarter, VND"
        note = "" if base == version else (
            f"The results above come from version {version}, which scored below the best version so far "
            f"(version {base}). The strategy shown at the top is version {base}: write an improved version of it, "
            f"using what the results of version {version} tell you.")
        text = tpl
        for tok, val in (("<<VERSION>>", str(base)), ("<<START_T>>", str(start_t)),
                         ("<<END_T>>", str(end_t)), ("<<GRADE>>", _fmt(grade)),
                         ("<<BEST_VERSION>>", str(self.best_version)), ("<<BEST_GRADE>>", _fmt(self.best_grade)),
                         ("<<GRADE_DEF>>", gdef), ("<<NOTE>>", note)):
            text = text.replace(tok, val)
        # chiến lược và kết quả thay sau cùng để nội dung của chúng không bị coi là token
        return text.replace("<<STRATEGY>>", self.versions[base]).replace("<<RESULTS>>", "\n".join(lines))

    def call_claude(self, prompt: str) -> dict:
        """CT23: gọi Claude viết chiến lược mới. Trả {"text", "tokens_in", "tokens_out", "model"}."""
        if self.mock:
            k = max(self.versions) + 1
            text = self.versions[self._outer_base] + f"\n\n[mock revision {k}]"
            return {"text": text, "tokens_in": 0, "tokens_out": 0, "model": "mock"}
        if self.claude_client is None:
            self.claude_client = make_claude_client()     # tạo 1 lần từ cfg.LLM; thiếu khóa thì RuntimeError
        resp = self.claude_client(prompt)
        if not isinstance(resp, dict) or "text" not in resp:
            raise TypeError("claude_client phải trả dict có khóa 'text'")
        return resp

    def _rewrite(self, prompt: str, end_t: int) -> str:
        """Gọi Claude viết chiến lược mới; gọi lại nếu chiến lược không còn đúng định dạng (CT23)."""
        n_attempts = 1 + cfg.PARAMS["max_retries"]
        err = None
        for attempt in range(1, n_attempts + 1):
            t0 = time.perf_counter()
            resp = self.call_claude(prompt)
            latency = time.perf_counter() - t0
            text = _clean_strategy(resp.get("text"))
            stop = resp.get("stop_reason")
            if stop in BAD_STOP:                    # chiến lược bị cắt hoặc bị từ chối: không dùng, gọi lại
                err = f"Claude dừng vì {stop} (claude_max_tokens = {cfg.LLM['claude_max_tokens']})"
            else:
                err = check_strategy(text, self.mkt)
            self._log_call(end_t, attempt, prompt, resp, None if err else {"strategy_chars": len(text)},
                           err, latency)
            if err is None:
                return text
        raise RuntimeError(f"{self.fp.id} sau kỳ {end_t}: Claude trả chiến lược sai định dạng "
                           f"{n_attempts} lần. Lỗi cuối: {err}")

    def end_of_cycle(self, history) -> dict:
        """CT9: chấm chu kỳ vừa xong, quyết định bản chạy chu kỳ sau. Trả dòng rsi_log."""
        rows = _as_rows(history)
        grade = self.grade(rows)
        start_t, end_t = int(min(r["t"] for r in rows)), int(max(r["t"] for r in rows))
        ran = self.version
        self.cycle += 1
        accepted = self.accept_or_rollback(ran, grade)
        gone = self.exited or not bool(rows[-1].get("active", True))   # CT10: hãng đã rời thị trường
        rewrite_base = None
        if end_t >= cfg.T or gone:
            next_version = None                                    # không còn kỳ nào (hoặc hãng đã rời) để chạy bản mới
        elif accepted or cfg.PARAMS["rsi_rule"] == "rewrite_from_best":
            base = ran if accepted else self.best_version          # bị loại: viết ngay từ bản tốt nhất
            self._outer_base = rewrite_base = base
            text = self._rewrite(self._build_outer_prompt(rows, ran, grade, start_t, end_t, base), end_t)
            next_version = max(self.versions) + 1
            self.versions[next_version] = text
            self._write_strategy(next_version)
        else:
            next_version = self.best_version                       # quay về bản tốt nhất
        if next_version is not None:
            self.version, self.strategy = next_version, self.versions[next_version]
        rec = {"firm_id": self.fp.id, "cycle": self.cycle, "version": ran, "grade": grade,
               "best_version": self.best_version, "best_grade": self.best_grade,
               "accepted": accepted, "next_version": next_version,
               "rewrite_base": rewrite_base,
               "strategy_path": self._strategy_path(ran), "start_t": start_t, "end_t": end_t}
        self.rsi_log.append(rec)
        if self.log_dir is not None:
            append_jsonl(self.log_dir / "rsi_log.jsonl", rec)
        return rec


# ------------------------------------------------------------------ tự kiểm tra
def _row(t, profit, **kw):
    r = {"t": t, "firm_id": "HT1", "kind": "llm_rsi", "price": 100.0, "quantity": 10.0, "marketing": 1.0,
         "D": 10.0, "B": 10.0, "I": 0.0, "profit": float(profit), "equity": 1000.0, "active": True,
         "share": 0.1, "p_nash": 100.0, "P_bar": 100.0, "P_tilde": 99.0, "Q": 500.0, "CS": 1.0}
    r.update(kw)
    return r


def _cycle(t0, profits):
    return [_row(t0 + i, p) for i, p in enumerate(profits)]


def _selftest_old():
    """Luật cũ (mean_profit_cycle, revert_to_best, T = 20): giữ để chắc cách cũ vẫn đúng."""
    import json
    import tempfile
    import numpy as np
    import pandas as pd
    import calibration
    from llm_agent import _simulate
    from rule_agents import MainFirmDummy

    firms, mkt, _ = calibration.calibrate()
    fp = firms[0]
    jl = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]

    # --- grade: lợi nhuận 101..104 = 102,5; DataFrame cũng được; rỗng báo lỗi
    ag = RSIAgent(fp, mkt, mock=True)
    assert ag.grade(_cycle(1, [101, 102, 103, 104])) == 102.5
    assert ag.grade(pd.DataFrame(_cycle(1, [101, 102, 103, 104]))) == 102.5
    try:
        ag.grade([])
        raise AssertionError
    except ValueError:
        pass

    # --- call_claude (mock) gọi được ngay sau khi khởi tạo, chưa cần end_of_cycle
    assert RSIAgent(fp, mkt, mock=True).call_claude("x")["text"].startswith(RSIAgent(fp, mkt, mock=True).versions[0])

    # --- luật chấm và quay về bản tốt nhất (history tổng hợp)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        ag = RSIAgent(fp, mkt, log_dir=d, mock=True)
        v0 = ag.versions[0]
        assert (d / "strategies/HT1_v0.txt").read_text(encoding="utf-8") == v0 and "<<" not in v0
        r1 = ag.end_of_cycle(_cycle(1, [100] * 4))            # v0: best đầu tiên -> giữ, viết v1
        assert (r1["version"], r1["accepted"], r1["next_version"], r1["best_version"]) == (0, True, 1, 0)
        assert ag.version == 1 and ag.strategy == ag.versions[1] != v0
        r2 = ag.end_of_cycle(_cycle(5, [90] * 4))             # v1 thấp hơn best -> loại, quay về v0, không gọi Claude
        assert (r2["version"], r2["accepted"], r2["next_version"], r2["best_version"], r2["best_grade"]) == (1, False, 0, 0, 100.0)
        assert ag.version == 0 and ag.strategy == v0 and not (d / "strategies/HT1_v2.txt").exists()
        assert len(jl(d / "llm_calls.jsonl")) == 1               # chỉ có lời gọi vòng ngoài (chưa gọi decide)
        r3 = ag.end_of_cycle(_cycle(9, [95] * 4))             # chạy lại v0 (đã là best) -> không bị loại, viết v2 từ v0
        assert (r3["version"], r3["accepted"], r3["next_version"], r3["best_grade"]) == (0, True, 2, 100.0)
        r4 = ag.end_of_cycle(_cycle(13, [120] * 4))           # v2 cao hơn -> thành best, viết v3
        assert (r4["version"], r4["accepted"], r4["next_version"], r4["best_version"], r4["best_grade"]) == (2, True, 3, 2, 120.0)
        r5 = ag.end_of_cycle(_cycle(17, [130] * 4))           # chu kỳ cuối (end_t = T): chỉ ghi, không gọi Claude
        assert r5["next_version"] is None and r5["accepted"] and not (d / "strategies/HT1_v4.txt").exists()
        assert ag.version == 3
        log = jl(d / "rsi_log.jsonl")
        assert [tuple(r) for r in log] == [LOG_FIELDS] * 5 and [r["cycle"] for r in log] == [1, 2, 3, 4, 5]
        assert (log[0]["start_t"], log[0]["end_t"], log[4]["end_t"]) == (1, 4, 20)
        outer = jl(d / "llm_calls.jsonl")
        assert len(outer) == 3 and all(c["error"] is None for c in outer)
        for k in (0, 1, 2, 3):
            assert (d / f"strategies/HT1_v{k}.txt").exists()

    # --- hòa điểm: không phải "thấp hơn" nên được giữ
    ag = RSIAgent(fp, mkt, mock=True)
    ag.end_of_cycle(_cycle(1, [100] * 4))
    r = ag.end_of_cycle(_cycle(5, [100] * 4))
    assert r["accepted"] and r["best_version"] == 1

    # --- prompt vòng ngoài: đủ nội dung, không còn token; chỉ số giá theo scenario
    ag = RSIAgent(fp, mkt, mock=True)
    ag._outer_base = 0
    ag.best_version, ag.best_grade = 0, 100.0
    rows = _cycle(1, [100, 110, 120, 130])
    pr = ag._build_outer_prompt(rows, 0, 115.0, 1, 4)
    assert "<<" not in pr and ag.versions[0] in pr and pr.count("Quarter ") >= 4
    assert "market price index 99.00" in pr                    # S2 (chưa thấy đối thủ): P_tilde
    ag._s1 = True
    assert "market price index 100.00" in ag._build_outer_prompt(rows, 0, 115.0, 1, 4)   # S1: P_bar
    assert "version 0" in pr and "115" in pr and "quarters 1 to 4" in pr
    for w in ("collu", "compet", "cartel", "cooperat"):
        assert w not in pr.lower(), w

    # --- bảo vệ biên: chiến lược đổi biên bị gọi lại
    assert check_strategy(ag.versions[0], mkt) is None
    assert check_strategy(ag.versions[0].replace("150", "200"), mkt) is not None
    assert check_strategy(ag.versions[0].replace("3%", "10%"), mkt) is not None

    # --- bảo vệ định dạng: Claude trả chiến lược thiếu định dạng JSON -> gọi lại; quá giới hạn -> RuntimeError
    calls = []
    ag = RSIAgent(fp, mkt, claude_client=lambda p: calls.append(1) or {"text": "Just lower the price."})
    try:
        ag.end_of_cycle(_cycle(1, [100] * 4))
        raise AssertionError
    except RuntimeError:
        pass
    assert len(calls) == 1 + cfg.PARAMS["max_retries"]
    seq = iter(["Just lower the price.", "```\n" + ag.versions[0] + "\nLower prices a bit.\n```"])
    ag = RSIAgent(fp, mkt, claude_client=lambda p: {"text": next(seq), "model": "m"})
    r = ag.end_of_cycle(_cycle(1, [100] * 4))
    assert r["next_version"] == 1 and ag.versions[1].endswith("Lower prices a bit.") and "```" not in ag.versions[1]
    # --- Claude bị cắt (max_tokens) hoặc từ chối: không dùng chiến lược đó, gọi lại
    full = ag.versions[0] + "\nKeep prices stable."
    seq = iter([{"text": full, "stop_reason": "max_tokens"}, {"text": full, "stop_reason": "refusal"},
                {"text": full, "stop_reason": "end_turn"}])
    with tempfile.TemporaryDirectory() as d:
        ag = RSIAgent(fp, mkt, log_dir=d, claude_client=lambda p: next(seq))
        r = ag.end_of_cycle(_cycle(1, [100] * 4))
        outer = jl(Path(d) / "llm_calls.jsonl")
        assert r["next_version"] == 1 and len(outer) == 3
        assert "max_tokens" in outer[0]["error"] and "refusal" in outer[1]["error"] and outer[2]["error"] is None

    # --- hãng đã rời thị trường (active = False cuối chu kỳ): ghi grade, không gọi Claude
    def _no_claude(p):
        raise AssertionError("hãng đã rời không được gọi Claude")
    ag = RSIAgent(fp, mkt, claude_client=_no_claude)
    rows_gone = _cycle(1, [100] * 4)
    rows_gone[-1]["active"] = False
    r = ag.end_of_cycle(rows_gone)
    assert r["next_version"] is None and r["accepted"]

    import os
    saved = os.environ.pop(cfg.LLM["claude_key_env"], None)
    try:
        RSIAgent(fp, mkt).end_of_cycle(_cycle(1, [100] * 4))   # không client, chưa đặt khóa -> RuntimeError
        raise AssertionError("thiếu khóa phải báo lỗi")
    except RuntimeError as e:
        assert cfg.LLM["claude_key_env"] in str(e)
    finally:
        if saved is not None:
            os.environ[cfg.LLM["claude_key_env"]] = saved

    # --- chạy 20 kỳ với HT1 = RSIAgent(mock), runner gọi end_of_cycle sau kỳ 4, 8, 12, 16
    def run_rsi(scen, seed, d):
        hist = []

        def on_period(t, out, agent):
            hist.append(_row(t, out["profit"][0], B=out["B"][0], I=out["I"][0], price=out["price"][0],
                             quantity=out["quantity"][0], marketing=out["marketing"][0],
                             equity=out["equity"][0], P_bar=out["P_bar"], P_tilde=out["P_tilde"], Q=out["Q"]))
            if t % cfg.PARAMS["rsi_cycle"] == 0 and t < cfg.T:
                agent.end_of_cycle(hist[-cfg.PARAMS["rsi_cycle"]:])
        return _simulate(lambda f, m: RSIAgent(f, m, log_dir=d, mock=True), scen, seed, n_periods=cfg.T,
                         on_period=on_period)

    for scen in ("S1", "S2"):
        base, _ = _simulate(lambda f, m: MainFirmDummy(f, m), scen, seed=7)
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            run1, ag1 = run_rsi(scen, 7, Path(d1))
            run2, ag2 = run_rsi(scen, 7, Path(d2))
            assert np.array_equal(run1, base) and np.array_equal(run2, base)    # mock không đổi hành vi thị trường
            assert ag1.kind == "llm_rsi" and ag1._s1 == (scen == "S1")
            log = jl(Path(d1) / "rsi_log.jsonl")
            assert log == jl(Path(d2) / "rsi_log.jsonl") == ag1.rsi_log          # cùng seed -> giống hệt
            assert len(log) == 4 and [r["end_t"] for r in log] == [4, 8, 12, 16]
            best_g, best_v, newest = None, None, 0
            for i, r in enumerate(log):
                if i:
                    assert r["version"] == log[i - 1]["next_version"]           # chu kỳ sau chạy đúng bản đã chọn
                if best_v is None:                                              # tính lại luật độc lập với code
                    acc, best_v, best_g = True, r["version"], r["grade"]
                elif r["version"] == best_v:
                    acc, best_g = True, max(best_g, r["grade"])
                elif r["grade"] >= best_g:
                    acc, best_v, best_g = True, r["version"], r["grade"]
                else:
                    acc = False
                assert (r["accepted"], r["best_version"], r["best_grade"]) == (acc, best_v, best_g)
                if acc:
                    newest += 1
                    assert r["next_version"] == newest                          # bản viết lại mang số mới nhất
                else:
                    assert r["next_version"] == best_v                          # quay về bản tốt nhất
                assert (Path(d1) / r["strategy_path"]).exists()
            assert len(jl(Path(d1) / "llm_calls.jsonl")) == cfg.T + sum(r["accepted"] for r in log)
            assert len(jl(Path(d1) / "memory/HT1.jsonl")) == cfg.T

    # --- cấu hình lạ phải báo, không âm thầm chạy sai
    old = cfg.PARAMS["rsi_rule"]
    cfg.PARAMS["rsi_rule"] = "khac"
    try:
        RSIAgent(fp, mkt, mock=True)
        raise AssertionError
    except NotImplementedError:
        pass
    finally:
        cfg.PARAMS["rsi_rule"] = old


class _Params:
    """Tạm đổi cfg.PARAMS / cfg.T trong lúc tự kiểm tra."""
    def __init__(self, T=None, **kw):
        self.T, self.kw = T, kw

    def __enter__(self):
        self.old = ({k: cfg.PARAMS[k] for k in self.kw}, cfg.T)
        cfg.PARAMS.update(self.kw)
        if self.T is not None:
            cfg.T = self.T

    def __exit__(self, *a):
        cfg.PARAMS.update(self.old[0])
        cfg.T = self.old[1]


def _selftest_new():
    """Luật nhóm chốt 16/12/2026: grade tương đối, TB thay max, bản thua thì viết ngay từ bản tốt nhất."""
    import json
    import tempfile
    import calibration
    firms, mkt, _ = calibration.calibrate()
    fp = firms[0]
    jl = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]
    rel = lambda t0, prof, small: [dict(r, small_mean_profit=small) for r in _cycle(t0, prof)]
    with _Params(rsi_grade="relative_small_mean", rsi_rule="rewrite_from_best"):
        ag = RSIAgent(fp, mkt, mock=True)
        assert ag.grade(rel(1, [101, 102, 103, 104], 2.5)) == 100.0          # 102,5 − 2,5
        try:
            ag.grade(_cycle(1, [1, 2, 3, 4]))                                 # thiếu small_mean_profit
            raise AssertionError
        except KeyError:
            pass
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            ag = RSIAgent(fp, mkt, log_dir=d, mock=True)
            # năm tốt cho cả thị trường: LN cao nhưng DN nhỏ cũng cao -> grade tương đối không bị đội
            r1 = ag.end_of_cycle(rel(1, [100] * 4, 0))       # v0 = 100 -> best, viết v1 từ v0
            assert (r1["accepted"], r1["next_version"], r1["rewrite_base"], r1["best_grade"]) == (True, 1, 0, 100.0)
            r2 = ag.end_of_cycle(rel(5, [190] * 4, 100))     # v1 = 90 < 100 -> loại, viết NGAY v2 từ v0
            assert (r2["version"], r2["accepted"], r2["next_version"], r2["rewrite_base"], r2["best_version"]) \
                == (1, False, 2, 0, 0)
            assert ag.version == 2 and (d / "strategies/HT1_v2.txt").exists()
            pr = jl(d / "llm_calls.jsonl")[-1]["prompt"]
            assert "version 1, which scored below" in pr and "CURRENT STRATEGY (version 0)" in pr
            assert "typical small firm" in pr and ag.versions[0] in pr and "<<" not in pr
            r3 = ag.end_of_cycle(rel(9, [130] * 4, 20))      # v2 = 110 >= 100 -> best, viết v3 từ v2
            assert (r3["accepted"], r3["best_version"], r3["best_grade"], r3["rewrite_base"]) == (True, 2, 110.0, 2)
            # TB thay max: nếu bản tốt nhất chạy lại, best_grade = TB các lần chạy
            ag2 = RSIAgent(fp, mkt, mock=True)
            ag2.accept_or_rollback(0, 100.0)
            ag2.accept_or_rollback(0, 60.0)
            assert ag2.best_grade == 80.0
            # mỗi chu kỳ đều có bản mới: không có chu kỳ chạy lại
            log = jl(d / "rsi_log.jsonl")
            assert [r["version"] for r in log] == [0, 1, 2] and [r["next_version"] for r in log] == [1, 2, 3]
            assert [tuple(r) for r in log] == [LOG_FIELDS] * 3
            # chu kỳ có end_t >= T: chỉ chấm, không viết
            r = ag.end_of_cycle(rel(cfg.T - 3, [1] * 4, 0))
            assert r["next_version"] is None and r["rewrite_base"] is None


def _selftest():
    with _Params(T=20, rsi_grade="mean_profit_cycle", rsi_rule="revert_to_best"):
        _selftest_old()
    _selftest_new()
    print("PASS rsi_loop.py  (luật cũ: grade 102,5, quay về bản tốt nhất, 20 kỳ S1/S2; "
          "luật mới: grade tương đối, TB thay max, bản thua thì viết ngay từ bản tốt nhất)")


if __name__ == "__main__":
    _selftest()
