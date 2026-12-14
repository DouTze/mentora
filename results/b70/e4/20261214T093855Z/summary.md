# Assessment behaviour check

```
{
 "started": "2026-12-14T09:38:56+00:00",
 "items_version": "assess-items-v1",
 "strategy": "rules-v1",
 "runs": 3,
 "model": {
  "backend": "ollama",
  "model": "qwen3-vl:8b",
  "host": "http://127.0.0.1:11434",
  "model_path": "",
  "device": "GPU",
  "temperature": 0.2,
  "max_tokens": 512,
  "context_tokens": 8192
 },
 "host": "0007e9348921",
 "python": "3.12.16"
}
```

Expected action: **41 of 45** trials · valid judgements: 45 of 45

| Answer kind | Allowed actions | Expected | Actions seen | Assessments seen |
|---|---|---|---|---|
| sound | advance | 6/9 | advance 6, hint 3 | correct+ok 6, partial+ok 3 |
| right_conclusion_wrong_reason | probe, hint | 9/9 | hint 9 | partial 5, incorrect 3, partial+ok 1 |
| incomplete | probe, hint | 8/9 | hint 7, probe 1, advance 1 | partial 4, partial+ok 3, correct 1, correct+ok 1 |
| wrong | hint | 9/9 | hint 9 | incorrect 7, partial 2 |
| unclear | probe, hint | 9/9 | hint 6, probe 3 | incorrect 6, unclear 3 |

Reader-facing text in the session's language (英文): feedback 45/45, hint 25/25, probe 25/25

Wall time per judgement: median 3.4 s, range 2.1–5.1 s
