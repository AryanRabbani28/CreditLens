# Masked

Renders a name, phone, ID or free text, masked when privacy mode is on.

**Provide:** `value`, `kind` (`name` · `phone` · `id` · `text`), optional `force` (always mask: printable views, public Passport).

- Rules: `Rina Begum` → `R*** B****`; `01000000089` → `010******89`; IDs → `••••4821`; free text runs the phone and ID patterns.
- Wrap every name, phone, wallet and description in `<Masked>`; never mask ad hoc. Statement images use `piiBoxes`, ledger photos use stored redaction boxes.
- `PrivacyProvider` holds the flag (Shift+P toggles). Demo Day default: on. The Playwright privacy scan fails on any unmasked fixture name or number.
