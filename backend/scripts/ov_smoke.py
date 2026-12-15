"""OpenVINO smoke test on the target machine, through the adapter and task code the app uses.

    .venv/bin/python scripts/ov_smoke.py --model-path models/qwen3-8b-int4-ov --device GPU.0
    .venv/bin/python scripts/ov_smoke.py --model-path models/qwen3-8b-int4-ov --device CPU --json out/ov-cpu.json

Checks, in order:
1. health: the device is listed and the model directory is an OpenVINO IR export;
2. load: builds the pipeline (the first load on a GPU compiles kernels into <model>/.ov_cache, later loads reuse it);
3. decode: a fixed prompt, greedy, one warm-up and then --decode-runs runs; median tok/s and time to first token
   as reported by OpenVINO GenAI's perf_metrics;
4. structured: one schema-constrained task through run_structured (constrained decoding);
5. assess: two answers from evals/assessment/items.json through the app's assessment path (scripts/assess_probe.py):
   a sound answer must advance, a wrong one must get a hint.
Exit 0 when every check passes. Importing OpenVINO first records the telemetry opt-out (app/llm/ov_telemetry.py).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from langchain_core.messages import HumanMessage  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from app import config  # noqa: E402
from app.llm.runtime import BackendPool, CallBudget, ListSink, ModelRuntime, ModelSnapshot  # noqa: E402
from app.llm.tasks import TaskContext, TaskError, run_structured  # noqa: E402
from app.tutor import library  # noqa: E402
from assess_probe import ITEMS, judge_once  # noqa: E402  (same folder)

DECODE_PROMPT = ("Explain, in about 200 words and in plain English, why gradient descent can diverge when the "
                 "learning rate is too large, and how a reader can recognise it from a training-loss curve.")
SOURCE = ("The mean value theorem requires f to be continuous on the closed interval [a, b] and differentiable on "
          "the open interval (a, b). Under these two conditions there is at least one c in (a, b) with "
          "f'(c) = (f(b) - f(a)) / (b - a).")


class Points(BaseModel):
    conditions: list[str] = Field(min_length=1)
    conclusion: str = Field(min_length=2)


def show(label: str, ok: bool, detail: str = "") -> bool:
    print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""), flush=True)
    return ok


async def main(args) -> int:
    snap = ModelSnapshot("openvino", args.model_path, "", args.model_path, args.device, 0.0, args.max_tokens, 8192)
    rt = ModelRuntime(snap, BackendPool())
    backend = rt.backend
    report: dict = {"device": args.device, "model_path": args.model_path, "host": platform.node()}

    health = await backend.health()
    report["devices"] = health.get("devices")
    print("devices:", health.get("devices"))
    if not show("health", health["ok"], health["detail"]):
        return 1

    t0 = time.perf_counter()
    await backend._pipeline()
    report["load_s"] = round(time.perf_counter() - t0, 1)
    show("load", True, f"{report['load_s']} s on {args.device}")

    ok = True
    runs = []
    msgs = [{"role": "user", "content": DECODE_PROMPT}]
    for i in range(args.decode_runs + 1):
        r = await backend.generate(msgs, temperature=0.0, max_tokens=args.max_tokens, context_tokens=8192)
        if i == 0:
            continue   # warm-up
        runs.append({"latency_ms": r.latency_ms, **r.usage})
    tps = [x["tokens_per_sec"] for x in runs if x.get("tokens_per_sec")]
    ttft = [x["ttft_ms"] for x in runs if x.get("ttft_ms") is not None]
    report["decode"] = {"runs": runs, "median_tokens_per_sec": statistics.median(tps) if tps else None,
                        "median_ttft_ms": statistics.median(ttft) if ttft else None}
    ok = show("decode", bool(tps), f"median {report['decode']['median_tokens_per_sec']} tok/s, "
              f"TTFT {report['decode']['median_ttft_ms']} ms over {len(runs)} runs "
              f"(out {[x.get('completion_tokens') for x in runs]} tok)") and ok

    ctx = TaskContext(rt, CallBudget.for_task("guide"), ListSink())
    try:
        p, recs = await run_structured(ctx, [HumanMessage(content=(
            "Read the passage and list the conditions it states and its conclusion. Output JSON only: "
            '{"conditions":["…"],"conclusion":"…"}\n\n' + SOURCE))], Points,
            task="guide", node="smoke.structured", prompt_version="smoke-2", min_max_tokens=512)
        report["structured"] = {"ok": True, "attempts": len(recs), "value": p.model_dump()}
        show("structured", True, f"{len(p.conditions)} conditions in {len(recs)} call(s)")
    except TaskError as e:
        report["structured"] = {"ok": False, "kind": e.kind, "detail": e.detail}
        ok = show("structured", False, f"{e.kind}: {e.detail}")

    item = json.loads(ITEMS.read_text(encoding="utf-8"))["items"][0]
    strategy = library.load_strategies()["rules-v1"]
    report["assess"] = []
    for kind, want in (("sound", "advance"), ("wrong", "hint")):
        r = await judge_once(rt, strategy, item, item["answers"][kind])
        action = (r["decision"] or {}).get("action")
        report["assess"].append({"kind": kind, "action": action, "judgement": r["judgement"], "error": r["error"],
                                 "wall_ms": r["wall_ms"]})
        ok = show(f"assess {kind}", action == want,
                  f"{(r['judgement'] or {}).get('assessment')} → {action or r['error']} (want {want}), "
                  f"{r['wall_ms'] / 1000:.1f} s") and ok

    report["ok"] = ok
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print("wrote", args.json)
    print("\nresult:", "all passed" if ok else "some checks failed")
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-path", default=config.OPENVINO_MODEL_PATH)
    ap.add_argument("--device", default=config.OPENVINO_DEVICE)
    ap.add_argument("--decode-runs", type=int, default=3)
    ap.add_argument("--max-tokens", type=int, default=256)
    ap.add_argument("--json", default="")
    sys.exit(asyncio.run(main(ap.parse_args())))
