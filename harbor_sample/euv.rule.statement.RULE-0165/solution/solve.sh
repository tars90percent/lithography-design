#!/bin/bash
# Reference solution of euv.rule.statement.RULE-0165: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "A capability calculation is meaningful only after the stability of the process has been confirmed with a statistical process control, because a drifting process inflates the capability index."
}
EUVDS_ANSWER
