#!/bin/bash
# Reference solution of euv.optics.value.mirror_count: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 12.0
}
EUVDS_ANSWER
