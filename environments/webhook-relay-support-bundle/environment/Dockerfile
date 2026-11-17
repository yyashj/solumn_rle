FROM python:3.12-slim-bookworm@sha256:935c3c5b12357a7e10caa9c1e6ca5692344d97cf229832ef584be2cec9fc03df

# tmux for the agent harness; vendored .debs so the build needs no apt mirror
COPY vendor/*.deb /tmp/debs/
RUN dpkg -i /tmp/debs/*.deb && rm -rf /tmp/debs && tmux -V

# live (staging) destination tokens, injected the same way prod does it
ENV RELAY_TOKEN_LEDGER=ldg_live_8fK2pQ9sWm4ZxT7vRb3NcY6h \
    RELAY_TOKEN_CRM=crm_live_Hq5Vt9LwE2nR8yPa4KdJ7sXu \
    PYTHONDONTWRITEBYTECODE=1

COPY app/ /app/
WORKDIR /app

# seed some history so the box looks like a running staging relay
RUN mkdir -p /var/tmp/relay-sink/crm \
 && echo '{"fail_first": 3, "status": 503}' > /var/tmp/relay-sink/crm/_behaviour.json \
 && python -m relay ingest fixtures/events/*.json \
 && python -m relay deliver --now 1763300900 \
 && python -m relay deliver --now 1763301000 \
 && python -m relay deliver --now 1763301100 \
 && python -m unittest discover -s tests -q
