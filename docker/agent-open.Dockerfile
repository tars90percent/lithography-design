# Open-book agent image: the project (model, budgets, training environment, knowledge base) at
# /opt/euvds, without the task machinery, so that the agent can use the code but cannot read
# or regenerate the answers.
#
#   docker build -f docker/agent-open.Dockerfile -t ghcr.io/tars90percent/euvds-agent-open:latest .
#
# The build context is the project root.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLBACKEND=Agg \
    EUVDS_PROJECT=/opt/euvds \
    PYTHONPATH=/opt/euvds

RUN pip install --no-cache-dir numpy==2.4.6 PyYAML==6.0.4 matplotlib==3.10.9 Pillow==12.2.0

WORKDIR /opt/euvds
COPY . /opt/euvds
RUN rm -rf /opt/euvds/euvds/tasks /opt/euvds/harbor_sample /opt/euvds/rebuild \
    && find /opt/euvds -name '__pycache__' -type d -prune -exec rm -rf {} + \
    && python3 -c "import euvds.budgets.error_budget, euvds.gym.plant, euvds.knowledge.render_knowledge"

WORKDIR /workspace
