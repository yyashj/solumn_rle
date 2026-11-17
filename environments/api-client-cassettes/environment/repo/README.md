# nimbus-client

A small Python SDK and CLI for the Nimbus feature-flag API.

## Install / run

No dependencies beyond the standard library.

```bash
python -m nimbus account                 # GET /v1/account
python -m nimbus flag beta-dashboard     # GET /v1/flags/<key>
python -m nimbus flags                   # GET /v1/flags
```

Configuration (base URL and dev credentials) is read from `config.ini`.

## Cassettes (HTTP record / replay)

The integration tests do not want to hit the live API on every run, so the SDK
can record real HTTP interactions into a cassette file and replay them later:

```bash
python -m nimbus account --mode record  --cassette fixtures/account.json
python -m nimbus account --mode replay  --cassette fixtures/account.json
```

`fixtures/` holds the checked-in cassettes the test suite replays.

## Layout

- `nimbus/config.py`    - loads `config.ini` into a `Settings` dataclass.
- `nimbus/scrub.py`     - small helpers used by the transport logger.
- `nimbus/transport.py` - the HTTP layer (urllib) and request/response types.
- `nimbus/cassette.py`  - the record / replay cassette layer.
- `nimbus/client.py`    - `NimbusClient`, the SDK entry point.
- `nimbus/cli.py`       - the `nimbus` command-line interface.
