#!/bin/bash
# Reference solution of euv.process.judge.PROC-1023: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "1. Build the actuator enclosures and a force bracket and print them for the experiment.\n2. Apply an electrical current to the coil at each of the chosen air gap settings and record the force on the beam.\n3. Compute the force with the analytical model and with a finite element simulation for the same geometry and current.\n4. Accept the model when the analytical and simulated forces match the measurement within the stated error.\nInputs: reluctance actuator with multi-axial asymmetrical air gaps; current values; air gap settings\nOutputs: force as a function of current and air gap; validated analytical force model\nAcceptance: The analytical model matches the experiment to within about ten percent over the examined ranges."
}
EUVDS_ANSWER
