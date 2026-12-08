#!/bin/bash
# Reference solution of euv.fault.related.MF-012: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "ids": [
    "RULE-005",
    "RULE-008",
    "SIM-001",
    "SIM-011"
  ]
}
EUVDS_ANSWER
