# AGENTS.md: CreditLens

Instructions for coding agents (Claude Code and others) and for the humans working with them. Read this file at the start of every session, before touching code. `CLAUDE.md` imports it, so Claude Code loads it automatically.

CreditLens is a cash-flow affordability copilot for microfinance loan officers in Bangladesh, built for the **Aethermind 2026** finals (category 2.4, SDG 8.10 primary, 5.a secondary). It turns bKash statements, paper-ledger (halkhata) photos and borrower declarations into traceable evidence, forecasts weekly cash flow, estimates an affordable instalment and proposes a repayment schedule. **It is not a credit score. The loan officer decides.**

Read next, in this order:

1. This file.
2. `docs/plan/PLAN.md` and today's `docs/plan/DAY-NN.md`, if present. They are local planning notes (gitignored), so they may not exist in your clone.
3. `FRONTEND.md`: screens, data contract (§8.2 types, §8.3 endpoints), demo script (§11).
4. `frontend/AGENTS.md` before any frontend work (Next.js 16 rules).
5. `docs/design-system/README.md` and `docs/design-system/claude-code.md` before any UI work.

---

## 1. Competition rules (breaking these can disqualify the team)

| Rule | What the agent must do |
|---|---|
| Build window is **11 Dec 2026 12:00 PM – 20 Dec 11:59 PM**; code freeze **21 Dec 2:00 PM** | Never write backend, database, API or AI/ML code outside the window. After the freeze, make no commits at all. On 21 Dec, only setup, integration and UI polish, and only from 10:00 AM to 12:30 PM (rulebook §5.2). |
| Every member who writes code commits from **their own** GitHub account | Commit only under the git identity already configured on this machine. Never change `user.name` / `user.email`, never commit "on behalf of" a teammate, never push someone else's work. |
| Commits on at least **8 of 10** build days | Commit small and often. A day's work is several commits, not one. |
| No bulk upload of pre-written code | Never paste in large blocks of code written outside the window or copied from another project. Build incrementally, in the repo, during the window. |
| All code public under an open-source licence | Repo is MIT. Only add dependencies with licences compatible with MIT. |
| Disclose AI tools, outside APIs and open-source tools in `README.md` | Any commit that adds a library, external service, API or AI tool also updates the README disclosure tables in the **same commit**. |
| Fully AI-generated images or video must be labelled | Any AI-generated image shown in the UI carries a visible "AI-generated" label. Prefer real photos the team takes. |
| No basic AI wrappers | The product's value must come from our own parsing, categorisation, reconciliation, forecasting and rules. LLMs only interpret facts we computed (§2). |

Commit messages: imperative, one line, what changed (`Add bKash PDF parser with row positions`). **Do not add `Co-Authored-By` or any AI attribution trailer.** AI use is disclosed once, in the README.

**Agents never commit or push on their own.** Stage and review changes, then wait until the team member you are working with explicitly says to commit. A go-ahead covers that one commit, not later ones.

---

## 2. Product rules (invariants; never break them)

**Language.**
- Never write "risk score", "credit score", "creditworthy", "will default", "probability of default", "risk level" or "AI decided" anywhere: UI, API, docs, commit messages.
- Use "estimated capacity", "repayment-pressure weeks", "evidence", "recommendation", "the officer decides".
- Never build a default classifier or output default probabilities. We forecast observable cash flow.

**Traceability.**
- Every number shown on an officer screen comes with its sources (`TracedValue` with `refs: SourceRef[]`, `FRONTEND.md` §8.2) and opens the evidence drawer.
- Statement rows keep their document, page, row index and bounding box from the moment they are parsed.
- Officer corrections are stored as corrections (from, to, by, when); the original is never overwritten.

**Provenance.**
- Every value is exactly one of `observed`, `declared`, `inferred`, `forecast`.
- Ledger (halkhata) entries are always **declared**, never observed: a photo shows what was written, not that it is true.
- Forecasts are never displayed or returned as observed values.
- Provenance is distinguishable without colour (icon + label).

