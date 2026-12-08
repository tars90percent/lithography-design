#!/bin/bash
# Reference solution of euv.rule.choice.RULE-0608: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "D"
}
EUVDS_ANSWER
