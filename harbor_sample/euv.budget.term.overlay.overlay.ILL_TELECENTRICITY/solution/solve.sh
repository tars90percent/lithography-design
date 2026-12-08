#!/bin/bash
# Reference solution of euv.budget.term.overlay.overlay.ILL_TELECENTRICITY: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "term": 4.942214380224164e-15
}
EUVDS_ANSWER
