#!/bin/bash
# E2 second half: whole-guide time, B70 vs CPU only. warm-up (discarded) + 2 runs per device.
set -u
RID=$(date -u +%Y%m%dT%H%M%SZ); O=~/results/b70/e2-guide/$RID; mkdir -p $O; cp ~/mentora/COMMIT $O/commit.txt
cd ~/mentora/backend
run() { # dev host
  for r in warmup run1 run2; do
    echo "$(date -u +%FT%TZ) start $1 $r" >> $O/progress.log
    .venv/bin/python scripts/eval_reading.py candidate --backend ollama --model qwen3-vl:8b --host $2 \
      --cases code-block,list-tcp --jobs 1 --out $O/$1-$r > $O/$1-$r.console.log 2>&1
    echo "$(date -u +%FT%TZ) end $1 $r exit $?" >> $O/progress.log
  done
}
run gpu http://127.0.0.1:11434
echo "CPU server: OLLAMA_VULKAN=0 OLLAMA_LLM_LIBRARY=cpu GGML_VK_VISIBLE_DEVICES=-1 OLLAMA_NO_CLOUD=1" > $O/cpu-server.txt
OLLAMA_VULKAN=0 OLLAMA_LLM_LIBRARY=cpu GGML_VK_VISIBLE_DEVICES=-1 OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:11600 OLLAMA_KEEP_ALIVE=30m \
  setsid ~/ollama/bin/ollama serve > $O/ollama-cpu.log 2>&1 < /dev/null & CP=$!
for i in $(seq 1 30); do curl -sf http://127.0.0.1:11600/api/version >/dev/null && break; sleep 1; done
run cpu http://127.0.0.1:11600
kill $CP; sleep 3
grep -c "library=Vulkan" $O/ollama-cpu.log > $O/cpu-server-vulkan-lines.txt
cp ~/mentora/backend/scripts/e2_guide.sh $O/ 2>/dev/null; cp ~/scratch/e2_guide.sh $O/
(cd $O && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
echo "$(date -u +%FT%TZ) done" >> $O/progress.log
