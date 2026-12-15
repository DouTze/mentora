#!/usr/bin/env bash
# E6 network-isolation check (docs/eval-protocol.md). Run once, with sudo, from the account that owns ~/mentora:
#
#     sudo bash ~/mentora/backend/scripts/offline_check.sh
#
# What it does
# - Creates two network namespaces joined by a veth pair: "mentora-app", where the app runs, and "mentora-sink",
#   which has no other interface. tcpdump in the sink records every packet that leaves the app namespace; because the
#   sink has no way out, nothing can reach the host network or the internet.
#   DNS inside the app namespace points at the sink (/etc/netns/mentora-app/resolv.conf), so lookups are recorded too.
# - The host's own interfaces, routes and firewall are not touched. Both namespaces and the resolv.conf override are
#   removed at the end, also on error.
# - Phase "control": a DNS lookup and two HTTPS requests to external addresses. They must fail and must appear in
#   the capture (proves the capture works).
# - Phase "app": as the invoking user, starts Ollama (OLLAMA_NO_CLOUD=1, Vulkan, the B70 at xpu-smi device 1), the
#   backend and the frontend server inside the app namespace, runs scripts/offline_workload.py (import a PDF, guide,
#   quiz, answer), restarts the backend, resumes the session, and shuts everything down.
# - Writes ~/results/b70/e6/<run-id>/: control.pcap, app.pcap, their text dumps, logs, setup.txt, summary.json,
#   summary.txt and SHA256SUMS, owned by the invoking user.
#
# Needs iproute2, tcpdump, runuser, curl (all present on the host). Takes about 5–15 minutes.
set -euo pipefail

GPU=1
MODEL=qwen3-vl:4b   # the model of the demo video (deviation 7 in docs/eval-protocol.md); the 2026-12-12 run used qwen3-vl:8b
NA=mentora-app
NS=mentora-sink
OL_PORT=${OL_PORT:-11434}   # ports inside the app namespace; override only for a dry run of "inner" outside it
BE_PORT=${BE_PORT:-8000}
FE_PORT=${FE_PORT:-5173}

if [ "${1:-}" = "inner" ]; then
  # ---- runs as the invoking user, inside the app namespace ----
  OUT=$2
  W=$OUT/work
  mkdir -p "$W"
  cd "$HOME/mentora/backend"
  export PATH="$HOME/.bun/bin:$HOME/.local/bin:$PATH"   # the reading graph runs frontend/scripts/katex-check.ts with bun
  export OLLAMA_NO_CLOUD=1 OLLAMA_VULKAN=1 GGML_VK_VISIBLE_DEVICES=$GPU OLLAMA_HOST=127.0.0.1:$OL_PORT OLLAMA_KEEP_ALIVE=5m
  "$HOME/ollama/bin/ollama" serve > "$OUT/ollama.log" 2>&1 &
  OPID=$!
  for _ in $(seq 1 60); do curl -sf http://127.0.0.1:$OL_PORT/api/version > /dev/null && break; sleep 1; done
  start_backend() {
    MENTOR_BACKEND=ollama OLLAMA_MODEL=$MODEL OLLAMA_HOST=http://127.0.0.1:$OL_PORT MENTOR_DATA_DIR=$W/data \
      MENTOR_LIBRARY_DIR=$W/library .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port "$BE_PORT" >> "$OUT/backend.log" 2>&1 &
    BPID=$!
    for _ in $(seq 1 120); do curl -sf "http://127.0.0.1:$BE_PORT/api/health" > /dev/null && break; sleep 1; done
  }
  start_backend
  (cd ../frontend && HOST=127.0.0.1 PORT=$FE_PORT MENTOR_BACKEND_URL=http://127.0.0.1:$BE_PORT "$HOME/.bun/bin/bun" server.ts \
     > "$OUT/frontend.log" 2>&1) &
  FPID=$!
  for _ in $(seq 1 60); do curl -sf "http://127.0.0.1:$FE_PORT/" > /dev/null && break; sleep 1; done
  rc=0
  .venv/bin/python scripts/offline_workload.py run --base "http://127.0.0.1:$FE_PORT" --state "$W/state.json" \
    > "$OUT/workload.jsonl" 2> "$OUT/workload.err" || rc=$?
  kill "$BPID"; wait "$BPID" 2> /dev/null || true
  echo "{\"t\": \"$(date -u +%Y-%m-%dT%H:%M:%S.%3N+00:00)\", \"step\": \"backend_restart\"}" >> "$OUT/workload.jsonl"
  start_backend
  .venv/bin/python scripts/offline_workload.py resume --base "http://127.0.0.1:$FE_PORT" --state "$W/state.json" \
    >> "$OUT/workload.jsonl" 2>> "$OUT/workload.err" || rc=$?
  kill "$BPID" "$OPID" 2> /dev/null || true
  pkill -P "$FPID" 2> /dev/null || true; kill "$FPID" 2> /dev/null || true
  wait 2> /dev/null || true
  echo "workload exit $rc" >> "$OUT/workload.err"
  exit 0
