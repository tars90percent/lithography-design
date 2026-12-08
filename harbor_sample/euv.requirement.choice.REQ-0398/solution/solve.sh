#!/bin/bash
# Reference solution of euv.requirement.choice.REQ-0398: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "C"
}
EUVDS_ANSWER