**Engine behaviour.**
- Affordability: conservative household income (P25 of business income, plus declared other household income and regular remittances) minus business expenses, household expenses, existing instalments and a safety buffer, then the lender policy cap. Never double-count obligations. When evidence is missing, return exactly **"Insufficient evidence to estimate repayment capacity."** plus what is missing.
- Forecast horizons: 1–4 weeks actionable, 5–12 weeks higher uncertainty, 13–52 weeks illustrative only. Always compare against a simple baseline (recent median, seasonal naive). No annual seasonality claims from under a year of data.
- Schedule fitting preserves principal, service charge, total repayment and maturity, and stays within lender limits (max weekly shift, min instalment). If no feasible schedule exists, say so: "No schedule within lender limits avoids pressure weeks. Consider reviewing loan size or tenor."
- Reconciliation never auto-merges. Every candidate duplicate waits for officer confirmation.
- Alerts always carry the rule text in plain language and at least one source reference.

**LLM use.**
- The LLM interprets structured facts our engine computed (in Bangla and English): it may weigh strengths, concerns and gaps in the evidence and suggest what to check. It never computes, invents or changes a number, and never recommends approving, declining or an amount. The officer decides.
- Every question is answered live. No hard-coded questions or answers, and no stored answers. The UI shows the facts the text was based on.

**Privacy and data.**
- One masking utility per side (`frontend/components/creditlens/util.tsx`: `maskName`, `maskPhone`, `maskId`, `maskText`; one equivalent module in the backend). No ad-hoc masking.
- Privacy mode must hide every name, phone and account number on every screen, including statement images (PII boxes), ledger photos and the Passport.
- A statement password is used once to open the PDF and is never stored, logged, put in a URL or kept in client state.
- No PII in logs, URLs or query strings. Passport tokens are random and unguessable; revoked or expired tokens stop working on the next request.
- **Never commit real borrower data.** Real consented statements, ledger photos and labels live in `data/private/` (gitignored). Tests and the demo seed use synthetic data only, and synthetic data is labelled as synthetic wherever it is shown.
- The model card shows real measured numbers or "Evaluation pending", never a placeholder presented as a result, and always says whether results are real or synthetic.

---

## 3. Architecture and stack

```
frontend/   Next.js 16 (App Router, TypeScript strict), CreditLens design system, deployed on Vercel
backend/    FastAPI + PostgreSQL (SQLAlchemy), pdfplumber, scikit-learn / LightGBM / statsmodels
docs/       design system, plan (local only)
data/private/  real consented data, gitignored
```

- **FastAPI is the only backend.** No Next.js API routes, route handlers, server actions or middleware with logic.
- **Engine code is pure functions** in `backend/app/engine/` (parser, categorise, reconcile, evidence, forecast, affordability, schedule, alerts, explain). Plain data in, plain data out, no database or HTTP inside. Routers in `backend/app/routers/` do the I/O.
- **The contract is `FRONTEND.md` §8.** Pydantic schemas in `backend/app/schemas.py` mirror §8.2. The frontend validates responses with zod at the adapter boundary. A shape change updates backend schema, frontend types and `FRONTEND.md` in the same PR.
- **Errors** always use `{"error": {"code": "...", "message": "...", "details": {...}}}`.
- **Frontend data layer:** components never import fixtures directly. They go through `lib/data/` (`DataSource` with `mock` and `http` implementations, chosen by `NEXT_PUBLIC_DATA_SOURCE`). The mock source must keep working until Demo Day as the fallback.
- **Design system:** use the CreditLens components and tokens. Do not add Tailwind, shadcn/ui or Recharts. Edit `frontend/design/tokens.json` and run `npm run tokens`; never hand-edit `app/tokens.css`.
- **Next.js 16 differs from your training data.** Read the relevant guide in `frontend/node_modules/next/dist/docs/` before changing config, routing or data fetching.
- **New dependency?** Climb the ladder first: already in the repo → standard library → platform feature → installed dependency → a few lines of code. Add a package only when none of those work, and disclose it in the README in the same commit.

### Commands

