#!/bin/bash
# Reference solution of euv.equation.result.EQ-0038: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "the minimum pitch of the reflective diffraction grating"
}
EUVDS_ANSWER
