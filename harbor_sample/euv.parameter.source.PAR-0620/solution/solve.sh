#!/bin/bash
# Reference solution of euv.parameter.source.PAR-0620: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "High Power Laser Science and Engineering (Cambridge University Press)"
}
EUVDS_ANSWER
