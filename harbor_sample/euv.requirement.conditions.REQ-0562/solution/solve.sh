#!/bin/bash
# Reference solution of euv.requirement.conditions.REQ-0562: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "resolution limit expected beyond 2030"
}
EUVDS_ANSWER
