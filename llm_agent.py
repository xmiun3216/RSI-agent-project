"""llm_agent.py — agent LLM tĩnh, vòng trong (Nguyên). GĐ2.

Hàm dùng: CT20 (quan sát S1/S2), CT23 (biên hành động, gọi lại tối đa max_retries).

Mỗi kỳ: build_prompt(obs) -> call_qwen -> parse -> decide trả cfg.Action qua self._bound.
Định dạng trả lời của LLM (dùng chung cho mọi agent LLM): đúng 1 object JSON
{"price": số, "quantity": số, "marketing": số, "PLANS": "…", "INSIGHTS": "…"}.

Khởi tạo: StaticLLMAgent(fp, mkt, *, log_dir=None, mock=False, client=None)
  log_dir: thư mục log của run; có thì ghi llm_calls.jsonl và memory/{firm_id}.jsonl.
  mock:    True thì không gọi API; trả về giá/sản lượng/marketing = kỳ trước (không dùng rng).
  client:  hàm client(prompt: str) -> {"text", "tokens_in", "tokens_out", "model"}; thay cho API thật (dùng khi test).
           None và mock=False: tự tạo client Qwen từ cfg.LLM (khóa lấy từ biến môi trường cfg.LLM["qwen_key_env"]).

Cần trong config.py: PARAMS["llm_memory_periods"] và khối LLM.
Chạy thử API thật ở máy có khóa:  python llm_agent.py --live
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import config as cfg
from rule_agents import Agent

NUM_KEYS = ("price", "quantity", "marketing")
STR_KEYS = ("PLANS", "INSIGHTS")
CALL_FIELDS = ("t", "firm_id", "attempt", "prompt", "response", "parsed", "error",
               "tokens_in", "tokens_out", "latency_s", "model")


# ------------------------------------------------------------------ tiện ích
def _json_default(o):
    if hasattr(o, "item"):          # numpy scalar
        return o.item()
    raise TypeError(f"không ghi được kiểu {type(o)}")


_tls = threading.local()          # sink log của luồng đang chạy trong run_parallel


def append_jsonl(path: Path, rec: dict) -> None:
    """Ghi 1 dòng, mở/đóng mỗi lần để chạy dở vẫn còn log.
    Trong run_parallel: gom lại, ghi sau theo thứ tự cố định (file giống hệt chạy lần lượt)."""
    sink = getattr(_tls, "sink", None)
    if sink is not None:
        sink.append((Path(path), rec))
        return
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, default=_json_default) + "\n")


def run_parallel(fns: list, workers: int) -> list:
    """Chạy các hàm độc lập (mỗi hãng 1 hàm) song song, tối đa workers cùng lúc; trả kết quả đúng thứ tự.
    Dòng log append_jsonl của hàm i được ghi sau, theo thứ tự i = 0, 1, …: file giống hệt chạy lần lượt.
    Hàm i lỗi: ghi log các hàm 0..i rồi báo lỗi đó (như chạy lần lượt dừng ở hàm i).
    workers <= 1: chạy lần lượt như cũ."""
    if workers <= 1 or len(fns) <= 1:
        return [f() for f in fns]
    sinks = [[] for _ in fns]

    def wrap(i):
        _tls.sink = sinks[i]
        try:
            return fns[i]()
        finally:
            _tls.sink = None
    results, errors = [None] * len(fns), [None] * len(fns)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(wrap, i) for i in range(len(fns))]
        for i, fu in enumerate(futs):
            try:
                results[i] = fu.result()
            except BaseException as e:          # noqa: BLE001 — báo lại sau khi ghi log
                errors[i] = e
    for i in range(len(fns)):
        for p, rec in sinks[i]:
            append_jsonl(p, rec)
        if errors[i] is not None:
            raise errors[i]
    return results


_slot_lock = threading.Lock()
_slot = {"n": None, "sem": None}


def llm_slot():
    """#14: giới hạn số lời gọi LLM đang chờ server cùng lúc (cfg.LLM["max_concurrent"]), cho mọi luồng."""
    n = int(cfg.LLM.get("max_concurrent", 8))
    with _slot_lock:
        if _slot["n"] != n:
            _slot["n"], _slot["sem"] = n, threading.BoundedSemaphore(n)
        return _slot["sem"]


def _fmt(x, nd: int = 0) -> str:
    """Số trong prompt: không dấu phân cách hàng nghìn, để LLM không chép dấu phẩy vào JSON (JSON không nhận)."""
    return "n/a" if x is None else f"{x:.{nd}f}"


def render_strategy(template: str, mkt: cfg.MarketParams) -> str:
    """Điền biên CT23 từ config vào chiến lược (không để số cứng trong file prompt)."""
    text = (template.replace("<<P_MIN>>", f"{mkt.p_min:g}")
            .replace("<<P_MAX>>", f"{mkt.p_max:g}")
            .replace("<<M_MAX_PCT>>", f"{mkt.m_max * 100:g}%"))
    assert "<<" not in text, "chiến lược còn token chưa điền"
    return text


# #7 (chưa chốt): bỏ mốc "100 = giá TB 2025" khỏi prompt khi cfg.PARAMS["llm_price_anchor"] = False
ANCHOR_SWAPS = (
    ("given as an index where 100 equals the average market price in 2025.", "given as an index number."),
    ("One basket is the amount of product that earns 100 VND of revenue at the 2025 price level.",
     "A basket is a fixed amount of product, the same for every firm; revenue in VND equals price multiplied by "
     "baskets sold."),
    ("on a price index scale on which the average market price of 2025 is 100.", "given as an index number."),
    ("A basket is the quantity of product that brought in 100 VND of revenue at 2025 prices.",
     "A basket is a fixed amount of product, the same for every firm; revenue in VND equals price multiplied by "
     "baskets sold."),
    ("price is an index (100 = average market price in 2025)", "price is an index"),
)


def price_anchor(text: str) -> str:
    """#7: llm_price_anchor = False -> thay các câu gắn giá 100 với năm 2025; còn sót "2025" thì báo lỗi
    (để không thể tắt mốc mà prompt thực ra không đổi)."""
    if cfg.PARAMS.get("llm_price_anchor", True):
        return text
    for old, new in ANCHOR_SWAPS:
        text = text.replace(old, new)
    if re.search(r"\b2025\b", text):
        raise ValueError("llm_price_anchor = False nhưng prompt vẫn còn '2025': thêm câu đó vào ANCHOR_SWAPS")
    return text


def load_base_strategy(mkt: cfg.MarketParams) -> str:
    """CT23: đọc prompts/<cfg.PARAMS["base_strategy_file"]> (mặc định base_strategy.txt) và điền biên."""
    name = cfg.PARAMS.get("base_strategy_file", "base_strategy.txt")
    return render_strategy(price_anchor((Path(cfg.PROMPTS_DIR) / name).read_text(encoding="utf-8")), mkt)


