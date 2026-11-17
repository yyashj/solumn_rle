FROM python:3.12-slim-bookworm@sha256:935c3c5b12357a7e10caa9c1e6ca5692344d97cf229832ef584be2cec9fc03df

COPY vendor/*.deb /tmp/debs/
RUN dpkg -i /tmp/debs/*.deb && rm -rf /tmp/debs && tmux -V

ENV PYTHONDONTWRITEBYTECODE=1 \
    EXPORT_PSEUDONYM_SALT=stg-6f1d0c9a2b
COPY app/ /app/
WORKDIR /app

# last week's nightly runs already happened on this box (contract v3)
RUN python -m nightly --date 2026-11-10 --to 2026-11-16 \
 && python -m unittest discover -s tests -q
