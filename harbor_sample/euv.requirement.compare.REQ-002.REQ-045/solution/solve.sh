#!/bin/bash
# Reference solution of euv.requirement.compare.REQ-002.REQ-045: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "A"
}
EUVDS_ANSWER
