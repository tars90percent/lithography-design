#!/bin/bash
# Reference solution of euv.component.choice.COMP-0705: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "C"
}
EUVDS_ANSWER
