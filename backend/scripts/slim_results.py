"""Reduce a B70 run folder to what the published figures need, before it goes into results/b70/.

    .venv/bin/python scripts/slim_results.py <run-dir> [<run-dir> ...]

Works in place, so run it on a copy. The run folders written on the server hold every source text, prompt and model
output; the repository keeps only statuses, timings, token counts and check counts:
- eval_reading.py results.json (E1, E2 whole guide): drops the units' text, the guides, the source excerpts, the held
  drafts, error details and the raw model output of every call; keeps what scripts/b70_report.py reads.
- assess_probe.py results.json (E4): drops the rendered prompt, the model's evidence quote and its feedback text;
  keeps the assessment, the rule, the action, timings and tokens.
- offline_check.sh run (E6): drops work/, the app's data folder (databases, imported PDF, page images).
The server's SHA256SUMS (of the full files) is kept as SHA256SUMS.full and a new SHA256SUMS covers the slim folder.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

CASE_KEYS = ("id", "expect_import_error", "import_error", "import_error_ok", "planner", "unit_count", "segment_ms",
             "guide_latency_ms", "first_guide_ms", "calls_per_unit", "budget_exceeded", "retries")
TRACE_KEYS = ("node", "purpose", "error_kind", "latency_ms", "operation_key", "usage", "estimated_input")
STATUS_KEYS = ("unit", "unit_id", "status", "calls", "revised", "fixes", "findings")
UNIT_CHECK_KEYS = ("segments", "kept", "lost", "forbidden", "narration", "missing_chinese_text", "kept_guide_only")


def slim_case(c: dict) -> dict:
    out = {k: c[k] for k in CASE_KEYS if k in c}
    if "fallback_notes" in c:
        out["fallback_notes"] = len(c["fallback_notes"])
    if "segmentation" in c:
        out["segmentation"] = {k: (len(v) if isinstance(v, list) else v) for k, v in c["segmentation"].items()}
    if "calls" in c:
        out["calls"] = [{k: x.get(k) for k in ("task", "prompt_chars", "latency_ms", "usage")} for x in c["calls"]]
    if "guide_status" in c:
        out["guide_status"] = [{**{k: g.get(k) for k in STATUS_KEYS},
                                "error": {"code": g["error"].get("code")} if g.get("error") else None}
                               for g in c["guide_status"]]
    if "guides_check" in c:
        gc = c["guides_check"]
        out["guides_check"] = {**{k: v for k, v in gc.items() if k != "units"},
                               "units": {u: {k: v.get(k) for k in UNIT_CHECK_KEYS} for u, v in gc.get("units", {}).items()}}
    if "llm_trace" in c:
        out["llm_trace"] = [{k: t.get(k) for k in TRACE_KEYS} for t in c["llm_trace"]]
    return out


def slim_assess_row(r: dict) -> dict:
    j, d, m = r.get("judgement") or {}, r.get("decision") or {}, r.get("message") or {}
    return {"run": r.get("run"), "item": r.get("item"), "kind": r.get("kind"), "expected": r.get("expected"),
            "expected_ok": r.get("expected_ok"), "wall_ms": r.get("wall_ms"), "error": bool(r.get("error")),
            "judgement": {k: j.get(k) for k in ("assessment", "reasoning_ok")},
            "decision": {k: d.get(k) for k in ("rule", "action", "assessment", "reasoning_ok", "hint_count",
                                                "probe_count", "strategy_id")},
            "message_action": m.get("action"), "language": r.get("language"),
            "calls": [{k: x.get(k) for k in ("purpose", "latency_ms", "usage", "error_kind")} for x in r.get("calls", [])]}


def slim_json(path: Path) -> bool:
    doc = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(doc, dict) and "pipeline" in doc and "results" in doc:
        doc["results"] = [slim_case(c) for c in doc["results"]]
    elif isinstance(doc, dict) and "rows" in doc and "meta" in doc:
        doc["rows"] = [slim_assess_row(r) for r in doc["rows"]]
    else:
        return False
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return True


def sha256sums(run: Path) -> str:
    lines = []
    for p in sorted(x for x in run.rglob("*") if x.is_file() and x.name not in ("SHA256SUMS", "SHA256SUMS.full")):
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  ./{p.relative_to(run).as_posix()}")
    return "\n".join(lines) + "\n"


def slim_run(run: Path) -> list[str]:
    changed = []
    for p in sorted(run.rglob("results.json")):
        if slim_json(p):
            changed.append(str(p.relative_to(run)))
    if (run / "work").is_dir() and (run / "summary.json").is_file():
        shutil.rmtree(run / "work")
        changed.append("work/")
    if changed and (run / "SHA256SUMS").is_file():
        if not (run / "SHA256SUMS.full").exists():
            (run / "SHA256SUMS").rename(run / "SHA256SUMS.full")
        (run / "SHA256SUMS").write_text(sha256sums(run), encoding="utf-8")
    return changed


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    for arg in sys.argv[1:]:
        print(arg, slim_run(Path(arg)) or "unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
