// Runtime settings. Everything can be overridden with env vars so tests and the
// staging box can point the service at a scratch data dir.
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

export const config = {
  port: Number(process.env.PORT ?? 8787),
  dataDir: process.env.DATA_DIR ?? path.join(root, 'data'),
  maxBodyBytes: Number(process.env.MAX_BODY_BYTES ?? 256 * 1024),
  maxEventsPerBatch: 500,
};

export const paths = {
  consent: () => path.join(config.dataDir, 'consent.json'),
  sessions: () => path.join(config.dataDir, 'sessions.json'),
  metrics: () => path.join(config.dataDir, 'metrics.json'),
  transcripts: () => path.join(config.dataDir, 'transcripts'),
};
