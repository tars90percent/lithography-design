#!/bin/bash
# Reference solution of euv.failure.cause.FM-0703: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "The operational qualification tests are run at one convenient setting."
}
EUVDS_ANSWER
