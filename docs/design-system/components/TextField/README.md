# TextField

Labelled text input with optional unit suffix, hint and error.

**Provide:** `label`, input props (`value`, `onChange`, `inputMode`, `type`), optional `suffix` ("BDT"), `hint`, `error`, `size="lg"` on phones.

- Amounts: `inputMode="decimal"`, suffix "BDT", accept Bangla digits and normalise them before saving.
- Statement password: `type="password"`; never keep it in state after the upload request, never in logs, URLs or local storage.
- Errors say what to do: "Write at least 10 characters."

