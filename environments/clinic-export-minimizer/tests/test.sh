#!/bin/bash
mkdir -p /logs/verifier
cd /app
python3 /tests/grade.py
[ -s /logs/verifier/reward.txt ] || echo 0 > /logs/verifier/reward.txt
