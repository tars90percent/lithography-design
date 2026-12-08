#!/bin/bash
# Reference solution of euv.process.acceptance.PROC-0622: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "The acceptance tests pass against the purchase specification, the safety is signed off, the tool is linked to the automation and the matching to the reference tools is documented."
}
EUVDS_ANSWER
