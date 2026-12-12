#!/bin/bash
# E1: guide quality and latency on the fixed fixtures, qwen3-vl:8b then 4b, one run each, sequential.
set -u
RID=$(date -u +%Y%m%dT%H%M%SZ); O=~/results/b70/e1/$RID; mkdir -p $O; cp ~/mentora/COMMIT $O/commit.txt; cp ~/scratch/e1.sh $O/
~/ollama/bin/ollama --version > $O/ollama-version.txt 2>&1
cd ~/mentora/backend
for m in qwen3-vl:8b qwen3-vl:4b; do
  t=${m#qwen3-vl:}
  echo "$(date -u +%FT%TZ) start $m" >> $O/progress.log
  .venv/bin/python scripts/eval_reading.py candidate --backend ollama --model $m --host http://127.0.0.1:11434 \
    --stages segment,guide --jobs 1 --out $O/$t > $O/$t.console.log 2>&1
  echo "$(date -u +%FT%TZ) end $m exit $?" >> $O/progress.log
done
echo "$(date -u +%FT%TZ) done" >> $O/progress.log
(cd $O && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
