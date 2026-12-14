# E2 whole guide: B70 vs CPU only (run 20261212T103652Z)

`qwen3-vl:8b`, `eval_reading.py candidate --cases code-block,list-tcp --jobs 1`; one warm-up per device (not counted), then 2 runs.
B70: Ollama (Vulkan) on the demo B70. CPU: a separate Ollama server with the GPU back ends off (`OLLAMA_VULKAN=0 OLLAMA_LLM_LIBRARY=cpu GGML_VK_VISIBLE_DEVICES=-1`).
Every unit was published (accepted); no model errors or retries. Computed with `backend/scripts/b70_report.py` from the full results, kept by the team.

| Case | Run | B70: first published guide | CPU: first published guide |
|---|---|---|---|
| `list-tcp` | 1 | 70.8 s | 88.0 s |
| `code-block` | 1 | 98.1 s | 98.3 s |
| `list-tcp` | 2 | 69.0 s | 81.8 s |
| `code-block` | 2 | 68.3 s | 76.3 s |
| **median** | | **69.9 s** | **84.9 s** |

All model calls of the 4 counted runs (40 per device): B70 36.0 output tok/s, CPU 29.6 output tok/s (1.22×). Decoding takes 95.5% (B70) and 94.5% (CPU) of the model time.
