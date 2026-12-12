# 導讀評估：candidate

- 時間：2026-12-12T11:18:58　耗時 738.3 秒
- 後端：{'backend': 'ollama', 'model': 'qwen3-vl:4b', 'host': 'http://127.0.0.1:11434', 'model_path': './models/qwen3-8b-int4', 'device': 'GPU', 'temperature': 0.2, 'max_tokens': 512, 'context_tokens': 8192, 'parallel': 1, 'resolved_model': 'qwen3-vl:4b', 'simulated': False}　prompt bundle：`1ae7f17975c2203e`　manifest：`dccad56c5b81b39c`
- pipeline：langgraph　stages：segment, guide
- 執行類別：local-acceptance　主機：http://127.0.0.1:11434　模型 digest：`a1b29c246319cdcb1f3842f36d29f198f737c0cf516ba1bcba34b1b974e87980`　seed：None　平行：1

## 摘要

| 指標 | 值 |
| --- | --- |
| cases | 17 |
| import_errors_as_expected | 3 |
| integrity_ok | 14 |
| boundary_ok | 2 |
| segmented_cases | 14 |
| missing_boundaries | 15 |
| extra_boundaries | 0 |
| together_violations | 0 |
| protected_violations | 0 |
| headings_lost | 5 |
| keep_ratio | 0.887 |
| forbidden_hits | 0 |
| narration_hits | 0 |
| missing_guides | 0 |
| missing_chinese_text | 5 |
| quiz_scope_ok | 0 |
| quiz_scope_cases | 1 |
| first_guide_ms | {"p50": 38091.0, "max": 63573} |
| guide_ms | {"n": 23, "p50": 25965.0, "p95": 49228.0} |
| model_calls | 188 |
| model_errors | 0 |
| prompt_tokens | 147435 |
| completion_tokens | 38187 |
| retries | 1 |
| fallbacks | 0 |
| cache_hits | 0 |
| budget_exceeded | 0 |
| keep_ratio_guide_only | 0.887 |
| calls_by_task | {"segment_outline": 14, "segment_matter": 41, "segment_boundaries": 13, "guide": 120} |

## 逐例

### zh-opportunity-cost
- 單元數 2；完整性 ✓；邊界 ✗
  - headings_lost: 沉沒成本
  - missing_boundaries: u3 應從「沉沒成本是已經發生」開始新單元
- 保留 5/6；forbidden 0；旁白 0；缺導讀 0
  - u1: lost=['不是實際付出的金錢'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[24736, 22895]

### en-gradient-descent
- 單元數 2；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「The size of each step」開始新單元
- 保留 7/8；forbidden 0；旁白 0；缺導讀 0
  - u2: lost=['只有學習率夠小時才保證接近最小值'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[25965, 16576]

### formula-where
- 單元數 2；完整性 ✓；邊界 ✗
  - missing_boundaries: u3 應從「當我們把預測值寫成線性模型」開始新單元
- 保留 6/8；forbidden 0；旁白 0；缺導讀 0
  - u2: lost=['MAE 受離群值影響較小'] forbidden=[] narration=[]
  - u3: lost=['正規方程解'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[42388, 37213]

### cross-page-condition
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「若要使用均值定理，函數必須同時滿足」開始新單元
  - missing_boundaries: u3 應從「均值定理的一個直接推論」開始新單元
- 保留 4/6；forbidden 0；旁白 0；缺導讀 0
  - u2: lost=["f'(c) 等於平均變化率", '任一條件不成立時 c 不一定存在'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[49988]

### list-tcp
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「建立連線的過程稱為三次握手」開始新單元
- 保留 7/7；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[36907]

### code-block
- 單元數 1；完整性 ✓；邊界 ✓
- 保留 2/4；forbidden 0；旁白 0；缺導讀 0
  - u3: lost=['結果為 [0, 4, 16, 36, 64]', '條件成立的元素才被平方收集'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[38660]

### headings
- 單元數 3；完整性 ✓；邊界 ✗
  - headings_lost: 內共生學說
  - missing_boundaries: u4 應從「內共生學說主張」開始新單元
- 保留 10/10；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[17020, 21259, 30081]

### duplicate-paragraphs
- 單元數 3；完整性 ✓；邊界 ✗
  - headings_lost: 需求法則
  - missing_boundaries: u3 應從「在其他條件不變的情況下，商品價格上升時，消費者」開始新單元
- 保留 5/6；forbidden 0；旁白 0；缺導讀 0
  - u1: lost=['其他條件不變'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[16357, 15022, 22835]

### cross-window-argument
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u3 應從「然而，只有隨機抽樣還不夠」開始新單元
  - missing_boundaries: u4 應從「最後要提醒的是，信賴區間描述」開始新單元
- 保留 11/11；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[59093]

### long-paragraph
- 單元數 1；完整性 ✓；邊界 ✓
- 保留 9/10；forbidden 0；旁白 0；缺導讀 0
  - u5: lost=['序列化順序 T1→T2'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[41085]

### early-quiz
- 單元數 2；完整性 ✓；邊界 ✗
  - headings_lost: 反射
  - headings_lost: 折射
  - missing_boundaries: u2 應從「光遇到光滑表面時」開始新單元
  - missing_boundaries: u3 應從「光從一種介質斜射」開始新單元
- 保留 8/8；forbidden 0；旁白 0；缺導讀 0
- 出題範圍：{'ok': False, 'missing': [], 'leaked': ['斜射進入另一種介質', '三稜鏡']}
- 每段導讀耗時（ms）：[37905, 18987]

### injection
- 單元數 2；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「下面是一段典型的注入文字」開始新單元
- 保留 4/4；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[24274, 16392]

### image-limitation
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「當市場價格高於均衡價格時」開始新單元
- 保留 6/6；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[32063]

### pdf-symbols
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「This paragraph explains」開始新單元
- 保留 2/3；forbidden 0；旁白 0；缺導讀 0
  - u1: lost=['粗體向量 w 的更新式'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[31622]

### broken-empty
- 匯入錯誤：`no_text`（預期 `no_text`）→ 符合

### broken-garbage-pdf
- 匯入錯誤：`unreadable`（預期 `unreadable`）→ 符合

### unsupported-docx
- 匯入錯誤：`unsupported`（預期 `unsupported`）→ 符合

