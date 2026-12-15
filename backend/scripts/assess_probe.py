"""Assessment behaviour check (E4): fixed questions × kinds of answer × runs, through the code the app uses.

For every answer it builds the request with TutorService._build_request, calls the model with run_structured
(task "assess", the same budget and schema as the learning graph's assess node), and lets engine.decide pick the
tutor action. It reports whether the action is one the contract allows for that kind of answer
(evals/assessment/items.json → expected_actions), plus the judgement, the message and every model call.
The session's output language is the one the app picks for a material in the items' language with the default setting
(guides in the source's language), and the report counts the reader-facing texts (feedback, hint, probe) written in it.

    .venv/bin/python scripts/assess_probe.py --backend ollama --model qwen3-vl:8b --runs 3 --out data/evals/e4-b70-8b
    .venv/bin/python scripts/assess_probe.py --backend openvino --model-path models/qwen3-8b-int4-ov --device GPU.0 --runs 1
    .venv/bin/python scripts/assess_probe.py --backend mock --runs 1          # wiring only

Exit code 0 when every call returned a valid judgement (the expected-action rate is a result, not a pass/fail).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import platform
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from langchain_core.messages import HumanMessage  # noqa: E402

from app.llm.runtime import BackendPool, CallBudget, ListSink, ModelRuntime, ModelSnapshot  # noqa: E402
from app.llm.tasks import TaskContext, TaskError, run_structured  # noqa: E402
from app.models import ModelJudgement  # noqa: E402
from app.tutor import engine, library  # noqa: E402
from app.tutor.reading import output_language, source_language  # noqa: E402
from app.tutor.session import TutorService  # noqa: E402

ITEMS = ROOT / "evals" / "assessment" / "items.json"
KINDS = ("sound", "right_conclusion_wrong_reason", "incomplete", "wrong", "unclear")


def build_case(item: dict) -> tuple[dict, dict]:
    q = {"id": f"{item['id']}-q1", "type": "diagnostic", "concept_id": item["concept"]["id"], **item["question"]}
    content = {"id": item["id"], "title": item["content_title"], "concepts": [item["concept"]], "questions": [q]}
    return content, q


HAN_RE = re.compile(r"[㐀-䶿一-鿿豈-﫿]")


def item_language(item: dict) -> dict:
    """The session output language the app would pick for this item's material with the default setting."""
    text = " ".join([item["concept"].get("explanation", ""), item["question"].get("prompt", "")])
    return output_language("source", source_language(text))


def language_check(j: dict | None, lang: dict) -> dict:
    """Per reader-facing field the model wrote: True when it is in the session's language (judged by whether it has
    Chinese characters), None when the field is empty."""
    zh = lang.get("code") == "zh" or lang.get("name") == "中文"
    return {"expected": lang.get("name"),
            **{f: (bool(HAN_RE.search(t)) == zh if (t := (j or {}).get(f)) else None) for f in ("feedback", "hint", "probe")}}


async def judge_once(rt: ModelRuntime, strategy: dict, item: dict, answer: str) -> dict:
    content, q = build_case(item)
    concept = engine.get_concept(content, q["concept_id"])
    state = engine.initial_state(content)
    lang = item_language(item)
    no_history = SimpleNamespace(db=SimpleNamespace(list_turns=lambda sid: []))
    messages, mmeta = TutorService._build_request(no_history, content, strategy, state, q, concept, answer, "probe",
                                                  lang)
    sink = ListSink()
    ctx = TaskContext(rt, CallBudget.for_task("assess"), sink)
    out: dict = {"prompt": messages[0]["content"]}
    t0 = time.perf_counter()
    try:
        j, _ = await run_structured(ctx, [HumanMessage(content=messages[0]["content"])], ModelJudgement,
                                    task="assess", node="assess", prompt_version="assess-probe", meta=mmeta,
                                    source_ids=[concept["id"]])
        _, msg, decision = engine.decide(state, j, strategy, content)
        out.update(judgement=j.model_dump(), decision=decision, message=msg.model_dump(), error=None)
        out["language"] = language_check(out["judgement"], lang)
    except TaskError as e:
        out.update(judgement=None, decision=None, message=None, error={"kind": e.kind, "detail": e.detail})
    out["wall_ms"] = round((time.perf_counter() - t0) * 1000)
    out["calls"] = [{"purpose": r.purpose, "latency_ms": r.latency_ms, "usage": r.usage, "error_kind": r.error_kind,
                     "raw": r.raw} for r in sink.records]
    return out


