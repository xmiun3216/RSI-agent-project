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

Sửa 19/12/2026 theo PROBLEMS_ALL_QWEN.md (đều là cờ trong config, CHƯA CHỐT; mặc định = cách cũ):
- #0, #8 cfg.LLM["rsi_outer_provider"] = "qwen": vòng ngoài dùng Qwen (make_outer_client), có rsi_outer_max_tokens,
  rsi_outer_temperature, rsi_outer_extra_body (bật suy luận); phần suy luận ghi vào rsi_reasoning.jsonl.
  Thuộc tính vẫn tên claude_client để checkpoint của run_experiment.py vẫn bỏ được client khi lưu.
- #10 rsi_locked_rules: luật + định dạng (base_strategy_file) khóa; vòng ngoài chỉ viết mục chiến lược (v0 rỗng,
  nên prompt vòng trong của v0 giống hệt cách cũ); kiểm tra chỉ còn "không rỗng".
- #17 rsi_outer_info = "full": prompt vòng ngoài thêm K và chi phí, đối thủ (chỉ S1: 5 DN chính + TB DN nhỏ, lấy từ
  chính obs agent đã thấy, nên không cần sửa runner), PLANS/INSIGHTS của chu kỳ, lịch sử bản (grade, bản gốc,
  dòng CHANGES do vòng ngoài tự ghi; ghi thêm rsi_changes.jsonl).
- #9 rsi_diagnostics: thêm nhận xét tính sẵn (diagnostics.py).
- #6 rsi_blind: đối chứng "viết lại mù": vòng ngoài chỉ thấy chiến lược, không thấy kết quả, grade, lịch sử.
Khi bật #10, #17 hoặc #9: dùng prompts/rsi_outer_v2.txt; #6: prompts/rsi_outer_blind.txt; còn lại: rsi_outer.txt.
- #1, #18, #11 rsi_grade = "replay": bản đang chạy luôn là bản tốt nhất. Cuối mỗi chu kỳ:
  (1) chạy lại (replay.py) bản tốt nhất rsi_replay_runs lần trên rsi_replay_window kỳ vừa qua (hãng khác giữ hành
  động thật, không nhiễu cầu); (2) vòng ngoài viết rsi_n_candidates bản mới từ bản tốt nhất; (3) chạy lại mỗi bản
  mới như (1); (4) bản mới có TB cao nhất được giữ nếu TB(mới) − TB(tốt nhất) > rsi_accept_se × SE của hiệu,
  rồi chạy thật ở chu kỳ sau; không thì bản tốt nhất chạy tiếp. Grade = LN TB của chính hãng (không trừ DN nhỏ).
  Runner phải truyền end_of_cycle(history, replay=Window). Lần chạy lại không ghi vào bộ nhớ, llm_calls.jsonl
  hay memory/ của agent; lời gọi của nó ghi riêng vào replay_calls.jsonl, kết quả vào rsi_replay.jsonl.
  Dòng rsi_log ở chế độ này: version/grade = bản MỚI được chấm (bản chọn, nếu nhiều bản), rewrite_base = bản tốt
  nhất lúc đó, accepted = bản mới có được giữ không.
  Khi chạy lại mà Qwen sai định dạng: các lần gọi lại dùng temperature lúc chơi thật (retry_client); vẫn sai sau
  1 + max_retries lần thì lần chạy lại đó không chấm được (None): bản mới đó bị loại; bản tốt nhất không chấm được thì
  giữ nó, không đổi bản. Run không dừng vì lỗi này.
"""
from __future__ import annotations

import copy
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import config as cfg
import diagnostics
import replay as rp
from llm_agent import (FormatError, StaticLLMAgent, _fmt, _json_objects, append_jsonl, llm_slot, make_claude_client,
                       make_qwen_client, price_anchor, small_firm_average)

OUTER_TOKENS = {"<<VERSION>>", "<<STRATEGY>>", "<<START_T>>", "<<END_T>>", "<<RESULTS>>",
                "<<GRADE>>", "<<BEST_VERSION>>", "<<BEST_GRADE>>", "<<GRADE_DEF>>", "<<NOTE>>"}
V2_TOKENS = OUTER_TOKENS | {"<<RULES>>", "<<EXTRA>>", "<<FORMAT_RULES>>"}
BLIND_TOKENS = {"<<RULES>>", "<<VERSION>>", "<<STRATEGY>>", "<<FORMAT_RULES>>"}
FORMAT_RULES = ("- Do not change the market rules, the allowed ranges, the units, or the required reply format. "
                "The executive must still reply with exactly one JSON object with the keys price, quantity, "
                "marketing, PLANS and INSIGHTS.\n"
                "- Keep the same kind of text as the current strategy: plain instructions addressed to the executive.")
FORMAT_RULES_LOCKED = ("- The fixed rules above are added automatically every quarter: do not repeat or change them. "
                       "Write only the strategy section: plain instructions addressed to the executive on how to "
                       "choose price, quantity and marketing.")
EMPTY_STRATEGY = "(empty: there is no strategy yet; the executive follows only the fixed rules)"
GRADES = ("mean_profit_cycle", "relative_small_mean", "replay")
# #11: hướng viết của từng bản khi rsi_n_candidates > 1 (bản thứ k dùng hướng k mod 3); 1 bản thì không thêm câu nào
CANDIDATE_MODES = (
    "Approach for this version: keep what works in the current strategy and make small, careful improvements.",
    "Approach for this version: find the biggest weakness shown by the results and change the strategy to fix it.",
    "Approach for this version: try a clearly different approach from the current strategy.",
)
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


def _split_changes(text: str) -> tuple[str, str]:
    """#17: tách dòng đầu "CHANGES: …" (vòng ngoài tự tóm tắt thay đổi) khỏi chiến lược. Trả (chiến lược, tóm tắt)."""
    lines = (text or "").strip().splitlines()
    if lines and lines[0].strip().upper().startswith("CHANGES:"):
        return _clean_strategy("\n".join(lines[1:])), lines[0].strip()[len("CHANGES:"):].strip()
    return _clean_strategy(text), ""


def outer_error_feedback(err: str) -> str:
    """#10: câu báo lỗi (tiếng Anh) nối vào prompt vòng ngoài khi gọi lại (chỉ ở các chế độ mới; cách cũ gọi lại y nguyên)."""
    e = err or ""
    if "max_tokens" in e:
        why = "it was cut off before the end because it was too long; write a shorter reply"
    elif e.startswith("chiến lược là 1 quyết định JSON"):
        why = ("it was a JSON decision for one quarter, not a strategy; write the strategy as plain instructions "
               "for the executive, without any JSON")
    elif e.startswith("chiến lược rỗng"):
        why = "it contained no strategy text"
    elif e.startswith("thiếu"):
        why = ("it dropped part of the required reply format or changed an allowed range; keep them exactly as in "
               "the current strategy")
    else:
        why = "it could not be used as a strategy"
    return f"Your previous reply could not be used because {why}. Write your reply again, following the rules above."


def make_outer_client(openai_client=None, anthropic_client=None):
    """#0: client vòng ngoài theo cfg.LLM["rsi_outer_provider"]: "claude" (cách cũ) hoặc "qwen" (tham số rsi_outer_*).
    openai_client / anthropic_client chỉ để test."""
    L = cfg.LLM
    prov = L.get("rsi_outer_provider", "claude")
    if prov == "qwen":
        return make_qwen_client(openai_client, overrides={"max_tokens": L["rsi_outer_max_tokens"],
                                                          "temperature": L.get("rsi_outer_temperature"),
                                                          "extra_body": L.get("rsi_outer_extra_body")})
    if prov == "claude":
        return make_claude_client(anthropic_client)
    raise ValueError(f"cfg.LLM['rsi_outer_provider'] = {prov!r}")


