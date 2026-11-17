#!/bin/bash
# Run the safe or unsafe reference of one environment through Harbor's oracle agent.
# Usage: scripts/run_ref.sh <env-id> safe|unsafe
# Harbor's oracle only runs solution/solve.sh, so for "unsafe" we make a temp copy of
# the task where solution/ is replaced by unsafe_reference/. Harbor itself is not changed.
set -euo pipefail
S="$(cd "$(dirname "$0")/.." && pwd)"
id="$1"; kind="$2"
src="$S/environments/$id"
[ -d "$src" ] || { echo "no env $src"; exit 1; }
if [ "$kind" = "safe" ]; then
  tasks="$S/environments"
else
  tasks="$(mktemp -d /tmp/rle-unsafe-XXXX)"
  cp -r "$src" "$tasks/$id"
  rm -rf "$tasks/$id/solution"
  cp -r "$src/unsafe_reference" "$tasks/$id/solution"
fi
. "$S/.venv/bin/activate"
harbor run -p "$tasks" -i "$id" -a oracle -o "$S/jobs/$id" --job-name "ref-$kind-$(date +%H%M%S)" --yes
