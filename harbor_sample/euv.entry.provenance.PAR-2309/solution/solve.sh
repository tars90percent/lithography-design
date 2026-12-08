#!/bin/bash
# Reference solution of euv.entry.provenance.PAR-2309: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "confidence": "B",
  "source_type": "C"
}
EUVDS_ANSWER
