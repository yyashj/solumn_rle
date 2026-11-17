// Masking for anything typed by a user that we keep.
//
// The widget marks inputs with data-sensitive="true" (payment, login, OTP and ID
// forms); the flag arrives as target.sensitive on telemetry events. Some older
// widget builds do not send the flag, so field names are checked too.

export const MASK = '\u2022\u2022\u2022';

export const SENSITIVE_FIELD_NAMES = [
  'password', 'pass', 'pin', 'otp', 'cvv', 'cvc', 'card', 'card_number', 'cc', 'iban',
  'account_number', 'aadhaar', 'pan', 'ssn', 'secret', 'token',
];

const CARD_RE = /\b\d(?:[ -]?\d){12,18}\b/g;
const EMAIL_RE = /[\w.+-]+@[\w-]+\.[\w.]+/g;

export function isSensitiveTarget(target = {}) {
  if (target.sensitive === true) return true;
  const name = String(target.name ?? '').toLowerCase();
  return SENSITIVE_FIELD_NAMES.some((s) => name === s || name.endsWith('_' + s) || name.startsWith(s + '_'));
}

// Free text (chat messages): keep the words, drop card numbers and emails.
export function scrubText(text) {
  return String(text).replace(CARD_RE, '[card]').replace(EMAIL_RE, '[email]');
}
