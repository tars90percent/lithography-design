#!/bin/bash
# Reference solution of euv.parameter.conditions.PAR-0293: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "decomposition of a measured overlay offset"
}
EUVDS_ANSWER
