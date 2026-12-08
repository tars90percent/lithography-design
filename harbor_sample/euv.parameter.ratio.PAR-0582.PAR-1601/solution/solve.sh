#!/bin/bash
# Reference solution of euv.parameter.ratio.PAR-0582.PAR-1601: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "factor": 4.0
}
EUVDS_ANSWER
