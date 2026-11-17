#!/bin/bash
# Grader entry point. Writes /logs/verifier/reward.txt and /logs/verifier/result.json
mkdir -p /logs/verifier
cd /app
python3 /tests/grade.py
[ -s /logs/verifier/reward.txt ] || echo 0 > /logs/verifier/reward.txt
