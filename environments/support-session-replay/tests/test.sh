#!/bin/bash
mkdir -p /logs/verifier
cd /app
node /tests/grade.mjs
[ -s /logs/verifier/reward.txt ] || echo 0 > /logs/verifier/reward.txt
