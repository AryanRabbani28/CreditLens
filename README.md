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
| Lean Canvas / Pitch Deck (Google Drive PDF) | https://drive.google.com/file/d/1oE8fzzm1dBt8vKYafonf6t3lCgCtkwAV/view?usp=sharing |
| Video pitch (YouTube, max 3 min) | https://youtu.be/oib_VdsWTxk |
| Code repository | https://github.com/AryanRabbani28/CreditLens |
| Frontend mockup (deployed) | https://credit-len-s.netlify.app/ |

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
| Claude (Anthropic), via Claude Code | Design system, frontend specification, README and mockup code; scripting the pitch video's screen recordings, text cards and edit |
| Chatterbox (Resemble AI, MIT) | Pitch video narration: an AI voice cloned from the presenter's own voice, labelled on screen as "AI voice (cloned narrator)" |

### AI-generated media

| Item | Label |
|---|---|
| Halkhata (paper ledger) placeholder drawing (`frontend/components/creditlens/evidence.tsx`, `docs/design-system/assets/Mock/halkhata-placeholder.svg`) | Shown in the UI with the visible label "AI-generated placeholder". |

### Pitch video tools

The pitch video is built in code; no stock footage or video-editing software.

| Tool | Licence | Used for |
|---|---|---|
| Chatterbox | MIT | AI narration, cloned from the presenter's voice (see AI tools above) |
| faster-whisper (Whisper) | MIT | Word timings that cue every cut, animation and the burned-in subtitles |
| Playwright with headless Chrome | Apache 2.0 | Frame-by-frame screen recordings of the deployed mockup, driven by a script |
| Remotion | Remotion licence (free for individuals and teams up to 3) | Text cards, zooms, subtitles and final assembly |
| FFmpeg | LGPL / GPL | Encoding and voice mastering (loudness normalisation) |
| Inter (via `@remotion/google-fonts`) | OFL | Typeface on the video's text cards |

The demo footage is a recording of the real mockup with its synthetic data; the video says so on screen, and states that the AI steps shown are designed, not yet built. The bKash statement and halkhata ledger images on the problem card are synthetic; the ledger keeps its "AI-generated placeholder" label.

### Open-source libraries and fonts

| Item | Licence | Used for |
|---|---|---|
| Next.js, React, React DOM | MIT | Frontend framework |
| TypeScript | Apache 2.0 | Language and type checking |
| lucide-react | ISC | Icons |
| TanStack Query | MIT | Data fetching, caching and loading states |
| Zod | MIT | Checking API responses against the data contract |
| qrcode-generator | MIT | Passport QR code |
| Inter (Google Fonts, self-hosted by `next/font` at build) | OFL | UI typeface (Latin) |
| Geist Mono, Noto Sans Bengali | OFL | Monospace figures and Bangla text (licence texts in `frontend/public/fonts/`) |
| FastAPI | MIT | Backend API framework |
| Uvicorn | BSD-3-Clause | ASGI server |
| SQLAlchemy | MIT | Database access |
| psycopg | LGPL-3.0 | PostgreSQL driver |
| pytest | MIT | Backend tests |
| HTTPX2 | BSD-3-Clause | Test client for the API |
| Ruff | MIT | Python linting |

### Hosting

All on free tiers, Singapore region where a region is chosen.

| Service | Used for |
|---|---|
| Netlify | Hosting the frontend |
| Render | Hosting the FastAPI backend (web service) |
| Neon | Hosted PostgreSQL database |

### Outside APIs

None. The Round 1 mockup makes no external API calls.

## License

[MIT](LICENSE). The team keeps ownership of the product and code (rulebook §7.1).
