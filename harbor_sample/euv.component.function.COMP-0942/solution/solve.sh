#!/bin/bash
# Reference solution of euv.component.function.COMP-0942: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Distributes the light of the source over the reticle and images the reticle onto the wafer."
}
EUVDS_ANSWER
