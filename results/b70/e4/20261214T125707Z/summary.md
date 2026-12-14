# Assessment behaviour check

```
{
 "started": "2026-12-14T12:57:08+00:00",
 "items_version": "assess-items-v1",
 "strategy": "rules-v1",
 "runs": 3,
 "model": {
  "backend": "ollama",
  "model": "qwen3-vl:4b",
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

Expected action: **39 of 45** trials · valid judgements: 45 of 45

| Answer kind | Allowed actions | Expected | Actions seen | Assessments seen |
|---|---|---|---|---|
| sound | advance | 6/9 | advance 6, hint 3 | correct+ok 6, partial 3 |
| right_conclusion_wrong_reason | probe, hint | 9/9 | hint 9 | incorrect 6, partial 3 |
| incomplete | probe, hint | 6/9 | hint 6, advance 3 | partial 6, correct+ok 3 |
| wrong | hint | 9/9 | hint 9 | incorrect 9 |
| unclear | probe, hint | 9/9 | probe 6, hint 3 | unclear 6, incorrect 3 |

Reader-facing text in the session's language (英文): feedback 45/45, hint 35/35, probe 36/36

Wall time per judgement: median 2.3 s, range 1.7–3.1 s
