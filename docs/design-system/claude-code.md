# Building CreditLens with this system (for Claude Code)

This page tells a coding agent how to turn this design system into the Next.js frontend described in `docs/FRONTEND.md`. Read `README.md` first for the rules; this page is the wiring.

## What to copy where

| From this system | To the repo | Notes |
|---|---|---|
| `components/src/**` | `frontend/components/creditlens/` | React 18 + TypeScript. Add `'use client';` as the first line of every file that uses hooks (all except `fixtures.ts`). Keep file names. |
| `components/bundle.css` | `frontend/app/creditlens.css` | Import once in `app/layout.tsx`, after `tokens.css`. Every class is prefixed `cl-`. |
| `tokens.json` | `frontend/design/tokens.json` | Source of truth for values. |
| `tools/tokens-to-css.mjs` | `frontend/scripts/tokens-to-css.mjs` | `node scripts/tokens-to-css.mjs design/tokens.json > app/tokens.css`. Re-run whenever tokens change; never hand-edit `tokens.css`. |
| `fonts/*.woff2` | `frontend/public/fonts/` | The generated `tokens.css` points `@font-face` at `/fonts/…`. |
| `assets/Fixtures/*.json` | `frontend/mocks/fixtures/` | Same shapes as `components/src/fixtures.ts` and FRONTEND.md §8.2. |
| `assets/Mock/*.svg` | `frontend/public/mock/` | Replace the halkhata placeholder with the team's own photo before submitting. |
| `assets/Logos/*.svg` | `frontend/public/` and `app/icon.svg` | Proposed mark; confirm with the team. |
| `licenses/*` | `frontend/public/fonts/` or repo `licenses/` | OFL texts for Geist and Noto Sans Bengali. |

Dependencies: `react`, `react-dom`, `lucide-react`, `qrcode-generator`. That is all the components need. The charts are plain SVG, so Recharts is optional (see below).

## Layout root

```tsx
// app/layout.tsx
import './tokens.css';
import './creditlens.css';
import './globals.css'; // Tailwind, if used

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="light" suppressHydrationWarning>
      <body>{children}</body>
    </html>
  );
}
```

Wrap the officer area in providers once (a client component):

```tsx
'use client';
import { PrivacyProvider, LangProvider } from '@/components/creditlens/util';
export function Providers({ children }: { children: React.ReactNode }) {
  return <PrivacyProvider defaultEnabled><LangProvider lang="en">{children}</LangProvider></PrivacyProvider>;
}
```

Dark mode: set `data-theme="dark"` on `<html>`; with no attribute the generated CSS follows `prefers-color-scheme`.

## Routes → samples

| Route (FRONTEND.md §4) | Start from | Tour step |
|---|---|---|
| `/` | Hero in `display`, `SyntheticBadge variant="mockup"`, Start the demo (`Button variant="filled" size="lg"`) | 1 |
| `/officer` | `screens/PortfolioScreen.tsx` | 2 |
| `/officer/borrowers/[id]/intake` | `TextField`, `Switch`, `LedgerPhotoViewer` + entry form in a split view, `GroupedList` for declarations | 3 |
| `/officer/borrowers/[id]/evidence` | `screens/EvidenceMapScreen.tsx` | 4 |
| `/officer/borrowers/[id]/reconcile` | `ReconcileMatch` + the reconciliation `dl` from EvidenceMapScreen | 5 |
| `/officer/borrowers/[id]/assessment` and `/schedule` | `screens/AssessmentScreen.tsx` (split it in two routes) | 6–7 |
| `/officer/borrowers/[id]/decision` | `SegmentedControl` (Approve · Modify · Decline), reason codes from FRONTEND.md §6.5, `TextField` (min 10 characters), `Banner tone="positive"` on save | 8 |
| `/officer/borrowers/[id]/alerts` | `screens/AlertsScreen.tsx` | 9 |
| `/borrower/passport`, `/p/[token]` | `screens/PassportScreen.tsx` (each phone is a page) | 10 |
| `/model-card` | `CalibrationChart illustrative`, `SyntheticBadge variant="illustrative"`, an accuracy table with "Evaluation pending" cells | 11 |

