#!/bin/bash
# collect.sh <env> <job-dir-name> <dest-kind>
# Copies the verifier output and agent logs of one Harbor job into results/<env>/<dest-kind>/<job>/.
# Files are copied as-is; nothing is edited.
set -euo pipefail
cd "$(dirname "$0")/.."
env=$1; job=$2; kind=$3
src=$(ls -d jobs/$env/$job/${env}__*/ | head -1)
dst=results/$env/$kind/$job
rm -rf "$dst"; mkdir -p "$dst"
cp "$src"/verifier/reward.txt "$src"/verifier/result.json "$src"/verifier/test-stdout.txt "$dst"/
for f in agent/trajectory.json agent/terminus_2.pane agent/oracle.txt trial.log; do
  [ -f "$src/$f" ] && cp "$src/$f" "$dst/"
done
[ -f jobs/$env/$job/result.json ] && cp jobs/$env/$job/result.json "$dst/harbor_job_result.json"
echo "$dst: reward=$(cat $dst/reward.txt)"
