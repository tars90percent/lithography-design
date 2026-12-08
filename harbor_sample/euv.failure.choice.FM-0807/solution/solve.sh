#!/bin/bash
# Reference solution of euv.failure.choice.FM-0807: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "B"
}
EUVDS_ANSWER
