#!/usr/bin/env node
// node bin/purge-replays.js [--days N]  (cron: daily)
import { purge } from '../src/replay.js';

const i = process.argv.indexOf('--days');
const days = i > -1 ? Number(process.argv[i + 1]) : 14;
if (!Number.isFinite(days) || days < 0) {
  console.error('--days must be a non-negative number');
  process.exit(2);
}
console.log(`removed ${purge(days)} replay(s) older than ${days} day(s)`);
