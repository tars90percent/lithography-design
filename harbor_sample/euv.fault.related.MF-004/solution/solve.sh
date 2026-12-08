#!/bin/bash
# Reference solution of euv.fault.related.MF-004: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "ids": [
    "SIM-006",
    "RULE-001",
    "RULE-002"
  ]
}
EUVDS_ANSWER