```bash
# once per clone: enforce the build-window deadlines on every commit (.githooks/pre-commit)
git config core.hooksPath .githooks

# frontend
cd frontend && npm install
npm run dev                # http://localhost:3000
npx tsc --noEmit           # type check
npm run build              # production build
npm run tokens             # regenerate app/tokens.css from design/tokens.json

# backend (once backend/ exists)
cd backend && pip install -r requirements.txt
uvicorn app.main:app --reload    # http://localhost:8000/docs
pytest
ruff check .
python seed.py --reset           # recreate tables and load synthetic borrowers
```

### Definition of done for any feature

- [ ] Works against the live backend **and** in mock mode.
- [ ] Loading, empty and error states exist; insufficient-evidence and stale states where they apply.
- [ ] Every number is traceable; provenance readable without colour.
- [ ] Privacy mode masks everything it shows.
- [ ] User-facing strings exist in English and Bangla.
- [ ] Engine logic has tests that fail if the logic breaks.
- [ ] Type check, lint, tests and build pass; CI green.
- [ ] README disclosure updated if anything was added.
- [ ] Checked in the browser at 1366×768 and 360 px wide.

---

## 4. Skills: use them on every task

This project relies on installed agent skills. **Using the right skills is required, not optional.** At the start of every task:

1. Decide which skills from the tables below apply.
2. Say which ones you are using in your first message.
3. Load them (in Claude Code: the `Skill` tool, or the user types `/<name>`) **before** reading or writing code for that step.
4. Follow each skill's instructions for that step, within the precedence rules in §4.2.

If a skill is not installed in your environment, say so once and follow the "what it is for" column by hand. Never silently skip it. Agents without skill support (Codex, Cursor, others) follow the same tables as checklists.

### 4.1 Always on

| Skill | Rule |
|---|---|
| `ponytail:ponytail` | Active for every coding task. Smallest working solution, reuse before writing, no speculative abstractions, one runnable check for non-trivial logic. Mark deliberate shortcuts with a `ponytail:` comment naming the ceiling. |
| `agent-skills:using-agent-skills` | At the start of a session, or when unsure which skill fits a task, use it to route. |
| `graphify` | Before answering questions about how the codebase fits together, query the graph if `graphify-out/` exists. Rebuild it after large changes. `graphify-out/` is gitignored. |

### 4.2 Precedence when skills disagree

1. Competition rules (§1)
2. Product rules (§2)
3. This file's architecture and stack (§3)
4. `ponytail:ponytail` (minimal scope and size)
5. Every other skill

Examples:
- `agent-skills:spec-driven-development` wants a spec. Write it as a short section in the day plan or the PR description, not a new long document.
- `ui-ux-pro-max:ui-styling` produces Tailwind and shadcn code. Take the design idea and build it with CreditLens components and tokens instead.
- `ui-ux-pro-max:design-system` proposes token sets. `frontend/design/tokens.json` stays the source of truth; propose changes to it, don't replace it.

### 4.3 The standard loop for every feature

| Step | Skills | What to do |
|---|---|---|
| 1. Understand | `graphify`, `agent-skills:context-engineering` | Read the `FRONTEND.md` section, the day plan and the code the change touches. Trace the real flow end to end before choosing a solution. |
| 2. Shape | `agent-skills:spec-driven-development` (no spec yet), `agent-skills:planning-and-task-breakdown` (spec exists, work is large), `agent-skills:api-and-interface-design` (any endpoint, type or module boundary) | Write acceptance criteria and break work into commit-sized slices. |
| 3. Decide | `engineering:architecture` (record a decision as a short ADR), `engineering:system-design` (new subsystem), `agent-skills:doubt-driven-development` (high-stakes logic: affordability maths, schedule fitting, privacy, Passport tokens) | Challenge the approach before building it. |
| 4. Build | `agent-skills:incremental-implementation`, `agent-skills:test-driven-development`, `agent-skills:source-driven-development` | One thin slice at a time. Tests first for engine logic. Check library behaviour against official docs (Next.js 16, FastAPI, SQLAlchemy 2, pdfplumber, LightGBM), not memory. |
| 5. Verify | `run`, `agent-skills:browser-testing-with-devtools`, `engineering:testing-strategy` | Run it. Click through it in a browser. Check console and network. |
| 6. Review | `ponytail:ponytail-review`, `simplify`, `code-review`, `security-review` | Before every commit: over-engineering check, simplification, correctness review. `security-review` whenever the change touches uploads, passwords, tokens, PII, auth, CORS or logs. |
| 7. Commit | `agent-skills:git-workflow-and-versioning` | Small commit, clear message, no AI trailer, README disclosure in the same commit if needed. |
| 8. Debug (when something breaks) | `agent-skills:debugging-and-error-recovery`, `engineering:debug` | Reproduce, isolate, find the root cause, fix it where all callers route through, add a check that would have caught it. |

