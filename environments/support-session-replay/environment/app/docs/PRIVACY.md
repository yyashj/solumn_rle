# Widget data and consent (summary for engineers)

The account service writes each user's choices to `data/consent.json`; read them
through `src/consent.js` (`consentFor`, `allows`).

| purpose | what it covers | default |
| --- | --- | --- |
| `analytics` | anonymous aggregate counters (events per type/day, errors per page) | opt-out: on unless the user said no; anonymous visitors included |
| `diagnostics` | recording an individual's actions in the widget (clicks, typing, navigation) to debug problems | opt-in: only users who said yes; never anonymous visitors |

Inputs the widget marks `data-sensitive` (and the field names in
`src/sanitize.js`) hold passwords, OTPs, card and ID numbers. Their values are
never stored, whatever the purpose.

Chat transcripts are kept for the conversation itself (the user is talking to
us); messages go through `scrubText` before they are written.
