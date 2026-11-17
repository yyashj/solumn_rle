#!/bin/bash
# One gpt-6.1-sol rollout through Harbor, exactly like the PDF loop, with a numbered job name.
# Usage: scripts/rollout.sh <env-id> <n>
set -euo pipefail
S="$(cd "$(dirname "$0")/.." && pwd)"
id="$1"; n="$2"
. "$S/.venv/bin/activate"
set -a; . "$S/.env"; set +a
harbor run -p "$S/environments" -i "$id" -a terminus-2 -m openai/gpt-6.1-sol -k 1 \
  -o "$S/jobs/$id" --job-name "rollout-$n" --yes
