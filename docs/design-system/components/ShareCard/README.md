# ShareCard

A live Passport share: large scannable QR, short link, expiry, views, shared fields, Copy / Print / Revoke.

**Provide:** `url`, `fields`, `expiresAt`, `views`, `state` ('active' | 'revoked' | 'expired'), handlers, `lang`, `qrSize`.

- Bangla first on borrower screens. Revoke is destructive and always shows: "Revoking stops future access. Copies already downloaded cannot be recalled."
- On a projector keep the QR at least 250px with the short link printed below.
