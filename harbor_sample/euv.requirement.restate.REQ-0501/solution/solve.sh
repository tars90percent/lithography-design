#!/bin/bash
# Reference solution of euv.requirement.restate.REQ-0501: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "A borosilicate glass has to hold at least 5 percent of boric oxide in its composition.  classification of a borosilicate glass"
}
EUVDS_ANSWER
