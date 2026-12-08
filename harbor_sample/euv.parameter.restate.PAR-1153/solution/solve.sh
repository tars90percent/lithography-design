#!/bin/bash
# Reference solution of euv.parameter.restate.PAR-1153: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "The EDA suite of SEMI standards, also known as Interface A, comprises E120, E125, E128, E132, E134, E138 and E164.  also known as Interface A"
}
EUVDS_ANSWER
