#!/bin/bash
# Reference solution of euv.component.function.COMP-0430: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Measures the absolute distance to the wafer top surface so that the faster control sensors can be corrected against a trustworthy reference."
}
EUVDS_ANSWER
