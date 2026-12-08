#!/bin/bash
# Reference solution of euv.entry.quote_statement.REQ-0066: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "C"
}
EUVDS_ANSWER
