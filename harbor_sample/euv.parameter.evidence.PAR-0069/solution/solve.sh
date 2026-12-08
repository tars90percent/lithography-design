#!/bin/bash
# Reference solution of euv.parameter.evidence.PAR-0069: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "B"
}
EUVDS_ANSWER
