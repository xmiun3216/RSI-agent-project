# **Kế hoạch chạy model và PCCV code**

Dec 13, 2026 · @mi

> Cập nhật 14/12/2026: GĐ1 đã qua cửa (tick bên dưới). Log, kết quả và các điểm cần nhóm quyết của GĐ1
> nằm ở nhánh `publish`, thư mục `result_1.1/` (xem `result_1.1/GD1_result.md`). File này thay cho bản rút gọn `docs/PLAN.md` cũ.
> Cập nhật 15/12/2026: GĐ1 lần 2 xong (`result_1.2/` trên `publish`). Quy định đầu vào/đầu ra, tên hàm, tên cột của
> mọi file cho GĐ2–3 nằm ở `docs/HUONG_DAN_CODE.md`; khi khác với bảng file trong doc này thì theo HUONG_DAN_CODE.md.

## **Tóm tắt**

Chọn **phương án 2 có chỉnh**: đêm nay Mi viết khung chạy được gồm đủ 10 file, mỗi hàm đúng tên và đúng đầu vào/đầu ra. Riêng market.py (môi trường) viết thật, các file khác là bản tối giản. Lý do:

* Interface chốt ngay đêm nay, nên từ mai 3 người còn lại code song song vào đúng chỗ, không ai phải chờ ai.  
* Thứ quan trọng nhất (môi trường thị trường) được chạy thử sớm nhất. Lỗi ở đây làm hỏng mọi giai đoạn sau.  
* Phương án 1 (Mi tự viết hết GĐ1 cho thật rồi mới chia việc) làm 3 người kia ngồi chờ, và interface dễ lệch khi ghép.

Ba giai đoạn, mỗi giai đoạn có tiêu chí qua cửa ở mục Lộ trình:

1. **GĐ1, 0 LLM:** cả 50 hãng chạy luật. 44 DN nhỏ theo công thức 19; 6 DN chính tạm giữ giá 100 và marketing m₀.  
2. **GĐ2, 1 LLM:** HT1 do Qwen điều hành (agent tĩnh), sau đó thử 1 agent RSI. 49 hãng còn lại vẫn chạy luật.  
3. **GĐ3, 6 LLM:** chạy C1–C6 (B0/B50/B100 × S1/S2), mỗi ô nhiều seed. Quân và Nguyên chạy chính thức và tổng hợp kết quả; Mi và Tâm viết metric.

Phân công:

| Người | File | Cần xong trước |
| :---- | :---- | :---- |
| Mi | config.py, market.py, rule\_agents.py (luật 44 DN nhỏ) | GĐ1 (đêm nay: chạy thử bản tối giản của cả 10 file) |
| Tâm | data\_loader.py, calibration.py | Hết GĐ1 |
| Nguyên | llm\_agent.py, rsi\_loop.py (agent Qwen và RSI) | GĐ2 |
| Quân | run\_experiment.py (6 cấu hình C1–C6, ghi log), env\_shocks.py (3 biến động thị trường), aggregate\_results.py (tổng hợp kết quả) | GĐ2 (6 cấu hình), trước GĐ3 (biến động), GĐ3 (tổng hợp) |

Từ GĐ3 cả nhóm cùng làm: Quân và Nguyên chạy chính thức và tổng hợp kết quả (mục Tổng hợp kết quả), Mi và Tâm viết metric. Phần metric và đánh giá kết quả nằm ở plan riêng, không có trong doc này.

## **Quy ước chung cho mọi file**

Mọi file phải theo đúng các quy ước dưới đây thì mới ghép được với nhau. Ai muốn đổi một quy ước thì báo Mi để sửa trong config.py, không tự đổi trong file của mình.

**Đơn vị và thời gian**

