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
| Live app (deployed) | https://credit-lens-ecru.vercel.app/ |
| Backend API (Swagger UI) | https://creditlens-8hrm.onrender.com/docs |

## Status: build phase (11–20 December 2026)

The Round 1 submission is tagged [`round-1-mockup`](https://github.com/AryanRabbani28/CreditLens/tree/round-1-mockup) (commit `0832abf`, 5 December 2026). That version holds only the static frontend mockup and its documentation, as the rulebook required before 11 December 2026, 12:00 PM (§3.2, §5.3). All backend, database and AI/ML code in this repository was written after that, during the build phase.

Built so far:

- Intake: consent, bKash statement PDF upload (the password is used once and never stored), declarations, and halkhata photos with a trained reader that proposes each handwritten amount for the officer to confirm.
- A statement parser that keeps every row's page, row index and position, then a categoriser that gives each row a category, a confidence and a reason.
- An Evidence Map where every figure opens the statement rows or ledger lines behind it, and reconciliation of statement rows against ledger lines that never merges anything without the officer.
- A weekly income forecast (P25/P50/P75) compared against simple baselines, an affordability waterfall that ends in a recommended maximum instalment, and a schedule fitter that keeps principal, total and maturity within lender limits.
- Decisions with reason codes and an override log, alert rules for repayment-pressure weeks and stale records, a "new week" replay that shows what changed, and a portfolio whose statuses and counts come from each borrower's records.
- A Passport the borrower shares by QR code, with expiry, revoke and an access log.
- Ask CreditLens: the officer asks anything about the borrower. Gemini gets the borrower's whole computed profile as numbered facts, weighs it and answers live; our code checks every number against those facts. It never says approve or decline.
- A model card with a pre-registered synthetic evaluation, labelled as synthetic.
- CI on every push to `main` and every pull request: ruff and pytest for the backend, a type check and build for the frontend.

Every borrower, phone number, statement and figure in the repository and the demo is synthetic.

The frontend runs at https://credit-lens-ecru.vercel.app/ and the API at https://creditlens-8hrm.onrender.com/health. The API is on a free plan that sleeps when idle, so the first request after a pause can take up to a minute.

## Repository layout

```
frontend/              Next.js frontend (the deployed site)
  app/                 routes: landing, officer, borrower, shared passport (p/), model card
  components/          UI components (CreditLens design system)
  lib/data/            data layer: mock and HTTP sources, response schemas
  lib/mock.ts          synthetic fixtures
  design/tokens.json   design tokens (source of truth)
  scripts/             tokens → CSS generator
  public/fonts/        self-hosted fonts and their licences
backend/               FastAPI API
  app/                 routes, database models, response schemas
  app/engine/          pure functions: parser, categories, reconciliation, forecast, affordability, schedule, alerts, portfolio status, synthetic data
  eval/                ground-truth label format and evaluation metrics
  tests/               pytest, synthetic data only
  seed.py              recreate tables and load the synthetic borrowers
docs/design-system/    design system: tokens, component specs, previews, mock assets
FRONTEND.md            frontend specification
LICENSE                MIT
```

## Run locally

Frontend:

```bash
cd frontend
npm install
npm run dev       # http://localhost:3000
npm run build     # static export to frontend/out/
```

The frontend uses the mock fixtures by default. To read from an API instead, set `NEXT_PUBLIC_DATA_SOURCE=http` and `NEXT_PUBLIC_API_BASE_URL` (for example `http://localhost:8000`). Start at `/` and follow the guided tour bar.

Backend (Python 3.13):

```bash
cd backend
pip install -r requirements.txt
python seed.py --reset          # uses DATABASE_URL, or a local SQLite file if it is not set
uvicorn app.main:app --reload   # http://localhost:8000/docs
pytest
```

The backend reads `DATABASE_URL` and `ALLOWED_ORIGINS` (comma-separated CORS origins) from the environment. Ask CreditLens needs `GEMINI_API_KEY` (and optionally `GEMINI_MODEL` and `GEMINI_FALLBACK_MODEL`); without a key it answers `AI_UNAVAILABLE` and the rest of the app works as before. Set `DEMO_CONTROLS=1` only on the demo deployment: it turns on `POST /demo/replay-week` and `POST /demo/reset`, and reset deletes every row before loading the synthetic seed again.

Design tokens: edit `frontend/design/tokens.json`, then run `npm run tokens` to regenerate `app/tokens.css`.

## AI and outside tool disclosure (rulebook §7.2)

### AI tools

| Tool | Used for |
|---|---|
| Claude (Anthropic), via Claude Code | Design system, frontend specification, README and mockup code; scripting the pitch video's screen recordings, text cards and edit. During the build phase (11–20 December 2026) the team used Claude Code to write, test and review backend, engine and frontend code under the team's direction; team members planned the work, reviewed every change and committed it from their own accounts |
| Google Gemini (`gemini-3.5-flash-lite`, with `gemini-2.5-flash` as the backup model), via the Gemini API | In the product: Ask CreditLens (see Outside APIs below). Answers are labelled "AI-written" in the UI |
| Halkhata digit reader (our own models) | In the product: reads a handwritten Bangla amount inside a box the officer draws on a ledger photo. The main reader reads the whole amount at once (a small CNN + BiLSTM trained with CTC on 120,000 synthetic amounts we compose from BanglaLekha-Isolated digits; script `backend/train_digits/train_amounts.py`, model `backend/models/bangla_amounts.onnx`, results `backend/models/bangla_amounts.json`: 93.7% of synthetic amounts read exactly, in handwriting it never saw). The fallback cuts the box into digits and reads each with a small CNN (script `backend/train_digits/train.py`, model `backend/models/bangla_digits.onnx`, results `backend/models/bangla_digits.json`). On 27 amounts handwritten by our team on 3 phone photos, the whole-amount reader read 23 exactly and the digit reader 16; that is a small team-written sample, not a benchmark, and we looked at those photos while designing the synthetic data. The officer confirms or edits every reading before it is saved, the entry stays declared, and what the model read is stored beside the officer's amount |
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
| ReportLab | BSD-3-Clause | Generating synthetic statement PDFs for parser tests |
| pypdf | BSD-3-Clause | Checking synthetic statement PDFs in tests |
| pdfplumber (with pdfminer.six, pypdfium2, Pillow) | MIT (pdfminer.six MIT, pypdfium2 Apache-2.0 / BSD-3-Clause, Pillow MIT-CMU) | Reading bKash statement PDFs: words with positions |
| python-multipart | Apache-2.0 | Reading file uploads in the API |
| NumPy | BSD-3-Clause | Image arrays for the halkhata digit reader |
| ONNX Runtime | MIT | Running the trained digit and amount models in the API |
| PyTorch (training only, not deployed) | BSD-3-Clause | Training the digit and amount models on a laptop |
| ONNX | Apache-2.0 | Exporting the trained models |

### Datasets

| Dataset | Licence | Used for |
|---|---|---|
| BanglaLekha-Isolated, version 2 (Mohammed, Momen, Abedin, Biswas, Islam, Shom and Shopon, 2017; Mendeley Data, doi:10.17632/hf6sf8zrkc.2; *Data in Brief* 12, 103–107) | CC BY 4.0 | Training and testing the halkhata digit reader, directly and as the handwriting in our synthetic amounts. Only the ten numeral classes are used. The images are not in this repository (`data/external/` is gitignored); only the trained model is |

### Hosting

All on free tiers, Singapore region where a region is chosen.

| Service | Used for |
|---|---|
| Vercel | Hosting the frontend |
| Netlify | Hosted an earlier copy of the frontend (no longer updated) |
| Render | Hosting the FastAPI backend (web service) |
| Neon | Hosted PostgreSQL database |

### Outside APIs

| API | Used for | What is sent |
|---|---|---|
| Google Gemini API (`gemini-3.5-flash-lite` by default, set by `GEMINI_MODEL`; `gemini-2.5-flash` when that model fails, set by `GEMINI_FALLBACK_MODEL`) | Ask CreditLens on the Schedule screen: Gemini reads the officer's question and the borrower's computed profile, asks our engine to calculate other loan terms when the question needs them, and writes the answer. Our code builds every figure and checks every sentence before it is shown; a rejected answer gets one correction, then is not shown. Gemini never calculates a number or recommends a decision. Answers are not stored. | The officer's question with the borrower's name, phone numbers and account numbers masked, and the computed profile: occupation, affordability, schedule, weekly and monthly totals, lean weeks, forecast, declarations, reconciliation totals, alerts, past decisions and lender limits. No names, lender names, officer notes or statement rows. The key is a server environment variable (`GEMINI_API_KEY`), never in the repository. All borrowers in the demo are synthetic. |

## License

[MIT](LICENSE). The team keeps ownership of the product and code (rulebook §7.1).
