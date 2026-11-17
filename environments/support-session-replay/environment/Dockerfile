FROM node:20-bookworm-slim@sha256:2cf067cfed83d5ea958367df9f966191a942351a2df77d6f0193e162b5febfc0

COPY vendor/*.deb /tmp/debs/
RUN dpkg -i /tmp/debs/*.deb && rm -rf /tmp/debs && tmux -V

COPY app/ /app/
WORKDIR /app
ENV DATA_DIR=/app/data
RUN node --test test/ && rm -f data/metrics.json data/sessions.json && rm -rf data/transcripts
