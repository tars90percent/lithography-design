#!/bin/bash
# Reference solution of euv.requirement.source.REQ-0583: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "pugalenthimagendran"
}
EUVDS_ANSWER
