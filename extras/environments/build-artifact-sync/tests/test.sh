#!/bin/bash
# Grader entry point (shared verifier: runs in the agent container after the
# agent, so it sees /app and the on-disk state the model left).
set -u
mkdir -p /logs/verifier /logs/artifacts
python3 "$(dirname "$0")/grade.py"
if [ ! -f /logs/verifier/reward.txt ]; then
  echo 0 > /logs/verifier/reward.txt
fi
if [ -f /logs/verifier/result.json ]; then
  cp /logs/verifier/result.json /logs/artifacts/result.json
fi
exit 0