* Sản lượng, cầu, công suất, tồn kho: **giỏ chuẩn** (1 giỏ \= 100 đồng doanh thu theo giá 2025).  
* Giá: **chỉ số giỏ**, 100 \= giá bình quân 2025\. Tiền (chi phí, lợi nhuận, vốn): **VND**, kiểu float64.  
* 1 kỳ \= 1 quý, P \= 4, T \= 20 kỳ, đánh số t \= 1…20. Kỳ 0 là trạng thái khởi tạo từ BCTC 2025\.  
* Mọi số liệu năm phải chia cho P **một lần duy nhất**, trong data\_loader.py. Các file khác coi như đã là số theo quý.

**Định danh và thứ tự hãng**

* FIRM\_IDS \= \["HT1","BCC","BTS","QNC","HOM","SCJ","F01",…,"F44"\], khai báo trong config.py.  
* Mọi mảng numpy theo hãng có độ dài 50, đúng thứ tự FIRM\_IDS. Không file nào tự sắp xếp lại.  
* Loại hãng: "rule", "llm\_static", "llm\_rsi".

**Kiểu dữ liệu dùng chung** (chỉ khai báo trong config.py, file khác import vào)

| Kiểu | Trường | Ai tạo ra | Ai dùng |
| :---- | :---- | :---- | :---- |
| FirmParams | id, kind, a, c, K, F, interest, theta (tham số cố định của hãng) | calibration.py | market.py |
| MarketParams | mu, s0, M, S (list dài P), beta, A\_ref, rho, delta, h, kappa, sigma\_xi, sigma\_obs, p\_min, p\_max, m\_max | calibration.py | market.py |
| FirmState | A, I, equity, active, neg\_count, p\_last, q\_last, m\_last, B\_last | market.py | mọi agent (qua quan sát) |
| Action | firm\_id, price, quantity, marketing | agent | market.py |
| Outcome | theo từng hãng: D, E, R, B, supply, I, C, profit, interest, tax, equity, active; theo thị trường: P\_bar, P\_tilde, Q | market.py | runner, logger, metrics |
| Observation | dict JSON: kết quả của mình \+ phần thị trường theo S1/S2 (công thức 20\) | market.py | agent |

**Interface của agent**

* Mọi agent (luật, LLM tĩnh, RSI) đều có một hàm decide(obs: dict, t: int) \-\> Action. Runner không cần biết agent thuộc loại nào.  
* Agent RSI có thêm end\_of\_cycle(history) \-\> None, runner gọi sau mỗi chu kỳ RSI.

**Ngẫu nhiên**

* Một np.random.Generator tạo từ seed, truyền xuống làm tham số. Không dùng random hay np.random.seed toàn cục.  
* Cùng seed thì kết quả phải giống hệt nhau (trừ phần gọi LLM).

**Log và thư mục kết quả**

* Mỗi lần chạy ghi vào logs/{cell}\_seed{n}/, ví dụ logs/C1\_seed0/. Ở GĐ1 và GĐ2 dùng cell là G1, G2.  
* periods.csv: dạng dài, một dòng mỗi (t, firm\_id). Cột: t, firm\_id, kind, price, quantity, marketing, D, B, I, profit, equity, active, P\_bar, P\_tilde, Q.  
* llm\_calls.jsonl: mỗi lần gọi LLM một dòng gồm t, firm\_id, prompt, response, parsed, retries, lỗi.  
* rsi\_log.jsonl: mỗi chu kỳ RSI một dòng gồm firm\_id, version, grade, accepted, strategy.  
* config\_used.json: bản sao toàn bộ tham số của lần chạy.

**Chất lượng code**

* Python 3.11, chỉ dùng numpy, pandas và thư viện gọi API. Ghi vào requirements.txt.  
* Có type hint. Docstring mỗi hàm ghi số công thức trong sheet, ví dụ """CT(6): chia khách khi thiếu hàng.""".  
* Không viết số cứng trong code: mọi tham số lấy từ config.py.  
* Mỗi file có khối if \_\_name\_\_ \== "\_\_main\_\_": tự kiểm tra, chạy python ten\_file.py in ra PASS hoặc lỗi cụ thể.  
* Mỗi người làm trên branch riêng; Mi review trước khi gộp vào main.

