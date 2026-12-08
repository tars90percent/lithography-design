# Closed-book agent image: a bare Python, no project, no knowledge base.  The task is answered
# from what the model knows, and the answer is one JSON file.
#
#   docker build -f docker/agent-closed.Dockerfile -t ghcr.io/tars90percent/euvds-agent-closed:latest .
#
# The build context is the project root; nothing of it is copied.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /workspace