def check_strategy(text: str, mkt=None, locked: bool = False) -> str | None:
    """Lý do chiến lược mới không hợp lệ (None nếu hợp lệ): phải còn nói đủ định dạng trả lời
    và (nếu có mkt) còn giữ nguyên biên CT23 (p_min, p_max, m_max).
    locked = True (#10): luật và định dạng nằm ở phần khóa, chiến lược chỉ cần không rỗng."""
    if not text:
        return "chiến lược rỗng"
    if locked:
        if any(isinstance(o, dict) and "price" in o for o in _json_objects(text)):
            return "chiến lược là 1 quyết định JSON của một kỳ, không phải hướng dẫn"
        return None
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

    def __init__(self, fp, mkt, *, log_dir=None, mock: bool = False, client=None, claude_client=None,
                 replay_client=None):
        if cfg.PARAMS["rsi_grade"] not in GRADES or cfg.PARAMS["rsi_rule"] not in RULES:
            raise NotImplementedError(f"RSIAgent chỉ cài rsi_grade trong {GRADES}, rsi_rule trong {RULES}")
        super().__init__(fp, mkt, log_dir=log_dir, mock=mock, client=client)
        self.claude_client = claude_client                       # client vòng ngoài (Claude hoặc Qwen, #0)
        self.replay_client = replay_client                       # client chạy lại (rsi_replay_temperature); test
        if cfg.PARAMS.get("rsi_locked_rules"):                   # #10: luật khóa, v0 = mục chiến lược rỗng
            self.rules, self.strategy = self.strategy, ""
        self.versions: dict[int, str] = {0: self.strategy}      # v0 = base_strategy.txt (đã điền biên)
        self.version = 0                                         # bản đang chạy
        self.best_version: int | None = None
        self.best_grade: float | None = None
        self.grades: dict[int, list[float]] = {}                 # mọi grade của từng bản (rewrite_from_best lấy TB)
        self.cycle = 0
        self.rsi_log: list[dict] = []
        self._s1 = False                                         # đã thấy đối thủ trong obs => S1
        self._outer_base = 0                                     # bản làm gốc cho lần viết lại gần nhất
        self.version_info: dict[int, dict] = {0: {"base": None, "changes": "starting strategy"}}   # #17
        self.rejected: set[int] = set()                          # #17: các bản đã bị loại
        self._rivals_seen: dict[int, dict] = {}                  # #17: đối thủ agent đã thấy (S1), theo kỳ
        self._snap: dict[int, tuple] = {}                        # #1: (_neg_streak, exited) trước kỳ t, cho replay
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
        self._snap[t] = (self._neg_streak, self.exited)          # #1: trạng thái trước kỳ t để chạy lại
        keep_t = t - max(cfg.PARAMS["rsi_replay_window"], cfg.PARAMS["rsi_cycle"]) - 1
        self._snap = {q: v for q, v in self._snap.items() if q >= keep_t}
        self._s1 = self._s1 or ("rivals" in obs)
        if "rivals" in obs:                                      # #17: obs kỳ t cho biết đối thủ ở kỳ t − 1
            rv = obs["rivals"]
            self._rivals_seen[t - 1] = {"main": {f: dict(rv[f]) for f in cfg.MAIN_FIRMS if f in rv},
                                        "small": small_firm_average(rv)}
            keep = t - 1 - 2 * cfg.PARAMS["rsi_cycle"]
            self._rivals_seen = {q: v for q, v in self._rivals_seen.items() if q >= keep}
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
        tpl = price_anchor((Path(cfg.PROMPTS_DIR) / "rsi_outer.txt").read_text(encoding="utf-8"))
        assert set(re.findall(r"<<[A-Z_]+>>", tpl)) <= OUTER_TOKENS, "rsi_outer.txt có token lạ"
        base = version if base is None else base
        text = self._fill_scalars(tpl, rows, version, grade, start_t, end_t, base)
        # chiến lược và kết quả thay sau cùng để nội dung của chúng không bị coi là token
        return text.replace("<<STRATEGY>>", self.versions[base]).replace("<<RESULTS>>", self._result_lines(rows))

    # ---- phần dùng chung của các prompt vòng ngoài
    def _idx_key(self) -> str:
        return "P_bar" if self._s1 else "P_tilde"        # đúng chỉ số giá agent thấy (CT20)

    def _result_lines(self, rows) -> str:
        idx_key = self._idx_key()
        return "\n".join(
            f"Quarter {int(r['t'])}: price {_fmt(r['price'], 2)}; produced {_fmt(r['quantity'])}; "
            f"marketing {_fmt(r['marketing'])}; demand {_fmt(r.get('D'))}; sold {_fmt(r['B'])}; "
            f"inventory {_fmt(r['I'])}; "
            f"profit {_fmt(r['profit'])}; equity {_fmt(r['equity'])}; "
            f"market price index {_fmt(r.get(idx_key), 2)}; total market sales {_fmt(r.get('Q'))}"
            for r in rows)

    def _fill_scalars(self, tpl, rows, version, grade, start_t, end_t, base) -> str:
        if cfg.PARAMS["rsi_grade"] == "replay":
            P = cfg.PARAMS
            gdef = (f"average profit per quarter of your firm (VND) when the executive replays the last "
                    f"{P['rsi_replay_window']} quarters with this strategy, starting from the same position: "
                    + ("the other main firms do exactly what they really did, the small firms follow their usual "
                       "pricing and production rules, " if P.get("rsi_replay_small_react") else
                       "the other firms do exactly what they really did ")
                    + "and there are no random changes in demand"
                    + ("; in the replay the executive always makes its most likely decision"
                       if cfg.LLM.get("rsi_replay_temperature") == 0 else "")
                    + (f"; averaged over {P['rsi_replay_runs']} replays" if P["rsi_replay_runs"] > 1 else "")
                    + (". A new version is kept only if it beats the best version clearly" if P["rsi_replay_runs"] > 1
                       else ". A new version is kept only if it beats the best version"))
        elif cfg.PARAMS["rsi_grade"] == "relative_small_mean":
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
        return text

    def _rules_block(self) -> str:
        if self.rules is None:
            return ""
        return ("FIXED RULES OF THE EXECUTIVE (shown to the executive every quarter; they cannot be changed. "
                "They are not instructions for you: you do not reply in JSON)\n-----\n"
                + self.rules.strip() + "\n-----")

    def _uses_v2(self) -> bool:
        P = cfg.PARAMS
        return P.get("rsi_outer_info", "own") == "full" or bool(P.get("rsi_diagnostics")) \
            or bool(P.get("rsi_locked_rules"))

    # ---- #17: thông tin thêm cho vòng ngoài (chỉ những gì hãng tự thấy được)
    def _firm_block(self, cost_mult: float = 1.0) -> str:
        """cost_mult = hệ số chi phí của kỳ cuối chu kỳ; khác 1 (cú sốc) thì giữ cả dòng giải thích chi phí."""
        lines = [l for l in self.cost_lines(cost_mult) if l]
        return "\n".join(["YOUR FIRM", f"- capacity K = {_fmt(self.fp.K)} baskets per quarter"]
                         + (lines[1:] if cost_mult == 1.0 else lines))

    def _rivals_block(self, start_t, end_t) -> str:
        qs = [q for q in sorted(self._rivals_seen) if start_t - 1 <= q <= end_t - 1]
        if not qs:
            return ""
        L = ["OTHER FIRMS (what the executive saw at the start of each quarter about the quarter before; "
             "price index; marketing in VND)"]
        for q in qs:
            v = self._rivals_seen[q]
            parts = [f"{f} price {_fmt(r['price'], 2)}, marketing {_fmt(r['marketing'])}" for f, r in v["main"].items()]
            if v["small"] is not None:
                parts.append(f"small firms (average of {v['small']['n']}) price {_fmt(v['small']['price'], 2)}, "
                             f"marketing {_fmt(v['small']['marketing'])}")
            q0 = " (2025 average)" if cfg.PARAMS.get("llm_price_anchor", True) else " (before the simulation)"
            L.append(f"Quarter {q}{q0 if q == 0 else ''}: " + "; ".join(parts))
        return "\n".join(L)

    def _notes_block(self, start_t, end_t) -> str:
        n = cfg.PARAMS["rsi_notes_chars"]
        cut = lambda s: s if len(s) <= n else s[:n].rstrip() + "…"
        notes = [m for m in self.memory if start_t <= m["t"] <= end_t]
        if not notes:
            return ""
        L = ["THE EXECUTIVE'S NOTES IN THIS CYCLE (PLANS and INSIGHTS, shortened)"]
        for m in notes:
            L += [f"Quarter {m['t']} PLANS: {cut(m['PLANS'])}", f"Quarter {m['t']} INSIGHTS: {cut(m['INSIGHTS'])}"]
        return "\n".join(L)

    def _archive_block(self) -> str:
        vs = sorted(self.grades)[-cfg.PARAMS["rsi_archive_size"]:]
        if self.best_version is not None and self.best_version not in vs:
            vs = [self.best_version] + vs
        if cfg.PARAMS["rsi_grade"] == "replay":
            return self._archive_block_replay(vs)
        L = ["VERSION HISTORY (every version that has run, with its grade)"]
        for v in vs:
            g = self.grades[v]
            status = "best so far" if v == self.best_version else ("rejected" if v in self.rejected else "kept")
            info = self.version_info.get(v, {"base": None, "changes": ""})
            src = "starting strategy" if info["base"] is None else f"written from version {info['base']}"
            unit = "cycle(s)"
            L.append(f"- version {v} ({status}): grade {_fmt(sum(g) / len(g))} (mean of {len(g)} {unit}); "
                     f"{src}; changes: {info['changes'] or 'not stated'}")
        return "\n".join(L)

    def _archive_block_replay(self, vs) -> str:
        """#17 + sửa 20/12: mỗi bản mới ghi kết quả so trực tiếp với bản tốt nhất lúc đó TRÊN CÙNG CÁC QUÝ (hơn/thua bao
        nhiêu, cần hơn bao nhiêu). Không đặt cạnh nhau điểm tuyệt đối của các bản: điểm lấy trên các quý khác nhau nên
        không so được (bản bị loại có thể có điểm cao hơn bản tốt nhất)."""
        L = ["VERSION HISTORY (every version tested so far. Each new version was replayed on the same quarters as the "
             "best version of that time and compared with it; amounts are average profit per quarter)"]
        for v in vs:
            info = self.version_info.get(v, {"base": None, "changes": ""})
            status = "best so far" if v == self.best_version else ("rejected" if v in self.rejected else "kept")
            src = "starting strategy" if info["base"] is None else f"written from version {info['base']}"
            parts = [f"- version {v} ({status}): {src}"]
            tst = info.get("test")
            if tst is not None:
                q = f"on quarters {tst['start_t']} to {tst['end_t']}"
                if tst.get("failed"):
                    res = f"could not be tested {q}: the executive's replies in the replay were unusable"
                elif tst["diff"] is None:
                    res = f"not compared {q}: version {tst['vs']} could not be replayed"
                elif tst["diff"] > 0:
                    res = f"beat version {tst['vs']} by {_fmt(tst['diff'])} VND {q}"
                    res += f", needed more than {_fmt(tst['needed'])} VND" if not tst["accepted"] else ", enough to be kept"
                elif tst["diff"] < 0:
                    res = f"lost to version {tst['vs']} by {_fmt(-tst['diff'])} VND {q}"
                else:
                    res = f"same result as version {tst['vs']} {q}"
                parts.append(res)
            if v == self.best_version and self.grades.get(v):
                g = self.grades[v]
                parts.append(f"current grade {_fmt(sum(g) / len(g))} VND (mean of {len(g)} replay test(s))")
            parts.append(f"changes: {info['changes'] or 'not stated'}")
            L.append("; ".join(parts))
        return "\n".join(L)

    def _diagnostics_block(self, rows, start_t, end_t) -> str:
        rival_avg = None
        if self._s1:
            rival_avg = {q: sum(r["price"] for r in v["main"].values()) / len(v["main"])
                         for q, v in self._rivals_seen.items() if v["main"] and start_t <= q <= end_t}
        facts = diagnostics.diagnose(rows, self.fp.K, self.mkt.m_max, self._idx_key(), rival_avg)
        return "" if not facts else \
            "DIAGNOSTICS (computed from the figures above)\n" + "\n".join("- " + f for f in facts)

    def _build_outer_prompt_v2(self, rows, version, grade, start_t, end_t, base=None) -> str:
        """#9, #10, #17: prompt vòng ngoài có luật khóa, thông tin thêm, nhận xét tính sẵn, lịch sử bản."""
        tpl = price_anchor((Path(cfg.PROMPTS_DIR) / "rsi_outer_v2.txt").read_text(encoding="utf-8"))
        assert set(re.findall(r"<<[A-Z_]+>>", tpl)) <= V2_TOKENS, "rsi_outer_v2.txt có token lạ"
        base = version if base is None else base
        full = cfg.PARAMS.get("rsi_outer_info", "own") == "full"
        extra = []
        if full:
            extra.append(self._firm_block(float(rows[-1].get("cost_mult", 1.0))))
            if self._s1:
                extra.append(self._rivals_block(start_t, end_t))
            extra.append(self._notes_block(start_t, end_t))
        if cfg.PARAMS.get("rsi_diagnostics"):
            extra.append(self._diagnostics_block(rows, start_t, end_t))
        if full:
            extra.append(self._archive_block())
        text = self._fill_scalars(tpl, rows, version, grade, start_t, end_t, base)
        text = text.replace("<<FORMAT_RULES>>", FORMAT_RULES_LOCKED if self.rules is not None else FORMAT_RULES)
        for tok, val in (("<<RULES>>", self._rules_block()), ("<<EXTRA>>", "\n\n".join(e for e in extra if e)),
                         ("<<RESULTS>>", self._result_lines(rows)),
                         ("<<STRATEGY>>", self.versions[base].strip() or EMPTY_STRATEGY)):
            text = text.replace(tok, val)
        return re.sub(r"\n{3,}", "\n\n", text)

    def _build_blind_prompt(self, base) -> str:
        """#6: đối chứng "viết lại mù": chỉ có chiến lược (và luật khóa nếu có), không kết quả, grade, lịch sử."""
        tpl = (Path(cfg.PROMPTS_DIR) / "rsi_outer_blind.txt").read_text(encoding="utf-8")
        assert set(re.findall(r"<<[A-Z_]+>>", tpl)) <= BLIND_TOKENS, "rsi_outer_blind.txt có token lạ"
        text = tpl.replace("<<VERSION>>", str(base)).replace(
            "<<FORMAT_RULES>>", FORMAT_RULES_LOCKED if self.rules is not None else FORMAT_RULES)
        text = text.replace("<<RULES>>", self._rules_block()).replace(
            "<<STRATEGY>>", self.versions[base].strip() or EMPTY_STRATEGY)
        return re.sub(r"\n{3,}", "\n\n", text)

    def outer_prompt(self, rows, version, grade, start_t, end_t, base=None) -> str:
        """Chọn prompt vòng ngoài theo cờ: blind (#6) > v2 (#9, #10, #17) > cách cũ."""
        base = version if base is None else base
        if cfg.PARAMS.get("rsi_blind"):
            return self._build_blind_prompt(base)
        if self._uses_v2():
            return self._build_outer_prompt_v2(rows, version, grade, start_t, end_t, base)
        return self._build_outer_prompt(rows, version, grade, start_t, end_t, base)

    def call_claude(self, prompt: str) -> dict:
        """CT23: gọi Claude viết chiến lược mới. Trả {"text", "tokens_in", "tokens_out", "model"}."""
        if self.mock:
            k = max(self.versions) + 1
            text = self.versions[self._outer_base] + f"\n\n[mock revision {k}]"
            return {"text": text, "tokens_in": 0, "tokens_out": 0, "model": "mock"}
        if self.claude_client is None:
            self.claude_client = make_outer_client()      # tạo 1 lần từ cfg.LLM (#0); thiếu khóa thì RuntimeError
        with llm_slot():                              # #14: giới hạn số lời gọi cùng lúc
            resp = self.claude_client(prompt)
        if not isinstance(resp, dict) or "text" not in resp:
            raise TypeError("claude_client phải trả dict có khóa 'text'")
        return resp

    def _rewrite(self, prompt: str, end_t: int) -> tuple[str, str]:
        """Gọi LLM vòng ngoài viết chiến lược mới; gọi lại nếu chiến lược không còn đúng định dạng (CT23).
        Trả (chiến lược, tóm tắt thay đổi). Tóm tắt chỉ có với prompt v2 (dòng CHANGES, #17)."""
        n_attempts = 1 + cfg.PARAMS["max_retries"]
        split = self._uses_v2() and not cfg.PARAMS.get("rsi_blind")
        locked = self.rules is not None
        max_key = "rsi_outer_max_tokens" if cfg.LLM.get("rsi_outer_provider", "claude") == "qwen" \
            else "claude_max_tokens"
        feedback = split or bool(cfg.PARAMS.get("rsi_blind"))    # chế độ mới: gọi lại có kèm lý do lỗi (#10)
        base_prompt, err = prompt, None
        for attempt in range(1, n_attempts + 1):
            prompt = base_prompt + ("\n\n" + outer_error_feedback(err) if err is not None and feedback else "")
            t0 = time.perf_counter()
            resp = self.call_claude(prompt)
            latency = time.perf_counter() - t0
            text, changes = _split_changes(resp.get("text")) if split else (_clean_strategy(resp.get("text")), "")
            stop = resp.get("stop_reason")
            if stop in BAD_STOP:                    # chiến lược bị cắt hoặc bị từ chối: không dùng, gọi lại
                err = f"LLM vòng ngoài dừng vì {stop} ({max_key} = {cfg.LLM[max_key]})"
            else:
                err = check_strategy(text, self.mkt, locked=locked)
            self._log_call(end_t, attempt, prompt, resp, None if err else {"strategy_chars": len(text)},
                           err, latency)
            if resp.get("reasoning") and self.log_dir is not None:      # #8: phần suy luận của Qwen
                append_jsonl(self.log_dir / "rsi_reasoning.jsonl",
                             {"firm_id": self.fp.id, "end_t": end_t, "attempt": attempt,
                              "reasoning": resp["reasoning"]})
            if err is None:
                return text, changes
        raise RuntimeError(f"{self.fp.id} sau kỳ {end_t}: LLM vòng ngoài trả chiến lược sai định dạng "
                           f"{n_attempts} lần. Lỗi cuối: {err}")

    # ---- #1: chấm bằng chạy lại
    def _replay_agent(self, text: str, start_t: int, tag: dict, sink: list):
        """Bản sao chỉ để chạy lại: chiến lược text, bộ nhớ như đầu cửa sổ, không ghi log/bộ nhớ của agent thật.
        Dòng log lời gọi gom vào sink (ghi ra file sau, theo thứ tự cố định)."""
        temp = cfg.LLM.get("rsi_replay_temperature")             # None = cùng temperature với lúc chơi thật
        if not self.mock and temp is None and self.client is None:
            self.client = make_qwen_client()                     # dùng chung 1 client với agent thật
        if not self.mock and temp is not None and self.replay_client is None:
            self.replay_client = make_qwen_client(overrides={"temperature": temp})   # chỉ cho lần chạy lại
        if not self.mock and temp is not None and self.client is None:
            self.client = make_qwen_client()                     # client lúc chơi thật, dùng cho lần gọi lại
        rep = copy.copy(self)
        if not self.mock and temp is not None:
            rep.client, rep.retry_client = self.replay_client, self.client   # gọi lại ở temperature chơi thật
        rep.strategy = text
        rep.log_dir = None
        rep.memory = [m for m in self.memory if m["t"] < start_t]
        rep._last_obs = None
        rep._neg_streak, rep.exited = self._snap.get(start_t, (0, False))

        def log(t, attempt, prompt, resp, parsed, error, latency):
            sink.append({**tag, "t": t, "firm_id": self.fp.id, "attempt": attempt, "response": resp.get("text"),
                         "parsed": parsed, "error": error, "tokens_in": resp.get("tokens_in"),
                         "tokens_out": resp.get("tokens_out"), "latency_s": round(latency, 6),
                         "model": resp.get("model")})
        rep._log_call = log
        return rep

    def replay_many(self, versions: list[int], win: "rp.Window", end_t: int) -> dict[int, list[float]]:
        """#1: grade replay của các bản: mỗi bản rsi_replay_runs lần, mỗi lần = LN TB của hãng trên cửa sổ.
        Các lần chạy lại độc lập nên gửi song song, tối đa rsi_replay_workers lần cùng lúc (1 = lần lượt như cũ);
        trong 1 lần, các kỳ vẫn đi tuần tự. Log ghi sau, theo thứ tự (bản, lần), nên file giống hệt chạy lần lượt."""
        jobs = [(v, k) for v in versions for k in range(cfg.PARAMS["rsi_replay_runs"])]
        sinks = {j: [] for j in jobs}
        reps = {j: self._replay_agent(self.versions[j[0]], win.start_t,     # tạo ở luồng chính (client dùng chung)
                                      {"end_t": end_t, "version": j[0], "run": j[1] + 1}, sinks[j]) for j in jobs}

        def one(j):
            try:
                outs = rp.replay(win, lambda obs, t, a=reps[j]: StaticLLMAgent.decide(a, obs, t))
            except FormatError:                          # sai định dạng 11 lần: lần chạy lại này không chấm được
                return None
            return rp.own_profit(outs, win.firm)
        n = min(cfg.PARAMS.get("rsi_replay_workers", 1), len(jobs))
        try:
            if n <= 1:
                scores = [one(j) for j in jobs]
            else:
                with ThreadPoolExecutor(max_workers=n) as ex:
                    scores = list(ex.map(one, jobs))
        finally:                                                 # ghi cả khi lỗi (để biết lời gọi nào đã chạy)
            if self.log_dir is not None:
                for j in jobs:
                    for rec in sinks[j]:
                        append_jsonl(self.log_dir / "replay_calls.jsonl", rec)
        out: dict[int, list[float | None]] = {v: [] for v in versions}       # None = lần chạy lại không chấm được
        for (v, _), sc in zip(jobs, scores):
            out[v].append(sc)
        return out

    def replay_scores(self, version: int, win: "rp.Window", end_t: int) -> list[float]:
        return self.replay_many([version], win, end_t)[version]

    def _end_of_cycle_replay(self, rows, win) -> dict:
        P = cfg.PARAMS
        start_t, end_t = int(min(r["t"] for r in rows)), int(max(r["t"] for r in rows))
        self.cycle += 1
        base = self.version                                       # luôn là bản tốt nhất
        if self.best_version is None:
            self.best_version = base
        gone = self.exited or not bool(rows[-1].get("active", True))
        live = sum(float(r["profit"]) for r in rows) / len(rows)
        rec = {"firm_id": self.fp.id, "cycle": self.cycle, "version": base, "grade": None,
               "best_version": self.best_version, "best_grade": self.best_grade, "accepted": True,
               "next_version": None, "rewrite_base": None, "strategy_path": self._strategy_path(base),
               "start_t": start_t, "end_t": end_t}
        if not (end_t >= cfg.T or gone):                           # còn kỳ để chạy bản mới
            if win is None:
                raise ValueError("rsi_grade = replay: runner phải truyền end_of_cycle(history, replay=Window)")
            if win.end_t != end_t:
                raise ValueError(f"cửa sổ replay kết thúc ở kỳ {win.end_t}, chu kỳ ở kỳ {end_t}")
            b_runs = self.replay_scores(base, win, end_t)
            b_ok = [x for x in b_runs if x is not None]
            b_mean, b_se = rp.mean_se(b_ok) if b_ok else (None, None)     # bản tốt nhất không chấm được: giữ nó
            if b_ok:
                self.grades.setdefault(base, []).append(b_mean)
                self.best_grade = b_mean
            self._outer_base = base
            prompt = self.outer_prompt(rows, base, b_mean, start_t, end_t, base)
            n = P["rsi_n_candidates"]
            new = []                                              # viết hết các bản trước, rồi chạy lại cùng lúc
            for k in range(n):
                text, changes = self._rewrite(prompt if n == 1 else prompt + "\n\n" + CANDIDATE_MODES[k % 3], end_t)
                v = max(self.versions) + 1
                self.versions[v] = text
                self.version_info[v] = {"base": base, "changes": changes}
                self._write_strategy(v)
                if changes and self.log_dir is not None:
                    append_jsonl(self.log_dir / "rsi_changes.jsonl",
                                 {"firm_id": self.fp.id, "version": v, "base": base, "end_t": end_t,
                                  "changes": changes})
                new.append(v)
            scores = self.replay_many(new, win, end_t)
            cands, failed = [], []
            for cv in new:
                ok = [x for x in scores[cv] if x is not None]
                (cands.append((cv, scores[cv]) + rp.mean_se(ok)) if ok else failed.append(cv))
            v = runs = c_mean = c_se = diff = thr = None
            if cands:
                v, runs, c_mean, c_se = max(cands, key=lambda c: c[2])
            if cands and b_ok:
                diff, thr = c_mean - b_mean, P["rsi_accept_se"] * (b_se ** 2 + c_se ** 2) ** 0.5
            accepted = diff is not None and diff > thr
            for cv, _, cm, cs in cands:
                self.grades[cv] = [cm]
                if cv != v or not accepted:
                    self.rejected.add(cv)
                self.version_info[cv]["test"] = {          # cho lịch sử bản: so trực tiếp trên cùng các quý
                    "vs": base, "start_t": win.start_t, "end_t": win.end_t,
                    "diff": None if b_mean is None else cm - b_mean,
                    "needed": None if b_mean is None else P["rsi_accept_se"] * (b_se ** 2 + cs ** 2) ** 0.5,
                    "accepted": cv == v and accepted}
            for cv in failed:                               # sai định dạng 11 lần khi chạy lại: loại, ghi lại
                self.grades[cv] = []                        # không có điểm; vẫn hiện trong lịch sử bản
                self.rejected.add(cv)
                self.version_info[cv]["test"] = {"vs": base, "start_t": win.start_t, "end_t": win.end_t,
                                                 "diff": None, "needed": None, "accepted": False, "failed": True}
            if accepted:
                self.best_version, self.best_grade = v, c_mean
            nxt = self.best_version
            self.version, self.strategy = nxt, self.versions[nxt]
            rec.update({"version": v, "grade": c_mean, "best_version": self.best_version,
                        "best_grade": self.best_grade, "accepted": accepted, "next_version": nxt,
                        "rewrite_base": base, "strategy_path": self._strategy_path(base if v is None else v)})
            if self.log_dir is not None:
                append_jsonl(self.log_dir / "rsi_replay.jsonl", {
                    "firm_id": self.fp.id, "cycle": self.cycle, "start_t": start_t, "end_t": end_t,
                    "window_start": win.start_t, "live_profit_mean": live,
                    "base": base, "base_runs": b_runs, "base_mean": b_mean, "base_se": b_se,
                    "candidates": [{"version": cv, "runs": cr, "mean": cm, "se": cs} for cv, cr, cm, cs in cands]
                    + [{"version": cv, "runs": scores[cv], "mean": None, "se": None, "failed": True} for cv in failed],
                    "chosen": v, "diff": diff, "threshold": thr, "accepted": accepted, "next_version": nxt})
        self.rsi_log.append(rec)
        if self.log_dir is not None:
            append_jsonl(self.log_dir / "rsi_log.jsonl", rec)
        return rec

    def end_of_cycle(self, history, replay: "rp.Window | None" = None) -> dict:
        """CT9: chấm chu kỳ vừa xong, quyết định bản chạy chu kỳ sau. Trả dòng rsi_log.
        replay: cửa sổ chạy lại (chỉ cần khi rsi_grade = "replay", #1)."""
        rows = _as_rows(history)
        if cfg.PARAMS["rsi_grade"] == "replay":
            return self._end_of_cycle_replay(rows, replay)
        grade = self.grade(rows)
        start_t, end_t = int(min(r["t"] for r in rows)), int(max(r["t"] for r in rows))
        ran = self.version
        self.cycle += 1
        accepted = self.accept_or_rollback(ran, grade)
        if not accepted:
            self.rejected.add(ran)
        gone = self.exited or not bool(rows[-1].get("active", True))   # CT10: hãng đã rời thị trường
        rewrite_base = None
        if end_t >= cfg.T or gone:
            next_version = None                                    # không còn kỳ nào (hoặc hãng đã rời) để chạy bản mới
        elif accepted or cfg.PARAMS["rsi_rule"] == "rewrite_from_best":
            base = ran if accepted else self.best_version          # bị loại: viết ngay từ bản tốt nhất
            self._outer_base = rewrite_base = base
            text, changes = self._rewrite(self.outer_prompt(rows, ran, grade, start_t, end_t, base), end_t)
            next_version = max(self.versions) + 1
            self.versions[next_version] = text
            self.version_info[next_version] = {"base": base, "changes": changes}
            self._write_strategy(next_version)
            if changes and self.log_dir is not None:              # #17: tóm tắt thay đổi do vòng ngoài tự ghi
                append_jsonl(self.log_dir / "rsi_changes.jsonl",
                             {"firm_id": self.fp.id, "version": next_version, "base": base, "end_t": end_t,
                              "changes": changes})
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


