#!/bin/bash
# Reference solution of euv.entry.lifecycle.PAR-1961: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "stages": [
    "design"
  ]
}
EUVDS_ANSWER
