#!/bin/bash
# Reference solution of euv.parameter.evidence.PAR-1215: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "A"
}
EUVDS_ANSWER
