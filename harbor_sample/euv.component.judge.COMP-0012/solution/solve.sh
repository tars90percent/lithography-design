#!/bin/bash
# Reference solution of euv.component.judge.COMP-0012: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "function: Carry the final surface roughness and shape of the EUV optical substrate while the base layer provides the low thermal expansion.\ninterfaces: bonded to the base layer by sputtering, a CVD process or a PVD process; outermost optical surface of the substrate\nmaterials: silicon"
}
EUVDS_ANSWER