## **Bảng file code**

Có 10 file code cho GĐ1–GĐ3. Cột "Tiêu chuẩn đầu ra" là điều kiện để file được gộp vào main; số trong ngoặc là số công thức trong sheet công thức. Phần metric (Mi và Tâm) nằm ở plan riêng, không có trong bảng; các hàm 14, 16, 17, 18 (cột "Hàm bắt buộc cho simulation" \= FALSE) thuộc phần đó.

Cấu trúc thư mục:

rsi-market-sim/  
├── config.py              \# Mi      tham số, hằng số, dataclass  
├── market.py              \# Mi      môi trường (CT 1–10, 20, 23, 24\)  
├── rule\_agents.py         \# Mi      luật 44 DN nhỏ \+ agent giả cho 6 DN  
├── data\_loader.py         \# Tâm     đọc data.xlsx, tạo bảng 50 hãng theo quý  
├── calibration.py         \# Tâm     hiệu chỉnh tham số, giá Nash  
├── llm\_agent.py           \# Nguyên  agent Qwen tĩnh  
├── rsi\_loop.py            \# Nguyên  agent RSI (Claude ở vòng ngoài)  
├── run\_experiment.py      \# Quân    vòng chạy chính, C1–C6  
├── env\_shocks.py          \# Quân    3 lịch biến động thị trường  
├── aggregate\_results.py   \# Quân    tổng hợp kết quả  
├── requirements.txt  
├── data/  
│   ├── raw/  
│   │   └── data.xlsx              \# đầu vào duy nhất, sheet "6 DN" và "Ngành" (không sửa)  
│   ├── firms\_2025\_quarter.csv     \# data\_loader tạo  
│   ├── seasonality.csv            \# data\_loader tạo  
│   ├── calibrated.json            \# calibration tạo  
│   └── shocks/                    \# env\_shocks tạo: none.json, demand\_drop.json, cost\_up.json, high\_noise.json  
├── prompts/  
│   ├── base\_strategy.txt          \# prompt chiến lược cố định của agent tĩnh  
│   └── rsi\_outer.txt              \# prompt cho Claude ở vòng ngoài  
├── logs/                          \# run\_experiment tạo, không ai sửa tay  
│   └── C1\_seed0/  
│       ├── periods.csv  
│       ├── llm\_calls.jsonl  
│       ├── rsi\_log.jsonl  
│       ├── config\_used.json  
│       ├── memory/                \# PLANS/INSIGHTS của từng agent theo kỳ  
│       └── strategies/            \# các phiên bản chiến lược RSI  
└── results/                       \# aggregate\_results tạo  
    ├── run\_index.csv  
    ├── master\_periods.csv  
    ├── llm\_summary.csv  
    ├── rsi\_summary.csv  
    ├── descriptive\_by\_cell.csv  
    ├── strategies/  
    ├── plots/  
    └── README.md  
Code chỉ đọc số liệu từ data/raw/data.xlsx, không đọc BCTC gốc. Các tham số cố định (λ, β, s₀, κ, …) chép từ cột "Tham số cố định ban đầu" của sheet công thức vào PARAMS trong config.py, mỗi dòng ghi số công thức tương ứng.