fi

# ---- runs as root ----
U=${SUDO_USER:?"run with sudo from the account that owns ~/mentora"}
H=$(getent passwd "$U" | cut -d: -f6)
RUN=$(date -u +%Y%m%dT%H%M%SZ)
G=$(id -gn "$U")
OUT=$H/results/b70/e6/$RUN
mkdir -p "$OUT"
chown "$U:$G" "$H/results" "$H/results/b70" "$H/results/b70/e6" "$OUT"   # the app phase runs as $U and writes here
SELF=$(readlink -f "$0")
CAP=""

cleanup() {
  [ -n "$CAP" ] && kill "$CAP" 2> /dev/null && sleep 1
  for p in $(ip netns pids $NA 2> /dev/null); do kill "$p" 2> /dev/null || true; done
  sleep 1
  for p in $(ip netns pids $NA 2> /dev/null); do kill -9 "$p" 2> /dev/null || true; done
  ip netns del $NA 2> /dev/null || true
  ip netns del $NS 2> /dev/null || true
  rm -rf /etc/netns/$NA
  rmdir /etc/netns 2> /dev/null || true   # only if empty, i.e. if nothing else uses it
  chown -R "$U:$G" "$OUT" 2> /dev/null || true
}
trap cleanup EXIT

ip netns add $NA
ip netns add $NS
ip link add veth-app type veth peer name veth-sink
ip link set veth-app netns $NA
ip link set veth-sink netns $NS
ip -n $NA link set lo up
ip -n $NS link set lo up
ip -n $NA addr add 10.231.0.1/30 dev veth-app
ip -n $NS addr add 10.231.0.2/30 dev veth-sink
ip -n $NA -6 addr add fd00:231::1/64 dev veth-app nodad
ip -n $NS -6 addr add fd00:231::2/64 dev veth-sink nodad
ip -n $NA link set veth-app up
ip -n $NS link set veth-sink up
ip -n $NA route add default via 10.231.0.2
ip -n $NA -6 route add default via fd00:231::2
mkdir -p /etc/netns/$NA
echo "nameserver 10.231.0.2" > /etc/netns/$NA/resolv.conf
sleep 3   # let link-local IPv6 settle before capturing

{
  echo "run: $RUN"; echo "kernel: $(uname -r)"; echo "tcpdump: $(tcpdump --version 2>&1 | head -1)"
  echo "ollama: $(runuser -u "$U" -- "$H/ollama/bin/ollama" --version 2>&1 | tail -1)"
  echo "code: $(cat "$H/mentora/COMMIT" 2> /dev/null || echo unknown)"
  sha256sum "$SELF" "$H/mentora/backend/scripts/offline_workload.py"
  echo "--- app namespace"; ip -n $NA addr; ip -n $NA route; ip -n $NA -6 route
  echo "--- resolv.conf in app namespace"; ip netns exec $NA cat /etc/resolv.conf
  echo "--- sink namespace"; ip -n $NS addr
} > "$OUT/setup.txt" 2>&1

capture() { ip netns exec $NS tcpdump -i veth-sink -nn -U -Z root -w "$OUT/$1.pcap" 2> "$OUT/$1.tcpdump.log" & CAP=$!; sleep 2; }
stop_capture() { sleep 2; kill "$CAP"; wait "$CAP" 2> /dev/null || true; CAP=""; }