def summarise(rows: list[dict], expected: dict[str, list[str]]) -> str:
    ok = sum(r["expected_ok"] for r in rows)
    valid = sum(r["error"] is None for r in rows)
    lines = [f"Expected action: **{ok} of {len(rows)}** trials · valid judgements: {valid} of {len(rows)}", "",
             "| Answer kind | Allowed actions | Expected | Actions seen | Assessments seen |", "|---|---|---|---|---|"]
    for k in KINDS:
        rs = [r for r in rows if r["kind"] == k]
        if not rs:
            continue
        acts = Counter((r["decision"] or {}).get("action", "error") for r in rs)
        verdicts = Counter(f"{(r['judgement'] or {}).get('assessment', 'error')}"
                           f"{'+ok' if (r['judgement'] or {}).get('reasoning_ok') else ''}" for r in rs)
        lines.append(f"| {k} | {', '.join(expected[k])} | {sum(r['expected_ok'] for r in rs)}/{len(rs)} | "
                     f"{', '.join(f'{a} {n}' for a, n in acts.most_common())} | "
                     f"{', '.join(f'{v} {n}' for v, n in verdicts.most_common())} |")
    langs = [r["language"] for r in rows if r.get("language")]
    if langs:
        per = {f: [x[f] for x in langs if x[f] is not None] for f in ("feedback", "hint", "probe")}
        lines += ["", f"Reader-facing text in the session's language ({langs[0]['expected']}): "
                      + ", ".join(f"{f} {sum(v)}/{len(v)}" for f, v in per.items())]
    lat = sorted(r["wall_ms"] for r in rows if r["error"] is None)
    if lat:
        lines += ["", f"Wall time per judgement: median {lat[len(lat) // 2] / 1000:.1f} s, "
                      f"range {lat[0] / 1000:.1f}–{lat[-1] / 1000:.1f} s"]
    return "\n".join(lines) + "\n"


async def main(args) -> int:
    spec = json.loads(ITEMS.read_text(encoding="utf-8"))
    strategy = library.load_strategies()[args.strategy]
    snap = ModelSnapshot(args.backend, args.model, args.host, args.model_path, args.device, args.temperature,
                         args.max_tokens, args.context_tokens)
    rt = ModelRuntime(snap, BackendPool())
    items = [i for i in spec["items"] if not args.item or i["id"] in args.item]
    rows: list[dict] = []
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for run in range(1, args.runs + 1):
        for item in items:
            for kind in KINDS:
                r = await judge_once(rt, strategy, item, item["answers"][kind])
                action = (r["decision"] or {}).get("action")
                r.update(run=run, item=item["id"], kind=kind, answer=item["answers"][kind],
                         expected=spec["expected_actions"][kind], expected_ok=action in spec["expected_actions"][kind])
                rows.append(r)
                j = r["judgement"] or {}
                print(f"run {run} {item['id']:15s} {kind:30s} → {j.get('assessment', '-'):9s} "
                      f"reasoning_ok={j.get('reasoning_ok', '-')!s:5s} action={action or r['error']['kind']:8s} "
                      f"{'✓' if r['expected_ok'] else '✗'} {r['wall_ms'] / 1000:.1f}s", flush=True)
    summary = summarise(rows, spec["expected_actions"])
    print("\n" + summary)
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        meta = {"started": started, "items_version": spec["version"], "strategy": strategy["id"], "runs": args.runs,
                "model": {**snap.__dict__}, "host": platform.node(), "python": platform.python_version()}
        (out / "results.json").write_text(json.dumps({"meta": meta, "rows": rows}, ensure_ascii=False, indent=1),
                                          encoding="utf-8")
        (out / "summary.md").write_text(f"# Assessment behaviour check\n\n```\n{json.dumps(meta, indent=1)}\n```\n\n"
                                        + summary, encoding="utf-8")
        print(f"wrote {out}/results.json and summary.md")
    return 0 if all(r["error"] is None for r in rows) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="ollama", choices=["ollama", "openvino", "mock"])
    ap.add_argument("--model", default="qwen3-vl:8b")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--model-path", default="")
    ap.add_argument("--device", default="GPU")
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--max-tokens", type=int, default=512)
    ap.add_argument("--context-tokens", type=int, default=8192)
    ap.add_argument("--strategy", default="rules-v1")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--item", action="append", help="only these item ids (repeatable)")
    ap.add_argument("--out", default="")
    sys.exit(asyncio.run(main(ap.parse_args())))