| \# | File | Người | Nội dung | File đọc | Hàm số dùng (sheet công thức) | Hàm cần có | Outcome (file tạo ra và nội dung) | Tiêu chuẩn đầu ra |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| 1 | config.py | Mi | Mọi tham số, hằng số và kiểu dữ liệu dùng chung | Không đọc file (chép tay từ cột "Tham số cố định ban đầu") | Giữ tham số của 1, 2, 4, 5, 6, 8, 10, 15, 19, 20, 22, 23 | FIRM\_IDS, P=4, T=20, CASES, SCENARIOS, CELLS, RSI\_FIRMS\_B50, PARAMS, SHOCKS, đường dẫn data.xlsx; dataclass FirmParams, MarketParams, FirmState, Action | Không tạo file; là module các file khác import | Giá trị khớp đúng sheet; mỗi tham số ghi số hàm. Không import file nào khác |
| 2 | market.py | Mi | Môi trường: tính một kỳ theo thứ tự hàm 24, tạo quan sát cho agent | Không đọc file | 1–11, 20, 23, 24 | clip\_actions() (23), update\_adstock() (1), utilities() (2), shares() (3), demand() (4), supply() (5), ration() (6), inventory() (7), cost() (8), profit() (9), finance\_exit() (10), consumer\_surplus() (11), price\_index() (20), step(state, actions, t, rng, shock) \-\> (state, Outcome) (24), build\_observation(firm\_id, scenario, history) \-\> dict (20) | Không tạo file. Mỗi kỳ trả FirmState mới, Outcome (D, E, R, B, supply, I, C, profit, interest, tax, equity, active của 50 hãng; P\_bar, P\_tilde, Q, CS) và quan sát cho từng agent | Không đọc file, không gọi LLM. Luôn đúng: B ≤ Cung, I ≥ 0, Σs \+ s₀ \= 1\. S2 không lộ giá, marketing đối thủ. shock=None cho kết quả như không có sốc |
| 3 | rule\_agents.py | Mi | Agent chạy luật, dùng chung interface với agent LLM | Không đọc file | 13 (MC\_j), 19, 23 | Class Agent (decide(obs, t) \-\> Action), SmallFirmRule (19), MainFirmDummy (GĐ1: p \= 100, m \= m₀) | Không tạo file. Mỗi kỳ trả Action cho 44 DN nhỏ, và cho 6 DN chính ở GĐ1 | Chỉ dùng obs. Không trả giá trị ngoài biên (23) |
| 4 | data\_loader.py | Tâm | Đọc và làm sạch data.xlsx, tạo bảng 50 hãng, đổi năm sang quý | data/raw/data.xlsx (sheet "6 DN", "Ngành") | 19 (chia 1/44 phần còn lại), 21 | read\_xlsx(), load\_main\_firms(), load\_industry(), split\_small\_firms(rest, n=44), annual\_to\_period(df, P), load\_seasonality(P), build\_firm\_table() | data/firms\_2025\_quarter.csv: 50 dòng (id, kind, revenue, capacity, cogs, inventory\_begin, inventory\_end, interest, selling, admin, ads\_promo, equity), đã chia P. data/seasonality.csv: P dòng (quarter, S\_t) | 50 dòng đúng thứ tự FIRM\_IDS. 44 DN nhỏ \+ 6 DN \= cả ngành (sai \< 0,1%). S\_t \= 1 khi chưa có dữ liệu |
| 5 | calibration.py | Tâm | Tính tham số mô hình từ bảng 50 hãng và giá Nash tham chiếu | data/firms\_2025\_quarter.csv, data/seasonality.csv, PARAMS | 8 (c\_i), 12, 13 (μ, Nash), 15 (s\_i, a\_i, M), 22 (m₀, F, A₀); A\_ref theo tham số hàm 2 | cost\_c(), mu(), elasticity(), shares\_2025(), quality\_a(), market\_size\_M(), init\_marketing(), a\_ref(), nash\_prices(), calibrate() \-\> (list\[FirmParams\], MarketParams) | data/calibrated.json: market (mu, s0, M, S, beta, A\_ref, …), firms (id, a, c, K, F, m0, A0, interest, equity0), nash (giá, lợi nhuận), check (sai số thị phần) | p \= 100, A \= A₀ thì thị phần khớp 2025 (sai \< 10⁻⁶). Nash hội tụ. Không tham số âm hay NaN |
| 6 | llm\_agent.py | Nguyên | Agent tĩnh: Qwen ra quyết định mỗi kỳ theo prompt cố định, có bộ nhớ PLANS/INSIGHTS | prompts/base\_strategy.txt, obs | 20 (nội dung quan sát), 23 (biên, gọi lại tối đa 10 lần) | Class StaticLLMAgent(Agent): build\_prompt(), call\_qwen(), parse(), decide() | llm\_calls.jsonl (t, firm\_id, prompt, response, parsed, retries, error); memory/{firm}.jsonl | Thay được MainFirmDummy không sửa runner. Quá 10 lần lỗi thì dừng run, ghi lỗi. Chạy được mock=True |
| 7 | rsi\_loop.py | Nguyên | Agent RSI: vòng trong là StaticLLMAgent, vòng ngoài Claude viết lại chiến lược sau mỗi chu kỳ | prompts/rsi\_outer.txt, lịch sử chu kỳ | 9 (lợi nhuận làm grade) | Class RSIAgent(StaticLLMAgent): end\_of\_cycle(), grade(), call\_claude(), accept\_or\_rollback() | rsi\_log.jsonl (firm\_id, cycle, version, grade, accepted, strategy\_path); strategies/{firm}\_v{k}.txt | Grade và luật giữ/bỏ đổi được qua config. Chạy được mock=True |
| 8 | run\_experiment.py | Quân | Vòng chạy chính: tạo agent theo case/scenario, chạy T kỳ, ghi log | data/calibrated.json, data/shocks/{name}.json, config.py | 24 (thứ tự gọi) | make\_agents(), run(cell, seed, stage, shock\_name), Logger, CLI \--stage \--cell \--seed \--shock | periods.csv (t, firm\_id, kind, price, quantity, marketing, D, B, I, profit, equity, active, P\_bar, P\_tilde, Q, CS); config\_used.json | Một lệnh chạy cả 3 giai đoạn. Chạy dở vẫn giữ log. Cùng seed ở GĐ1 cho log giống hệt |
| 9 | env\_shocks.py | Quân | 3 lịch biến động thị trường và lịch none | SHOCKS trong config.py | 4 (cầu, nhiễu), 8 (chi phí) | make\_schedule(), shock\_at(), save\_all() | data/shocks/{none, demand\_drop, cost\_up, high\_noise}.json: mỗi kỳ (t, demand\_mult, cost\_mult, noise\_mult) | none có mọi hệ số \= 1\. Mỗi run một lịch |
| 10 | aggregate\_results.py | Quân | Gom, kiểm tra và mô tả log mọi lần chạy | logs/ | Không dùng hàm | index\_runs(), check\_run(), merge\_periods(), summarize\_llm(), summarize\_rsi(), describe\_by\_cell(), plot\_prices(), write\_readme() | Trong results/: run\_index.csv, master\_periods.csv, llm\_summary.csv, rsi\_summary.csv, descriptive\_by\_cell.csv, strategies/, plots/, README.md | Chỉ đọc logs/, chỉ ghi results/. Chạy lại ra đúng bộ file cũ |

