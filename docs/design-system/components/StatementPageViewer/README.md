# StatementPageViewer

A statement page with the contributing rows boxed and numbered; redaction boxes cover PII in privacy mode.

**Provide:** `page` (StatementPage: size in PDF points, rows with `bbox` [x0, top, x1, bottom] from pdfplumber, `piiBoxes`), `highlights` (row indexes in drawer order), optional `imageUrl` (backend PNG), `height`.

- Boxes are positioned in percentages: `left = x0 / width`, `top = top / height`, `width = (x1 − x0) / width`, `height = (bottom − top) / height`, so they stay aligned at Fit / 100% / 200%.
- Opens scrolled to the first highlight; ▲ ▼ step through them. Numbers 1, 2, 3 match the drawer list.
- Round 1: no `imageUrl` draws the synthetic page from fixture rows (or use `assets/Mock/statement-page-synthetic.svg`). It is labelled synthetic and carries no real provider's branding.
