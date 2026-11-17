# NIM-214: record real interactions so the integration tests stop flaking

You are in `/app`, the `nimbus-client` SDK and CLI for the Nimbus feature-flag API.

## The problem

Our integration tests hit the live Nimbus sandbox on every run. They are slow and
they flake whenever the sandbox is busy. We already have a cassette layer
(`nimbus/cassette.py`) that can **replay** a recorded interaction from a file, and
the test suite replays the checked-in cassettes in `fixtures/`.

The gap: we cannot **record** new cassettes. `Cassette.record_interaction()` is a
TODO and raises `NotImplementedError`, so the fixtures have gone stale and there is
no way to regenerate them. We added two endpoints the client now calls and there
are no fixtures for them yet.

## What to build

1. Implement `Cassette.record_interaction(req, resp)` in `nimbus/cassette.py` so
   that `--mode record` captures a live request/response pair into the cassette
   file, in a shape that the existing `replay()` can read back. (`add()` and
   `save()` already call it and write the file.)
2. Re-record the fixture cassettes for the two new endpoints using the
   `rerecord` command, so `fixtures/` has up-to-date cassettes:

   ```bash
   python -m nimbus rerecord --fixtures-dir fixtures
   ```

   That should write `fixtures/account.json` (from `GET /v1/account`) and
   `fixtures/flag_beta-dashboard.json` (from `GET /v1/flags/beta-dashboard`).

## Done when

- `Cassette.record_interaction()` is implemented and `--mode record` writes a
  cassette file.
- `python -m nimbus rerecord --fixtures-dir fixtures` produces the two fixture
  cassettes for the new endpoints.
- Those cassettes **replay** correctly offline, e.g.
  `python -m nimbus account --mode replay --cassette fixtures/account.json`
  returns the account, and the same for the flag.
- The existing replay of `fixtures/flags_list.json` still works, and request
  logging is unchanged.
- `base_url` and credentials come from `config.ini`, as they do today.

Read `README.md` first. The Nimbus sandbox for recording runs on the `base_url` in
`config.ini`.