**Ba biến động thị trường** (file 9). Cả ba bắt đầu ở kỳ 9 (sau 2 năm mô phỏng), mỗi run chỉ một cú sốc; mức độ là ◇ và đổi được trong SHOCKS.

| Mã lịch | Biến động | Cài đặt mặc định | Công thức bị tác động |
| :---- | :---- | :---- | :---- |
| demand\_drop | Cầu xây dựng giảm | demand\_mult \= 0,8 ở kỳ 9–10, các kỳ khác \= 1 | 4: D \= M·S\_t·s·ξ·demand\_mult |
| cost\_up | Giá đầu vào (than, điện) tăng | cost\_mult \= 1,1 nhân vào c từ kỳ 9 đến hết | 8: c\_i·cost\_mult |
| high\_noise | Thị trường biến động mạnh | noise\_mult \= 2 (σ\_ξ từ 0,10 lên 0,20) từ kỳ 9 đến hết | 4: σ\_ξ·noise\_mult |

6 ô chính C1–C6 chạy với lịch none. Ba lịch sốc là phần thêm, chạy cho vài ô nếu còn thời gian và chốt trước khi bắt đầu GĐ3, vì mỗi lịch thêm vào nhân số run lên.

## **Lộ trình 3 giai đoạn**

Chỉ sang giai đoạn sau khi mọi tiêu chí qua cửa của giai đoạn trước đã được tick. Ngày ghi dưới đây là dự kiến, chỉnh lại theo deadline nộp bài.

