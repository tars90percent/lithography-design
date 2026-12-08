#!/bin/bash
# Reference solution of euv.parameter.source.PAR-1977: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Applied Sciences (MDPI)"
}
EUVDS_ANSWER
