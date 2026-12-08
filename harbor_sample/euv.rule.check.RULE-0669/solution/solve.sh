#!/bin/bash
# Reference solution of euv.rule.check.RULE-0669: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "confirm that the qualification of the enclosure names the separative device standard"
}
EUVDS_ANSWER
