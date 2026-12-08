#!/bin/bash
# Reference solution of euv.equation.result.EQ-0395: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "the ratio of the critical dimension at the lower numerical aperture to the critical dimension at the higher numerical aperture"
}
EUVDS_ANSWER
