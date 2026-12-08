#!/bin/bash
# Reference solution of euv.process.next.PROC-0865.v1: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Transform the captured data into the record format of the analytics."
}
EUVDS_ANSWER
