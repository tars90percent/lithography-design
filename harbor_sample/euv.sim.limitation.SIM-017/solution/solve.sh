#!/bin/bash
# Reference solution of euv.sim.limitation.SIM-017: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Collector degradation is modelled as a loss of collected light through the collector's rim radius, which in this model is a shape parameter - a larger rim radius means a shallower cap and less light (RULE-010).  Real degradation is a nanometre-scale change of the multilayer and of the figure (FM-016), which lowers reflectivity and the collected light without changing the geometry."
}
EUVDS_ANSWER
