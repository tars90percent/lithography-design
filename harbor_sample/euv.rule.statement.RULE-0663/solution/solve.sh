#!/bin/bash
# Reference solution of euv.rule.statement.RULE-0663: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "ISO 14644-3 describes how to measure airflow, filter leakage, room pressure and recovery so that two testers who work on the same room produce results that can be compared."
}
EUVDS_ANSWER
