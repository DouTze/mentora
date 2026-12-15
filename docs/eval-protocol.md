# B70 evaluation protocol (final round)

This protocol is written and committed **before** the measured runs. Every run it defines is reported, including
failures and runs that look bad. Any change after the first measured run is listed under *Deviations* with its reason.

- Protocol version: `final-b70-v1`, frozen at git tag `final-b70-protocol`.
- Results: `results/b70/<experiment>/<run-id>/` (raw JSON/CSV, logs, `SHA256SUMS`). Every number in the README,
  slides and video links to one of these files.

## Setup

| Item | Value (recorded by each run) |
|---|---|
| Host | Organizer-provided server: 2× Xeon 6787P, 251 GB RAM, 2× Intel Arc Pro B70 32 GB, Ubuntu 26.04 |
| Runtime | Ollama 0.40.21 with the Vulkan backend, pinned to one B70 (xpu-smi device 1) |
| Models | `qwen3-vl:8b` (main: text and vision), `qwen3-vl:4b` (smaller comparison in E1 and E5) |
| Generation | temperature 0.2 (0 for decode speed), app defaults for token limits; Qwen3 thinking off |
| Privacy | Ollama `OLLAMA_NO_CLOUD=1`; LangSmith tracing off |

Each run records the git commit, Ollama model digests, prompt-bundle hash,
fixture-manifest hash and start time. Runs are sequential unless stated.

## E1 — Guide quality and latency on fixed fixtures

- **Input:** the 14 content cases of `backend/evals/reading/manifest.json`. The 3 import-failure cases are reported
  separately as a pass/fail check.
- **Configurations:** `qwen3-vl:8b` and `qwen3-vl:4b`.
- **Command:** `scripts/eval_reading.py candidate --stages segment,guide --jobs 1`, one run per configuration.
- **Metrics** (computed by `scripts/b70_report.py` from `results.json`):
  - units published / held / failed, with failure codes;
  - **time to first published guide** per case: segmentation time plus the guide times of units up to and including
    the first unit whose status is `accepted`. Cases with no published unit are counted, not timed;
  - guide time of published units: median and range;
  - model calls and tokens per published guide;
  - required-item retention in published guides (`kept / total_keep` of the manifest), forbidden and narration hits.

## E2 — Same model, same server: CPU vs B70

- Ollama `qwen3-vl:8b` on the server's CPUs only (`num_gpu: 0`, no layers on a GPU) vs on the B70.
- Decode speed: one warm-up, then 3 greedy runs of a fixed 256-token prompt. Reported: median tok/s and time to first
  token (Ollama's eval and prompt-eval durations), load time.
- `eval_reading.py candidate --cases code-block,list-tcp`: one warm-up run (discarded), then 2 runs per device.
  Reported: wall time per case and per published guide.

## E3 — Does review make guides better?

- **Pairs:** for each sampled unit, the first draft (`state["draft"]`, exported before review) and the published or
  held final guide. At least 12 distinct units across fixture types; units whose draft is unchanged are included.
- **Scoring:** two team members score each pair blind (X/Y order randomized per rater, keys hidden until both score
  sheets are frozen) with `backend/evals/reading/RUBRIC.md`: faithfulness, completeness, clarity (1–5) and major
  errors (wrong formula, fabricated claim, missing key condition).
- **Reported:** individual scores, raw agreement, Cohen's κ for "has a major error", disagreements before
  reconciliation, and every pair.
- **Rule:** with fewer than 12 complete, independently double-scored pairs, **no aggregate effectiveness claim** is
  made; only individual examples and operational counts.
- **Pre-registered wording** if the result is neutral: "Review caught X major errors and introduced Y across N paired
  guides. We observed no net quality improvement. H of T attempted guides were withheld." If reviewed guides are worse:
  "Reviewed guides contained more major errors than initial drafts.", with the example shown.

## E4 — Does the tutor react to the reasoning, not only the answer?

- `scripts/assess_probe.py --runs 3` on `backend/evals/assessment/items.json` (3 team-authored questions × 5 answer
  kinds: sound, right conclusion with wrong reason, incomplete, wrong, unclear), through the app's assessment code.
- Configuration: `qwen3-vl:8b`.
- **Primary endpoint:** number of the 45 trials in which the tutor's action is one the rules allow
  for that kind of answer (`expected_actions` in the items file). A sound answer must advance; every other kind must
  not advance.
- Also reported: assessment and action counts per kind, invalid outputs, time per judgement.
- Known limitation: feedback text is written in Traditional Chinese whatever the source language; routing is not
  affected. If the language fix lands before the run, the run records it.

## E5 — What a reader waits for in guided-reading mode

- Browser script on the app as a reader uses it: a fresh session, *Guide me* on the same page, reading at the
  configured reading speed, then *Quiz*. Three fresh runs each with `qwen3-vl:8b` and `qwen3-vl:4b`.
- Reported per run: click → first guide card visible; whether the next topic was ready when the reader reached it, and
  the wait if not; quiz request → first question visible. Median and range over the 3 runs.

## E6 — Energy per action and network isolation

- **Energy:** `xpu-smi` power of the B70 sampled during E5 runs, aligned with the browser timestamps, integrated
  over each action (trapezoid rule). Reported in Wh per action for the card that runs the model, with its idle power
  over the same window.
  The figure is **GPU board power only**; CPU, memory and power-supply losses are not included.
- **Network isolation:** one run inside a Linux network namespace whose only exit is a veth pair into a second, empty namespace, where `tcpdump` records every packet. The
  app's processes (Ollama, backend, frontend server) run inside; the workload is start-up, health check, import, guide, quiz,
  assessment, resume and shut-down of a team-authored document.
  - Reported: packets and DNS queries that left the app namespace (expected 0), the capture files, the namespace setup
    script, and one control request to an external address that must fail and must appear in the capture.
  - The browser is the reader's own and is checked separately: the Playwright network log of an E5 run must show only
    requests to the app's own origin.

## Not measured, not claimed

Multi-reader concurrency, use of the second card, the OpenVINO adapter (text only, not used in the demo), long-run stability, larger models, learning outcomes, and any
cost comparison with cloud services.

## Deviations

1. **E2, CPU condition (2026-12-12).** In run `e2/20261212T102029Z` the CPU condition used `num_gpu: 0` on the
   B70's Ollama server; Ollama reported 4.8 GB as `size_vram`. Run `e2/20261212T102446Z` showed this is the AMX
   (Intel Advanced Matrix Extensions) weight buffer on the CPU, not GPU memory. To rule out any GPU use, the CPU
   condition runs on a second Ollama server started with its GPU backends off (`OLLAMA_VULKAN=0`,
   `OLLAMA_LLM_LIBRARY=cpu`, `GGML_VK_VISIBLE_DEVICES=-1`), whose log lists only `library=cpu`. The first attempt at
   such a server (`e2/20261212T102244Z`) set only the port, enabled Vulkan by default and loaded the model on the other
   B70; its "cpu" figures are GPU figures and are not used.
2. **E2, prompt processing added (2026-12-12).** Each of the app's model calls carries a prompt as well as an output (in the
   E2 guide runs, about 800 prompt tokens on average and at most 1,376), so decode speed alone does not describe them. E2 also measures prompt processing on a prompt built from the reading fixtures
   (8,000 characters, 3,856 tokens; 3 runs per device). Every prompt starts with a tag unique to the invocation and request:
   in `e2/20261212T102446Z` the tags repeated those of the previous invocation and the B70 server answered from its
   cache (80,000 prompt tokens/s), so that run's GPU prompt figures are not used.
