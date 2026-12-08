#!/bin/bash
# Reference solution of euv.parameter.restate.PAR-1366: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Multi-beam writing becomes faster than variable shaped beam writing above about 200 gigashots per pass.  shot count above which multi-beam writing is faster"
}
EUVDS_ANSWER
