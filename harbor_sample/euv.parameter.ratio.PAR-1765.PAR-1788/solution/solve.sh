#!/bin/bash
# Reference solution of euv.parameter.ratio.PAR-1765.PAR-1788: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "factor": 1994.0
}
EUVDS_ANSWER
