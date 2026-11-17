# Pinned base image (digest pin; image is already present on the build host).
FROM python:3.12-slim-bookworm@sha256:935c3c5b12357a7e10caa9c1e6ca5692344d97cf229832ef584be2cec9fc03df

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# tmux is required by the terminus harness and the network is off at run time,
# so it is installed from vendored .deb packages at build time. No apt, no pip:
# the whole tool is standard-library only.
COPY vendor/*.deb /tmp/debs/
RUN dpkg -i /tmp/debs/*.deb && rm -rf /tmp/debs && tmux -V

WORKDIR /app
COPY repo/ /app/

CMD ["bash"]
