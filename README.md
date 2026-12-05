# CreditLens

A cash-flow affordability copilot for microfinance loan officers in Bangladesh. It turns mobile-money statements, paper-ledger (halkhata) photos and borrower declarations into traceable evidence, estimates repayment capacity and proposes a repayment schedule. It is not a credit score: the loan officer decides.

**Aethermind 2026** · Category **2.4 Microfinance and Financial Inclusion**

## UN SDG targets

| | Target | How CreditLens contributes |
|---|---|---|
| Primary | **SDG 8.10**: expand access to banking, insurance and financial services for all | Lets MFIs lend to borrowers with no bank history by sizing loans to evidenced cash flow instead of collateral or salary slips. |
| Secondary | **SDG 5.a**: give women equal rights to economic resources, including access to financial services | Most microfinance borrowers in Bangladesh are women; affordability checks aim to cut over-indebtedness and repayment stress in lean weeks. |

## Submission links

| Item | Link |
|---|---|
| Lean Canvas / Pitch Deck (Google Drive PDF) | _TODO_ |
| Video pitch (YouTube, max 3 min) | _TODO_ |
| Code repository | https://github.com/AryanRabbani28/CreditLens |
| Frontend mockup (deployed) | _TODO_ |

## Round 1 status: static mockup only

This repository was created on 5 December 2026 and currently holds **only the Round 1 static frontend mockup and its documentation**, as the rulebook requires before 11 December 2026, 12:00 PM (§3.2, §5.3):

- No backend, database, API integration or AI/ML code.
- No API routes, server actions or network calls; the site is a static export.
- Every borrower, phone number, statement and figure is synthetic and comes from fixtures in `frontend/lib/mock.ts`.

Backend, data and AI work starts in the build phase (11–20 December 2026) with daily commits from each coding member's own account.

## Repository layout

```
frontend/              Next.js static mockup (the deployed site)
  app/                 routes: landing, officer, borrower, shared passport (p/), model card
  components/          UI components (CreditLens design system)
  lib/mock.ts          synthetic fixtures
  design/tokens.json   design tokens (source of truth)
  scripts/             tokens → CSS generator
  public/fonts/        self-hosted fonts and their licences
docs/design-system/    design system: tokens, component specs, previews, mock assets
FRONTEND.md            frontend specification
LICENSE                MIT
```

## Run locally

```bash
cd frontend
npm install
npm run dev       # http://localhost:3000
npm run build     # static export to frontend/out/
```

Deploy `frontend/` to Vercel (framework: Next.js; the static export needs no configuration). Start at `/` and follow the guided tour bar.

Design tokens: edit `frontend/design/tokens.json`, then run `npm run tokens` to regenerate `app/tokens.css`.

## AI and outside tool disclosure (rulebook §7.2)

### AI tools

| Tool | Used for |
|---|---|
| Claude (Anthropic), via Claude Code | Design system, frontend specification, README and mockup code |

### AI-generated media

| Item | Label |
|---|---|
| Halkhata (paper ledger) placeholder drawing (`frontend/components/creditlens/evidence.tsx`, `docs/design-system/assets/Mock/halkhata-placeholder.svg`) | Shown in the UI with the visible label "AI-generated placeholder". |

### Open-source libraries and fonts

| Item | Licence | Used for |
|---|---|---|
| Next.js, React, React DOM | MIT | Frontend framework |
| TypeScript | Apache 2.0 | Language and type checking |
| lucide-react | ISC | Icons |
| qrcode-generator | MIT | Passport QR code |
| Inter (Google Fonts, self-hosted by `next/font` at build) | OFL | UI typeface (Latin) |
| Geist Mono, Noto Sans Bengali | OFL | Monospace figures and Bangla text (licence texts in `frontend/public/fonts/`) |

### Outside APIs

None. The Round 1 mockup makes no external API calls.

## Team

| Name | Role |
|---|---|
| Aryan Rabbani Puonno | _TODO_ |
| _TODO_ | _TODO_ |

## License

[MIT](LICENSE). The team keeps ownership of the product and code (rulebook §7.1).