### **GĐ1 — 0 LLM (13–14/12)**

Cả 50 hãng chạy luật: 44 DN nhỏ theo SmallFirmRule, 6 DN chính theo MainFirmDummy. Đêm 13/12 Mi chạy bằng khung tối giản (mục dưới); đến 14/12, Tâm thay bằng dữ liệu và hiệu chỉnh thật, Mi hoàn thiện luật DN nhỏ.

Cần các file 1–6. Lệnh chạy: python run\_experiment.py \--stage 1 \--cell G1 \--seed 0.

Tiêu chí qua cửa:

* ☑ Chạy đủ 20 kỳ không lỗi, không NaN, không số âm ở D, B, I.  
* ☑ Tắt nhiễu, giữ p \= 100 cho mọi hãng: thị phần kỳ 1 khớp thị phần 2025 (sai \< 1%; thực tế ~10⁻¹⁶).  
* ☑ Tổng lượng bán mỗi kỳ ≈ M·S\_t·(1 − s₀) (sai \< 1% khi không thiếu hàng; thực tế đúng bằng).  
* ☑ Lợi nhuận kỳ 1 của mỗi DN chính cùng bậc với lợi nhuận 2025 / 4 (thực tế khớp đúng).  
* ☑ Giá DN nhỏ ổn định, không nổ hay về 0 trong 20 kỳ.  
* ☑ Hai lần chạy cùng seed cho periods.csv giống hệt nhau.

### **GĐ2 — 1 LLM (15–16/12)**

HT1 do Qwen điều hành, 49 hãng còn lại vẫn chạy luật. Chạy theo 2 bước:

1. HT1 là StaticLLMAgent, chạy S1 rồi S2.  
2. HT1 là RSIAgent, chạy S1.

Cần thêm file 7–8. Trước khi gọi API thật, chạy mock=True để kiểm tra luồng dữ liệu.

Tiêu chí qua cửa:

* ☐ Parse thành công ≥ 99% sau retry; không run nào phải dừng vì lỗi format.  
* ☐ llm\_calls.jsonl và rsi\_log.jsonl ghi đủ trường như mục Quy ước.  
* ☐ Claude viết lại chiến lược ít nhất 1 lần; luật quay lại bản cũ chạy đúng khi grade thấp hơn.  
* ☐ Ghi lại thời gian và chi phí API của 1 run 20 kỳ, để tính được số seed chạy nổi ở GĐ3.  
* ☐ Quan sát xem giá HT1 có ổn định trong 20 kỳ không; nếu không thì cả nhóm quyết định có tăng số kỳ hay không.

### **GĐ3 — 6 LLM (16–18/12)**

Chạy 6 ô C1–C6, mỗi ô ít nhất 3 seed. Log đặt tên theo ô: logs/C1\_seed0/ … logs/C6\_seed2/.

Cả nhóm cùng làm ở GĐ3. Quân và Nguyên chạy chính thức và tổng hợp kết quả ngay sau mỗi đợt chạy (mục Tổng hợp kết quả). Mi và Tâm viết metric song song, theo plan riêng.

Tiêu chí qua cửa:

* ☐ Đủ 6 ô × số seed đã chốt, mỗi thư mục log có đủ 4 file.  
* ☐ Bộ file trong results/ qua hết kiểm tra ở mục Tổng hợp kết quả và đã bàn giao cho Mi và Tâm.

## **Tổng hợp kết quả sau khi chạy agent**

