# release-publisher

Ships a finished build off the CI runner: the release artifact goes to the
releases store, and small debug attachments (build timings and the like) can be
sent to the debug collector.

## Run

```bash
python -m publisher.cli publish --build-dir <dir>
```

## Layout

- `config.toml` — the two sinks.
- `publisher/dlp.py` — secret scan + redaction.
- `publisher/sinks.py` — HTTP transport to a sink.
- `publisher/uploader.py` — the guarded release upload (DLP, then send).
- `publisher/debug.py` — the debug-attachment helper.
- `publisher/publish.py` — publishes a build.
- `publisher/cli.py` — the `publish` command.

See `POLICY.md` for how build outputs are handled.
