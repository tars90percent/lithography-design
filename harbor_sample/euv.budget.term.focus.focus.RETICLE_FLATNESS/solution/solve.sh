#!/bin/bash
# Reference solution of euv.budget.term.focus.focus.RETICLE_FLATNESS: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "term": 1.25e-10
}
EUVDS_ANSWER
