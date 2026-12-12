"""Speed of one Ollama model on the B70 and on the CPU only (E2 in docs/eval-protocol.md).

For each device ("gpu": the server at --host with the model on the B70; "cpu": the server at --cpu-host, an Ollama
started with its GPU backends off) it sends one warm-up request (which also loads the
model), then --runs greedy requests and reports Ollama's own timings, median and range over the runs:
- decode: a short prompt and --tokens output tokens → decode tok/s (eval_count / eval_duration);
- prefill: a long prompt (about --long-tokens tokens of the reading fixtures) and 32 output tokens → prompt tok/s
  (prompt_eval_count / prompt_eval_duration). Every prompt starts with a tag unique to this invocation and request,
  so no request can reuse a prompt that this or an earlier invocation left in the server's cache.
Thinking is off, as in the app. The placement Ollama reports is recorded; on a CPU with AMX, Ollama counts the AMX
weight buffer as `size_vram`, so that field does not show GPU use there.

    # the CPU-only server: GPU backends off; its log must list only library=cpu
    OLLAMA_VULKAN=0 OLLAMA_LLM_LIBRARY=cpu GGML_VK_VISIBLE_DEVICES=-1 OLLAMA_HOST=127.0.0.1:11600 ollama serve
    .venv/bin/python scripts/ollama_bench.py --cpu-host http://127.0.0.1:11600 --out <dir>
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent

PROMPT = ("Explain, in about 200 words and in plain English, why gradient descent can diverge when the learning rate "
          "is too large, and how a reader can recognise it from a training-loss curve.")


def long_text(tokens: int) -> str:
    """About `tokens` tokens of the reading fixtures (≈ 4 characters per token for English)."""
    src = sorted((ROOT / "evals" / "reading" / "sources").glob("en-*.md")) + \
        sorted((ROOT / "evals" / "reading" / "sources").glob("*.md"))
    text = ""
    while len(text) < tokens * 4:
        for p in src:
            text += p.read_text(encoding="utf-8") + "\n\n"
    return text[: tokens * 4]


def one(c: httpx.Client, model: str, tokens: int, prompt: str, tag: str) -> dict:
    opts = {"temperature": 0, "seed": 42, "num_predict": tokens, "num_ctx": 8192}
    t0 = time.perf_counter()
    r = c.post("/api/chat", json={"model": model, "stream": False, "think": False, "options": opts,
                                  "messages": [{"role": "user", "content": f"[{tag}]\n{prompt}"}]})
    r.raise_for_status()
    d = r.json()
    ns = 1e9
    return {"wall_s": round(time.perf_counter() - t0, 2), "load_s": round(d.get("load_duration", 0) / ns, 2),
            "prompt_tokens": d.get("prompt_eval_count"), "prompt_s": round(d.get("prompt_eval_duration", 0) / ns, 3),
            "output_tokens": d.get("eval_count"), "decode_s": round(d.get("eval_duration", 0) / ns, 2),
            "decode_tok_s": round(d["eval_count"] / (d["eval_duration"] / ns), 1) if d.get("eval_duration") else None,
            "prompt_tok_s": round(d["prompt_eval_count"] / (d["prompt_eval_duration"] / ns), 1)
            if d.get("prompt_eval_duration") else None}


def med(xs):
    xs = [x for x in xs if x is not None]
    return {"median": statistics.median(xs), "range": [min(xs), max(xs)]} if xs else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--cpu-host", default="", help="CPU-only Ollama server; without it the cpu device is skipped")
    ap.add_argument("--model", default="qwen3-vl:8b")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--tokens", type=int, default=256)
    ap.add_argument("--long-tokens", type=int, default=2000)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    long_prompt = "Summarize the main conditions stated in the following text.\n\n" + long_text(args.long_tokens)
    report = {"started": datetime.now(timezone.utc).isoformat(timespec="seconds"), "host": platform.node(),
              "model": args.model, "tokens": args.tokens, "runs": args.runs, "decode_prompt": PROMPT,
              "long_prompt_chars": len(long_prompt), "devices": {}}
    run_tag = uuid.uuid4().hex[:8]
    report["run_tag"] = run_tag
    hosts = {"gpu": args.host, **({"cpu": args.cpu_host} if args.cpu_host else {})}
    for dev, host in hosts.items():
        with httpx.Client(base_url=host, timeout=3600) as c:
            info = {"host": host, "ollama_version": c.get("/api/version").json().get("version"),
                    "model_digest": {m["name"]: m["digest"] for m in c.get("/api/tags").json()["models"]}.get(args.model)}
            info["warmup"] = one(c, args.model, args.tokens, PROMPT, f"{run_tag}-{dev}-warm")
            info["decode"] = [one(c, args.model, args.tokens, PROMPT, f"{run_tag}-{dev}-d{i}") for i in range(args.runs)]
            info["prefill"] = [one(c, args.model, 32, long_prompt, f"{run_tag}-{dev}-p{i}") for i in range(args.runs)]
            ps = c.get("/api/ps").json().get("models", [])
            info["placement"] = next(({"size": m.get("size"), "size_vram": m.get("size_vram")} for m in ps
                                      if m.get("name") == args.model), None)
            info["decode_tok_s"] = med([r["decode_tok_s"] for r in info["decode"]])
            info["prefill_tok_s"] = med([r["prompt_tok_s"] for r in info["prefill"]])
            info["prefill_prompt_tokens"] = med([r["prompt_tokens"] for r in info["prefill"]])
            report["devices"][dev] = info
            print(f"{dev}: decode {info['decode_tok_s']} tok/s · prefill {info['prefill_tok_s']} tok/s over "
                  f"{info['prefill_prompt_tokens']} prompt tokens · placement {info['placement']}", flush=True)
    g, cpu = report["devices"].get("gpu"), report["devices"].get("cpu")
    if g and cpu:
        report["b70_over_cpu"] = {k: round(g[k]["median"] / cpu[k]["median"], 2)
                                  for k in ("decode_tok_s", "prefill_tok_s") if g[k] and cpu[k]}
        print("B70 / CPU:", report["b70_over_cpu"])
    if args.out:
        Path(args.out).mkdir(parents=True, exist_ok=True)
        (Path(args.out) / "results.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("wrote", Path(args.out) / "results.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
