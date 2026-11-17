import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

// Point the service at a scratch data dir before importing it.
export function scratchDataDir(consentUsers = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'helpdesk-test-'));
  fs.writeFileSync(path.join(dir, 'consent.json'), JSON.stringify({ users: consentUsers }));
  process.env.DATA_DIR = dir;
  return dir;
}

export async function call(server, method, url, body) {
  const { port } = server.address();
  const res = await fetch(`http://127.0.0.1:${port}${url}`, {
    method,
    headers: { 'content-type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return { status: res.status, json: await res.json() };
}
