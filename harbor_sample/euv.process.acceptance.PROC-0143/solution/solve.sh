#!/bin/bash
# Reference solution of euv.process.acceptance.PROC-0143: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "The residual figure change of the mirror over the operating temperature range stays inside the wavefront budget."
}
EUVDS_ANSWER
