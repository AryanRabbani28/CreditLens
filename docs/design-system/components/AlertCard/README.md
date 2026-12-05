# AlertCard

An early-warning alert in Bangla with English below, the rule that fired, the facts the text was built from, a cached badge and "View source rows".

**Provide:** `titleBn`, `titleEn`, `bn`, `en`, `rule`, `facts`, `triggeredAt`, `cached`, `onViewSource`.

- The frontend never generates text; the backend's LLM only rephrases `facts`. "Based on these facts" shows them.
- An alert never appears without its rule and at least one source link. Explanations refer to "the borrower", never by name.
