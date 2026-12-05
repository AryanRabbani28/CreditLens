# Logos

A proposed mark drawn for this system (a lens over rising bars). There was no existing CreditLens logo; confirm with the team before printing or submitting it.

- `creditlens-app-icon.svg` — app icon and favicon, light theme: white glyph on `brand` (#007f78). Corner radius matches `radius-xl` proportions.
- `creditlens-app-icon-dark.svg` — dark theme: `on-brand` dark glyph (#002b28) on the dark `brand` (#3cc4b7).
- `creditlens-glyph.svg` — the glyph alone in `brand` (#007f78), for small inline use on light grounds. Fixed ink: `<img>` cannot inherit CSS colour; in React use `<AppIcon variant="glyph" />`, which follows `currentColor`.
- Wordmark: set "CreditLens" in the display family, weight 700, letter-spacing −0.02em, beside the icon. No wordmark file, so it always uses the live font.
