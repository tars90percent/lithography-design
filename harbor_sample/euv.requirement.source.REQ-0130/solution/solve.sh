#!/bin/bash
# Reference solution of euv.requirement.source.REQ-0130: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Industrial Lasers"
}
EUVDS_ANSWER
