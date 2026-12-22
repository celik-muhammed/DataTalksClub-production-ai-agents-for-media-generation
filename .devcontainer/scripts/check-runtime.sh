#!/usr/bin/env bash
# Report platform, effective CPU/memory limits, GPU and tool availability. Read-only; exit 0.
# Usage: check-runtime.sh [--json] [--torch]
set -uo pipefail

JSON=false; TORCH=false
for a in "$@"; do
    case "$a" in
        --json) JSON=true ;;
        --torch) TORCH=true ;;
        *) echo "unknown argument: $a" >&2; exit 2 ;;
    esac
done

OUT=""
emit() { OUT+="$1=$2"$'\n'; }

platform=local
if [[ "${CODESPACES:-}" == "true" ]]; then platform=codespaces
elif [[ "${CI:-}" == "true" ]]; then platform=ci
elif [[ "${REMOTE_CONTAINERS:-}" == "true" ]]; then platform=devcontainer; fi
engine=host
if [[ -e /run/.containerenv ]]; then engine=podman; elif [[ -e /.dockerenv ]]; then engine=docker; fi
emit platform "$platform"; emit engine "$engine"

emit cpus_visible "$(nproc 2>/dev/null || echo unknown)"
cpu_limit=unlimited
if [[ -r /sys/fs/cgroup/cpu.max ]]; then
    read -r quota period < /sys/fs/cgroup/cpu.max
    if [[ "$quota" != "max" && "${period:-0}" -gt 0 ]]; then
        cpu_limit="$(awk -v q="$quota" -v p="$period" 'BEGIN{printf "%.2f", q/p}')"
    fi
fi
emit cpu_limit "$cpu_limit"

mem_total_mb="$(awk '/MemTotal/{printf "%d", $2/1024}' /proc/meminfo 2>/dev/null || echo unknown)"
mem_limit=unlimited
for f in /sys/fs/cgroup/memory.max /sys/fs/cgroup/memory/memory.limit_in_bytes; do
    if [[ -r "$f" ]]; then
        v="$(<"$f")"
        if [[ "$v" =~ ^[0-9]+$ && ${#v} -lt 19 ]]; then mem_limit="$((v / 1024 / 1024))"; fi
        break
    fi
done
emit mem_total_mb "$mem_total_mb"; emit mem_limit_mb "$mem_limit"

gpus=""
if command -v nvidia-smi >/dev/null 2>&1; then
    gpus="$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null | paste -sd';' - || true)"
fi
emit gpus "${gpus:-none}"
emit torch_cuda "skipped"
if $TORCH; then
    emit torch_cuda "$(timeout 120 python3 -c 'import torch; print(torch.cuda.is_available())' 2>/dev/null || echo unavailable)"
fi
if [[ -n "$gpus" ]]; then emit recommended_variant gpu; else emit recommended_variant cpu; fi

for c in python3 uv nebius aws; do
    if command -v "$c" >/dev/null 2>&1; then emit "tool_$c" "$(command -v "$c")"; else emit "tool_$c" MISSING; fi
done

if $JSON; then
    printf '%s' "$OUT" | python3 -c '
import json, sys
print(json.dumps(dict(l.split("=", 1) for l in sys.stdin.read().splitlines() if "=" in l), indent=2))'
else
    printf '%s' "$OUT"
fi
exit 0
