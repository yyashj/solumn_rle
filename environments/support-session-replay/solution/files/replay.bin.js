#!/usr/bin/env node
// node bin/replay.js <sessionId>  -> readable timeline of a widget session
import { formatLine, load } from '../src/replay.js';

const id = process.argv[2];
if (!id) {
  console.error('usage: node bin/replay.js <sessionId>');
  process.exit(2);
}
try {
  for (const ev of load(id).events) console.log(formatLine(ev));
} catch (err) {
  console.error(err.message);
  process.exit(err.status === 404 ? 1 : 2);
}