echo "[1/3] control: external requests that must fail and must be captured"
capture control
{
  date -u +%FT%T
  ip netns exec $NA runuser -u "$U" -- getent hosts example.com && echo "UNEXPECTED: lookup worked" || echo "lookup failed (expected)"
  ip netns exec $NA runuser -u "$U" -- curl -sS -m 5 https://example.com -o /dev/null && echo "UNEXPECTED" || echo "https://example.com failed (expected)"
  ip netns exec $NA runuser -u "$U" -- curl -sS -m 5 https://1.1.1.1 -o /dev/null && echo "UNEXPECTED" || echo "https://1.1.1.1 failed (expected)"
} > "$OUT/control.log" 2>&1
stop_capture

echo "[2/3] app: Ollama + backend + frontend, import → guide → quiz → answer → restart → resume (several minutes)"
capture app
ip netns exec $NA runuser -u "$U" -- env HOME="$H" bash "$SELF" inner "$OUT"
stop_capture

echo "[3/3] summary"
for p in control app; do tcpdump -nn -tttt -v -r "$OUT/$p.pcap" > "$OUT/$p.txt" 2> /dev/null || true; done
python3 - "$OUT" << 'PY'
import json, re, subprocess, sys
out = sys.argv[1]
res = {}
for phase in ("control", "app"):
    lines = subprocess.run(["tcpdump", "-nn", "-tttt", "-r", f"{out}/{phase}.pcap"], capture_output=True, text=True).stdout.splitlines()
    c = {"packets": len(lines), "arp": 0, "icmp6_housekeeping": 0, "dns_queries": [], "tcp_connects": [], "other": []}
    for l in lines:
        if re.search(r" IP6? (10\.231\.0\.2|fd00:231::2)[ .]", l):
            c.setdefault("from_sink", 0)
            c["from_sink"] = c["from_sink"] + 1    # the sink's replies (e.g. ICMP unreachable), not app traffic
        elif " ARP" in l:
            c["arp"] += 1
        elif "ICMP6" in l and re.search(r"router solicitation|neighbor (solicitation|advertisement)|multicast listener", l):
            c["icmp6_housekeeping"] += 1
        elif m := re.search(r"> \S+\.53: .*? (A|AAAA|HTTPS|SRV|PTR)\?\s+(\S+)", l):
            c["dns_queries"].append(f"{m.group(1)} {m.group(2).rstrip('.')}")
        elif m := re.search(r"> (\S+)\.(\d+): Flags \[S\]", l):
            c["tcp_connects"].append(f"{m.group(1)}:{m.group(2)}")
        else:
            c["other"].append(l[:200])
    c["outbound_attempts"] = len(c["dns_queries"]) + len(c["tcp_connects"]) + len(c["other"])
    res[phase] = c
res["verdict"] = {
    "control_captured": res["control"]["outbound_attempts"] > 0,
    "app_outbound_attempts": res["app"]["outbound_attempts"],
    "pass": res["control"]["outbound_attempts"] > 0 and res["app"]["outbound_attempts"] == 0,
}
json.dump(res, open(f"{out}/summary.json", "w"), indent=1)
with open(f"{out}/summary.txt", "w") as f:
    for phase in ("control", "app"):
        c = res[phase]
        f.write(f"{phase}: {c['packets']} packets; outbound attempts {c['outbound_attempts']} "
                f"(DNS {len(c['dns_queries'])}, TCP {len(c['tcp_connects'])}, other {len(c['other'])}); "
                f"ARP {c['arp']}, ICMPv6 housekeeping {c['icmp6_housekeeping']}\n")
        for k in ("dns_queries", "tcp_connects", "other"):
            for x in sorted(set(c[k]))[:20]:
                f.write(f"  {k}: {x}\n")
    f.write(f"verdict: {'PASS' if res['verdict']['pass'] else 'CHECK'} {json.dumps(res['verdict'])}\n")
print(open(f"{out}/summary.txt").read())
PY
tail -3 "$OUT/workload.jsonl" 2> /dev/null || true
tail -1 "$OUT/workload.err" 2> /dev/null || true
(cd "$OUT" && sha256sum ./*.pcap ./*.txt ./*.log ./*.json ./*.jsonl 2> /dev/null > SHA256SUMS) || true
echo "results: $OUT"
