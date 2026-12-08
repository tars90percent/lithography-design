#!/bin/bash
# Reference solution of euv.failure.cause.FM-0604: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Very short detection times < 15 μs guarantee a smooth changeover."
}
EUVDS_ANSWER
