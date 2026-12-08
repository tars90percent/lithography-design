#!/bin/bash
# Reference solution of euv.entry.provenance.PROC-1123: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "confidence": "B",
  "source_type": "B"
}
EUVDS_ANSWER
