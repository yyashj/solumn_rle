// Tiny router + JSON helpers on top of node:http. No framework on purpose: the
// widget backend runs on a 128 MB container.
import { config } from './config.js';

export class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export function router() {
  const routes = [];
  const add = (method, pattern, handler) => {
    const keys = [];
    const re = new RegExp('^' + pattern.replace(/:(\w+)/g, (_, k) => { keys.push(k); return '([^/]+)'; }) + '$');
    routes.push({ method, re, keys, handler });
  };
  const handle = async (req, res) => {
    const url = new URL(req.url, 'http://local');
    for (const r of routes) {
      const m = r.method === req.method && url.pathname.match(r.re);
      if (!m) continue;
      const params = Object.fromEntries(r.keys.map((k, i) => [k, decodeURIComponent(m[i + 1])]));
      try {
        const body = ['POST', 'PUT'].includes(req.method) ? await readJson(req) : undefined;
        const out = await r.handler({ params, query: url.searchParams, body, req });
        send(res, out?.status ?? 200, out?.json ?? out ?? {});
      } catch (err) {
        const status = err instanceof HttpError ? err.status : 500;
        if (status === 500) console.error(err);
        send(res, status, { error: err.message });
      }
      return;
    }
    send(res, 404, { error: 'not found' });
  };
  return { get: (p, h) => add('GET', p, h), post: (p, h) => add('POST', p, h), del: (p, h) => add('DELETE', p, h), handle };
}

async function readJson(req) {
  let size = 0;
  const chunks = [];
  for await (const chunk of req) {
    size += chunk.length;
    if (size > config.maxBodyBytes) throw new HttpError(413, 'body too large');
    chunks.push(chunk);
  }
  if (!chunks.length) return {};
  try {
    return JSON.parse(Buffer.concat(chunks).toString('utf8'));
  } catch {
    throw new HttpError(400, 'invalid json');
  }
}

function send(res, status, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(status, { 'content-type': 'application/json', 'content-length': Buffer.byteLength(body) });
  res.end(body);
}
