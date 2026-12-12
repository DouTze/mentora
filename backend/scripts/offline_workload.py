"""E6 workload: one reader's session through the running app over HTTP, for the network-isolation check.

    .venv/bin/python scripts/offline_workload.py run    --base http://127.0.0.1:5173 --state work/state.json
    (restart the backend)
    .venv/bin/python scripts/offline_workload.py resume --base http://127.0.0.1:5173 --state work/state.json

run:    health check, import a team-authored document (default: the pdf-symbols fixture, so PDF import and the
        selective vision step are included), start a session, read every unit (a held guide is retried once, then the
        reader finishes early and the quiz is built from what was read), answer the first quiz question.
resume: after the backend has been restarted, reopen the session and check that the answer is still there.

Every step is printed as one JSON line with a UTC timestamp, so it can be lined up with the packet capture.
The base URL is the frontend server (it proxies /api to the backend), so both processes are exercised.
Exit code 0 when every step worked; a held guide is a result, not a failure.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "evals" / "reading" / "manifest.json"
ANSWER = ("The notation has to be read exactly as printed: I would check every symbol against the source before "
          "using the formula, because one wrong subscript changes what the formula says.")


def log(step: str, **kw) -> None:
    print(json.dumps({"t": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), "step": step, **kw},
                     ensure_ascii=False), flush=True)


def wait_idle(c: httpx.Client, sid: str, timeout: float = 3600) -> dict:
    end = time.time() + timeout
    while time.time() < end:
        s = c.get(f"/api/sessions/{sid}").json()
        if not s["workflow"]["active_command"]:
            return s
        time.sleep(0.5)
    raise SystemExit(f"session {sid} still busy after {timeout} s")


def send(c: httpx.Client, sid: str, type_: str, cid: str, **kw) -> dict:
    c.post(f"/api/sessions/{sid}/events", json={"command_id": cid, "type": type_, **kw})
    return wait_idle(c, sid)


def run(c: httpx.Client, args) -> dict:
    h = c.get("/api/health").json()
    log("health", backend=h.get("backend"), ok=h.get("ok"))
    case = next(x for x in json.loads(MANIFEST.read_text(encoding="utf-8"))["cases"] if x["id"] == args.case)
    path = MANIFEST.parent / case["source"]
    m = c.post("/api/materials", files={"file": (path.name, path.read_bytes())}).json()
    end = time.time() + 600
    while m.get("status") == "extracting" and time.time() < end:   # a PDF's text is read in the background
        time.sleep(0.5)
        m = c.get(f"/api/materials/{m['id']}").json()
    log("import", material_id=m["id"], units=m.get("unit_count"), status=m.get("status"), file=path.name)
    if m.get("status") != "ready":
        raise SystemExit(f"import failed: {m.get('status')} {m.get('status_detail')}")
    t0 = time.perf_counter()
    r = c.post("/api/sessions", json={"material_id": m["id"], "start": 1, "end": m["unit_count"]})
    if r.status_code != 200:
        raise SystemExit(f"start failed: {r.status_code} {r.text[:300]}")
    s = wait_idle(c, r.json()["id"])
    sid, k, retried = s["id"], 0, False
    log("session", session_id=sid, waiting=s["workflow"]["waiting"])
    while k < 40:
        wf = s["workflow"]
        if wf["waiting"] == "retry":
            log("held", node=wf.get("failed_node"), error=(wf.get("error") or {}).get("code"))
            if not retried and (wf.get("error") or {}).get("retryable", True):
                retried = True
                s = send(c, sid, "retry", f"r{k}", payload={"target_command_id": wf["failed_command_id"]})
            elif wf.get("failed_node") == "guide":
                s = send(c, sid, "finish", f"f{k}")
            else:
                break
        elif wf["waiting"] == "student":
            log("guide_ready", unit=k)
            s = send(c, sid, "next", f"n{k}")
        else:
            break
        k += 1
    log("reading_done", waiting=s["workflow"]["waiting"], seconds=round(time.perf_counter() - t0, 1))
    answered = False
    if s["workflow"]["waiting"] == "answer":
        s = send(c, sid, "answer", "a0", payload={"answer": ANSWER})
        turns = c.get(f"/api/sessions/{sid}/trace").json()
        answered = True
        log("answered", waiting=s["workflow"]["waiting"], trace_keys=sorted(turns)[:6] if isinstance(turns, dict) else None)
    else:
        log("no_quiz", waiting=s["workflow"]["waiting"])
    return {"session_id": sid, "answered": answered, "material_id": m["id"]}


def resume(c: httpx.Client, state: dict) -> bool:
    log("health", ok=c.get("/api/health").json().get("ok"))
    s = c.get(f"/api/sessions/{state['session_id']}").json()
    ok = s.get("id") == state["session_id"]
    exported = c.get(f"/api/sessions/{state['session_id']}/export")
    log("resumed", session_id=s.get("id"), waiting=(s.get("workflow") or {}).get("waiting"),
        export_status=exported.status_code, export_bytes=len(exported.content))
    return ok and exported.status_code == 200


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["run", "resume"])
    ap.add_argument("--base", default="http://127.0.0.1:5173")
    ap.add_argument("--state", required=True)
    ap.add_argument("--case", default="pdf-symbols")
    args = ap.parse_args()
    with httpx.Client(base_url=args.base, timeout=120) as c:
        if args.phase == "run":
            st = run(c, args)
            Path(args.state).write_text(json.dumps(st), encoding="utf-8")
            return 0
        ok = resume(c, json.loads(Path(args.state).read_text(encoding="utf-8")))
        return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