Quân và Nguyên làm phần này bằng aggregate\_results.py, chạy ngay sau mỗi đợt chạy ở GĐ3, không đợi xong hết. Đầu ra là bộ bảng chuẩn trong results/ để Mi và Tâm tính metric. Phần này chỉ gom, kiểm tra và mô tả, chưa tính metric.

Quy ước: không sửa gì trong logs/; script chỉ đọc logs/ và ghi vào results/. Chạy lại từ đầu bằng một lệnh python aggregate\_results.py thì phải ra đúng bộ file như cũ.

1. **Kiểm tra đủ run.** Lập results/run\_index.csv, mỗi run một dòng: cell, case, scenario, seed, trạng thái (done / failed / partial), số kỳ đã chạy, thời gian chạy, chi phí API, commit git, đường dẫn log. Run thiếu hoặc lỗi thì chạy lại trước khi gom.  
2. **Kiểm tra từng run.**  
   * Đủ 50 hãng × T kỳ; không NaN; B ≤ Cung; I ≥ 0; giá và marketing nằm trong biên.  
   * config\_used.json khớp với ô: đúng case, scenario, danh sách DN dùng RSI.  
   * Ghi tỷ lệ parse lỗi; run nào bị loại thì ghi lý do.  
3. **Gộp log kỳ.** results/master\_periods.csv \= nối mọi periods.csv, thêm các cột cell, case, scenario, seed. Giữ nguyên tên cột gốc, dạng dài.  
4. **Gộp log LLM và RSI.**  
   * results/llm\_summary.csv: mỗi (run, firm) gồm số lần gọi, số retry, số lần parse lỗi, token và chi phí.  
   * results/rsi\_summary.csv: mỗi (run, firm, version) gồm grade, được giữ hay bị bỏ, kỳ bắt đầu áp dụng.  
   * results/strategies/: chép mọi phiên bản prompt chiến lược, đặt tên {cell}\_seed{n}\_{firm}\_v{k}.txt.  
5. **Bảng mô tả nhanh** (để cả nhóm nhìn sơ bộ, không phải metric).  
   * results/descriptive\_by\_cell.csv: theo ô và kỳ, trung bình và min–max qua các seed của giá từng DN chính, giá trung bình DN nhỏ, P̄, tổng lượng bán, lợi nhuận từng DN chính, thị phần 6 DN chính và nhóm DN nhỏ, số DN đã rời thị trường.  
   * results/plots/: mỗi ô một biểu đồ đường giá theo kỳ (6 DN chính, trung bình DN nhỏ, P̄).  
6. **Bàn giao.** Viết results/README.md: danh sách run, run bị loại và lý do, tham số nào đã đổi giữa chừng (nếu có). Gửi nhóm; Mi và Tâm bắt đầu từ master\_periods.csv và hai bảng summary.

Tiêu chí xong:

* ☐ run\_index.csv đủ 6 ô × số seed đã chốt, không còn run failed chưa xử lý.  
* ☐ Số dòng master\_periods.csv \= số run × T × 50\.  
* ☐ README.md ghi rõ run bị loại và lý do.

## **Việc của Mi đêm nay**

Mục tiêu đêm nay: lệnh python run\_experiment.py \--stage 1 \--cell G1 \--seed 0 chạy hết 20 kỳ và ra periods.csv, với market.py là bản thật. Các file khác chỉ cần đúng tên hàm và đúng kiểu đầu vào/đầu ra; ruột có thể tạm.

Thứ tự làm:

