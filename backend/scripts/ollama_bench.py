"""Decode speed of one Ollama model on the GPU and on the CPU only (E2 in docs/eval-protocol.md).

    .venv/bin/python scripts/ollama_bench.py --model qwen3-vl:8b --runs 3 --out data/evals/e2-decode

For each device ("gpu": Ollama's default placement; "cpu": num_gpu 0, no layers on a GPU) it sends one warm-up
request (which also loads the model for that placement), then --runs greedy requests of a fixed prompt with a fixed
number of output tokens, and reports Ollama's own timings: decode tok/s (eval_count / eval_duration), prompt
processing time and load time. Median and range over the runs. Thinking is off, as in the app.
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

PROMPT = ("Explain, in about 200 words and in plain English, why gradient descent can diverge when the learning rate "
          "is too large, and how a reader can recognise it from a training-loss curve.")


def one(c: httpx.Client, model: str, tokens: int, num_gpu: int | None) -> dict:
    opts = {"temperature": 0, "seed": 42, "num_predict": tokens, "num_ctx": 4096}
    if num_gpu is not None:
        opts["num_gpu"] = num_gpu
    t0 = time.perf_counter()
    r = c.post("/api/chat", json={"model": model, "stream": False, "think": False, "options": opts,
                                  "messages": [{"role": "user", "content": PROMPT}]})
    r.raise_for_status()
    d = r.json()
    ns = 1e9
    return {"wall_s": round(time.perf_counter() - t0, 2), "load_s": round(d.get("load_duration", 0) / ns, 2),
            "prompt_tokens": d.get("prompt_eval_count"), "prompt_s": round(d.get("prompt_eval_duration", 0) / ns, 3),
            "output_tokens": d.get("eval_count"), "decode_s": round(d.get("eval_duration", 0) / ns, 2),
            "decode_tok_s": round(d["eval_count"] / (d["eval_duration"] / ns), 1) if d.get("eval_duration") else None}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--model", default="qwen3-vl:8b")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--tokens", type=int, default=256)
    ap.add_argument("--devices", default="gpu,cpu")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    report = {"started": datetime.now(timezone.utc).isoformat(timespec="seconds"), "host": platform.node(),
              "model": args.model, "tokens": args.tokens, "runs": args.runs, "prompt": PROMPT, "devices": {}}
    with httpx.Client(base_url=args.host, timeout=1800) as c:
        report["ollama_version"] = c.get("/api/version").json().get("version")
        tags = {m["name"]: m["digest"] for m in c.get("/api/tags").json()["models"]}
        report["model_digest"] = tags.get(args.model)
        for dev in args.devices.split(","):
            num_gpu = 0 if dev == "cpu" else None
            warm = one(c, args.model, args.tokens, num_gpu)
            runs = [one(c, args.model, args.tokens, num_gpu) for _ in range(args.runs)]
            ps = c.get("/api/ps").json().get("models", [])
            placed = next(({"size": m.get("size"), "size_vram": m.get("size_vram")} for m in ps
                           if m.get("name") == args.model), None)
            tps = [r["decode_tok_s"] for r in runs if r["decode_tok_s"]]
            pr = [r["prompt_s"] for r in runs]
            report["devices"][dev] = {"warmup": warm, "runs": runs, "placement": placed,
                                      "median_decode_tok_s": statistics.median(tps) if tps else None,
                                      "range_decode_tok_s": [min(tps), max(tps)] if tps else None,
                                      "median_prompt_s": statistics.median(pr)}
            print(f"{dev}: decode median {report['devices'][dev]['median_decode_tok_s']} tok/s "
                  f"(range {report['devices'][dev]['range_decode_tok_s']}), prompt median "
                  f"{report['devices'][dev]['median_prompt_s']} s, warm-up load {warm['load_s']} s, placement {placed}",
                  flush=True)
    g, cpu = report["devices"].get("gpu"), report["devices"].get("cpu")
    if g and cpu and g["median_decode_tok_s"] and cpu["median_decode_tok_s"]:
        report["gpu_over_cpu_decode"] = round(g["median_decode_tok_s"] / cpu["median_decode_tok_s"], 2)
        print(f"B70 / CPU decode speed: {report['gpu_over_cpu_decode']}×")
    if args.out:
        Path(args.out).mkdir(parents=True, exist_ok=True)
        (Path(args.out) / "results.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("wrote", Path(args.out) / "results.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
