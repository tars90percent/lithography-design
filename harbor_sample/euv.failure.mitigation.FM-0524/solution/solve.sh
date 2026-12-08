#!/bin/bash
# Reference solution of euv.failure.mitigation.FM-0524: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Replace the manual cleaning by the motorised cleaning substrate."
}
EUVDS_ANSWER
