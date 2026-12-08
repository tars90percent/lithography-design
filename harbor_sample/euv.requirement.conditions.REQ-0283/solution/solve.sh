#!/bin/bash
# Reference solution of euv.requirement.conditions.REQ-0283: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "total allowable overlay budget at the 140 nm node"
}
EUVDS_ANSWER
