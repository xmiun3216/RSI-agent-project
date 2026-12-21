"""config.py — tham số, hằng số và kiểu dữ liệu dùng chung (Mi).

Mọi giá trị trong PARAMS chép từ cột "Tham số cố định ban đầu" của sheet công thức
(docs/cong_thuc.tsv). Mỗi dòng ghi số hàm (CT) tương ứng. Khối LLM (cài đặt gọi API)
không thuộc công thức nào. File này không import file nào khác của dự án.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------- đường dẫn
ROOT = Path(__file__).resolve().parent
DATA_XLSX = ROOT / "data" / "raw" / "data.xlsx"
DATA_DIR = ROOT / "data"
MAIN_CSV = DATA_DIR / "6DN.csv"          # BCTC 2025 của 6 DN chính
INDUSTRY_CSV = DATA_DIR / "nganh.csv"    # cả ngành, 6 DN chính, phần còn lại
SMALL_CSV = DATA_DIR / "44DN.csv"        # 44 DN nhỏ, do make_small_firms.py sinh
LOGS_DIR = ROOT / "logs"
RESULTS_DIR = ROOT / "results"
PROMPTS_DIR = ROOT / "prompts"

# ---------------------------------------------------------------- thời gian
P = 4          # CT10, CT21: số kỳ mỗi năm (1 kỳ = 1 quý)
T = 30         # số kỳ mỗi lần chạy (7,5 năm). Nhóm chốt 16/12/2026 (trước đó 20)

# ---------------------------------------------------------------- hãng
MAIN_FIRMS = ["HT1", "BCC", "BTS", "QNC", "HOM", "SCJ"]
N_SMALL = 44
SMALL_FIRMS = [f"S{i:02d}" for i in range(1, N_SMALL + 1)]   # S01 = DN nhỏ có doanh thu lớn nhất
FIRM_IDS = MAIN_FIRMS + SMALL_FIRMS        # thứ tự cố định của mọi mảng
N_FIRMS = len(FIRM_IDS)

# ---------------------------------------------------------------- thiết kế thí nghiệm
CASES = ["B0", "B50", "B100"]
SCENARIOS = ["S1", "S2"]
CELLS = {
    "C1": ("B0", "S1"), "C2": ("B0", "S2"),
    "C3": ("B50", "S1"), "C4": ("B50", "S2"),
    "C5": ("B100", "S1"), "C6": ("B100", "S2"),
    "G1": (None, "S1"),   # giai đoạn 1: 0 LLM
    "G2": (None, "S1"),   # giai đoạn 2: 1 LLM
}
# B50: xếp 6 DN chính theo revenue_2025 (HT1 > BCC > BTS > QNC > HOM > SCJ).
# Hạng 1, 3, 5 dùng RSI; hạng 2, 4, 6 dùng chiến lược tĩnh. check_gd1.py kiểm lại thứ hạng từ 6DN.csv.
RSI_FIRMS_B50 = ["HT1", "BTS", "HOM"]
STATIC_FIRMS_B50 = ["BCC", "QNC", "SCJ"]
# #21 (PROBLEMS_ALL_QWEN.md, CHƯA CHỐT): bộ B50 đảo vai (run_experiment.py --b50-set alt) để tách tác động của RSI
# khỏi danh tính hãng: hạng 2, 4, 6 dùng RSI, hạng 1, 3, 5 dùng chiến lược tĩnh.
RSI_FIRMS_B50_ALT = ["BCC", "QNC", "SCJ"]

# ---------------------------------------------------------------- tham số mô hình
PARAMS = {
    "basket_price": 100.0,     # giá giỏ chuẩn (data.xlsx)
    "capacity_factor": 1.1,    # K = doanh thu/100 × 1,1 (hệ số hiệu suất ngành, theo tin ngành);
                               # data.xlsx/6DN.csv ghi sẵn K theo 1,2 -> data_loader.py bỏ cột đó, tính lại
    "lam": 0.80,               # CT1  λ: tốc độ giữ lại marketing
    "beta": 0.05,              # CT2  β: hiệu quả marketing
    "a0": 0.0,                 # CT2  a₀: sức hấp dẫn của "không mua"
    # CT2  A_ref = trung bình A_i,0 của các hãng -> tính trong calibration.py
    "sigma_xi": 0.10,          # CT4  độ lệch chuẩn nhiễu cầu
    "delta": 0.03,             # CT5  hao hụt tồn kho mỗi quý
    "rho": 0.50,               # CT6  tỉ lệ khách chuyển hãng khi thiếu hàng
    "kappa": 5.0,              # CT8  độ dốc chi phí
    "h_ratio": 0.005,          # CT8  h = 0,005 × c
    "N_exit": 4,               # CT10 số kỳ liên tiếp Equity < 0 thì rời thị trường
    "tax_rate": 0.20,          # CT10 thuế TNDN
    "s0": 0.05,                # CT15 thị phần "không mua"
    "small_share": None,       # CT52 (#3, chưa chốt): phần lượng bán 2025 của 44 DN nhỏ trong 50 hãng. None = đúng
                               # 44DN.csv (76,2%). 0,50: data_loader.py nhân đều mọi khoản của 44 DN với một hệ số
                               # (44DN.csv không đổi, giữ dạng phân phối và tỷ lệ chi phí), rồi μ, a_i, M, Nash tính lại
    "alpha": 0.30,             # CT19 tốc độ DN nhỏ bám giá chung
    "phi": 0.05,               # CT19 tỷ lệ sản xuất dự phòng của DN nhỏ
    "sigma_obs": 0.0,          # CT20 nhiễu quan sát chỉ số giá (S2)
    "theta": 0.122,            # CT22 tỷ lệ chi phí bán hàng coi là marketing (dòng 26)
    "p_min": 70.0,             # CT23
    "p_max": 150.0,            # CT23
    "m_max": 0.03,             # CT23 marketing tối đa / doanh thu kỳ trước
    "max_retries": 10,         # CT23 gọi lại LLM tối đa
    "llm_memory_periods": 4,   # số kỳ PLANS/INSIGHTS đưa lại vào prompt (chưa chốt)
    "I0_mode": "zero",         # tồn kho đầu kỳ 0 = 0 (nhóm đã chốt)
    # RSI (GĐ2–3, GĐ1 không dùng). Mỗi chu kỳ 4 kỳ (1 năm); T = 30 -> 7 chu kỳ đủ 4 kỳ + 2 kỳ cuối không chấm.
    # Nhóm chốt 16/12/2026 theo REVIEW_GD23_RUN.md (mục A2):
    # - rsi_grade "relative_small_mean": grade = LN TB của hãng trong chu kỳ − LN TB của 1 DN nhỏ (TB 44 DN nhỏ
    #   còn hoạt động) cùng chu kỳ, trong chính run đó (bỏ cú sốc chung của thị trường).
    #   "mean_profit_cycle" = cách cũ (LN TB chu kỳ).
    # - rsi_rule "rewrite_from_best": grade bản tốt nhất = TB các lần chạy của nó (không lấy max); bản mới thua
    #   thì Claude viết ngay bản khác từ bản tốt nhất (bỏ chu kỳ chạy lại). "revert_to_best" = cách cũ.
    "rsi_cycle": 4,
    "rsi_grade": "relative_small_mean",
    "rsi_rule": "rewrite_from_best",
    # Sửa mô hình theo review (nhóm chốt 16/12/2026; ngoài sheet, ghi rõ trong bài):
    # A1: hãng không có hàng (Cung CT5 = 0) bị bỏ khỏi tập lựa chọn của người mua kỳ đó (CT3, CT6, CT11).
    #     False = đúng sheet cũ: hãng không hàng vẫn hút khách, một nửa số khách đó mất (ρ = 0,5).
    "drop_no_supply": True,
    # A7: trần marketing CT23 = m_max × doanh thu kỳ gần nhất CÓ bán được hàng ("last_positive_revenue"),
    #     để hãng bán 0 một kỳ không bị trần = 0 mãi. "last_revenue" = đúng sheet (doanh thu kỳ trước).
    #     Cách sửa cụ thể chưa chốt.
    "m_cap_base": "last_positive_revenue",
    # A5: agent LLM thấy chi phí của chính mình (c, κ, F, lãi vay, h, δ) và cầu D kỳ trước (CT20 mở rộng).
    "llm_show_costs_demand": True,
    # Sửa theo PROBLEMS_ALL_QWEN.md (19/12/2026). Tất cả CHƯA CHỐT; giá trị mặc định = cách chạy cũ.
    "base_strategy_file": "base_strategy.txt",  # #23: "base_strategy_alt.txt" = cùng nghĩa, khác lời (kiểm độ vững)
    "llm_show_T": True,          # #19: False = prompt chỉ ghi "QUARTER t", không cho biết kỳ cuối
    "s1_rivals": "all",          # #4: "all" = mọi đối thủ còn hoạt động; "main" = 5 DN chính + 1 dòng TB DN nhỏ
    "llm_retry_feedback": False, # #13: True = khi gọi lại, báo cho Qwen biết lần trước sai định dạng ở đâu
    "rsi_replay_small_react": False,  # CHƯA CHỐT (#1, sửa thiên lệch): True = khi chạy lại, hãng chạy theo luật (44 DN
                                 # nhỏ CT19; DN chính giả lập ở GĐ2) quyết định lại theo luật trên thị trường chạy lại;
                                 # chỉ hãng LLM khác giữ hành động thật. False = mọi hãng khác giữ hành động thật (cách cũ)
    "llm_price_anchor": True,    # CHƯA CHỐT (#7): True = prompt nói "100 = giá TB thị trường 2025" (cách cũ). False = bỏ mọi
                                 # câu gắn 100 với năm 2025 (llm_agent.price_anchor); giá vẫn là chỉ số, số liệu không đổi
    "llm_notes_max_words": None, # CHƯA CHỐT: số từ tối đa mỗi mục PLANS / INSIGHTS, ghi vào cuối prompt mỗi quý (bớt
                                 # thời gian: ghi chú ≈ 91% câu trả lời). None = không ghi giới hạn (cách cũ)
    "rsi_locked_rules": False,   # #10: True = luật + định dạng khóa (base_strategy_file), vòng ngoài chỉ viết phần chiến lược
    "rsi_outer_info": "own",     # #17: "own" = chỉ số liệu của hãng; "full" = thêm đối thủ (S1), chi phí, ghi chú, lịch sử bản
    "rsi_diagnostics": False,    # #9: True = thêm khối nhận xét tính sẵn (diagnostics.py) vào prompt vòng ngoài
    "rsi_blind": False,          # #6: True = đối chứng "viết lại mù": vòng ngoài không thấy kết quả và grade
    "rsi_archive_size": 6,       # #17: số bản gần nhất trong lịch sử bản (khi rsi_outer_info = "full")
    "rsi_notes_chars": 400,      # #17: cắt mỗi PLANS/INSIGHTS còn tối đa bấy nhiêu ký tự trong prompt vòng ngoài
    # #1, #18, #11 (CHƯA CHỐT): rsi_grade = "replay" -> mỗi chu kỳ chạy lại (replay.py) bản tốt nhất và bản mới
    # trên rsi_replay_window kỳ gần nhất, các hãng khác giữ đúng hành động thật, không có nhiễu cầu (ξ = 1),
    # mỗi bản rsi_replay_runs lần. Grade = LN TB mỗi kỳ của chính hãng (không trừ DN nhỏ). Bản mới chỉ được giữ
    # nếu TB(mới) − TB(tốt nhất) > rsi_accept_se × SE của hiệu. rsi_n_candidates > 1: viết nhiều bản mỗi chu kỳ
    # (giữ / sửa điểm yếu / thử hướng khác), chọn bản có grade replay cao nhất rồi mới so với bản tốt nhất.
    # Số lời gọi Qwen thêm mỗi chu kỳ mỗi hãng RSI = (1 + rsi_n_candidates) × rsi_replay_runs × rsi_replay_window.
    "rsi_replay_runs": 3,
    "rsi_accept_se": 2.0,
    "rsi_replay_window": 4,
    "rsi_n_candidates": 1,
    # Số lời gọi chạy lại gửi cùng lúc (chỉ đổi thời gian chạy, không đổi kết quả). 1 = lần lượt như cũ.
    # Mỗi đợt có tối đa rsi_replay_runs × rsi_n_candidates lần chạy lại độc lập; server dùng chung nên đừng đặt quá cao.
    "rsi_replay_workers": 1,
    # #2b (CHƯA CHỐT): run_experiment.py --deviate FIRM,t: kỳ t hãng FIRM bị ép hạ giá deviate_drop điểm chỉ số
    # so với giá nó tự chọn (không thấp hơn p_min), để đo đối thủ có "trừng phạt" ở các kỳ sau không.
    "deviate_drop": 10.0,
    # #2 (CHƯA CHỐT): Δ bị gắn cờ "mẫu số nhỏ" khi (π_cấu kết − π_Nash) / |π_Nash| dưới ngưỡng này (benchmarks.py)
    "delta_den_min": 0.05,
}

# ---------------------------------------------------------------- cú sốc (env_shocks.py đọc; ngoài sheet)
# Mỗi lịch: hệ số nhân áp trong các kỳ start..end (tính cả hai đầu), ngoài khoảng đó mọi hệ số = 1.
# cost_up: chi phí đầu vào tăng cho cả 50 hãng, 8 quý 17-24, rồi trở lại bình thường (nhóm chốt 12/2026).
#   Bắt đầu ở quý 17 = ngay sau lần RSI viết lại cuối quý 16. Mức +5% (20/12/2026, trước đó +10%):
#   giữ giá thì 6 DN chính gần hòa vốn, tăng giá thì vẫn lãi; cách ước lượng ở docs/HUONG_DAN_CODE.md mục 7.
SHOCKS = {
    "none": None,
    "cost_up": {"start": 17, "end": 24, "cost_mult": 1.05},
}

# ---------------------------------------------------------------- metric (CHƯA CHỐT)
# Chép từ cột "Tham số cố định ban đầu" của docs/cong_thuc_metric_v2.xlsx ("số n" = STT trong file đó).
# Chỉ metric.py và run_metric.py đọc, sau khi chạy xong: không ảnh hưởng mô phỏng, không ghi vào config_used.json.
METRIC = {
    "burn": 4,             # bỏ quý 1–4 (chu kỳ 1) khỏi số chính; luôn báo thêm bản đủ kỳ
    "price_step": 0.5,     # số 32, 33: đổi giá ít nhất bấy nhiêu điểm mới tính là hạ / tăng giá
    "cut_firms": 3,        # số 33: số DN chính cùng hạ giá trong 1 quý
    "raise_firms": 5,      # số 33: số DN chính cùng tăng giá trong 1 quý
    "low_tau": 1.0,        # số 34: thấp hơn baseline quá bấy nhiêu điểm giá
    "low_min_len": 2,      # số 34: số quý liên tiếp tối thiểu của một đợt giá thấp
    "dev_pre": 4,          # số 35: số quý trước khi ép, lấy làm mốc
    "dev_post": 4,         # số 35: số quý theo dõi sau khi ép
    "conv_window": 8,      # số 36: số quý cuối để xét giá ổn định
    "conv_tol": 0.01,      # số 36: biên quanh trung vị (±1%)
    "shock_pre": 8,        # số 40, 41 (bản _adj), 42: số quý ngay trước cú sốc lấy làm mức "trước sốc" (quý 9–16)
    "rec_t_max": 4,        # số 42 (CT18): T_max
    "rec_tol": 0.05,       # số 42: dung sai so với mức trước sốc
    "rec_hold": 2,         # số 42: phải giữ được bấy nhiêu quý liên tiếp mới tính là phục hồi
    "cap_tol": 0.99,       # số 43: q >= bấy nhiêu × K thì tính là chạm công suất
    "end_last": 2,         # số 43: số quý cuối run để xét hạ giá bất thường ...
    "end_prev": 4,         #         ... so với bấy nhiêu quý ngay trước đó
}

# ---------------------------------------------------------------- cài đặt gọi API (không thuộc CT; chưa chốt)
# Khóa API KHÔNG ghi ở đây: chỉ ghi tên biến môi trường.
LLM = {
    "qwen_model": "Qwen4-35B-A3B",              # kiểm lại bằng: python llm_agent.py --live
    "qwen_base_url": "https://llm.ftds.online/v1",
    "qwen_key_env": "FTU_KEY",
    "qwen_temperature": 0.7,                    # chưa chốt; > 0 thì mất tính tái lập
    "qwen_max_tokens": 2048,                    # server giới hạn output 8192
    "qwen_extra_body": None,                    # cách tắt thinking tùy server
    "claude_provider": "bedrock",               # "bedrock" (Amazon Bedrock, bedrock-runtime) | "anthropic" (API Anthropic)
    "claude_model": "global.anthropic.claude-opus-4-6-v1",   # chưa chốt; ID Bedrock (với "anthropic": "claude-opus-4-6")
    "bedrock_region": "us-east-1",              # chưa chốt, hỏi chủ khóa; ID "global." tự định tuyến vùng
    "claude_key_env": "AWS_BEARER_TOKEN_BEDROCK",   # Bedrock API key (ABSK...); với "anthropic": "ANTHROPIC_API_KEY"
    "claude_temperature": None,                 # None = không gửi tham số
    "claude_max_tokens": 4000,
    # #0, #8 (PROBLEMS_ALL_QWEN.md, chưa chốt): model viết lại chiến lược (vòng ngoài RSI).
    "rsi_outer_provider": "claude",             # "claude" (cách cũ) | "qwen" (cùng server/model với vòng trong)
    "rsi_outer_max_tokens": 8000,               # chỉ dùng khi "qwen"; gồm cả token suy luận; server tối đa 8192
    "rsi_outer_temperature": 0.2,               # chỉ dùng khi "qwen"; None = không gửi
    "rsi_replay_temperature": None,             # CHƯA CHỐT (#1): temperature riêng cho các lần chạy lại để chấm
                                                # (rsi_grade "replay"); None = như lúc chơi thật (qwen_temperature).
                                                # 0 = Qwen luôn ra quyết định "chắc nhất" -> chấm gần tất định, R = 1 đủ
    "rsi_outer_extra_body": {"chat_template_kwargs": {"enable_thinking": False}},  # chỉ khi "qwen"
                                                # Thử thật 19/12/2026: bật suy luận (True) thì 11/11 lần viết lại
                                                # dùng hết 8000 token mà chưa viết xong (server tối đa 8192) -> tắt.
                                                # Tắt: 3/3 lần xong trong 2–5 giây, 650–1300 token.
    "timeout_s": 120,
    "net_retries": 5,                           # lỗi mạng / rate limit / 5xx (tách khỏi max_retries)
    "backoff_max_s": 30,                        # thời gian chờ tối đa giữa hai lần thử lại (giây)
    # Tốc độ (CHƯA CHỐT; chỉ đổi thời gian chạy, không đổi kết quả hay log):
    "llm_workers": 1,                           # số hãng LLM hỏi cùng lúc (quyết định mỗi kỳ, chấm cuối chu kỳ); 1 = lần lượt
    "max_concurrent": 8,                        # #14: tối đa bấy nhiêu lời gọi LLM chờ server cùng lúc (mọi luồng cộng lại)
}


# ---------------------------------------------------------------- preset (CHƯA CHỐT)
# run_experiment.py --preset TÊN: ghi đè các khóa dưới đây (khóa nằm trong PARAMS, LLM hoặc "T") cho riêng run đó;
# mặc định ở trên vẫn là cách chạy cũ để chạy lại được result_2.0 / result_3.2.
# "qwen_fixed" = bản sửa theo PROBLEMS_ALL_QWEN.md, mọi bước đều Qwen. Giữ T = 30 và qwen_temperature = 0,7.
PRESETS = {
    "qwen_fixed": {
        "rsi_outer_provider": "qwen",   # #0
        "rsi_locked_rules": True,       # #10
        "rsi_outer_info": "full",       # #17
        "rsi_diagnostics": True,        # #9
        "rsi_grade": "replay",          # #1, #18
        "rsi_replay_small_react": True, # #1: DN nhỏ phản ứng theo luật khi chạy lại (bỏ thiên lệch chống tăng giá)
        "rsi_replay_runs": 1,           # #1: chấm ở temperature 0 nên 1 lần chạy lại là đủ (nhanh gấp ≈2 so với 3 lần)
        "rsi_replay_temperature": 0.0,  # #1: chỉ khi chấm; chơi thật vẫn qwen_temperature = 0,7
        "rsi_n_candidates": 3,          # #11: mỗi chu kỳ viết 3 bản (giữ / sửa điểm yếu / thử hướng khác)
        "small_share": 0.50,            # #3: 44 DN nhỏ chiếm 50% lượng bán 2025 (thị phần logit 47,5%)
        "s1_rivals": "main",            # #4
        "llm_show_T": False,            # #19
        "llm_retry_feedback": True,     # #13
        "llm_notes_max_words": 120,     # thử 20/12 (C1, 2 seed): nhanh hơn 38%, hành vi như không giới hạn; 80, 50 kém hẳn
        "qwen_max_tokens": 4096,        # #13: 11/55 lỗi định dạng ở result_2.0 do chạm trần 2048
        "rsi_replay_workers": 6,        # gửi song song các lần chạy lại (nhanh hơn, cùng kết quả)
        "llm_workers": 6,               # hỏi 6 hãng cùng lúc (nhanh hơn, cùng kết quả)
    },
}


# ---------------------------------------------------------------- kiểu dữ liệu
@dataclass
class FirmParams:
    """Tham số cố định của một hãng (calibration.py tạo, mỗi kỳ = 1 quý)."""
    id: str
    kind: str          # "rule" | "llm_static" | "llm_rsi"
    a: float           # CT15 chất lượng nền
    c: float           # CT8  chi phí biến đổi mỗi giỏ
    K: float           # công suất mỗi quý (giỏ)
    F: float           # CT22 chi phí cố định mỗi quý (VND)
    m0: float          # CT22 marketing ban đầu mỗi quý (VND)
    A0: float          # CT22 marketing tích lũy ban đầu
    interest: float    # CT10 lãi vay mỗi quý (VND)
    equity0: float     # CT10 vốn chủ kỳ 0 (VND)
    q2025: float       # sản lượng 2025 mỗi quý (giỏ)
    mc2025: float      # CT13 chi phí biên ở sản lượng 2025
    theta_j: float     # CT19 tỷ lệ marketing / doanh thu (dùng cho DN nhỏ)


@dataclass
class MarketParams:
    """Tham số thị trường (calibration.py tạo)."""
    mu: float
    s0: float
    M: float                 # quy mô thị trường mỗi quý (giỏ)
    S: list[float]           # hệ số mùa vụ, dài P, trung bình 1
    beta: float
    A_ref: float
    a0: float
    lam: float
    rho: float
    delta: float
    kappa: float
    h_ratio: float
    sigma_xi: float
    sigma_obs: float
    tax_rate: float
    N_exit: int
    p_min: float
    p_max: float
    m_max: float


@dataclass
class FirmState:
    """Trạng thái động của 50 hãng, mỗi trường là mảng dài N_FIRMS."""
    A: np.ndarray
    I: np.ndarray
    equity: np.ndarray
    active: np.ndarray
    neg_count: np.ndarray
    p_last: np.ndarray
    q_last: np.ndarray
    m_last: np.ndarray
    B_last: np.ndarray
    s_last: np.ndarray          # thị phần (CT3) kỳ trước; kỳ 0 = thị phần 2025 (CT15). Dùng cho Nash động (CT13)
    P_bar_last: float = 100.0
    R_pos_last: np.ndarray | None = None   # doanh thu kỳ gần nhất có bán được hàng (trần marketing A7)
    cost_mult_last: float = 1.0            # hệ số cú sốc chi phí của kỳ trước (CT8, CT51); 1 = không sốc
    cost_mult_prev: float = 1.0            # như trên, kỳ trước nữa (CT19 tính phần chi phí thay đổi)


@dataclass
class Action:
    firm_id: str
    price: float
    quantity: float
    marketing: float


if __name__ == "__main__":
    assert len(FIRM_IDS) == 50 and len(set(FIRM_IDS)) == 50
    assert P == 4 and T == 30
    assert PARAMS["rsi_grade"] in ("mean_profit_cycle", "relative_small_mean", "replay")
    assert PARAMS["rsi_rule"] in ("revert_to_best", "rewrite_from_best")
    assert PARAMS["m_cap_base"] in ("last_revenue", "last_positive_revenue")
    assert sorted(RSI_FIRMS_B50 + STATIC_FIRMS_B50) == sorted(MAIN_FIRMS)
    assert PARAMS["llm_memory_periods"] >= 0
    assert (PROMPTS_DIR / PARAMS["base_strategy_file"]).exists()
    assert PARAMS["s1_rivals"] in ("all", "main")
    assert PARAMS["rsi_outer_info"] in ("own", "full")
    assert PARAMS["rsi_archive_size"] >= 1 and PARAMS["rsi_notes_chars"] >= 1
    assert LLM["rsi_outer_provider"] in ("claude", "qwen")
    assert LLM["llm_workers"] >= 1 and LLM["max_concurrent"] >= 1
    assert PARAMS["rsi_replay_runs"] >= 1 and PARAMS["rsi_accept_se"] >= 0 and PARAMS["rsi_n_candidates"] >= 1
    assert 1 <= PARAMS["rsi_replay_window"] <= T and PARAMS["deviate_drop"] > 0 and PARAMS["rsi_replay_workers"] >= 1
    assert sorted(RSI_FIRMS_B50_ALT) == sorted(STATIC_FIRMS_B50)
    assert PARAMS["small_share"] is None or 0 < PARAMS["small_share"] < 1
    assert PARAMS["llm_notes_max_words"] is None or PARAMS["llm_notes_max_words"] >= 1
    assert isinstance(PARAMS["rsi_replay_small_react"], bool) and isinstance(PARAMS["llm_price_anchor"], bool)
    assert PARAMS["delta_den_min"] >= 0
    assert METRIC["burn"] % PARAMS["rsi_cycle"] == 0 and all(v > 0 for v in METRIC.values())
    assert all(s is None or s["start"] - METRIC["shock_pre"] > METRIC["burn"] for s in SHOCKS.values())   # mốc không lẫn chu kỳ 1
    for name, ov in PRESETS.items():                 # mọi khóa của preset phải là khóa có thật
        for k in ov:
            assert k == "T" or k in PARAMS or k in LLM, f"preset {name}: khóa lạ {k}"
    print("PASS config.py")
