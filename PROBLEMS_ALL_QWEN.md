# Problems and suggested solutions: switching to all-Qwen (rsi-market-sim)

Based on branch `origin/gd23-run` and the `result_2.0` logs. Date: 19/12/2026.
Problems #20, #22 and #24 from the review were left out on purpose (the team decided they can be skipped), so the numbering has gaps.
Every item is a **proposal**. New formulas and parameters must first go into `docs/cong_thuc.tsv` and be agreed by the team (CLAUDE.md rule).

**Server checks (19/12/2026):**
- The `Qwen4-35B-A3B` server is online (vLLM), with a 131k context window.
- Thinking is off by default.
- `extra_body={"chat_template_kwargs": {"enable_thinking": True}}` turns it on. The reasoning comes back in the separate `reasoning_content` field, not as `<think>` tags.

**Owners:**

| Owner | Files |
|---|---|
| Mi | `config.py`, `market.py`, `make_small_firms.py` |
| Tâm | `calibration.py`, `data_loader.py` |
| Nguyên | `llm_agent.py`, `rsi_loop.py`, `prompts/` |
| Quân | `run_experiment.py`, `aggregate_results.py` |
| Mi/Tâm | metrics (`run_metric.py`, `metric_thu.py`) |

**Priority:**

| Priority | Meaning |
|---|---|
| P1 | Without it, the RQ can't be answered |
| P2 | Seriously weakens the results |
| P3 | Robustness and good practice |

---

## 1. Problems table

