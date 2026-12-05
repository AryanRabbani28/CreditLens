CreditLens is a cash-flow affordability copilot for microfinance loan officers in Bangladesh. This system gives it an Apple-ecosystem feel: calm, dense and precise, with glass chrome, inset grouped lists, large titles and one tint colour. Every screen answers one question first: where did this number come from?

Build with it by reading, in order: this page, `claude-code.md` (how to port it into the Next.js app), then each component's `README.md` and live preview. The sample screens under **Screens** show how the parts compose.

## Principles

- **Evidence first.** Every number from data renders through `TracedFigure` and opens the `EvidenceDrawer` on the statement row, ledger photo, declaration or model inputs behind it. No bare data numbers on officer screens.
- **Never a score.** Show status (`StatusChip`), estimated capacity and repayment-pressure weeks. Never a risk score, grade, probability of default or "risk level".
- **The officer decides.** CreditLens recommends; the decision form, the footer copy and the override log keep that visible.
- **Honest about source and uncertainty.** Observed, declared, inferred and forecast values always look different (`ProvenanceTag`), forecasts show their band, and synthetic data says so (`SyntheticBadge`).
- **Bangla first for borrowers.** Borrower and Passport screens open in Bangla; officer screens open in English with a বাংলা toggle in the toolbar.

## Content and voice

- Plain, specific, calm. Short sentences. No exclamation marks, no emoji, no marketing words.
- Sentence case everywhere: "Add new week", "Reconciled income estimate". Buttons start with a verb.
- Talk about the work, not the AI: "Recommendation", "estimated capacity", "evidence", "the officer decides". Never "AI decided", "creditworthy", "will default", "risk score", "probability of default".
- Money: `BDT 12,000` in English with lakh grouping (`BDT 18,00,000`); `৳১২,০০০` in Bangla. Negative amounts use a true minus: `−BDT 1,500`. Use `formatBDT` for every amount.
- Dates: `14 Dec 2026`; short `14 Dec`; weeks are "Week of 14 Dec". Percentages carry at most one decimal.
- Required strings, word for word:
  - "Insufficient evidence to estimate repayment capacity."
  - "Records last updated 23 days ago. Stale records cannot support a current health assessment."
  - "No schedule within lender limits avoids pressure weeks. Consider reviewing loan size or tenor."
  - "The officer makes this decision. CreditLens provides evidence and estimates."
  - "Revoking stops future access. Copies already downloaded cannot be recalled."
  - "A photo shows what was written, not that it is true."
- Bangla copy comes from `bn.json`; LLM-rephrased explanations come from the backend and refer to "the borrower" (ঋণগ্রহীতা), never by name. A native speaker reviews every Bangla string before Dec 19.

## Colour

