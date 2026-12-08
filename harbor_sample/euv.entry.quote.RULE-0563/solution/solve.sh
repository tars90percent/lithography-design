#!/bin/bash
# Reference solution of euv.entry.quote.RULE-0563: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "To determine the composition of the outgassed molecules, we use a liquid nitrogen-cooled trap and subsequent GCMS analysis."
}
EUVDS_ANSWER