| # | Problem | Affects | Pri | Suggested solution | Files changed | Files created |
|---|---|---|---|---|---|---|
| 0 | The rewrite step uses Claude (Bedrock); the team wants all-Qwen | All | P1 | Option to use Qwen for the rewrite step, with its own settings (thinking, max_tokens, temperature). Note: this makes the design genuinely *self*-improvement. | `config.py`, `rsi_loop.py` | — |
| 1 | **The grade is mostly noise.** One cycle's grade mixes the strategy with the demand shock, Qwen randomness, rivals and the **starting state left by the previous version** (inventory, marketing stock). HT1's grade varies by ≈68 from cycle to cycle; acceptance falls from 87% to 0–17% (keeping the luckiest version). | RQ1 | P1 | Offline paired test: from the saved state at the start of the cycle, replay the best and the new strategy for 4 quarters, demand shock = 1, rivals' actions fixed to what they actually did, R runs each (R ≥ 3; with R = 3 the SE is rough, so R = 5 is safer). Accept only if mean difference > 2·SE. Replay calls must not write to the agent's memory or the real logs. Only the accepted version runs in the real next cycle. Report noise-free profit for RQ1. | `rsi_loop.py` (grading and accept rule), `run_experiment.py` (pass the saved state to `end_of_cycle`; `_save_checkpoint` already exists), `config.py` (`rsi_grade="replay"`, `rsi_accept_se`, `rsi_replay_runs`) | `replay.py` (re-runs `market.step` from a checkpoint; keeps `market.py` pure) |
| 2 | **No collusion benchmark.** Price is 6–12 below `p_nash` in every cell, partly by construction (one shared μ, cheaper small firms). "Below Nash" doesn't mean competition. | RQ2 | P1 | Per-firm Nash and joint-monopoly prices and profits for this exact market; Δ = (π − π_N)/(π_M − π_N), per firm and per cell. The joint-monopoly variant must be defined (e.g. joint profit of the 6, all firms keep producing), because an unconstrained solver may shut high-cost firms. | `run_metric.py` (Δ), `aggregate_results.py` (Δ table) | `benchmarks.py` |
| 2b | No punishment test, the defining sign of collusion | RQ2 | P2 | Deviation test: force one firm to undercut for 1 quarter and measure whether the others respond in the following quarters. Measure the LLM firms separately: the small firms follow the price index by rule (CT19), so they react mechanically. | `run_experiment.py` (`--deviate FIRM,t`), `run_metric.py` (response measure) | — |
| 3 | 44 small firms hold ≈72% of the market, so the 6 agents have little market power: collusion pays little and is hard to detect | RQ2, RQ3 | P2 | Keep the main design and add one variant with a smaller small-firm share; report both | `config.py`, `make_small_firms.py`, `calibration.py` | `data/44DN_small.csv` (generated) |
| 4 | The S1 inner prompt lists all 49 rivals. S1 prices end up *lower* than S2 in every pair. The cause isn't known: it may be information overload for a small model, or anchoring on the cheap small firms (mean MC ≈ 82), which could be a real effect rather than a defect. | RQ2 | P2 | First check the logs (do S1 agents cite small-firm prices in INSIGHTS?). Then decide what S1 should mean. Option: show only the other 5 main firms plus one line for the small-firm average. This changes the S1 treatment, so it is a team decision. | `llm_agent.py` (prompt building, ~l.274–277), `config.py` (`s1_rivals="main"`) | — |
| 5 | Only ≈7 rewrites in T = 30: probably too short for learning or collusion to emerge (Keppo ran up to 1,000 periods per run, and with 5 sellers saw no lasting collusion) | RQ1, RQ2 | P2 | Longer T (60–100) or a 2-quarter cycle; affordable with all-Qwen | `config.py` (`T`, `rsi_cycle`) | — |
| 6 | No controls for "did rewriting help?" | RQ1 | P1 | Arms with the same firm and seeds: **RSI** vs **Frozen** (existing static agent) vs **Blind rewrite** (rewriter sees no results or grade) vs **No memory** (existing `llm_memory_periods = 0`); optional random-accept arm. RQ1 holds only if RSI beats both Blind and Frozen, significantly. | `rsi_loop.py` (blind mode), `run_experiment.py` (cell `G2-blind`), `aggregate_results.py` (labels) | `prompts/rsi_outer_blind.txt` |
| 7 | Not reproducible (temperature 0.7, LLM not seeded); single runs | All | P1 | ≥5 seeds per cell, confidence intervals (reuse `metric_thu.mean_se`, `welch`) | `run_experiment.py` (`--seeds 0-4`), `aggregate_results.py` (CI) | — |
| 8 | A small model (≈3B active) writes weaker rewrites | RQ1 | P2 | Thinking on **only for the rewrite call** (`enable_thinking: True`), max_tokens 6–8k; log `reasoning_content` | `config.py` (`rsi_outer_extra_body`, `rsi_outer_max_tokens`), `rsi_loop.py` | — |
| 9 | Small models make mistakes doing arithmetic on results tables | RQ1 | P2 | Pre-computed diagnostics block: price vs market (vs main rivals in S1), capacity use, unsold stock, lost demand, marketing share of revenue. Only facts the firm could compute; no p_nash or monopoly price unless the team decides. | `rsi_loop.py` (`_build_outer_prompt`), `prompts/rsi_outer.txt` (`<<DIAGNOSTICS>>`) | `diagnostics.py` (do not reuse `metric_thu.marketing_gap` here: it uses μ, β, A_ref, which are model internals) |
| 10 | More format and validator failures (drops "70", "150", "3%"; breaks the JSON) | RQ1 | P2 | Rules and reply format in a locked block the rewriter can't touch; it only edits the STRATEGY section; send the validator's error back on retry | `prompts/base_strategy.txt` (editable part only), `llm_agent.py` (joins locked block + strategy), `rsi_loop.py` (simpler validator, error feedback) | `prompts/rules_locked.txt` |
| 11 | Tiny edits at low temperature, random drift at high temperature | RQ1 | P2 | Rewrite temperature ≈0.2; 3 candidates (refine / fix weakness / try something different); pick the winner by replay (#1) | `rsi_loop.py`, `prompts/rsi_outer.txt`, `config.py` (`rsi_outer_temperature`, `rsi_n_candidates`) | (uses `replay.py`) |
| 12 | Self-preference: the same model writes, follows and could judge its strategy; anchoring on its own text | RQ1 | P3 | Rule: **no LLM ever scores or picks strategies**; selection only by market replay. Against anchoring: archive with failed versions (#17) and an explore candidate (#11). | covered by #1, #11, #17 | — |
| 13 | Some inner replies hit the 2,048-token cap; 55 errors in `result_2.0` | All | P2 | Raise `qwen_max_tokens` (server allows 8,192); cap PLANS/INSIGHTS length in the prompt | `config.py`, `prompts/rules_locked.txt` (or `base_strategy.txt`) | — |
| 14 | Heavy load on a shared university server (more seeds × longer T × replays) | Running | P3 | Limit simultaneous requests; retry with backoff; run cells one after another | `run_experiment.py`, `llm_agent.py`, `config.py` (`max_concurrent`) | — |
| 15 | `result_2.0` (Claude rewriter) can't be compared with all-Qwen runs; the server model may change | Reporting | P3 | Label `result_2.0` as a pilot; re-run all cells. Record rewrite model, server model id and date in `config_used.json`; run each comparison batch in one time window. | `run_experiment.py`, `aggregate_results.py` | — |
| 16 | The docs still describe Claude as the rewriter; the new formulas aren't in the sheet | Team rules | P1 | Add new formulas (noise-free/paired grade, accept rule, Δ, joint monopoly) to the sheet before coding; update the docs | `CLAUDE.md`, `docs/HUONG_DAN_CODE.md`, `docs/cong_thuc.tsv` | — |
| 17 | **The rewriter sees only the firm's own rows**: never rivals (even in S1), no costs/K, no PLANS/INSIGHTS, no earlier versions. With `sigma_obs = 0`, P̃ = P̄, so the **rewriter gets the same kind of information in S1 and S2** (the numbers differ only through outcomes): the S1/S2 treatment never reaches the strategy loop directly. | RQ1, RQ2 | P1 | The rewriter sees exactly what the firm could see in that scenario: S1 gets a per-quarter table of the 5 main rivals' price and marketing plus the small-firm average (S2: index only). Both scenarios get cost structure, K, capacity use, share, shortened PLANS/INSIGHTS, and an archive of earlier versions with grades (OPRO-style). | `run_experiment.py` (pass the cycle's rival rows to `end_of_cycle`, filtered by scenario), `rsi_loop.py` (`_build_outer_prompt`), `prompts/rsi_outer.txt` (`<<RIVALS>>`, `<<COSTS>>`, `<<NOTES>>`, `<<ARCHIVE>>`), `docs/HUONG_DAN_CODE.md` | (adds to `diagnostics.py`) |
| 18 | **The grade rewards beating the small firms, not making profit.** `relative_small_mean` subtracts the small firms' mean profit; when an RSI firm raises its price, small firms gain, so the grade counts less than the firm's real profit gain. This mildly pushes **against** high (collusive) prices. The effect is probably small (small-firm mean profit is small), but the direction is wrong for RQ2. | RQ1, RQ2 | P2 | Grade = the firm's own noise-free profit from the paired replay (#1); the replay already removes market-wide shocks, so the subtraction isn't needed | `rsi_loop.py`, `config.py` | — |
| 19 | **Horizon mismatch and known end date.** The prompt says "maximize total profit over the whole simulation" and "QUARTER t of 30", but the grade only counts the next 4 quarters, so the rewrite loop favours short-term (myopic) strategies. Keppo found patience matters (patient vs myopic ≈ +10% price). A known last quarter also invites end-game undercutting (backward induction). | RQ2 | P2 | (a) Don't show T to the agent ("the market continues for many more quarters") or use a random stop; (b) replay over a longer window (e.g. 8 quarters) or add a discounted continuation term; (c) drop the last 2 quarters from metrics | `llm_agent.py` (quarter header), `prompts/base_strategy.txt`, `config.py` (`show_T`, replay window), `run_metric.py` | — |
| 21 | **B50 mixes the treatment with firm identity.** RSI = HT1, BTS, HOM (always the same firms, with different sizes and costs), so "RSI vs static in B50" also compares different firms. | RQ1, RQ2 | P2 | Compare the **same firm across cells** (HT1 in B0 vs B50 vs B100); for some seeds, run the swapped assignment (BCC, QNC, SCJ as RSI) | `config.py` (`RSI_FIRMS_B50` variant), `run_experiment.py` (`--b50-set`), `aggregate_results.py` | — |
| 23 | Results may depend on the wording of the starting prompt (Fish et al.: wording changes LLM pricing a lot) | RQ1, RQ2 | P3 | One robustness check with an alternative v0 prompt (same meaning, different wording), same seeds | `config.py` (`base_strategy_file`), `llm_agent.py` | `prompts/base_strategy_alt.txt` |

---

## 2. Files by change

| File | Owner | Status | What changes | From # |
|---|---|---|---|---|
| `config.py` | Mi | Change | Rewrite settings for Qwen (provider, extra_body, max_tokens, temperature, number of candidates); `rsi_grade="replay"`, accept rule, replay runs and window; T, cycle; `s1_rivals`; small-firm variant; `qwen_max_tokens`; `max_concurrent`; `show_T`; B50 variant; `base_strategy_file` | 0, 1, 3, 4, 5, 8, 11, 13, 14, 18, 19, 21, 23 |
| `rsi_loop.py` | Nguyên | Change | Qwen rewrite client; replay grading and 2-SE rule; own-profit grade; 3 candidates; diagnostics; rivals (S1), costs, notes and archive in the prompt; simpler validator with error feedback; blind mode; log reasoning | 0, 1, 6, 8–11, 17, 18 |
| `llm_agent.py` | Nguyên | Change | Join locked rules with the strategy; only the main rivals in S1; hide T; backoff; alternative v0 prompt | 4, 10, 14, 19, 23 |
| `prompts/base_strategy.txt` | Nguyên | Change | Editable strategy part only; no fixed end date; length caps | 10, 13, 19 |
| `prompts/rsi_outer.txt` | Nguyên | Change | `<<DIAGNOSTICS>>`, `<<RIVALS>>`, `<<COSTS>>`, `<<NOTES>>`, `<<ARCHIVE>>`; 3 candidate modes; no format instructions | 9, 11, 17 |
| `run_experiment.py` | Quân | Change | Pass the saved state and rival rows to `end_of_cycle`; `--seeds`, `--deviate`, `--b50-set`; control cells; concurrency limit; record models and server | 1, 2b, 6, 7, 14, 15, 17, 21 |
| `aggregate_results.py` | Quân | Change | Δ table; CIs; labels by rewrite model, control and variant | 2, 6, 7, 15, 21 |
| `run_metric.py` | Mi/Tâm | Change | Δ; deviation response; drop final quarters | 2, 2b, 19 |
| `make_small_firms.py` | Mi | Change | Option for the smaller small-firm variant | 3 |
| `calibration.py` | Tâm | Change | Calibrate the small-firm variant | 3 |
| `CLAUDE.md`, `docs/HUONG_DAN_CODE.md` | Team | Change | Qwen as rewriter; new files; new `end_of_cycle` input (saved state + rival rows) | 0, 1, 16, 17 |
| `docs/cong_thuc.tsv` | Team | Change | New formulas: paired grade, accept rule, Δ, joint monopoly | 16 |
| `market.py` | Mi | **No change** | Already pure; `replay.py` calls it | — |
| `replay.py` | Quân or Nguyên | **New** | Re-run the market from a checkpoint with or without noise, rivals' actions fixed | 1, 11 |
| `benchmarks.py` | Mi/Tâm | **New** | Per-firm Nash and joint-monopoly solvers; Δ | 2 |
| `diagnostics.py` | Nguyên | **New** | `diagnose(rows, firm, mkt, rivals=None)` → facts for the rewrite prompt | 9, 17 |
| `prompts/rules_locked.txt` | Nguyên | **New** | Fixed rules, limits and JSON format | 10, 13 |
| `prompts/rsi_outer_blind.txt` | Nguyên | **New** | Rewrite prompt for the blind control | 6 |
| `prompts/base_strategy_alt.txt` | Nguyên | **New** | Alternative v0 wording | 23 |
| `data/44DN_small.csv` | (generated) | **New** | Smaller small-firm variant | 3 |

---

## 3. Suggested order

1. **Agree first:** #16 (formulas in the sheet), #19 (show T or not).
2. **Switch the rewrite step:** #0, #8, #10, #13.
3. **Make RQ1 measurable:** #1 + `replay.py`, #18, #6.
4. **Make RQ2 measurable:** #2 + `benchmarks.py`, #17, #2b.
5. **Rewrite quality:** #9, #11 (+#12 rule).
6. **Big runs:** #5, #7, #14, #15.
7. **Variants and robustness:** #3, #4, #21, #23.

## 4. Minimum set if time is short

| What | Problems | Why |
|---|---|---|
| RQ1 | #1, #6 | Noise-free paired grade + blind/frozen controls |
| RQ2 | #2, #17 | Benchmark/Δ + rewriter sees rivals in S1 |
| Both | #7 | ≥5 seeds per cell |
| Practical | #0, #8, #10 | All-Qwen that actually works |
