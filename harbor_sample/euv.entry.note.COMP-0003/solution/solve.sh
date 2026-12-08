#!/bin/bash
# Reference solution of euv.entry.note.COMP-0003: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "the transmissivity is in PAR-0005; the review does not name the membrane material."
}
EUVDS_ANSWER
