#!/bin/bash
# Reference solution of euv.rule.check.RULE-0407: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Check that the natural frequency computed from the peak time agrees with the natural frequency read from the pole positions."
}
EUVDS_ANSWER
