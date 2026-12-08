#!/bin/bash
# Reference solution of euv.plant.separability.IL2_DZ.IF_DX.min: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "sigma": 22.424021596746297
}
EUVDS_ANSWER
