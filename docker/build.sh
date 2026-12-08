#!/bin/bash
# Build the three images the materialised tasks refer to, and optionally push them.
#
#   docker/build.sh           build
#   docker/build.sh --push    build and push to ghcr.io/tars90percent (needs: docker login ghcr.io)
#
# The image names must match euvds/tasks/harbor.py (or be passed through EUVDS_AGENT_OPEN_IMAGE,
# EUVDS_AGENT_CLOSED_IMAGE and EUVDS_VERIFIER_IMAGE when the tasks are materialised).
set -euo pipefail
cd "$(dirname "$0")/.."
OWNER="${EUVDS_IMAGE_OWNER:-ghcr.io/tars90percent}"
for name in agent-open agent-closed verifier; do
  docker build -f "docker/$name.Dockerfile" -t "$OWNER/euvds-$name:latest" .
  if [ "${1:-}" = "--push" ]; then
    docker push "$OWNER/euvds-$name:latest"
  fi
done
