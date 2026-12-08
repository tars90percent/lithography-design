#!/bin/bash
# Reference solution of euv.component.materials.COMP-0017: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "items": [
    "capping layer material selected for its phase behaviour",
    "absorber and spacer materials of the multilayer"
  ]
}
EUVDS_ANSWER