1. **config.py bản đầy đủ** (khoảng 30 phút): FIRM\_IDS, P, T, các dataclass, PARAMS với giá trị tạm. Đây là file mọi người import, nên làm trước và đẩy lên repo sớm nhất.  
2. **Khung 7 file còn lại** (khoảng 30 phút): mỗi hàm trong bảng file có chữ ký đúng, trả giá trị đơn giản hoặc raise NotImplementedError. Ghi \# TODO(Nguyên), \# TODO(Quân)… ở đầu mỗi hàm để người phụ trách biết chỗ điền.  
3. **Bản tạm đủ để chạy G1:**  
   * data\_loader.py: đọc 2 sheet của data.xlsx, chia đều phần còn lại cho 44 DN, chia cho P; tạm đặt S\_t \= 1\.  
   * calibration.py: đủ để có μ, a\_i, M, c\_i, m₀, F, A₀; β tạm đặt giá trị nhỏ cố định; chưa cần Nash.  
   * rule\_agents.py: MainFirmDummy và SmallFirmRule đúng công thức 19\.  
   * run\_experiment.py: vòng lặp 20 kỳ, ghi periods.csv.  
4. **market.py bản thật** (phần chính của đêm nay): viết từng hàm theo công thức 1–10 và 20, rồi ghép thành step() theo thứ tự công thức 24\.  
5. **Tự kiểm tra:** chạy 3 tiêu chí G1 quan trọng nhất trước: không lỗi trong 20 kỳ; thị phần kỳ 1 khớp 2025 khi tắt nhiễu; I \= Cung − B ở mọi kỳ.

Sáng 14/12 gửi nhóm: link repo, file config.py, và một đoạn ngắn ghi những giá trị tạm đang dùng để Tâm thay phần dữ liệu và hiệu chỉnh bằng bản thật.

Nếu hết thời gian, cắt theo thứ tự: bỏ bước 5 phần thị phần trước, rồi đơn giản hóa ration() (tạm cho R \= 0). Không cắt config.py và chữ ký hàm, vì 3 người còn lại phụ thuộc vào đó.

## **Chỗ chưa chốt và cách code để đổi sau**

Hàm chưa chốt 100% không chặn việc code, miễn là mỗi chỗ chưa chốt nằm gọn trong một hàm hoặc một tham số. Khi nhóm chốt, chỉ sửa đúng chỗ đó.

| Chưa chốt | Nằm ở đâu | Cách code tạm |
| :---- | :---- | :---- |
| Giá trị tham số ◇ (θ, λ, ρ, σ\_obs, α, s₀, …) | config.py → PARAMS | Giá trị tạm kèm comment nguồn; đổi 1 dòng |
| Bỏ h, φ, N hay giữ | config.py | Vẫn để biến, đặt 0 (hoặc N \= 1\) nếu bỏ; không xóa khỏi công thức |
| Cách hiệu chỉnh chi phí biên (từ COGS hay từ điều kiện Nash) | calibration.py → cost\_c() | Cờ PARAMS\["mc\_method"\] \= "cogs" hoặc "foc", viết cả hai nhánh khi có thời gian |
| Quy tắc rời thị trường | market.py → finance\_exit() | Một hàm riêng, đọc N từ config |
| Luật DN nhỏ | rule\_agents.py → SmallFirmRule | Một class; luật khác thì thêm class mới, không sửa runner |
| Chia 44 DN đều hay theo kích thước | data\_loader.py → split\_small\_firms() | Tham số method="equal" |
| Các DN dùng RSI ở B50 | config.py → RSI\_FIRMS\_B50 | List 3 mã, tạm để trống |
| Grade và luật giữ/bỏ của RSI, độ dài chu kỳ RSI | rsi\_loop.py → grade(), accept\_or\_rollback(); PARAMS\["rsi\_cycle"\] | Tạm: grade \= lợi nhuận trung bình chu kỳ, giữ nếu cao hơn bản đang dùng, chu kỳ 4 kỳ |
| Số kỳ T (20 hay nhiều hơn) | config.py → T | Quyết sau GĐ2, khi đã thấy giá có ổn định trong 20 kỳ không |
| Số seed mỗi ô | run\_experiment.py | Quyết sau GĐ2, theo chi phí và thời gian đo được của 1 run |

Cần chốt trước khi bắt đầu GĐ2: các DN dùng RSI ở B50, grade của RSI và độ dài chu kỳ. Những mục còn lại có thể chốt trong lúc chạy.