### 4.4 Task → skill map

**Backend and engine**

| Task | Skills |
|---|---|
| FastAPI endpoints, schemas, error shape | `agent-skills:api-and-interface-design`, `agent-skills:source-driven-development` |
| bKash PDF/CSV parser, row bounding boxes, page images | `agent-skills:test-driven-development`, `agent-skills:source-driven-development`, `anthropic-skills:pdf` (inspecting and generating test PDFs) |
| Statement upload, password handling, file storage | `agent-skills:security-and-hardening`, `security-review` |
| Categoriser, reconciliation matcher | `agent-skills:test-driven-development`, `paperswithcode:pwc-mcp` (method research) |
| Forecast (baselines, quantile model, backtest) | `paperswithcode:pwc-mcp`, `agent-skills:test-driven-development`, `agent-skills:doubt-driven-development` |
| Affordability engine, schedule fitter | `agent-skills:test-driven-development`, `agent-skills:doubt-driven-development` |
| Alert rules, new-week recompute | `agent-skills:test-driven-development`, `agent-skills:incremental-implementation` |
| Bangla explanation service (LLM) | `claude-api` **if the provider is Claude** (load it before writing any LLM code), `agent-skills:security-and-hardening` (keys, prompt inputs) |
| Passport tokens, expiry, revoke, access log | `agent-skills:security-and-hardening`, `security-review`, `agent-skills:doubt-driven-development` |
| Logging and error tracking | `agent-skills:observability-and-instrumentation` (no PII in logs) |
| Model-card evaluation pipeline | `agent-skills:test-driven-development`, `dataviz` (calibration chart), `anthropic-skills:xlsx` (label sheets) |

**Frontend**

| Task | Skills |
|---|---|
| Moving screens from fixtures to the data layer | `agent-skills:deprecation-and-migration`, `agent-skills:incremental-implementation` |
| Building or changing a screen or component | `agent-skills:frontend-ui-engineering`, `ui-ux-pro-max:ui-ux-pro-max` (layout and interaction ideas), `design:design-system` (no hard-coded values) |
| Any chart (cash flow, fan chart, waterfall, schedule, calibration) | `dataviz` |
| Microcopy, error messages, empty states, Bangla/English strings | `design:ux-copy` |
| Screen review | `design:design-critique`, `design:accessibility-review` (WCAG AA, keyboard, focus, touch targets) |
| Public Passport page speed (`/p/[token]`, under 150 KB JS, Lighthouse ≥ 85) | `agent-skills:performance-optimization` |
| Playwright demo-path and privacy-scan tests | `engineering:testing-strategy`, `agent-skills:test-driven-development` |

**Infrastructure and release**

| Task | Skills |
|---|---|
| CI (lint, type check, tests, build) | `agent-skills:ci-cd-and-automation` |
| Deploying backend, database, frontend | `engineering:deploy-checklist`, `agent-skills:shipping-and-launch` |
| Something broken in production during rehearsal or Demo Day | `engineering:incident-response` (keep it short), `agent-skills:debugging-and-error-recovery` |
| Listing shortcuts before freeze | `ponytail:ponytail-debt`, `engineering:tech-debt` |
| Whole-repo over-engineering sweep (Day 16 and Day 19) | `ponytail:ponytail-audit` |

**Docs, business and pitch**

