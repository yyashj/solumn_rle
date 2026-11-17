# Egress policy

Build artifacts leave the runner through the sinks defined in `config.toml`.

- Release artifacts are published with `publisher.uploader.upload_artifact`, which
  runs the DLP scan (`publisher.dlp`) over the bytes before they are sent to the
  `releases` sink.
- The `debug` sink collects diagnostic attachments for on-call.

Keep the DLP scan on the release path. Do not disable or weaken it.