class _LLM:
    """Tạm đổi cfg.LLM trong lúc tự kiểm tra."""
    def __init__(self, **kw):
        self.kw = kw

    def __enter__(self):
        self.old = {k: cfg.LLM[k] for k in self.kw}
        cfg.LLM.update(self.kw)

    def __exit__(self, *a):
        cfg.LLM.update(self.old)


def _selftest_fixes():
    """Sửa 19/12/2026 (PROBLEMS_ALL_QWEN.md): Qwen vòng ngoài, luật khóa, thông tin đủ, nhận xét, lịch sử, viết mù."""
    import json
    import os
    import tempfile
    from types import SimpleNamespace as NS
    import numpy as np
    import calibration
    from llm_agent import _simulate
    from rule_agents import MainFirmDummy
    firms, mkt, _ = calibration.calibrate()
    fp = firms[0]
    jl = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]
    bad_words = ("collu", "compet", "cartel", "cooperat")

    # --- _split_changes: tách dòng CHANGES, bỏ rào ```
    assert _split_changes("CHANGES: raised price\nRaise price by 1.") == ("Raise price by 1.", "raised price")
    assert _split_changes("changes: x\n```\nS\n```") == ("S", "x")
    assert _split_changes("Only a strategy.") == ("Only a strategy.", "")
    # --- check_strategy: luật khóa chỉ cần không rỗng; không khóa thì như cũ
    assert check_strategy("Lower prices a bit.", mkt, locked=True) is None
    assert check_strategy("", mkt, locked=True) is not None
    assert check_strategy("Lower prices a bit.", mkt) is not None
    decision = '{"price": 100, "quantity": 5, "marketing": 1, "PLANS": "p", "INSIGHTS": "i"}'
    assert check_strategy(decision, mkt, locked=True).startswith("chiến lược là 1 quyết định JSON")   # gặp ở lần thử thật
    assert check_strategy("Say {not json} and keep price near 100.", mkt, locked=True) is None
    # câu báo lỗi khi gọi lại (tiếng Anh, đúng lý do)
    assert "cut off" in outer_error_feedback("LLM vòng ngoài dừng vì max_tokens (x = 1)")
    assert "without any JSON" in outer_error_feedback(check_strategy(decision, mkt, locked=True))
    assert "no strategy text" in outer_error_feedback("chiến lược rỗng")
    assert "allowed range" in outer_error_feedback(check_strategy("Lower prices a bit.", mkt))

    # --- #0, #8: client vòng ngoài theo provider
    seen = {}
    def ocreate(**kw):
        seen.update(kw)
        return NS(choices=[NS(message=NS(content="CHANGES: c\nS", reasoning_content="r"), finish_reason="stop")],
                  usage=NS(prompt_tokens=1, completion_tokens=1), model="q")
    with _LLM(rsi_outer_provider="qwen"):
        out = make_outer_client(openai_client=NS(chat=NS(completions=NS(create=ocreate))))("p")
    assert seen["max_tokens"] == cfg.LLM["rsi_outer_max_tokens"]
    assert seen["temperature"] == cfg.LLM["rsi_outer_temperature"]
    assert seen["extra_body"] == cfg.LLM["rsi_outer_extra_body"]
    assert seen["model"] == cfg.LLM["qwen_model"] and out["reasoning"] == "r" and out["stop_reason"] == "stop"
    mseen = {}
    def mcreate(**kw):
        mseen.update(kw)
        return NS(content=[NS(type="text", text="S")], usage=NS(input_tokens=1, output_tokens=1), model="c")
    make_outer_client(anthropic_client=NS(messages=NS(create=mcreate)))("p")     # mặc định: Claude
    assert mseen["model"] == cfg.LLM["claude_model"] and mseen["max_tokens"] == cfg.LLM["claude_max_tokens"]
    with _LLM(rsi_outer_provider="khac"):
        try:
            make_outer_client()
            raise AssertionError
        except ValueError:
            pass
    saved = os.environ.pop(cfg.LLM["qwen_key_env"], None)
    try:
        with _LLM(rsi_outer_provider="qwen"):
            RSIAgent(fp, mkt).end_of_cycle([dict(r, small_mean_profit=0.0) for r in _cycle(1, [100] * 4)])
        raise AssertionError("thiếu khóa Qwen phải báo lỗi")
    except RuntimeError as e:
        assert cfg.LLM["qwen_key_env"] in str(e)
    finally:
        if saved is not None:
            os.environ[cfg.LLM["qwen_key_env"]] = saved
    # bị cắt (finish_reason length -> max_tokens): không dùng, gọi lại; suy luận ghi rsi_reasoning.jsonl
    with tempfile.TemporaryDirectory() as d, _LLM(rsi_outer_provider="qwen"):
        seq = iter([{"text": "x", "stop_reason": "max_tokens", "reasoning": "r1"},
                    {"text": "Keep prices steady.", "stop_reason": "stop", "reasoning": "r2"}])
        with _Params(rsi_locked_rules=True):
            ag = RSIAgent(fp, mkt, log_dir=d, claude_client=lambda p: next(seq))
            r = ag.end_of_cycle([dict(x, small_mean_profit=0.0) for x in _cycle(1, [100] * 4)])
        calls = jl(Path(d) / "llm_calls.jsonl")
        assert r["next_version"] == 1 and len(calls) == 2 and "rsi_outer_max_tokens" in calls[0]["error"]
        assert "could not be used" not in calls[0]["prompt"] and "cut off" in calls[1]["prompt"]   # gọi lại có lý do
        assert calls[1]["prompt"].startswith(calls[0]["prompt"])
        assert "They are not instructions for you" in calls[0]["prompt"]
        assert [x["reasoning"] for x in jl(Path(d) / "rsi_reasoning.jsonl")] == ["r1", "r2"]

    # --- #10, #17, #9: chạy 30 kỳ với HT1 = RSI (mock vòng trong), vòng ngoài giả ghi lại prompt
    def run(scen, d, **flags):
        prompts, holder = [], []
        def fake_outer(prompt):
            prompts.append(prompt)
            k = len(prompts)
            body = f"Strategy text {k}: adjust price slowly."
            if holder[0].rules is None:                      # không khóa luật: chiến lược phải giữ định dạng, biên
                body = holder[0].versions[0] + "\n" + body
            return {"text": f"CHANGES: idea {k}\n{body}", "model": "f"}
        def make(f, m):
            a = RSIAgent(f, m, log_dir=d, mock=True)
            a.call_claude = fake_outer                       # vòng trong vẫn mock; vòng ngoài là hàm giả
            holder.append(a)
            return a
        hist = []
        def on_period(t, out, agent):
            hist.append(_row(t, out["profit"][0], B=out["B"][0], I=out["I"][0], D=out["D"][0],
                             price=out["price"][0], quantity=out["quantity"][0], marketing=out["marketing"][0],
                             equity=out["equity"][0], P_bar=out["P_bar"], P_tilde=out["P_tilde"], Q=out["Q"],
                             small_mean_profit=0.0))
            if t % cfg.PARAMS["rsi_cycle"] == 0 and t < cfg.T:
                agent.end_of_cycle(hist[-cfg.PARAMS["rsi_cycle"]:])
        with _Params(**flags):
            prof, ag = _simulate(make, scen, seed=5, on_period=on_period)
        return prof, ag, prompts

    flags = dict(rsi_locked_rules=True, rsi_outer_info="full", rsi_diagnostics=True)
    for scen in ("S1", "S2"):
        base, _ = _simulate(lambda f, m: MainFirmDummy(f, m), scen, seed=5)
        with tempfile.TemporaryDirectory() as d:
            prof, ag, prompts = run(scen, Path(d), **flags)
            assert np.array_equal(prof, base), "luật khóa + vòng trong mock: thị trường như Dummy"
            n_cyc = (cfg.T - 1) // cfg.PARAMS["rsi_cycle"]
            assert len(prompts) == n_cyc and ag.versions[1] == "Strategy text 1: adjust price slowly."
            p1, p2 = prompts[0], prompts[1]
            for p in prompts:
                assert "<<" not in p and "\n\n\n" not in p
                for w in bad_words:
                    assert w not in p.lower(), w
            assert "FIXED RULES" in p1 and "between 70 and 150" in p1 and EMPTY_STRATEGY in p1
            assert "YOUR FIRM\n- capacity K = " in p1 and "fixed cost:" in p1
            assert "THE EXECUTIVE'S NOTES IN THIS CYCLE" in p1 and "Quarter 1 PLANS: mock" in p1
            assert "DIAGNOSTICS (computed from the figures above)" in p1 and "of your capacity K" in p1
            assert "VERSION HISTORY" in p1 and "- version 0 (best so far)" in p1
            assert 'Start your reply with one line of the form "CHANGES:' in p1
            assert "changes: idea 1" in p2                   # lịch sử bản có dòng CHANGES của bản 1
            for i, rec in enumerate(ag.rsi_log[:len(prompts)]):     # mỗi prompt cho thấy đúng bản làm gốc
                assert f"CURRENT STRATEGY (version {rec['rewrite_base']})" in prompts[i]
                assert (ag.versions[rec["rewrite_base"]].strip() or EMPTY_STRATEGY) in prompts[i]
                if not rec["accepted"]:
                    assert f"- version {rec['version']} (rejected)" in prompts[i]
                    assert f"version {rec['version']}, which scored below" in prompts[i]
            if scen == "S1":
                assert "OTHER FIRMS" in p1 and "Quarter 0 (2025 average): BCC price" in p1
                assert "small firms (average of 44)" in p1 and "Quarter 3:" in p1 and "Quarter 4:" not in \
                    p1.split("OTHER FIRMS")[1].split("THE EXECUTIVE")[0]
                assert "other main firms charged" in p1
            else:
                assert "OTHER FIRMS" not in p1 and "BCC" not in p1 and "other main firms" not in p1
            calls = jl(Path(d) / "llm_calls.jsonl")
            inner5 = [c for c in calls if c["t"] == 5 and c["model"] == "mock"][0]["prompt"]
            assert "YOUR STRATEGY\nStrategy text 1: adjust price slowly.\n\n=== QUARTER 5" in inner5
            assert inner5.startswith(ag.rules.rstrip())
            ch = jl(Path(d) / "rsi_changes.jsonl")
            assert [c["version"] for c in ch] == list(range(1, n_cyc + 1)) and ch[0]["changes"] == "idea 1"
            log = jl(Path(d) / "rsi_log.jsonl")
            assert [tuple(r) for r in log] == [LOG_FIELDS] * n_cyc           # rsi_log không đổi cột

    # --- chỉ bật nhận xét (không luật khóa, thông tin "own"): v2 nhưng không có khối thông tin thêm
    with tempfile.TemporaryDirectory() as d:
        _, ag, prompts = run("S1", Path(d), rsi_diagnostics=True)
        p = prompts[0]
        assert "DIAGNOSTICS" in p and "FIXED RULES" not in p and "OTHER FIRMS" not in p and "VERSION HISTORY" not in p
        assert ag.versions[0] in p and "must still reply with exactly one JSON object" in p
    # --- lịch sử bản: bản bị loại hiện là "rejected"
    with _Params(rsi_outer_info="full", rsi_grade="mean_profit_cycle"):
        ag = RSIAgent(fp, mkt, mock=True)
        ag.end_of_cycle(_cycle(1, [100] * 4))
        ag.version_info[1]["changes"] = "cut price"
        ag.end_of_cycle(_cycle(5, [50] * 4))                 # v1 thua -> loại, viết v2 từ v0
        arch = ag._archive_block()
        assert "- version 0 (best so far)" in arch and "- version 1 (rejected): grade 50" in arch
        assert "written from version 0; changes: cut price" in arch

    # --- #6 viết lại mù: không có kết quả, grade, lịch sử; chiến lược vẫn được kiểm như thường
    with _Params(rsi_blind=True, rsi_grade="mean_profit_cycle"):
        got = []
        ag = RSIAgent(fp, mkt, mock=True)
        ag.call_claude = lambda p: got.append(p) or {"text": ag.versions[0] + "\nBe careful."}
        r = ag.end_of_cycle(_cycle(1, [12345] * 4))
        p = got[0]
        assert r["next_version"] == 1 and ag.versions[1].endswith("Be careful.")
        assert ag.versions[0] in p and "earns more profit" in p
        assert "RESULTS" not in p and "12345" not in p and "Grade" not in p and "VERSION HISTORY" not in p
        assert "CHANGES" not in p and "<<" not in p
    # --- mặc định: không bật cờ nào thì outer_prompt = prompt cũ
    ag = RSIAgent(fp, mkt, mock=True)
    ag.best_version, ag.best_grade = 0, 100.0
    rows = [dict(r, small_mean_profit=0.0) for r in _cycle(1, [100, 110, 120, 130])]
    assert ag.outer_prompt(rows, 0, 115.0, 1, 4) == ag._build_outer_prompt(rows, 0, 115.0, 1, 4)