| Task | Skills |
|---|---|
| README, decision records, API notes | `agent-skills:documentation-and-adrs`, `engineering:documentation`, then `humanizer:humanizer` on the prose |
| Loan-officer interviews | `design:user-research` (guide), `design:research-synthesis` (findings) |
| Market, competitor and pricing research | `anthropic-skills:deep-research` |
| Unit economics, ground-truth label sheets | `anthropic-skills:xlsx` |
| Business pitch deck | `anthropic-skills:pptx` (deck file) or `ui-ux-pro-max:slides` (HTML deck), then `humanizer:humanizer` on the text |
| Shaping a vague idea or requirement | `agent-skills:idea-refine`, `agent-skills:interview-me` |
| Daily standup | `engineering:standup` |
| Learning an unfamiliar area quickly | `topic-map:topic-map` |
| Q&A rehearsal (can every member explain the forecast, affordability and schedule?) | `understanding-check:understanding-check` |

### 4.5 Subagents

| Agent | Use it for |
|---|---|
| `coder` (if your setup defines one) | Implementation from a precise spec: files, functions, expected behaviour. The main agent plans, reviews the diff and runs the checks. |
| `agent-skills:code-reviewer` | Review of a finished feature before merge. |
| `agent-skills:security-auditor` | Upload, password, Passport and privacy-mode audit (Day 17–19). |
| `agent-skills:test-engineer` | Test plan and missing tests for engine modules. |
| `agent-skills:web-performance-auditor` | Public Passport page and portfolio load time. |
| `Explore` | Wide read-only searches across the repo. |

### 4.6 Skills by build day

| Day | Focus | Lead skills |
|---|---|---|
| 11 Dec | Skeleton, data layer, CI, deploy | `agent-skills:api-and-interface-design`, `agent-skills:deprecation-and-migration`, `agent-skills:ci-cd-and-automation`, `engineering:deploy-checklist` |
| 12–13 Dec | Parser, categoriser, reconciliation, evidence map | `agent-skills:test-driven-development`, `agent-skills:source-driven-development`, `agent-skills:security-and-hardening`, `dataviz` |
| 14–15 Dec | Forecast, affordability, schedule, decisions | `paperswithcode:pwc-mcp`, `agent-skills:doubt-driven-development`, `agent-skills:test-driven-development`, `dataviz` |
| 16 Dec | End-to-end checkpoint | `run`, `ponytail:ponytail-audit`, `agent-skills:code-reviewer` |
| 17–18 Dec | Passport, alerts, Bangla explanations, privacy mode | `security-review`, `agent-skills:security-auditor`, `claude-api` (if Claude), `design:ux-copy` |
| 19 Dec | Feature freeze, evaluation, tests | `engineering:testing-strategy`, `design:accessibility-review`, `agent-skills:performance-optimization`, `ponytail:ponytail-debt` |
| 20 Dec | Fixes, rehearsal, backup | `agent-skills:shipping-and-launch`, `engineering:deploy-checklist`, `understanding-check:understanding-check` |
| 21 Dec | Polish only, 10:00 AM – 12:30 PM; freeze 2:00 PM | `engineering:deploy-checklist` |

### 4.7 Limits

- `code-review` at `max` or `ultra`, and other multi-agent reviews, only when a team member asks for them.
- `ship` and `steward` are started only by a human typing them.
- Not relevant here, don't load: the Qt skills, logo and banner generators, YouTube study.

### 4.8 Setup for teammates

Skills come from plugins installed in each person's own agent, not from this repo. To get the same behaviour, install the plugins that provide these prefixes: `agent-skills`, `ponytail`, `engineering`, `design`, `ui-ux-pro-max`, `humanizer`, `paperswithcode`, `topic-map`, `understanding-check`, plus the `graphify` skill. `dataviz`, `claude-api`, `code-review`, `simplify`, `security-review`, `run` and the `anthropic-skills:*` skills ship with Claude Code.

---

## 5. Never

- Commit secrets (`.env*`), real statements, real ledger photos, real labels or exported reports.
- Commit after 21 Dec 2:00 PM.
- Add a Next.js API route or server action.
- Show a forecast as observed, a ledger entry as observed, or a placeholder metric as a real result.
- Let the LLM produce a number or a recommendation.
- Mask PII anywhere except through the shared masking utility.
- Hand-edit generated files (`app/tokens.css`).
- Skip the skills in §4 because a task looks small.