- Page: `bg` (Apple grouped background; true black in dark). Content: `surface` cards with `shadow-card`. Recessed areas inside a card: `surface-inset`. Teal callouts and selection: `surface-tint`.
- Text: `ink` for titles and figures, `text` for body, `muted` for secondary. All three pass 4.5:1 on every ground in both themes.
- `brand` (#007F78) is the single tint colour: filled buttons, links, the selected segment, switches, observed data, focus. As text use it only on `surface`; on `bg` or `surface-tint` use `brand-strong`. Text on a brand fill is `on-brand` (white in light, deep teal in dark), never hard-coded white.
- Status colours mean state and nothing else: `positive` Healthy, `warning` Watch and declared data, `critical` Alert and pressure weeks, `info` Insufficient evidence, `neutral` Stale. Each pairs with its `-tint` for backgrounds and always ships with an icon and a word.
- Charts: `chart-in` for income and the fitted schedule, `chart-out` for outflows and the rigid schedule (validated for colour-vision deficiency), `chart-band` for P25–P75, `warning-tint` bands for lean weeks. Labels and values in chart text stay in `text` and `muted`, never in series colours.
- Glass: `material` (toolbar, tour bar) and `material-sidebar`, always with `blur-material` and `saturate(180%)`, over content that scrolls beneath.
- Focus: a solid 2px `focus-ring`, 2px offset, on every interactive element.
- Dark theme is its own set of values (Apple dark: black page, #1C1C1E cards). Cards trade their shadow for a hairline ring. Statement pages, ledger photos and QR codes stay on white paper in both themes.

## Type

- Families: `display` and `sans` use the system face first (SF Pro on Apple devices), then Geist, then Noto Sans Bengali for any Bangla glyph; `bangla` puts Noto Sans Bengali first; `mono` is SF Mono or Geist Mono. Geist and Noto Sans Bengali ship as files in `fonts/`, so Windows and Android demo machines render the same.
- Page titles: `large-title`. Card titles: `title-2`. Borrower name: `title-1`. Hero figure (one per view) and stat tiles: `figure-xl`. Body: `body`; tables and reasons: `callout`; row subtitles and chip labels: `subhead`; timestamps, legends and axis ticks: `footnote` (12px is the minimum on a projector). Section headers above lists: `section-label`, uppercase.
- Bangla: `title-bn`, `headline-bn`, `body-bn` at line height 1.6 so vowel signs never collide. Add `cl-bn` to any element holding Bangla.
- Numbers in columns use `tabular-nums`; standalone big figures keep proportional figures.

## Layout and spacing

- A 4px grid: `space-1` … `space-12`. Cards pad `space-5` on desktop, `space-4` on phones; cards sit `space-4` apart; page sides `space-8` at 1280px+.
- Officer frame: glass toolbar (`toolbar-height`), source-list sidebar (`sidebar-width`), scrolling content, and the evidence drawer docked on the right (`drawer-width`). Below 768px the sidebar becomes a segmented strip and the drawer a full-screen sheet.
- Breakpoints 360 · 768 · 1280. Officer screens must work at 1366×768 at 100% zoom; borrower, intake and Passport screens work one-handed at 360px with `control-lg` (44px) touch targets.
- Content blocks: page title row, then stat tiles (auto-fit, 190px minimum), then cards. One card per question; don't nest cards.

## Shape, depth and motion

- Radii grow with the container: `radius-sm` highlight boxes and tags, `radius-md` buttons, fields and segmented controls, `radius-lg` cards and lists, `radius-xl` sheets and the drawer, `radius-pill` chips, switches and the tour bar.
- Depth: `shadow-card` at rest, `shadow-raised` for the drawer, popovers, tooltips and the tour bar, `shadow-control` for the segmented thumb and switch knob. Borders identify controls (`control-border`); `separator` hairlines only divide.
- Motion is short and springy: `--dur-fast` 160ms for presses and hovers, `--dur-base` 240ms with `--ease-spring` for thumbs, switches and the drawer, staggered fades and count-ups for "What changed". Buttons scale to 0.97 when pressed. Everything respects `prefers-reduced-motion`.

## Provenance

| Kind | Style | Icon | Label |
|---|---|---|---|
| Observed | solid `brand` fill | file-check-2 | Observed · bKash statement |
| Declared | `warning` outline | notebook-pen | Declared · ledger / borrower |
| Inferred | dashed `control-border` outline | sparkles | Inferred · confirm |
| Forecast | hatched `chart-band` | trending-up | Forecast · P25 |
| Corrected | pencil badge on any of the above | pencil | Corrected by officer |

`TracedFigure` repeats the same code as a small dot: filled, ring, dashed ring, half-filled.

## Iconography

- lucide-react, stroke 1.75 at 16–20px (2 for 12–14px chips), in `brand` inside lists and the sidebar, `muted` elsewhere. It sits close to SF Symbols in weight. SF Symbols themselves are licensed for Apple platforms only, so they are not used on the web.
- Standard icons: status (circle-check, eye, triangle-alert, clock, circle-dashed, user-plus), provenance (above), evidence (file-text, notebook-pen, user-round, cpu, pencil), navigation (users, bell, scroll-text, sliders-horizontal, gauge, layout-grid, upload, activity, git-merge, chart-line, calendar-range, gavel).
- Status and flags always pair an icon with words. No emoji.
- The app icon in **Assets → Logos** is a proposal drawn for this system (a lens over rising bars), not an existing logo. With no approved mark, set "CreditLens" in the display family, 700, −0.02em, beside it.

## Privacy and demo data

- Wrap every name, phone, wallet number and description in `Masked`; one masking utility, never ad hoc. `PrivacyProvider` holds the flag; Shift+P toggles it; the toolbar pill shows "Privacy mode on". Demo Day default: on.
- Statement images get solid `redaction` boxes from `piiBoxes`; ledger photos use stored redaction boxes.
- Fixtures use the unallocated 010 phone prefix and invented names. Keep `SyntheticBadge` in the toolbar whenever fixtures show; model-card values stay "Illustrative" until the Dec 19–20 evaluation.
- The halkhata placeholder in **Assets → Mock** is AI-generated and labelled so; replace it with a photo of a ledger page the team writes. The statement page is synthetic, labelled, and carries no real provider's branding.

## Accessibility

- Every text pair above passes WCAG AA in both themes; marks, control borders and the focus ring pass 3:1.
- Every chart has a legend, a hover tooltip and "View as table". Lean weeks, pressure weeks and provenance never rely on colour alone.
- Everything interactive is reachable by keyboard: segmented controls use arrow keys, the drawer closes on Escape, figures open on Enter.

## Components

- **Actions:** Button, SegmentedControl, Switch, TextField
- **Status:** StatusChip, ProvenanceTag, SyntheticBadge, Masked
- **Figures:** TracedFigure, StatTile, CoverageBar
- **Lists and tables:** GroupedList, TransactionTable, Card
- **Evidence:** EvidenceDrawer, StatementPageViewer, LedgerPhotoViewer, ReconcileMatch
- **Charts:** CashFlowChart, ForecastFan, AffordabilityWaterfall, ScheduleCompare, CalibrationChart
- **Chrome:** Toolbar, Sidebar, TourBar, AppIcon
- **Feedback:** Banner, AlertCard, ChangeSummary, EmptyState
- **Passport:** ShareCard, QRCode
- **Screens (samples):** PortfolioScreen, EvidenceMapScreen, AssessmentScreen, AlertsScreen, PassportScreen

The bundle (`components/bundle.js`, `window.CreditLens`) runs on React 18 and also exposes `PrivacyProvider`, `LangProvider`, `format`, `mask`, `fixtures`, `demos` and `screens`. TypeScript sources are in `components/src/`; types in `components/index.d.ts`.