The screens use the shared `Shell` (toolbar, sidebar, docked drawer, tour bar) in `screens/shared.tsx`. In the app, move `Shell` into `app/officer/layout.tsx` and drive the sidebar's `value` from the pathname. Pass `inline` only in previews; in the app the toolbar is sticky and the tour bar is fixed.

## Round 1 rules (until Dec 11, 12:00 PM)

- `output: 'export'` in `next.config`; `generateStaticParams` over fixture IDs; no API routes, route handlers, server actions, middleware logic or fetch calls to a backend.
- Every figure comes from `mocks/fixtures/*.json`. The components only lay out values they are given (chart geometry, waterfall bar positions); keep any business calculation out of the frontend.
- Keep `TourBar` on every screen and `SyntheticBadge variant="mockup"` in the toolbar.
- README disclosure must list: Geist and Noto Sans Bengali (OFL), lucide-react (ISC), qrcode-generator (MIT), React and Next.js (MIT), and the AI tools used, including Claude for this design system and the AI-generated placeholder image.

## Tailwind and shadcn (optional)

The components are styled by `creditlens.css` and need no Tailwind. If you add Tailwind v4 for page layout, map colours under new names so nothing references itself:

```css
@import "tailwindcss";
@theme inline {
  --color-bg: var(--bg);
  --color-surface: var(--surface);
  --color-surface-inset: var(--surface-inset);
  --color-surface-tint: var(--surface-tint);
  --color-ink: var(--ink);
  --color-text: var(--text);
  --color-muted: var(--muted);
  --color-separator: var(--separator);
  --color-brand: var(--brand);
  --color-brand-strong: var(--brand-strong);
  --color-on-brand: var(--on-brand);
  --color-positive: var(--positive);
  --color-warning: var(--warning);
  --color-critical: var(--critical);
  --color-info: var(--info);
}
```

For shadcn, point its variables at the tokens: `--background: var(--bg)`, `--card: var(--surface)`, `--foreground: var(--text)`, `--primary: var(--brand)`, `--primary-foreground: var(--on-brand)`, `--muted-foreground: var(--muted)`, `--border: var(--separator)`, `--ring: var(--focus-ring)`, `--destructive: var(--critical)`, `--radius: 10px`. Prefer the CreditLens components over shadcn equivalents wherever both exist, so the look stays consistent.

## Charts: SVG here, Recharts in the spec

FRONTEND.md §2.4 lists Recharts. The chart components here are dependency-free SVG that already follow the chart specs (24px bar cap, 4px rounded data ends, 2px lines, hairline grid, legend, tooltip, "View as table"). Using them as they are is the fastest path; if the team keeps Recharts, rebuild each with the same tokens and specs:

- Cash flow: `BarChart` with `stackOffset="sign"`, outflows as negative values, `ReferenceArea` per lean week (`fill="var(--warning-tint)"`), `barSize={24}`, `radius={[4,4,0,0]}`.
- Forecast fan: `ComposedChart`; an `Area` with `[p25, p75]` ranges (`fill="var(--chart-band)"`), a dashed P50 `Line`, a solid observed `Line`, `ReferenceLine x={today}` and two `ReferenceArea`s for the horizon zones.
- Schedule: grouped `Bar`s (rigid `var(--chart-out)`, fitted `var(--chart-in)`) and a `Line type="stepAfter"` for capacity.

Update the spec and README if the team drops Recharts.

## Checks before every push

- `tsc --noEmit` passes (the sources here type-check under `strict`).
- Privacy scan (FRONTEND.md §13): with privacy mode on, no fixture name, phone or wallet number appears in page text.
- Copy scan: none of "risk score", "creditworthy", "will default", "probability of default", "AI decided".
- Look at every screen at 1366×768, 1920×1080 and 360px, in light and dark.

## A prompt to start with

> Read `docs/design-system/README.md` and `docs/design-system/claude-code.md`. Set up `frontend/` as a Next.js App Router project with `output: 'export'`. Copy the design system files as the table in claude-code.md says, generate `app/tokens.css` with the script, and build the Round 1 mockup routes from the sample screens with the fixtures in `mocks/fixtures/`. No API routes, server actions or backend calls. Keep the TourBar and the synthetic badge on every screen. Commit one screen per commit.