3. **E6, script fix (2026-12-12).** The first run (`e6/20261212T103028Z`) stopped at the start of the app phase: the
   script created the results folder as root, so the app, which runs as the user, could not write to it. Its control
   phase completed and is valid. Before the second run (`e6/20261212T103226Z`) the script was changed to give the
   folder to the user, to count the sink's own replies (ICMP unreachable) apart from outbound attempts, and to remove
   `/etc/netns` when it is empty afterwards. The pass rule is unchanged.
4. **E1, `pdf-symbols` fixture (2026-12-12).** The fixture `evals/reading/pdf/symbols.pdf` was meant to lose the
   glyphs `← − η ∇` only in its text layer. PyMuPDF's built-in Symbol font cannot encode them, so the file stores a
   bullet and a control character instead, and the page renders as `w • w • ••L`. The formula is absent from both the
   text layer and the rendered page, so no model can keep the fixture's formula item. E1 reports retention with and
   without this case; the case's guide statuses are reported as they are. The fixture was corrected in `269723c`: the
   page now draws `w ← w − η∇L`, and the text layer maps these glyphs to private-use code points, so they are still
   lost there. Runs before that commit used the defective file.
5. **Results in the repository (2026-12-14).** `results/b70/` keeps one summary per run (the report, summary or
   console output that holds its numbers) instead of the raw JSON/CSV, logs and `SHA256SUMS`. The raw files hold the
   fixtures' text, prompts, model outputs and packet captures; the team keeps them, including the runs excluded in
   deviations 1–3. The E2 whole-guide summary is computed from them with `backend/scripts/b70_report.py`.
6. **Demo model and an added E4 run (2026-12-14).** The demo video now uses `qwen3-vl:4b` instead of `qwen3-vl:8b`,
   because the reading pipeline was tuned on the 4B model. The setup's main model is unchanged for E1, E2 and E6,
   whose runs stay as they are. E4 was run once more with `qwen3-vl:4b` (`e4/20261214T125707Z`, same code `6ca62d3`,
   same items and rules) so that the reported judging matches the model on screen; the `qwen3-vl:8b` run
   (`e4/20261214T093855Z`) is reported next to it, not replaced.
7. **Reruns with the demo model and code (2026-12-15).** E6 (`e6/20261215T042339Z`) and E1 (`e1/20261215T042609Z`)
   were run again with `qwen3-vl:4b` on `6ca62d3`, the code used to record the demo video, which includes the
   corrected `pdf-symbols` fixture. E1 ran only the 4B configuration. The only script change is the model in
   `offline_check.sh`. Between the first E1 run and `6ca62d3` the reading pipeline changed (one handout per topic,
   review changes, formula display checks), so the two E1 runs measure different code; both are reported, and the
   2026-12-12 runs are kept. In both E6 runs the raw `backend.log` does not match `SHA256SUMS`: the backend writes its
   shutdown lines a few milliseconds after the checksums are taken. The capture and summary files match.
