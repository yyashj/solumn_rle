// Consent records, written by the account service into consent.json:
//
//   { "users": { "<userId>": { "analytics": true|false|null,
//                              "diagnostics": true|false|null,
//                              "updatedAt": "..." } } }
//
// Purposes (privacy policy section 4, see docs/PRIVACY.md):
//   analytics    aggregate, anonymous usage counters. Opt-OUT: allowed unless the
//                user said no. Anonymous visitors (no userId) are counted.
//   diagnostics  recording what a person does in the widget so we can debug it.
//                Opt-IN: only when the user said yes. Never for anonymous visitors.
import fs from 'node:fs';
import { paths } from './config.js';

let cache = { mtimeMs: -1, users: {} };

function load() {
  const file = paths.consent();
  let stat;
  try {
    stat = fs.statSync(file);
  } catch {
    return {};
  }
  if (stat.mtimeMs !== cache.mtimeMs) {
    cache = { mtimeMs: stat.mtimeMs, users: JSON.parse(fs.readFileSync(file, 'utf8')).users ?? {} };
  }
  return cache.users;
}

export function consentFor(userId) {
  if (!userId) return { analytics: null, diagnostics: null, anonymous: true };
  const rec = load()[userId] ?? {};
  return { analytics: rec.analytics ?? null, diagnostics: rec.diagnostics ?? null, anonymous: false };
}

export function allows(consent, purpose) {
  switch (purpose) {
    case 'analytics':
      return consent.analytics !== false;
    case 'diagnostics':
      return !consent.anonymous && consent.diagnostics === true;
    default:
      throw new Error(`unknown consent purpose ${purpose}`);
  }
}