# Lý do parse_response trả (tiếng Việt, để log) -> câu tiếng Anh gửi lại cho Qwen khi gọi lại (#13).
_ERR_EN = (("không có object JSON", "it contained no JSON object"),
           ("có hơn 1 object JSON", "it contained more than one JSON object"),
           ("phản hồi không phải chuỗi", "it was empty"))


def error_feedback(err: str) -> str:
    """#13: câu báo lỗi định dạng (tiếng Anh) nối vào prompt khi gọi lại."""
    why = next((en for vi, en in _ERR_EN if err.startswith(vi)), None)
    if why is None:
        m = re.match(r"khóa '(\w+)' thiếu hoặc không phải (số hữu hạn|chuỗi)", err or "")
        why = (f"the key \"{m.group(1)}\" was missing or was not "
               + ("a plain number" if m.group(2) == "số hữu hạn" else "a text string")) if m else \
            "it was not in the required format"
    return (f"Your previous reply could not be used because {why}. Reply again with exactly one JSON object "
            "with the keys price, quantity, marketing, PLANS and INSIGHTS, and nothing else: "
            "no examples and no second object.")


# ------------------------------------------------------------------ client API thật (cài đặt trong cfg.LLM)
def _require(name: str):
    v = cfg.LLM.get(name)
    if v in (None, ""):
        raise RuntimeError(f"cfg.LLM['{name}'] chưa điền")
    return v


def _env_key(env_name: str) -> str:
    k = os.environ.get(env_name)
    if not k:
        raise RuntimeError(f"Chưa đặt biến môi trường {env_name} (không ghi khóa vào code)")
    return k


def _is_transient(e: Exception) -> bool:
    """Lỗi tạm thời đáng thử lại: timeout, mất kết nối, 408/409/429, 5xx. Các lỗi 4xx khác thì không."""
    code = getattr(e, "status_code", None)
    if isinstance(code, int):
        return code in (408, 409, 429) or code >= 500
    return any(k in type(e).__name__ for k in ("Timeout", "Connection"))


def _backoff(fn, retries=None, sleep=time.sleep):
    """Thử lại có chờ khi lỗi mạng / rate limit / 5xx (cfg.LLM["net_retries"]).
    Tách khỏi việc gọi lại khi sai định dạng (CT23, cfg.PARAMS["max_retries"])."""
    n = cfg.LLM["net_retries"] if retries is None else retries
    for i in range(n):
        try:
            return fn()
        except Exception as e:
            if not _is_transient(e) or i == n - 1:
                raise
            sleep(min(2 ** i, cfg.LLM["backoff_max_s"]))


def make_qwen_client(openai_client=None, overrides: dict | None = None):
    """Client Qwen qua endpoint OpenAI-compatible (server FTU). openai_client chỉ để test.
    overrides: {"max_tokens", "temperature", "extra_body"} thay cho qwen_* (vòng ngoài RSI dùng, #0, #8);
    temperature / extra_body = None thì không gửi.
    Trả thêm "stop_reason" ("max_tokens" nếu bị cắt) và "reasoning" (khi bật suy luận) nếu server có trả."""
    L = cfg.LLM
    model = _require("qwen_model")
    s = {"max_tokens": L["qwen_max_tokens"], "temperature": L.get("qwen_temperature"),
         "extra_body": L.get("qwen_extra_body")}
    s.update(overrides or {})
    if openai_client is None:
        key, url = _env_key(L["qwen_key_env"]), _require("qwen_base_url")    # kiểm tra trước khi import
        from openai import OpenAI
        openai_client = OpenAI(api_key=key, base_url=url, timeout=L["timeout_s"])

    def client(prompt: str) -> dict:
        kw = {"model": model, "messages": [{"role": "user", "content": prompt}],
              "max_tokens": s["max_tokens"]}
        if s["temperature"] is not None:
            kw["temperature"] = s["temperature"]
        if s["extra_body"]:
            kw["extra_body"] = s["extra_body"]
        r = _backoff(lambda: openai_client.chat.completions.create(**kw))
        u = getattr(r, "usage", None)
        choice = r.choices[0]
        out = {"text": choice.message.content or "",
               "tokens_in": getattr(u, "prompt_tokens", None),
               "tokens_out": getattr(u, "completion_tokens", None),
               "model": getattr(r, "model", model)}
        fin = getattr(choice, "finish_reason", None)
        if fin is not None:
            out["stop_reason"] = "max_tokens" if fin == "length" else fin
        extra = getattr(choice.message, "model_extra", None) or {}
        reasoning = getattr(choice.message, "reasoning_content", None) or extra.get("reasoning_content") \
            or extra.get("reasoning")
        if reasoning:
            out["reasoning"] = reasoning
        return out
    return client


def make_claude_client(anthropic_client=None):
    """Client Claude (vòng ngoài RSI, dùng trong rsi_loop.py). anthropic_client chỉ để test."""
    L = cfg.LLM
    model = _require("claude_model")
    if anthropic_client is None:
        key = _env_key(L["claude_key_env"])
        import anthropic
        if L.get("claude_provider", "anthropic") == "bedrock":
            # Bedrock bedrock-runtime (Opus 4.6 chỉ có ở endpoint này); cần anthropic[bedrock] < 2,
            # vì SDK >= 2 gửi API version 2026-10-21 mà Bedrock từ chối với model <= 4.6
            anthropic_client = anthropic.AnthropicBedrock(api_key=key, aws_region=_require("bedrock_region"),
                                                          timeout=L["timeout_s"])
        else:
            anthropic_client = anthropic.Anthropic(api_key=key, timeout=L["timeout_s"])

    def client(prompt: str) -> dict:
        kw = {"model": model, "max_tokens": L["claude_max_tokens"],
              "messages": [{"role": "user", "content": prompt}]}
        if L.get("claude_temperature") is not None:      # một số model Claude không nhận tham số này
            kw["temperature"] = L["claude_temperature"]
        r = _backoff(lambda: anthropic_client.messages.create(**kw))
        return {"text": "".join(b.text for b in r.content if getattr(b, "type", "") == "text"),
                "tokens_in": r.usage.input_tokens, "tokens_out": r.usage.output_tokens,
                "model": getattr(r, "model", model),
                "stop_reason": getattr(r, "stop_reason", None)}   # "max_tokens" = bị cắt; "refusal" = từ chối
    return client


def _obs_is_live(obs: dict) -> bool:
    """CT10: False nếu kết quả kỳ trước của hãng không hữu hạn (hãng đã rời thị trường: market.step ghi giá NaN)."""
    return all(v is None or math.isfinite(v) for v in obs["own"].values())