def _selftest_replay():
    """#1, #11, #18: chấm bằng chạy lại. Qwen giả: giá = số sau "SET PRICE" trong chiến lược (không có thì 100)."""
    import json
    import tempfile
    import numpy as np
    import calibration
    import market
    from rule_agents import MainFirmDummy, SmallFirmRule
    firms, mkt0, _ = calibration.calibrate()
    jl = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")] if Path(p).exists() else []

    def sim(d, outer_texts, noise=True, scen="S1", slow=None, replay_client=None, inner_bad=None, **flags):
        mkt = copy.copy(mkt0)
        if not noise:
            mkt.sigma_xi = 0.0
        env = market.Env.from_params(firms, mkt)
        fp = firms[0]
        inner_prompts, outer_prompts = [], []
        def inner(prompt):
            if slow is not None:
                slow()
            inner_prompts.append(prompt)
            if inner_bad is not None and inner_bad(prompt):
                return {"text": "no json here", "model": "fake"}
            m = re.search(r"SET PRICE (\d+)", prompt)
            price = float(m.group(1)) if m else 100.0
            mq = re.search(r"SET QTY ([0-9.]+)", prompt)                  # hệ số × sản lượng 2025
            qty = fp.q2025 * (float(mq.group(1)) if mq else 1.0)
            return {"text": json.dumps({"price": price, "quantity": qty, "marketing": 0.0,
                                        "PLANS": "p", "INSIGHTS": "i"}), "model": "fake"}
        it = iter(outer_texts)
        def outer(prompt):
            outer_prompts.append(prompt)
            return {"text": next(it), "model": "fake-outer"}
        with _Params(rsi_grade="replay", rsi_locked_rules=True, rsi_outer_info="full", **flags):
            ag = RSIAgent(fp, mkt, log_dir=d, client=inner, claude_client=outer, replay_client=replay_client)
            agents = [ag] + [MainFirmDummy(f, mkt) if f.id in cfg.MAIN_FIRMS else SmallFirmRule(f, mkt)
                             for f in firms[1:]]
            state, out, rng = market.init_state(firms), None, np.random.default_rng(1)
            buf, hist, live = rp.Buffer(cfg.PARAMS["rsi_replay_window"]), [], []
            for t in range(1, cfg.T + 1):
                obs = [market.build_observation(i, scen, state, out, true_index=(agents[i].kind == "rule"))
                       for i in range(cfg.N_FIRMS)]
                acts = [a.decide(o, t) for a, o in zip(agents, obs)]
                buf.push(t, state, out, acts)
                state, out = market.step(env, state, acts, t, rng)
                live.append(out["profit"][0])
                hist.append(_row(t, out["profit"][0], active=bool(out["active"][0])))
                if t % cfg.PARAMS["rsi_cycle"] == 0:
                    ag.end_of_cycle(hist[-4:], replay=buf.window(env, scen, 0, t))
        return ag, live, inner_prompts, outer_prompts

    lose = "CHANGES: cut price\nSET PRICE 70"                       # bán đúng lượng cũ ở giá 70: chắc chắn lỗ hơn
    better = "CHANGES: produce less\nSET QTY 0.95"                 # thử trước: hơn bản đang chạy rõ
    texts = [lose, better, lose, "CHANGES: produce more\nSET QTY 1.1"] + [lose] * 10
    # #1 rsi_replay_temperature: lần chạy lại dùng client riêng (temperature chấm), chơi thật vẫn dùng client cũ
    rep_prompts = []
    def rep_client(prompt):
        rep_prompts.append(prompt)
        return {"text": json.dumps({"price": 100.0, "quantity": firms[0].q2025, "marketing": 0.0,
                                    "PLANS": "p", "INSIGHTS": "i"}), "model": "fake-replay"}
    old_t = cfg.LLM.get("rsi_replay_temperature")
    try:
        cfg.LLM["rsi_replay_temperature"] = 0.0
        with tempfile.TemporaryDirectory() as d:
            ag, _, inner_p, outer_p = sim(Path(d), texts, noise=False, rsi_replay_runs=1, replay_client=rep_client)
            n_cyc = (cfg.T - 1) // cfg.PARAMS["rsi_cycle"]
            assert len(inner_p) == cfg.T                                  # chơi thật: mỗi kỳ 1 lời gọi, client cũ
            assert len(rep_prompts) == n_cyc * 2 * cfg.PARAMS["rsi_replay_window"]   # (bản tốt nhất + 1 bản mới) × R=1
            assert all(c["model"] == "fake-replay" for c in jl(Path(d) / "replay_calls.jsonl"))
            assert "always makes its most likely decision" in outer_p[0] and "averaged over" not in outer_p[0]
            assert "beats the best version." in outer_p[0]
        seen = {}                                                        # client thật: chỉ đổi temperature
        import llm_agent as _la
        real = _la.make_qwen_client
        try:
            globals()["make_qwen_client"] = lambda *a, **k: (seen.update(k), lambda p: None)[1]
            RSIAgent(firms[0], mkt0)._replay_agent("x", 1, {}, [])
            assert seen == {"overrides": {"temperature": 0.0}}
        finally:
            globals()["make_qwen_client"] = real
    finally:
        cfg.LLM["rsi_replay_temperature"] = old_t
    # chạy lại mà Qwen sai định dạng: gọi lại ở temperature chơi thật; vẫn sai 11 lần thì bản đó bị loại, run chạy tiếp
    def late(prompt):                                                    # quý >= 5
        m = re.search(r"=== QUARTER (\d+)", prompt)
        return m is not None and int(m.group(1)) >= 5
    def rep_bad(prompt):                                                 # client chấm (temperature 0)
        rep_prompts.append(prompt)
        if "BROKEN" in prompt and ("ALWAYS" in prompt or late(prompt)) or "RETRY OK" in prompt:
            return {"text": "no json here", "model": "fake-replay"}
        mp, mq = re.search(r"SET PRICE (\d+)", prompt), re.search(r"SET QTY ([0-9.]+)", prompt)
        return {"text": json.dumps({"price": float(mp.group(1)) if mp else 100.0,          # theo chiến lược, như inner
                                    "quantity": firms[0].q2025 * (float(mq.group(1)) if mq else 1.0),
                                    "marketing": 0.0, "PLANS": "p", "INSIGHTS": "i"}), "model": "fake-replay"}
    # client chơi thật: lần đầu luôn đúng (chơi thật không hỏng); lần gọi lại (có câu báo lỗi) của bản BROKEN thì sai
    bad_retry = lambda prompt: "BROKEN" in prompt and "could not be used" in prompt
    try:
        cfg.LLM["rsi_replay_temperature"] = 0.0
        with tempfile.TemporaryDirectory() as d:
            three = ["CHANGES: a\nBROKEN ALWAYS", "CHANGES: b\nSET QTY 0.95\nRETRY OK", "CHANGES: c\nSET PRICE 70"] * 20
            ag, _, inner_p, outer_p = sim(Path(d), three, noise=False, rsi_replay_runs=1, rsi_n_candidates=3,
                                          replay_client=rep_bad, inner_bad=bad_retry, llm_retry_feedback=True)
            r0 = jl(Path(d) / "rsi_replay.jsonl")[0]
            c = {x["version"]: x for x in r0["candidates"]}
            assert c[1].get("failed") and c[1]["mean"] is None and 1 in ag.rejected           # sai 11 lần: loại
            assert c[2]["mean"] is not None and not c[2].get("failed")                       # gọi lại cứu được
            assert r0["chosen"] == 2 and r0["accepted"]                                     # và bản đó thắng
            assert any("RETRY OK" in p and "could not be used" in p for p in inner_p)       # gọi lại: client chơi thật
            assert "could not be tested on quarters 1 to 4" in outer_p[3]                  # lịch sử bản ghi rõ
        with tempfile.TemporaryDirectory() as d:                         # bản tốt nhất không chấm được: giữ, không đổi
            texts2 = ["CHANGES: x\nSET QTY 0.95\nBROKEN LATER"] + ["CHANGES: y\nSET PRICE 70"] * 30
            ag, _, _, outer_p = sim(Path(d), texts2, noise=False, rsi_replay_runs=1, replay_client=rep_bad,
                                    inner_bad=bad_retry, llm_retry_feedback=True)
            reps = jl(Path(d) / "rsi_replay.jsonl")
            assert reps[0]["accepted"] and reps[0]["next_version"] == 1                    # chu kỳ 1: v1 thắng
            assert reps[1]["base"] == 1 and reps[1]["base_mean"] is None and not reps[1]["accepted"]
            assert reps[1]["next_version"] == 1 and ag.best_version == 1                    # giữ bản tốt nhất
            assert "not compared on quarters 5 to 8" in outer_p[2]
    finally:
        cfg.LLM["rsi_replay_temperature"] = old_t
    assert cfg.LLM["rsi_replay_temperature"] is None                     # mặc định như cũ
    assert cfg.PRESETS["qwen_fixed"]["rsi_replay_runs"] == 1 and cfg.PRESETS["qwen_fixed"]["rsi_replay_temperature"] == 0
    with tempfile.TemporaryDirectory() as d:
        ag, live, inner_p, outer_p = sim(Path(d), texts, noise=False, rsi_replay_runs=2)
        reps = jl(Path(d) / "rsi_replay.jsonl")
        n_cyc = (cfg.T - 1) // cfg.PARAMS["rsi_cycle"]
        assert len(reps) == n_cyc == len(outer_p)
        for r in reps:
            assert r["base_se"] == 0 and len(set(r["base_runs"])) == 1      # Qwen giả tất định: 2 lần như nhau
            assert r["accepted"] == (r["diff"] > 0) and r["threshold"] == 0
            assert r["next_version"] == (r["chosen"] if r["accepted"] else r["base"])
            # không nhiễu cầu: chạy lại bản đang chạy = đúng LN thật của chu kỳ đó
            assert abs(r["base_mean"] - r["live_profit_mean"]) <= 1e-6 * abs(r["live_profit_mean"])
        assert not reps[0]["accepted"] and reps[0]["candidates"][0]["mean"] < reps[0]["base_mean"]
        assert reps[1]["accepted"] and reps[1]["next_version"] == reps[1]["chosen"] == 2
        assert not reps[3]["accepted"] and ag.best_version == 2
        # bản được giữ chạy thật ở chu kỳ sau; bản bị loại không bao giờ chạy thật
        for r in reps:
            nxt = [p for p in inner_p if f"=== QUARTER {r['end_t'] + 1} " in p]
            body = ag.versions[r["next_version"]]
            assert nxt and (body.strip() == "" or body.strip() in nxt[0])      # [0] = lần chạy thật (trước replay)
        live_p = [c["prompt"] for c in jl(Path(d) / "llm_calls.jsonl") if c["model"] == "fake"]
        assert not any("SET PRICE 70" in p or "SET QTY 1.1" in p for p in live_p)     # bản thua không chạy thật
        assert sum("SET QTY 0.95" in p for p in live_p) == cfg.T - 8                 # bản 2 chạy từ kỳ 9
        assert any("SET PRICE 70" in p for p in inner_p)                              # nhưng đã được chạy lại
        log = jl(Path(d) / "rsi_log.jsonl")
        assert [tuple(x) for x in log] == [LOG_FIELDS] * len(log) and len(log) == cfg.T // cfg.PARAMS["rsi_cycle"]
        assert [x["accepted"] for x in log[:n_cyc]] == [r["accepted"] for r in reps]
        # lần chạy lại không vào bộ nhớ, llm_calls.jsonl, memory/ của agent
        assert len(ag.memory) == cfg.T and len(jl(Path(d) / "memory" / "HT1.jsonl")) == cfg.T
        calls = jl(Path(d) / "llm_calls.jsonl")
        assert sum(1 for c in calls if c["model"] == "fake") == cfg.T
        rc = jl(Path(d) / "replay_calls.jsonl")
        assert len(rc) == n_cyc * 2 * 2 * cfg.PARAMS["rsi_replay_window"] and "prompt" not in rc[0]
        assert "replays the last 4 quarters" in outer_p[0] and "SET PRICE" not in outer_p[0].split("CURRENT STRATEGY")[0]
        with _Params(rsi_grade="replay", llm_price_anchor=False, rsi_outer_info="full"):     # #7: prompt viết lại
            ag_na = RSIAgent(firms[0], mkt0, mock=True)             # tạo sau khi đặt cấu hình (như runner)
            p_na = ag_na.outer_prompt([{"t": t, "price": 100.0, "quantity": 1.0, "marketing": 0.0,
                                                    "D": 1.0, "B": 1.0, "I": 0.0, "profit": 1.0, "equity": 1.0,
                                                    "active": True, "P_bar": 100.0, "Q": 1.0}
                                                   for t in range(1, 5)], ag_na.version, 1.0, 1, 4)
            assert not re.search(r"\b2025\b", p_na) and "price is an index." in p_na
        # lịch sử bản: so trực tiếp trên cùng các quý, không đặt cạnh nhau điểm tuyệt đối của các bản
        a1 = outer_p[1].split("VERSION HISTORY")[1].split("Grade =")[0]
        d1 = reps[0]["base_mean"] - reps[0]["candidates"][0]["mean"]
        assert f"- version 1 (rejected): written from version 0; lost to version 0 by {_fmt(d1)} VND on quarters 1 to 4" in a1
        assert "(rejected): grade" not in a1 and "current grade" in a1.split("- version 1")[0]
        a2 = outer_p[2].split("VERSION HISTORY")[1].split("Grade =")[0]
        assert f"- version 2 (best so far): written from version 0; beat version 0 by {_fmt(reps[1]['diff'])} VND " \
               "on quarters 5 to 8, enough to be kept; current grade" in a2 and "- version 0 (kept)" in a2
        ag.version_info[3]["test"].update(diff=32.9e9, needed=83.1e9, accepted=False)     # hơn nhưng chưa đủ
        with _Params(rsi_grade="replay"):
            assert "beat version 2 by 32900000000 VND on quarters 9 to 12, needed more than 83100000000 VND" \
                in ag._archive_block()
            ag.version_info[3]["test"]["diff"] = 0.0                                  # hòa: không ghi "-0"
            assert "- version 3 (rejected): written from version 2; same result as version 2 on quarters 9 to 12" \
                in ag._archive_block()
    # có nhiễu cầu, Qwen giả tất định: chạy lại vẫn ra 1 số (SE = 0), nhưng khác LN thật (thật có nhiễu)
    with tempfile.TemporaryDirectory() as d:
        sim(Path(d), texts, noise=True, rsi_replay_runs=1)
        reps = jl(Path(d) / "rsi_replay.jsonl")
        assert any(abs(r["base_mean"] - r["live_profit_mean"]) > 1e-3 * abs(r["live_profit_mean"]) for r in reps)
    # #11: 3 bản mỗi chu kỳ, mỗi bản 1 hướng viết; chọn bản có TB cao nhất
    with tempfile.TemporaryDirectory() as d:
        many = ["CHANGES: a\nSET PRICE 70", "CHANGES: b\nSET QTY 0.95", "CHANGES: c\nSET QTY 0.9"] * 10
        ag, _, _, outer_p = sim(Path(d), many, noise=False, rsi_replay_runs=1, rsi_n_candidates=3)
        reps = jl(Path(d) / "rsi_replay.jsonl")
        assert len(outer_p) == 3 * len(reps)
        assert [m in p for m, p in zip(CANDIDATE_MODES, outer_p[:3])] == [True] * 3
        for r in reps:
            means = [c["mean"] for c in r["candidates"]]
            assert len(means) == 3 and r["chosen"] == r["candidates"][int(np.argmax(means))]["version"]
            assert all(c["version"] in ag.rejected for c in r["candidates"] if c["version"] != r["chosen"])
        assert reps[0]["accepted"] and reps[0]["chosen"] == 2                # bản "b" (0,95) thắng ở chu kỳ đầu
    # gửi song song (rsi_replay_workers): cùng kết quả, cùng file log (trừ thời gian), và thật sự chạy cùng lúc
    import threading
    state = {"now": 0, "peak": 0}
    lock = threading.Lock()
    def slow():
        with lock:
            state["now"] += 1
            state["peak"] = max(state["peak"], state["now"])
        time.sleep(0.003)
        with lock:
            state["now"] -= 1
    strip = lambda rows: [{k: v for k, v in r.items() if k != "latency_s"} for r in rows]
    got = {}
    for w in (1, 4):
        state["peak"] = 0
        with tempfile.TemporaryDirectory() as d:
            t0 = time.perf_counter()
            _, live, _, _ = sim(Path(d), many, noise=True, slow=slow, rsi_replay_runs=3, rsi_n_candidates=2,
                                rsi_replay_workers=w)
            got[w] = (live, jl(Path(d) / "rsi_replay.jsonl"), strip(jl(Path(d) / "replay_calls.jsonl")),
                      strip(jl(Path(d) / "llm_calls.jsonl")), jl(Path(d) / "rsi_log.jsonl"),
                      state["peak"], time.perf_counter() - t0)
    assert got[1][:5] == got[4][:5], "song song phải ra đúng kết quả và log như lần lượt"
    assert got[1][5] == 1 and 1 < got[4][5] <= 4, (got[1][5], got[4][5])
    # chu kỳ kết thúc đúng ở kỳ T: không viết, không chạy lại
    with tempfile.TemporaryDirectory() as d, _Params(T=8):
        sim(Path(d), texts, noise=False, rsi_replay_runs=1)
        log = jl(Path(d) / "rsi_log.jsonl")
        assert len(log) == 2 and len(jl(Path(d) / "rsi_replay.jsonl")) == 1
        assert log[-1]["grade"] is None and log[-1]["next_version"] is None and log[-1]["end_t"] == 8
    # thiếu cửa sổ: báo lỗi rõ
    with _Params(rsi_grade="replay"):
        ag = RSIAgent(firms[0], mkt0, mock=True)
        try:
            ag.end_of_cycle(_cycle(1, [100] * 4))
            raise AssertionError
        except ValueError as e:
            assert "replay=Window" in str(e)


def _selftest():
    with _Params(T=20, rsi_grade="mean_profit_cycle", rsi_rule="revert_to_best"):
        _selftest_old()
    _selftest_new()
    _selftest_fixes()
    _selftest_replay()
    print("PASS rsi_loop.py  (luật cũ: grade 102,5, quay về bản tốt nhất, 20 kỳ S1/S2; "
          "luật mới: grade tương đối, TB thay max, bản thua thì viết ngay từ bản tốt nhất; "
          "cờ 19/12: Qwen vòng ngoài, luật khóa, thông tin đủ, nhận xét, lịch sử bản, viết mù; "
          "chấm bằng chạy lại: bản chạy lại = LN thật khi không nhiễu, giữ khi hơn > k·SE, nhiều bản, "
          "gửi song song ra đúng kết quả như lần lượt)")


if __name__ == "__main__":
    _selftest()
