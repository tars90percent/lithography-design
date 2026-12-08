#!/bin/bash
# Reference solution of euv.entry.note.EQ-0284: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Written here to express the two contributions to the fail over time that the source describes; the source does not give this expression."
}
EUVDS_ANSWER