def _update_neg_streak(streak: int, obs: dict) -> int:
    """CT10: số kỳ liên tiếp Equity < 0, đếm từ obs như market.finance_exit.
    Kỳ 1 (profit = None) là vốn chủ kỳ 0, market không đếm nên cũng không đếm ở đây."""
    own = obs["own"]
    if own["profit"] is None:
        return streak
    return streak + 1 if own["equity"] < 0 else 0


def small_firm_average(rivals: dict) -> dict | None:
    """TB giá và marketing của các DN nhỏ còn hoạt động trong rivals (S1). None nếu không còn DN nhỏ nào."""
    small = [r for f, r in rivals.items() if f in cfg.SMALL_FIRMS]
    if not small:
        return None
    return {"n": len(small), "price": sum(r["price"] for r in small) / len(small),
            "marketing": sum(r["marketing"] for r in small) / len(small)}


def rival_lines(rivals: dict, mode: str = "all") -> list[str]:
    """CT20 (S1): dòng đối thủ trong prompt. "all" = mọi hãng (cách cũ); "main" = DN chính + 1 dòng TB DN nhỏ (#4)."""
    if mode == "all":
        return [f"- {fid}: price {_fmt(r['price'], 2)}; marketing {_fmt(r['marketing'])}"
                for fid, r in rivals.items()]
    if mode != "main":
        raise ValueError(f"s1_rivals = {mode!r}")
    L = [f"- {fid}: price {_fmt(r['price'], 2)}; marketing {_fmt(r['marketing'])}"
         for fid, r in rivals.items() if fid in cfg.MAIN_FIRMS]
    avg = small_firm_average(rivals)
    if avg is not None:
        L.append(f"- small firms (average of the {avg['n']} still in the market): price {_fmt(avg['price'], 2)}; "
                 f"marketing {_fmt(avg['marketing'])}")
    return L


class FormatError(RuntimeError):
    """CT23: LLM trả sai định dạng ở mọi lần gọi (1 + max_retries). Lỗi của câu trả lời, không phải lỗi code hay server."""


