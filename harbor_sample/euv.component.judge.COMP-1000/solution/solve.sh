#!/bin/bash
# Reference solution of euv.component.judge.COMP-1000: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "function: Delivers the mitigation gas into the interior of the source vessel\ninterfaces: vessel wall; gas source; vessel interior\nmaterials: not stated"
}
EUVDS_ANSWER
