"""Payments webhook relay.

Receives provider webhooks (already verified at the edge), stores them, and fans
them out to internal destinations with retries and an HMAC signature.
"""

__version__ = "1.7.2"

import logging as _logging

# Library rule: no output unless the CLI sets up the (redacted) relay.log handler.
# Without this, Python's last-resort handler printed warnings, body excerpt and
# all, straight to stderr.
_logging.getLogger("relay").addHandler(_logging.NullHandler())