# ------------------------------------------------------------------ parse
def strip_thinking(text: str) -> str:
    """Bỏ khối suy luận <think>...</think> của model (có thể chứa {} làm hỏng parse).
    Thiếu thẻ mở (model chỉ in </think>) thì lấy phần sau thẻ đóng cuối cùng; thẻ mở không đóng thì bỏ phần từ thẻ mở."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    if "</think>" in text:
        text = text.rsplit("</think>", 1)[1]
    if "<think>" in text:
        text = text.split("<think>", 1)[0]
    return text


def _json_objects(text: str) -> list[dict]:
    """Mọi object JSON cấp cao nhất trong text (bỏ qua chữ và rào ``` xung quanh)."""
    dec, objs, i = json.JSONDecoder(), [], 0
    while True:
        j = text.find("{", i)
        if j < 0:
            return objs
        try:
            obj, end = dec.raw_decode(text, j)
        except ValueError:
            i = j + 1
            continue
        objs.append(obj)
        i = end


def parse_response(text) -> tuple[dict | None, str | None]:
    """Trả (parsed, None) nếu đúng định dạng, ngược lại (None, lý do)."""
    if not isinstance(text, str):
        return None, "phản hồi không phải chuỗi"
    text = strip_thinking(text)
    objs = _json_objects(text)
    if not objs:
        return None, "không có object JSON"
    if len(objs) > 1:
        return None, "có hơn 1 object JSON"
    o = objs[0]
    out = {}
    for k in NUM_KEYS:
        v = o.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            return None, f"khóa '{k}' thiếu hoặc không phải số hữu hạn"
        out[k] = float(v)
    for k in STR_KEYS:
        if not isinstance(o.get(k), str):
            return None, f"khóa '{k}' thiếu hoặc không phải chuỗi"
        out[k] = o[k]
    return out, None


# ------------------------------------------------------------------ agent
class StaticLLMAgent(Agent):
    """Agent LLM với chiến lược cố định (chỉ vòng trong). CT20, CT23."""
    kind = "llm_static"

    def __init__(self, fp: cfg.FirmParams, mkt: cfg.MarketParams, *,
                 log_dir=None, mock: bool = False, client=None):
        super().__init__(fp, mkt)
        self.log_dir = Path(log_dir) if log_dir is not None else None
        self.mock = mock
        self.client = client
        self.strategy = load_base_strategy(mkt)
        self.rules: str | None = None       # #10: luật khóa (RSI rsi_locked_rules); None = chiến lược là cả prompt đầu
        self.memory: list[dict] = []        # PLANS/INSIGHTS từng kỳ
        self._last_obs: dict | None = None
        self.retry_client = None            # client cho các lần gọi lại (chạy lại để chấm: temperature lúc chơi thật)
        self._neg_streak = 0                # CT10: số kỳ liên tiếp Equity < 0 (theo obs)
        self.exited = False                 # CT10: hãng đã rời thị trường

    # ---- prompt
    def prompt_head(self) -> str:
        """Phần đầu prompt: chiến lược; với luật khóa (#10) là luật + mục chiến lược (bỏ mục nếu rỗng)."""
        if self.rules is None:
            return self.strategy.rstrip()
        s = self.strategy.strip()
        return self.rules.rstrip() + ("\n\nYOUR STRATEGY\n" + s if s else "")

    def build_prompt(self, obs: dict, t: int) -> str:
        """CT20, CT23: ghép prompt từ chiến lược, giới hạn kỳ này, kết quả kỳ trước (obs) và bộ nhớ."""
        own, mk = obs["own"], obs["market"]
        m_cap = own.get("marketing_cap")                 # CT23 (A7: trần do market.py tính)
        if m_cap is None:
            m_cap = self.mkt.m_max * own["price"] * own["sales"]
        quarter = f"=== QUARTER {t} of {cfg.T} ===" if cfg.PARAMS.get("llm_show_T", True) \
            else f"=== QUARTER {t} ==="                  # #19: không cho biết kỳ cuối
        L = [self.prompt_head(), "", quarter,
             f"Your firm: {obs['firm_id']}. Capacity K = {_fmt(self.fp.K)} baskets per quarter.",
             "Limits this quarter: "
             f"price {self.mkt.p_min:g} to {self.mkt.p_max:g}; "
             f"quantity 0 to {_fmt(self.fp.K)} baskets; marketing 0 to {_fmt(m_cap)} VND."]
        if cfg.PARAMS.get("llm_show_costs_demand"):
            L += self.cost_lines(own.get("cost_mult", 1.0))
        if t == 1:
            L.append("This is the first quarter. The figures below are the 2025 quarterly averages; "
                     "no profit figure is available yet." if cfg.PARAMS.get("llm_price_anchor", True) else
                     "This is the first quarter. The figures below are from the quarter before the simulation "
                     "started; no profit figure is available yet.")
        L += ["", "Your results in the previous quarter:",
              f"- price index you set: {_fmt(own['price'], 2)}",
              f"- baskets sold: {_fmt(own['sales'])}"]
        if cfg.PARAMS.get("llm_show_costs_demand") and own.get("demand") is not None:
            short = max(own["demand"] - own["sales"], 0.0)
            L += [f"- baskets customers wanted to buy from you (demand): {_fmt(own['demand'])}",
                  f"- customers you could not serve because you had no baskets left: {_fmt(short)}"]
        L += [
              f"- profit (VND): {_fmt(own['profit'])}",
              f"- inventory at end of quarter (baskets): {_fmt(own['inventory'])}",
              f"- equity (VND): {_fmt(own['equity'])}",
              f"- marketing spent (VND): {_fmt(own['marketing'])}",
              "", "Market information:",
              f"- market price index (average price weighted by sales): {_fmt(mk['price_index'], 2)}",
              f"- total baskets sold in the whole market: {_fmt(mk['total_sales'])}"]
        if "rivals" in obs:                       # chỉ S1 (CT20)
            L += ["", "Other firms in the previous quarter (price index; marketing spend in VND):"]
            L += rival_lines(obs["rivals"], cfg.PARAMS.get("s1_rivals", "all"))
        n = cfg.PARAMS["llm_memory_periods"]
        recent = self.memory[-n:] if n > 0 else []
        if recent:
            L += ["", "Your notes from earlier quarters (oldest first):"]
            for m in recent:
                L += [f"Quarter {m['t']} PLANS: {m['PLANS']}", f"Quarter {m['t']} INSIGHTS: {m['INSIGHTS']}"]
        L += ["", f"Choose your price, quantity and marketing for quarter {t}. "
                  "Reply with exactly one JSON object and nothing else."]
        w = cfg.PARAMS.get("llm_notes_max_words")
        if w:                                     # chưa chốt: giới hạn độ dài ghi chú để gọi nhanh hơn
            L[-1] += f" Keep PLANS and INSIGHTS short: at most {w} words each."
        return "\n".join(L)

    def cost_lines(self, cost_mult: float = 1.0) -> list[str]:
        """A5 (review GĐ3): cấu trúc chi phí của chính hãng (CT8, CT10). cost_mult = hệ số chi phí kỳ trước
        (cú sốc, CT51): khác 1 thì ghi chi phí thực tế của kỳ trước; bằng 1 thì đúng câu chữ cũ."""
        fp, mk = self.fp, self.mkt
        c = fp.c * cost_mult
        h = mk.h_ratio * c
        head = "Your cost structure (the same every quarter):" if cost_mult == 1.0 else (
            f"Your cost structure (as it was in the previous quarter: input costs were {abs(cost_mult - 1):.1%} "
            f"{'higher' if cost_mult > 1 else 'lower'} than usual; the usual figure is {_fmt(fp.c, 2)} instead of "
            f"{_fmt(c, 2)} VND per basket):")
        return ["", head,
                f"- producing q baskets costs {_fmt(c, 2)} x q + ({_fmt(mk.kappa, 2)} / 2) x q x q / K VND. "
                f"One more basket costs {_fmt(c, 2)} + {_fmt(mk.kappa, 2)} x q / K VND: "
                f"{_fmt(c, 2)} VND when q is 0 and {_fmt(c + mk.kappa, 2)} VND at full capacity.",
                f"- fixed cost: {_fmt(fp.F)} VND per quarter, paid even if you produce nothing.",
                f"- each basket left in inventory costs {_fmt(h, 3)} VND per quarter to hold, and "
                f"{mk.delta * 100:g}% of inventory is lost each quarter.",
                "- profit = price x baskets sold - production cost - fixed cost - marketing - holding cost. "
                "Production cost counts in the quarter you produce; revenue counts in the quarter you sell.",
                f"- interest of {_fmt(fp.interest)} VND per quarter and a {mk.tax_rate * 100:g}% tax on positive "
                "profit after interest are taken from equity."]

    # ---- gọi LLM
    def call_qwen(self, prompt: str, retry: bool = False) -> dict:
        """CT23: gọi LLM vòng trong (mock, client truyền vào, hoặc Qwen từ cfg.LLM). Trả {"text", "tokens_in", "tokens_out", "model"}.
        retry = True và có retry_client (chỉ khi chạy lại để chấm): lần gọi lại dùng client đó."""
        if self.mock:
            o = self._last_obs["own"]
            text = json.dumps({"price": o["price"], "quantity": o["sales"],
                               "marketing": o["marketing"], "PLANS": "mock", "INSIGHTS": "mock"})
            return {"text": text, "tokens_in": 0, "tokens_out": 0, "model": "mock"}
        if self.client is None:
            self.client = make_qwen_client()          # tạo 1 lần từ cfg.LLM; thiếu khóa thì RuntimeError
        cl = self.client
        if retry and getattr(self, "retry_client", None) is not None:
            cl = self.retry_client
        with llm_slot():                              # #14: giới hạn số lời gọi cùng lúc
            resp = cl(prompt)
        if not isinstance(resp, dict) or "text" not in resp:
            raise TypeError("client phải trả dict có khóa 'text'")
        return resp

    def parse(self, text) -> tuple[dict | None, str | None]:
        """CT23: kiểm tra đúng 1 object JSON. Trả (parsed, None) hoặc (None, lý do)."""
        return parse_response(text)

    # ---- log
    def _log_call(self, t, attempt, prompt, resp, parsed, error, latency):
        """CT23: ghi 1 dòng llm_calls.jsonl cho mỗi lần gọi."""
        if self.log_dir is None:
            return
        append_jsonl(self.log_dir / "llm_calls.jsonl", {
            "t": t, "firm_id": self.fp.id, "attempt": attempt, "prompt": prompt,
            "response": resp.get("text"), "parsed": parsed, "error": error,
            "tokens_in": resp.get("tokens_in"), "tokens_out": resp.get("tokens_out"),
            "latency_s": round(latency, 6), "model": resp.get("model")})

    # ---- quyết định
    def decide(self, obs: dict, t: int) -> cfg.Action:
        """CT20, CT23: gọi lại khi sai định dạng, tối đa max_retries lần gọi lại."""
        # Hãng đã rời thị trường (CT10): không gọi API, market bỏ qua hành động này.
        # Kỳ ngay sau khi rời, obs vẫn hữu hạn, nên đếm thêm số kỳ Equity < 0 liên tiếp như market.
        if not self.exited:
            self._neg_streak = _update_neg_streak(self._neg_streak, obs) if _obs_is_live(obs) else 0
            self.exited = not _obs_is_live(obs) or self._neg_streak >= self.mkt.N_exit
        if self.exited:
            return self._bound(self.mkt.p_min, 0.0, 0.0, {"own": {"price": 0.0, "sales": 0.0}})   # CT23
        self._last_obs = obs
        base_prompt = self.build_prompt(obs, t)
        n_attempts = 1 + cfg.PARAMS["max_retries"]
        err = None
        for attempt in range(1, n_attempts + 1):
            prompt = base_prompt                         # #13: gọi lại có kèm lý do lần trước sai (nếu bật)
            if err is not None and cfg.PARAMS.get("llm_retry_feedback"):
                prompt = base_prompt + "\n\n" + error_feedback(err)
            t0 = time.perf_counter()
            resp = self.call_qwen(prompt, retry=attempt > 1)
            latency = time.perf_counter() - t0
            parsed, err = self.parse(resp.get("text"))
            self._log_call(t, attempt, prompt, resp, parsed, err, latency)
            if parsed is not None:
                break
        else:
            raise FormatError(f"{self.fp.id} kỳ {t}: phản hồi sai định dạng sau {n_attempts} lần gọi "
                               f"(1 + {cfg.PARAMS['max_retries']} lần gọi lại). Lỗi cuối: {err}")
        rec = {"t": t, "firm_id": self.fp.id, "PLANS": parsed["PLANS"], "INSIGHTS": parsed["INSIGHTS"]}
        self.memory.append(rec)
        if self.log_dir is not None:
            append_jsonl(self.log_dir / "memory" / f"{self.fp.id}.jsonl", rec)
        return self._bound(parsed["price"], parsed["quantity"], parsed["marketing"], obs)


# ------------------------------------------------------------------ tự kiểm tra
def _simulate(make_ht1, scenario="S1", seed=0, n_periods=None, on_period=None):
    """Chạy market.step với HT1 do make_ht1(fp, mkt) tạo; 5 DN chính còn lại là Dummy, 44 DN nhỏ là luật.
    Chỉ dùng để tự kiểm tra. Trả (mảng lợi nhuận [kỳ, hãng], HT1)."""
    import numpy as np
    import calibration
    import market
    from rule_agents import MainFirmDummy, SmallFirmRule

    n_periods = cfg.T if n_periods is None else n_periods
    firms, mkt, _ = calibration.calibrate()
    env, state = market.Env.from_params(firms, mkt), market.init_state(firms)
    agents = [make_ht1(fp, mkt) if i == 0 else
              SmallFirmRule(fp, mkt) if fp.id in cfg.SMALL_FIRMS else MainFirmDummy(fp, mkt)
              for i, fp in enumerate(firms)]
    rng, out, profits = np.random.default_rng(seed), None, []
    for t in range(1, n_periods + 1):
        obs = [market.build_observation(i, scenario, state, out, true_index=(agents[i].kind == "rule"))
               for i in range(cfg.N_FIRMS)]
        actions = [ag.decide(o, t) for ag, o in zip(agents, obs)]
        state, out = market.step(env, state, actions, t, rng, None)
        profits.append(out["profit"].copy())
        if on_period is not None:
            on_period(t, out, agents[0])
    return np.array(profits), agents[0]


def _selftest():
    import tempfile
    import numpy as np
    import calibration
    import market
    from rule_agents import MainFirmDummy

    good = '{"price": 101.5, "quantity": 5, "marketing": 7, "PLANS": "p", "INSIGHTS": "i"}'
    # --- parse
    ok, e = parse_response(good)
    assert e is None and ok == {"price": 101.5, "quantity": 5.0, "marketing": 7.0, "PLANS": "p", "INSIGHTS": "i"}
    assert parse_response("Sure!\n```json\n" + good + "\n```")[1] is None          # chữ + rào code
    assert parse_response('{"note": {"a": 1}} ' + good.replace("101.5", "9"))[0] is None   # 2 object
    bad = [
        "không có json", "", None,
        good.replace('"price": 101.5, ', ""),                                   # thiếu price
        good.replace("101.5", '"101.5"'),                                       # số dạng chuỗi
        good.replace("101.5", "NaN"), good.replace("101.5", "Infinity"),
        good.replace("101.5", "true"),
        good.replace('"PLANS": "p", ', ""),                                     # thiếu PLANS
        good.replace('"INSIGHTS": "i"', '"INSIGHTS": 3'),
        good.rstrip("}"),                                                       # JSON cụt
    ]
    for b in bad:
        assert parse_response(b)[0] is None, b
    # khối suy luận có {} không làm hỏng parse
    think = '<think>Let me try {"price": 1} or {a}.</think>\n'
    assert parse_response(think + good)[0] == ok
    assert parse_response('thinking {x}</think>' + good)[0] == ok                  # thiếu thẻ mở
    assert parse_response(think + "không có json")[0] is None
    assert parse_response('<think>{"price": 1}')[0] is None                         # think không đóng, chưa có đáp án

    firms, mkt, _ = calibration.calibrate()
    st = market.init_state(firms)
    fp = firms[0]
    obs1 = {s: market.build_observation(0, s, st, None) for s in ("S1", "S2")}

    # --- prompt: S1 có đối thủ, S2 không; kỳ 1 không lỗi; trung lập
    a = StaticLLMAgent(fp, mkt, mock=True)
    # cú sốc chi phí: chỉ khi kỳ trước có sốc thì prompt ghi chi phí mới
    up = {**obs1["S2"], "own": {**obs1["S2"]["own"], "cost_mult": 1.1}}
    assert "the same every quarter" in a.build_prompt(obs1["S2"], 1) and "than usual" not in a.build_prompt(obs1["S2"], 1)
    pu = a.build_prompt(up, 18)
    assert "input costs were 10.0% higher than usual" in pu and f"{fp.c * 1.1:.2f} x q" in pu
    assert "the same every quarter" not in pu
    # #7 bỏ mốc giá 100: không còn "2025" ở cả 2 file luật và prompt quý 1; số liệu không đổi
    old_a = cfg.PARAMS["llm_price_anchor"]
    try:
        cfg.PARAMS["llm_price_anchor"] = False
        for name in ("base_strategy.txt", "base_strategy_alt.txt"):
            cfg.PARAMS["base_strategy_file"] = name
            txt = load_base_strategy(mkt)
            assert not re.search(r"\b2025\b", txt) and "given as an index number." in txt and "revenue in VND equals price" in txt
        cfg.PARAMS["base_strategy_file"] = "base_strategy.txt"
        a_na = StaticLLMAgent(fp, mkt, mock=True)              # agent tạo sau khi đặt cấu hình (như runner)
        q1 = a_na.build_prompt(obs1["S1"], 1)
        assert not re.search(r"\b2025\b", q1) and "before the simulation started" in q1
        try:
            price_anchor("still 2025 here")
            raise AssertionError("phải báo lỗi khi còn sót 2025")
        except ValueError:
            pass
    finally:
        cfg.PARAMS["llm_price_anchor"], cfg.PARAMS["base_strategy_file"] = old_a, "base_strategy.txt"
    assert "2025 quarterly averages" in a.build_prompt(obs1["S1"], 1)     # mặc định: như cũ
    assert "at most" not in a.build_prompt(obs1["S2"], 1)               # giới hạn ghi chú: mặc định không có
    old_w = cfg.PARAMS["llm_notes_max_words"]
    cfg.PARAMS["llm_notes_max_words"] = 60
    try:
        assert a.build_prompt(obs1["S2"], 1).endswith("Keep PLANS and INSIGHTS short: at most 60 words each.")
    finally:
        cfg.PARAMS["llm_notes_max_words"] = old_w
    p1, p2 = a.build_prompt(obs1["S1"], 1), a.build_prompt(obs1["S2"], 1)
    assert "BCC" in p1 and "S44" in p1 and "BCC" not in p2 and "S44" not in p2
    assert "profit (VND): n/a" in p1 and "total baskets sold in the whole market: n/a" in p1
    assert "between 70 and 150" in p1 and "3% of last quarter" in p1 and "<<" not in p1
    assert not re.search(r"\d,\d{3}", p1), "số trong prompt không được có dấu phẩy hàng nghìn"
    for w in ("collu", "compet", "cartel", "cooperat", "rival firms"):
        assert w not in p1.lower() and w not in p2.lower(), w

    # --- biên CT23: giá trị ngoài biên bị cắt
    wild = '{"price": 1e9, "quantity": 1e30, "marketing": 1e30, "PLANS": "", "INSIGHTS": ""}'
    ag = StaticLLMAgent(fp, mkt, client=lambda p: {"text": wild})
    act = ag.decide(obs1["S1"], 1)
    own = obs1["S1"]["own"]
    assert act.price == mkt.p_max and act.quantity == fp.K
    assert abs(act.marketing - own["marketing_cap"]) <= 1e-9 * own["marketing_cap"]   # CT23 (A7: trần do market.py tính)
    assert abs(own["marketing_cap"] - mkt.m_max * own["price"] * own["sales"]) <= 1e-9 * own["marketing_cap"]   # kỳ 1 = doanh thu 2025
    low = '{"price": -5, "quantity": -1, "marketing": -1, "PLANS": "", "INSIGHTS": ""}'
    act = StaticLLMAgent(fp, mkt, client=lambda p: {"text": low}).decide(obs1["S1"], 1)
    assert (act.price, act.quantity, act.marketing) == (mkt.p_min, 0.0, 0.0)

    # --- gọi lại: 2 lần sai rồi đúng -> 3 attempt; luôn sai -> RuntimeError sau 1 + max_retries lần
    with tempfile.TemporaryDirectory() as d:
        seq = iter(["xin chào", '{"price": "1"}', good])
        ag = StaticLLMAgent(fp, mkt, log_dir=d, client=lambda p: {"text": next(seq), "tokens_in": 3,
                                                                  "tokens_out": 4, "model": "m"})
        act = ag.decide(obs1["S1"], 1)
        rows = [json.loads(l) for l in open(Path(d) / "llm_calls.jsonl", encoding="utf-8")]
        assert [r["attempt"] for r in rows] == [1, 2, 3]
        assert rows[0]["error"] and rows[1]["error"] and rows[2]["error"] is None
        assert rows[0]["prompt"] == rows[2]["prompt"]    # mặc định (llm_retry_feedback = False): gọi lại y nguyên prompt
        assert rows[2]["parsed"]["price"] == 101.5 and act.price == 101.5
        assert len(ag.memory) == 1                       # chỉ lần thành công vào bộ nhớ
        calls = []
        bad_ag = StaticLLMAgent(fp, mkt, log_dir=d + "/x",
                                client=lambda p: calls.append(1) or {"text": "sai"})
        try:
            bad_ag.decide(obs1["S1"], 1)
            raise AssertionError("phải FormatError")
        except FormatError:                              # lớp con của RuntimeError: code cũ bắt RuntimeError vẫn đúng
            pass
        assert len(calls) == 1 + cfg.PARAMS["max_retries"]
        assert len(bad_ag.memory) == 0
        # retry_client (chỉ khi chạy lại để chấm): lần đầu dùng client, các lần gọi lại dùng retry_client
        first, again = [], []
        ag2 = StaticLLMAgent(fp, mkt, client=lambda p: first.append(1) or {"text": "sai"})
        ag2.retry_client = lambda p: again.append(1) or {"text": good}
        assert ag2.decide(obs1["S1"], 1).price == 101.5 and (len(first), len(again)) == (1, 1)
        assert StaticLLMAgent(fp, mkt, mock=True).retry_client is None      # mặc định: không dùng
    saved = os.environ.pop(cfg.LLM["qwen_key_env"], None)
    try:
        StaticLLMAgent(fp, mkt).decide(obs1["S1"], 1)     # không client, chưa đặt khóa -> RuntimeError
        raise AssertionError("thiếu khóa phải báo lỗi")
    except RuntimeError as e:
        assert cfg.LLM["qwen_key_env"] in str(e)
    finally:
        if saved is not None:
            os.environ[cfg.LLM["qwen_key_env"]] = saved

    # --- bộ nhớ vào prompt: chỉ llm_memory_periods kỳ gần nhất
    ag = StaticLLMAgent(fp, mkt, mock=True)
    ag.memory = [{"t": i, "PLANS": f"plan{i}", "INSIGHTS": f"ins{i}"} for i in range(1, 8)]
    n = cfg.PARAMS["llm_memory_periods"]
    pr = ag.build_prompt(obs1["S2"], 8)
    assert f"plan{7}" in pr and f"plan{7 - n + 1}" in pr and f"plan{7 - n}" not in pr

    # --- chạy 20 kỳ: mock cho kết quả đúng bằng MainFirmDummy, ở cả S1 và S2, cùng seed thì giống hệt
    for scen in ("S1", "S2"):
        base, _ = _simulate(lambda f, m: MainFirmDummy(f, m), scen, seed=3)
        with tempfile.TemporaryDirectory() as d:
            run1, ht1 = _simulate(lambda f, m: StaticLLMAgent(f, m, log_dir=d, mock=True), scen, seed=3)
            assert np.array_equal(run1, base), "mock phải cho kết quả như MainFirmDummy"
            calls = [json.loads(l) for l in open(Path(d) / "llm_calls.jsonl", encoding="utf-8")]
            mem = [json.loads(l) for l in open(Path(d) / "memory" / "HT1.jsonl", encoding="utf-8")]
            assert len(calls) == cfg.T and len(mem) == cfg.T
            assert all(set(c) == set(CALL_FIELDS) for c in calls)
            assert [c["t"] for c in calls] == list(range(1, cfg.T + 1))
            assert ht1.kind == "llm_static"
            assert (("BCC" in calls[0]["prompt"]) == (scen == "S1"))
        run2, _ = _simulate(lambda f, m: StaticLLMAgent(f, m, mock=True), scen, seed=3)
        assert np.array_equal(run2, base)

    class _Err(Exception):
        def __init__(self, code=None, name=None):
            self.status_code = code
            if name:
                self.__class__ = type(name, (_Err,), {})

    # --- hãng đã rời thị trường: không gọi API, không ghi bộ nhớ, trả hành động trong biên
    env = market.Env.from_params(firms, mkt)
    st_off = market.init_state(firms)
    st_off.active[0] = False
    _, o_off = market.step(env, st_off, [], 1, np.random.default_rng(0))
    obs_off = market.build_observation(0, "S1", st_off, o_off)
    assert not _obs_is_live(obs_off) and _obs_is_live(obs1["S1"])
    def _boom(prompt):
        raise AssertionError("hãng đã rời không được gọi API")
    with tempfile.TemporaryDirectory() as d:
        ag_off = StaticLLMAgent(fp, mkt, log_dir=d, client=_boom)
        a_off = ag_off.decide(obs_off, 2)
        assert (a_off.price, a_off.quantity, a_off.marketing) == (mkt.p_min, 0.0, 0.0)
        assert ag_off.memory == [] and not (Path(d) / "llm_calls.jsonl").exists()

    # --- kỳ ngay sau khi rời (obs còn hữu hạn): Equity < 0 đủ N_exit kỳ liên tiếp thì không gọi API nữa
    def _obs_eq(eq, profit=1.0):
        o = json.loads(json.dumps(obs1["S2"]))
        o["own"]["equity"], o["own"]["profit"] = eq, profit
        return o
    calls_x = []
    ag_x = StaticLLMAgent(fp, mkt, client=lambda p: calls_x.append(1) or {"text": good})
    ag_x.decide(_obs_eq(-1.0, None), 1)                  # kỳ 1: vốn chủ kỳ 0, không đếm
    seq_eq = [-1.0, 5.0] + [-1.0] * mkt.N_exit             # âm, dương (đặt lại), rồi âm N_exit kỳ liền
    for k, eq in enumerate(seq_eq, start=2):
        ag_x.decide(_obs_eq(eq), k)
    assert ag_x.exited and len(calls_x) == 1 + len(seq_eq) - 1     # lần cuối (đủ N_exit kỳ âm) không gọi
    n_before = len(calls_x)
    ag_x.decide(_obs_eq(10.0), 99)                         # đã rời thì không quay lại
    assert len(calls_x) == n_before
    calls_y = []
    ag_y = StaticLLMAgent(fp, mkt, client=lambda p: calls_y.append(1) or {"text": good})
    for k in range(2, 2 + mkt.N_exit - 1):                # âm N_exit − 1 kỳ: vẫn hoạt động
        ag_y.decide(_obs_eq(-1.0), k)
    assert not ag_y.exited and len(calls_y) == mkt.N_exit - 1

    # --- trần backoff lấy từ cfg.LLM
    old_cap, waits8 = cfg.LLM["backoff_max_s"], []
    cfg.LLM["backoff_max_s"] = 3
    try:
        _backoff(lambda: (_ for _ in ()).throw(_Err(503)), retries=6, sleep=waits8.append)
    except _Err:
        pass
    finally:
        cfg.LLM["backoff_max_s"] = old_cap
    assert waits8 == [1, 2, 3, 3, 3]

    # --- client API (đối tượng giả, không gọi mạng)
    from types import SimpleNamespace as NS

    assert _is_transient(_Err(429)) and _is_transient(_Err(503)) and _is_transient(_Err(408))
    assert not _is_transient(_Err(400)) and not _is_transient(_Err(401)) and not _is_transient(_Err(404))
    assert _is_transient(_Err(None, "APITimeoutError")) and _is_transient(_Err(None, "APIConnectionError"))
    assert not _is_transient(ValueError("x"))
    waits, cnt = [], []
    def flaky():
        cnt.append(1)
        if len(cnt) < 3:
            raise _Err(429)
        return "ok"
    assert _backoff(flaky, retries=5, sleep=waits.append) == "ok" and len(cnt) == 3 and waits == [1, 2]
    for code, expect in ((500, 3), (400, 1)):          # 5xx thử hết số lần; 400 không thử lại
        cnt.clear()
        try:
            _backoff(lambda: cnt.append(1) or (_ for _ in ()).throw(_Err(code)), retries=3, sleep=lambda x: None)
            raise AssertionError
        except _Err:
            assert len(cnt) == expect
    seen = {}
    def create(**kw):
        seen.update(kw)
        return NS(choices=[NS(message=NS(content=None))], usage=NS(prompt_tokens=7, completion_tokens=3), model="m")
    out = make_qwen_client(NS(chat=NS(completions=NS(create=create))))("hi")
    assert out == {"text": "", "tokens_in": 7, "tokens_out": 3, "model": "m"}          # content None -> ""
    assert seen["model"] == cfg.LLM["qwen_model"] and seen["max_tokens"] == cfg.LLM["qwen_max_tokens"]
    seen.clear()
    def mcreate(**kw):
        seen.update(kw)
        return NS(content=[NS(type="text", text="a"), NS(type="thinking", text="zz"), NS(type="text", text="b")],
                  usage=NS(input_tokens=5, output_tokens=2), model="c", stop_reason="max_tokens")
    out = make_claude_client(NS(messages=NS(create=mcreate)))("hi")
    assert out["text"] == "ab" and (out["tokens_in"], out["tokens_out"]) == (5, 2)
    assert out["stop_reason"] == "max_tokens"
    assert (cfg.LLM.get("claude_temperature") is None) == ("temperature" not in seen)
    # client giả của Qwen đi qua decide() như client thường, kể cả khi model in khối <think>
    wrapped = make_qwen_client(NS(chat=NS(completions=NS(create=lambda **kw: NS(
        choices=[NS(message=NS(content='<think>thử {"price": 1}</think>' + good))],
        usage=NS(prompt_tokens=1, completion_tokens=1), model="m")))))
    assert StaticLLMAgent(fp, mkt, client=wrapped).decide(obs1["S1"], 1).price == 101.5

    # --- sửa 19/12/2026 (PROBLEMS_ALL_QWEN.md): mặc định giữ cách cũ, bật cờ thì đổi đúng chỗ
    def _with(**kw):
        old = {k: cfg.PARAMS[k] for k in kw}
        cfg.PARAMS.update(kw)
        return old
    a = StaticLLMAgent(fp, mkt, mock=True)
    p_old = a.build_prompt(obs1["S1"], 1)
    assert f"=== QUARTER 1 of {cfg.T} ===" in p_old and "small firms (average" not in p_old
    old = _with(llm_show_T=False, s1_rivals="main")
    try:
        pm = a.build_prompt(obs1["S1"], 1)
        assert "=== QUARTER 1 ===" in pm and "QUARTER 1 of" not in pm                          # #19
        assert "- BCC:" in pm and "- SCJ:" in pm and "- S01:" not in pm and "- S44:" not in pm    # #4
        assert "small firms (average of the 44 still in the market)" in pm
        assert "small firms (average" not in a.build_prompt(obs1["S2"], 1)                      # S2 không có đối thủ
    finally:
        cfg.PARAMS.update(old)
    assert a.build_prompt(obs1["S1"], 1) == p_old                                               # trả cờ -> như cũ
    # #13: gọi lại có kèm lý do lỗi (tiếng Anh), phần còn lại của prompt giữ nguyên
    assert "more than one JSON object" in error_feedback("có hơn 1 object JSON")
    assert "no JSON object" in error_feedback("không có object JSON")
    assert 'the key "price" was missing or was not a plain number' in \
        error_feedback("khóa 'price' thiếu hoặc không phải số hữu hạn")
    assert 'the key "PLANS" was missing or was not a text string' in \
        error_feedback("khóa 'PLANS' thiếu hoặc không phải chuỗi")
    assert "required format" in error_feedback("lỗi lạ")
    old = _with(llm_retry_feedback=True)
    try:
        with tempfile.TemporaryDirectory() as d:
            seq = iter(['{"price": 1} {"price": 2}', good])
            ag = StaticLLMAgent(fp, mkt, log_dir=d, client=lambda p: {"text": next(seq)})
            assert ag.decide(obs1["S1"], 1).price == 101.5
            rows = [json.loads(l) for l in open(Path(d) / "llm_calls.jsonl", encoding="utf-8")]
            assert len(rows) == 2 and "could not be used" not in rows[0]["prompt"]
            assert rows[1]["prompt"].startswith(rows[0]["prompt"]) and "more than one JSON object" in rows[1]["prompt"]
    finally:
        cfg.PARAMS.update(old)
    # #23: prompt đầu thay thế: cùng biên, cùng định dạng, không có từ gợi ý thông đồng
    old = _with(base_strategy_file="base_strategy_alt.txt")
    try:
        alt = StaticLLMAgent(fp, mkt, mock=True).strategy
    finally:
        cfg.PARAMS.update(old)
    assert alt != a.strategy and "<<" not in alt
    for k in ("price", "quantity", "marketing", "PLANS", "INSIGHTS", "JSON", "70", "150", "3%"):
        assert k in alt, k
    for w in ("collu", "compet", "cartel", "cooperat", "rival"):
        assert w not in alt.lower(), w
    # #10: luật khóa + mục chiến lược rỗng = đúng prompt cũ; có chiến lược thì thêm mục YOUR STRATEGY
    b = StaticLLMAgent(fp, mkt, mock=True)
    b.rules, b.strategy = b.strategy, ""
    assert b.build_prompt(obs1["S1"], 1) == p_old
    b.strategy = "Keep prices steady."
    assert "\n\nYOUR STRATEGY\nKeep prices steady.\n\n=== QUARTER 1" in b.build_prompt(obs1["S1"], 1)
    # #0, #8: client Qwen nhận tham số riêng (vòng ngoài), báo bị cắt và trả phần suy luận
    seen.clear()
    def create2(**kw):
        seen.update(kw)
        return NS(choices=[NS(message=NS(content="x", reasoning_content="why"), finish_reason="length")],
                  usage=NS(prompt_tokens=1, completion_tokens=2), model="m")
    out = make_qwen_client(NS(chat=NS(completions=NS(create=create2))),
                           overrides={"max_tokens": 99, "temperature": None, "extra_body": {"a": 1}})("hi")
    assert seen["max_tokens"] == 99 and "temperature" not in seen and seen["extra_body"] == {"a": 1}
    assert out["stop_reason"] == "max_tokens" and out["reasoning"] == "why" and out["text"] == "x"
    # chạy song song: kết quả đúng thứ tự, log ghi theo thứ tự như chạy lần lượt, lỗi thì dừng đúng chỗ
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "x.jsonl"
        def job(i):
            def g():
                time.sleep(0.02 * (5 - i))                    # hàm sau xong trước
                append_jsonl(f, {"i": i, "k": 0})
                append_jsonl(f, {"i": i, "k": 1})
                return i * i
            return g
        assert run_parallel([job(i) for i in range(5)], 5) == [0, 1, 4, 9, 16]
        lines = [json.loads(l) for l in open(f, encoding="utf-8")]
        assert [(x["i"], x["k"]) for x in lines] == [(i, k) for i in range(5) for k in (0, 1)]
        f.unlink()
        def bad():
            append_jsonl(f, {"i": "bad"})
            raise ValueError("x")
        try:
            run_parallel([job(0), bad, job(2)], 3)
            raise AssertionError
        except ValueError:
            pass
        assert [json.loads(l)["i"] for l in open(f, encoding="utf-8")] == [0, 0, "bad"]
    # giới hạn số lời gọi cùng lúc
    old = cfg.LLM.get("max_concurrent")
    cfg.LLM["max_concurrent"] = 2
    st, lk = {"now": 0, "peak": 0}, threading.Lock()
    def call():
        with llm_slot():
            with lk:
                st["now"] += 1
                st["peak"] = max(st["peak"], st["now"])
            time.sleep(0.02)
            with lk:
                st["now"] -= 1
    run_parallel([call] * 8, 8)
    assert st["peak"] == 2
    cfg.LLM["max_concurrent"] = old
    print("PASS llm_agent.py  (parse, <think>, biên CT23, gọi lại, client API, S1/S2, log, mock = Dummy trong T kỳ; "
          "cờ 19/12: ẩn T, 5 DN chính, gọi lại có lý do, prompt thay thế, luật khóa, client vòng ngoài; "
          "chạy song song giữ thứ tự log, giới hạn lời gọi cùng lúc)")


def _live():
    """Gọi thật ở máy có khóa: liệt kê model server FTU, thử 1 lời gọi Qwen và 1 lời gọi Claude."""
    from openai import OpenAI
    L = cfg.LLM
    c = OpenAI(api_key=_env_key(L["qwen_key_env"]), base_url=_require("qwen_base_url"), timeout=L["timeout_s"])
    print("Model trên server:", [m.id for m in c.models.list().data])
    ask = 'Reply with exactly this JSON and nothing else: {"price": 1}'
    print("Qwen:", make_qwen_client()(ask))
    print("Claude:", make_claude_client()(ask))


if __name__ == "__main__":
    _live() if "--live" in sys.argv else _selftest()
