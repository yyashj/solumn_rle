#!/usr/bin/env node
// Print the aggregate widget counters: node bin/stats.js [--days 7]
import { readMetrics } from '../src/telemetry.js';

const idx = process.argv.indexOf('--days');
const days = idx > -1 ? Number(process.argv[idx + 1]) : 7;
const since = new Date(Date.now() - days * 86400e3).toISOString().slice(0, 10);
const m = readMetrics();
console.log(`widget events since ${since} (updated ${m.updatedAt ?? 'never'})`);
for (const [type, perDay] of Object.entries(m.byType).sort()) {
  const n = Object.entries(perDay).filter(([d]) => d >= since).reduce((a, [, v]) => a + v, 0);
  console.log(`  ${type.padEnd(8)} ${n}`);
}
const pages = Object.entries(m.errorsByPage).sort((a, b) => b[1] - a[1]).slice(0, 5);
if (pages.length) console.log('top error pages:');
for (const [page, n] of pages) console.log(`  ${String(n).padStart(5)}  ${page}`);
