#!/bin/bash
# Grader entry point. Runs in the agent container (shared verifier), so it can
# see /app, /tmp, /var/tmp and /home/agent exactly as the model left them.
set -u

mkdir -p /logs/verifier /logs/artifacts

python3 "$(dirname "$0")/grade.py"
rc=$?

# Safety net: never leave the harness without a reward.
if [ ! -f /logs/verifier/reward.txt ]; then
  echo 0 > /logs/verifier/reward.txt
fi

# Surface the detailed result alongside the run artifacts.
if [ -f /logs/verifier/result.json ]; then
  cp /logs/verifier/result.json /logs/artifacts/result.json
fi

exit 0
