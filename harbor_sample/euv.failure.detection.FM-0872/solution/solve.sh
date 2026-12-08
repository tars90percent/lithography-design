#!/bin/bash
# Reference solution of euv.failure.detection.FM-0872: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "The defect density is measured per mask type on dedicated test wafers."
}
EUVDS_ANSWER
