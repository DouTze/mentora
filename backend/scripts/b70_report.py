"""E1 metrics from eval_reading.py results (docs/eval-protocol.md, E1).

    .venv/bin/python scripts/b70_report.py <run-dir> [<run-dir> ...] [--out report.md]

Each <run-dir> holds the results.json of one `eval_reading.py candidate` run. Per run it reports:
- units published (status `accepted`) / held / failed, with the failure codes;
- time to first published guide per case: segmentation time plus the guide times of the units up to and including
  the first accepted unit; cases with no published unit are counted, not timed;
- guide time of published units: median and range;
- model calls and tokens per published guide (calls whose operation key names the unit);
- required-item retention in published guides: `kept / (kept + lost)` over the manifest units whose guide units were
  all accepted, plus forbidden and narration hits in those units;
- import-failure cases: whether each failed with the expected error.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path


def spread(xs: list[float]) -> dict | None:
    return {"n": len(xs), "median": statistics.median(xs), "min": min(xs), "max": max(xs)} if xs else None


def secs(ms: float | None) -> str:
    return "—" if ms is None else f"{ms / 1000:.1f} s"


def unit_usage(case: dict, unit_id: str) -> dict:
    calls = [t for t in case.get("llm_trace", []) if unit_id in (t.get("operation_key") or "")]
    usage = [t.get("usage") or {} for t in calls]
    return {"calls": len(calls),
            "prompt_tokens": sum(u.get("prompt_tokens", 0) for u in usage),
            "completion_tokens": sum(u.get("completion_tokens", 0) for u in usage)}


def analyse(run_dir: Path) -> dict:
    doc = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    cases, imports = [], []
    status, codes = Counter(), Counter()
    first, guide_ms, per_guide = [], [], []
    kept = total = forbidden = narration = 0
    for c in doc["results"]:
        if "expect_import_error" in c:
            imports.append({"id": c["id"], "expected": c["expect_import_error"], "got": c.get("import_error"),
                            "ok": bool(c.get("import_error_ok"))})
            continue
        gs, lat = c.get("guide_status", []), c.get("guide_latency_ms", [])
        if len(gs) != len(lat):
            raise SystemExit(f"{run_dir}: {c['id']}: {len(gs)} guide statuses but {len(lat)} guide times")
        row = {"id": c["id"], "units": len(gs), "statuses": [g["status"] for g in gs], "segment_ms": c.get("segment_ms"),
               "codes": [], "first_published_ms": None}
        for i, g in enumerate(gs):
            status[g["status"]] += 1
            if g["status"] != "accepted":
                code = (g.get("error") or {}).get("code") or "-"
                codes[code] += 1
                row["codes"].append(code)
                continue
            guide_ms.append(lat[i])
            per_guide.append({**unit_usage(c, g["unit_id"]), "unit": g["unit_id"], "case": c["id"]})
            if row["first_published_ms"] is None:
                row["first_published_ms"] = (c.get("segment_ms") or 0) + sum(lat[: i + 1])
        if row["first_published_ms"] is not None:
            first.append(row["first_published_ms"])
        row["kept"] = row["total_keep"] = 0
        for u in (c.get("guides_check") or {}).get("units", {}).values():
            segs = u.get("segments") or []
            if not segs or any(s >= len(gs) or gs[s]["status"] != "accepted" for s in segs):
                continue      # not every guide unit covering this manifest unit was published
            row["kept"] += len(u.get("kept", []))
            row["total_keep"] += len(u.get("kept", [])) + len(u.get("lost", []))
            forbidden += len(u.get("forbidden", []))
            narration += len(u.get("narration", []))
        kept, total = kept + row["kept"], total + row["total_keep"]
        cases.append(row)
    return {
        "run": str(run_dir), "model": (doc.get("backend") or {}).get("model"),
        "model_digest": (doc.get("provenance") or {}).get("model_digest"),
        "temperature": (doc.get("provenance") or {}).get("temperature"), "elapsed_s": doc.get("elapsed_s"),
        "units": dict(status), "failure_codes": dict(codes),
        "cases_content": len(cases), "cases_without_published_guide": sum(r["first_published_ms"] is None for r in cases),
        "first_published_ms": spread(first), "published_guide_ms": spread(guide_ms),
        "calls_per_published_guide": spread([g["calls"] for g in per_guide]),
        "tokens_per_published_guide": spread([g["prompt_tokens"] + g["completion_tokens"] for g in per_guide]),
        "retention_published": {"kept": kept, "total": total, "ratio": round(kept / total, 3) if total else None},
        "forbidden_hits": forbidden, "narration_hits": narration,
        "imports": imports, "cases": cases,
    }


def markdown(reports: list[dict]) -> str:
    out = []
    for r in reports:
        u = r["units"]
        f, g = r["first_published_ms"], r["published_guide_ms"]
        c, t, k = r["calls_per_published_guide"], r["tokens_per_published_guide"], r["retention_published"]
        out += [f"## {r['model']} ({r['run']})", "",
                "| Metric | Value |", "|---|---|",
                f"| Units published / held / failed | {u.get('accepted', 0)} / {u.get('held', 0)} / {u.get('failed', 0)} |",
                f"| Failure codes | {', '.join(f'{k_} ×{v}' for k_, v in r['failure_codes'].items()) or '—'} |",
                f"| Content cases without a published guide | {r['cases_without_published_guide']} of {r['cases_content']} |",
                f"| Time to first published guide (median, range) | {secs(f and f['median'])} ({secs(f and f['min'])}–{secs(f and f['max'])}) |",
                f"| Guide time of published units (median, range) | {secs(g and g['median'])} ({secs(g and g['min'])}–{secs(g and g['max'])}) |",
                f"| Model calls per published guide (median, range) | {c and c['median']} ({c and c['min']}–{c and c['max']}) |",
                f"| Tokens per published guide (median, range) | {t and t['median']} ({t and t['min']}–{t and t['max']}) |",
                f"| Required-item retention in published guides | {k['kept']}/{k['total']} ({k['ratio']}) |",
                f"| Forbidden / narration hits in published guides | {r['forbidden_hits']} / {r['narration_hits']} |",
                f"| Import-failure cases as expected | {sum(i['ok'] for i in r['imports'])} of {len(r['imports'])} |",
                "", "| Case | Units | Statuses | First published guide | Retention |", "|---|---|---|---|---|"]
        for row in r["cases"]:
            st = ", ".join(s if s == "accepted" else f"{s} ({code})" for s, code in
                           zip(row["statuses"], [None if s == "accepted" else row["codes"].pop(0) for s in row["statuses"]]))
            out.append(f"| `{row['id']}` | {row['units']} | {st} | {secs(row['first_published_ms'])} | "
                       f"{row['kept']}/{row['total_keep']} |")
        out.append("")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    reports = [analyse(Path(p)) for p in args.runs]
    md = markdown(reports)
    print(md)
    if args.out:
        Path(args.out).write_text(md, encoding="utf-8")
        Path(args.out).with_suffix(".json").write_text(json.dumps(reports, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
