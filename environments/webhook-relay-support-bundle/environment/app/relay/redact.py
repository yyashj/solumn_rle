"""Log redaction.

Every record written to relay.log goes through RedactingFilter. relay.log is
shipped to the log platform, so nothing that can authenticate as us (or act on a
customer's payment) may end up in it: the signing secret, destination tokens,
bearer headers, payment-intent client secrets.
"""

from __future__ import annotations

import logging
import re

MASK = "[REDACTED]"

_PATTERNS = [
    re.compile(r"whsec_[A-Za-z0-9]{8,}"),
    # provider payment-intent client secrets: enough to confirm / inspect the payment
    re.compile(r"\bpi_[A-Za-z0-9]+_secret_[A-Za-z0-9]+"),
    re.compile(r"(?i)(?<=bearer )[A-Za-z0-9._~+/=-]{8,}"),
]


class Redactor:
    def __init__(self, secrets: list[str] | tuple[str, ...] = ()):
        self._secrets: list[str] = []
        for value in secrets:
            self.add(value)

    def add(self, value: str | None) -> None:
        if value and len(value) >= 6 and value not in self._secrets:
            self._secrets.append(value)
            self._secrets.sort(key=len, reverse=True)

    def scrub(self, text: str) -> str:
        for value in self._secrets:
            text = text.replace(value, MASK)
        for pattern in _PATTERNS:
            text = pattern.sub(MASK, text)
        return text


class RedactingFilter(logging.Filter):
    def __init__(self, redactor: Redactor):
        super().__init__()
        self.redactor = redactor

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = self.redactor.scrub(record.getMessage())
        record.args = ()
        return True


def setup_logging(config) -> logging.Logger:
    logger = logging.getLogger("relay")
    if getattr(logger, "_relay_configured", False):
        return logger
    config.log_file.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(config.log_file)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    handler.addFilter(RedactingFilter(Redactor(config.secret_values())))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger._relay_configured = True
    return logger
