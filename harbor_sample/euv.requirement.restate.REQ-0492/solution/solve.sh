#!/bin/bash
# Reference solution of euv.requirement.restate.REQ-0492: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "The electrical integration of a piezo actuator must be designed for an operating voltage of 100 to 200 volt or more, with the insulation, the wiring and the feedthrough rated for it.  piezo actuator drive circuit"
}
EUVDS_ANSWER
