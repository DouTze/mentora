# 導讀評估：candidate

- 時間：2026-12-12T10:44:44　耗時 183.4 秒
- 後端：{'backend': 'ollama', 'model': 'qwen3-vl:8b', 'host': 'http://127.0.0.1:11600', 'model_path': './models/qwen3-8b-int4', 'device': 'GPU', 'temperature': 0.2, 'max_tokens': 512, 'context_tokens': 8192, 'parallel': 1, 'resolved_model': 'qwen3-vl:8b', 'simulated': False}　prompt bundle：`1ae7f17975c2203e`　manifest：`dccad56c5b81b39c`
- pipeline：langgraph　stages：segment, guide
- 執行類別：local-acceptance　主機：http://127.0.0.1:11600　模型 digest：`9cf69da2b16d097f7def535917c4b55a95d6c7ee5700eb69ab86b01b3cfca487`　seed：None　平行：1

## 摘要

| 指標 | 值 |
| --- | --- |
| cases | 2 |
| import_errors_as_expected | 0 |
| integrity_ok | 2 |
| boundary_ok | 1 |
| segmented_cases | 2 |
| missing_boundaries | 1 |
| extra_boundaries | 0 |
| together_violations | 0 |
| protected_violations | 0 |
| headings_lost | 0 |
| keep_ratio | 0.818 |
| forbidden_hits | 0 |
| narration_hits | 0 |
| missing_guides | 0 |
| missing_chinese_text | 0 |
| quiz_scope_ok | 0 |
| quiz_scope_cases | 0 |
| first_guide_ms | {"p50": 91538.0, "max": 101030} |
| guide_ms | {"n": 2, "p50": 79910.5, "p95": 85002.2} |
| model_calls | 20 |
| model_errors | 0 |
| prompt_tokens | 15472 |
| completion_tokens | 4777 |
| retries | 0 |
| fallbacks | 0 |
| cache_hits | 0 |
| budget_exceeded | 0 |
| keep_ratio_guide_only | 0.818 |
| calls_by_task | {"segment_outline": 2, "segment_matter": 6, "segment_boundaries": 2, "guide": 10} |

## 逐例

### list-tcp
- 單元數 1；完整性 ✓；邊界 ✗
  - missing_boundaries: u2 應從「建立連線的過程稱為三次握手」開始新單元
- 保留 7/7；forbidden 0；旁白 0；缺導讀 0
- 每段導讀耗時（ms）：[85568]

### code-block
- 單元數 1；完整性 ✓；邊界 ✓
- 保留 2/4；forbidden 0；旁白 0；缺導讀 0
  - u3: lost=['結果為 [0, 4, 16, 36, 64]', '條件成立的元素才被平方收集'] forbidden=[] narration=[]
- 每段導讀耗時（ms）：[74253]

