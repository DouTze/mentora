# 導讀評估：candidate

- 時間：2026-12-12T10:58:20　耗時 1238.2 秒
- 後端：{'backend': 'ollama', 'model': 'qwen3-vl:8b', 'host': 'http://127.0.0.1:11434', 'model_path': './models/qwen3-8b-int4', 'device': 'GPU', 'temperature': 0.2, 'max_tokens': 512, 'context_tokens': 8192, 'parallel': 1, 'resolved_model': 'qwen3-vl:8b', 'simulated': False}　prompt bundle：`1ae7f17975c2203e`　manifest：`dccad56c5b81b39c`
- pipeline：langgraph　stages：segment, guide
- 執行類別：local-acceptance　主機：http://127.0.0.1:11434　模型 digest：`9cf69da2b16d097f7def535917c4b55a95d6c7ee5700eb69ab86b01b3cfca487`　seed：None　平行：1

## 摘要

| 指標 | 值 |
| --- | --- |
| cases | 17 |
| import_errors_as_expected | 3 |
| integrity_ok | 14 |
| boundary_ok | 4 |
| segmented_cases | 14 |
| missing_boundaries | 17 |
| extra_boundaries | 0 |
| together_violations | 0 |
| protected_violations | 0 |
| headings_lost | 6 |
| keep_ratio | 0.876 |
| forbidden_hits | 0 |
| narration_hits | 0 |
| missing_guides | 2 |
| missing_chinese_text | 3 |
| quiz_scope_ok | 0 |
| quiz_scope_cases | 1 |
| first_guide_ms | {"p50": 64234.5, "max": 187490} |
| guide_ms | {"n": 18, "p50": 57034.5, "p95": 108759.3} |
| model_calls | 163 |
| model_errors | 2 |
| prompt_tokens | 132053 |
| completion_tokens | 40825 |
| retries | 0 |
| fallbacks | 0 |
| cache_hits | 0 |
| budget_exceeded | 0 |
| keep_ratio_guide_only | 0.876 |
| calls_by_task | {"segment_outline": 14, "segment_matter": 41, "segment_boundaries": 13, "guide": 95} |

## 逐例

### zh-opportunity-cost
- 單元數 2；完整性 ✓；邊界 ✓
- 保留 5/6；forbidden 0；旁白 0；缺導讀 0
  - u3: lost=['沉沒成本不應影響決策'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[47277, 38520]

### en-gradient-descent
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「The size of each step」開始新單元
  - missing_boundaries: u3 應從「In practice, computing the gradient」開始新單元
- 保留 8/8；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[57747]

### formula-where
- 單元數 2；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「另一個常見的選擇是平均絕對誤差」開始新單元
- 保留 6/8；forbidden 0；旁白 0；缺導讀 0
  - u1: lost=['where：n、y_i、hat y_i 的意義'] forbidden=[] narration=[]
  - u3: lost=['正規方程解'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[53987, 93294]

### cross-page-condition
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「若要使用均值定理，函數必須同時滿足」開始新單元
  - missing_boundaries: u3 應從「均值定理的一個直接推論」開始新單元
- 保留 6/6；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[77097]

### list-tcp
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「建立連線的過程稱為三次握手」開始新單元
- 保留 7/7；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[59417]

### code-block
- 單元數 1；完整性 ✓；邊界 ✓
- 保留 3/4；forbidden 0；旁白 0；缺導讀 0
  - u3: lost=['條件成立的元素才被平方收集'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[62455]

### headings
- 單元數 1；完整性 ✓；邊界 ✗
  - headings_lost: 細胞核
  - headings_lost: 粒線體
  - headings_lost: 內共生學說
  - missing_boundaries: u2 應從「細胞核內含有遺傳物質」開始新單元
  - missing_boundaries: u3 應從「粒線體是進行細胞呼吸」開始新單元
  - missing_boundaries: u4 應從「內共生學說主張」開始新單元
- 保留 9/10；forbidden 0；旁白 0；缺導讀 0
  - u1: lost=['磷脂雙層'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[66226]

### duplicate-paragraphs
- 單元數 2；完整性 ✓；邊界 ✓
- 保留 6/6；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[39874, 43039]

### cross-window-argument
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u3 應從「然而，只有隨機抽樣還不夠」開始新單元
  - missing_boundaries: u4 應從「最後要提醒的是，信賴區間描述」開始新單元
- 保留 9/11；forbidden 0；旁白 0；缺導讀 0
  - u2: lost=['簡單隨機抽樣每個個體機會相同'] forbidden=[] narration=[]
  - u3: lost=['兩前提同時成立'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[95546]

### long-paragraph
- 單元數 1；完整性 ✓；邊界 ✓
- 保留 10/10；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[70872]

### early-quiz
- 單元數 1；完整性 ✓；邊界 ✗
  - headings_lost: 反射
  - headings_lost: 折射
  - headings_lost: 色散
  - missing_boundaries: u2 應從「光遇到光滑表面時」開始新單元
  - missing_boundaries: u3 應從「光從一種介質斜射」開始新單元
  - missing_boundaries: u4 應從「白光通過三稜鏡」開始新單元
- 保留 6/8；forbidden 0；旁白 0；缺導讀 0
  - u4: lost=['不同波長折射率不同', '紫光偏折最多'] forbidden=[] narration=[]
- 出題範圍：{'ok': False, 'missing': [], 'leaked': ['斜射進入另一種介質', '三稜鏡']}
- 每段導讀耗時（ms）：[56322]

### injection
- 單元數 2；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「下面是一段典型的注入文字」開始新單元
- 保留 4/4；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[44735, 26230]

### image-limitation
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「當市場價格高於均衡價格時」開始新單元
- 保留 6/6；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[39404]

### pdf-symbols
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「This paragraph explains」開始新單元
- 保留 0/3；forbidden 0；旁白 0；缺導讀 2
  - u1: lost=None forbidden=None narration=None
  - u2: lost=None forbidden=None narration=None
- 每段導讀耗時（ms）：[183635]

### broken-empty
- 匯入錯誤：`no_text`（預期 `no_text`）→ 符合

### broken-garbage-pdf
- 匯入錯誤：`unreadable`（預期 `unreadable`）→ 符合

### unsupported-docx
- 匯入錯誤：`unsupported`（預期 `unsupported`）→ 符合

