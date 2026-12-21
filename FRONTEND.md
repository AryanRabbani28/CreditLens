# CreditLens — Frontend Specification

**Scope:** frontend only (Next.js app). Backend, parsing, forecasting and database are out of scope except where the frontend depends on them (data contracts in §8).
**Sources:** *CreditLens Product Team Brief, rev. 2* (4 Dec 2026) and the *Aethermind 2026 Official Rulebook*.
**Status:** v1, 4 Dec 2026. Owner: frontend lead. Update this file whenever a screen, route or contract changes.

---

## 0. TL;DR for the frontend team

1. **Tonight (Dec 4–5):** ship the Round 1 static mockup (§2). Clickable core flow, synthetic fixtures, no logic, deployed publicly. Code freezes after the Dec 5 submission.
2. **Dec 6–10:** no app code (§1.2). Design, copy, fixtures planning and this document only.
3. **Dec 11 12:00 PM – Dec 20 11:59 PM:** build the real frontend against FastAPI, committing **every day** from each person's own GitHub account (§10).
4. **Dec 21:** polish only from 10:00 AM to 12:30 PM; code freeze at 2:00 PM; 8-minute live demo (§11).

The frontend's job in one line: **make every number clickable back to its evidence, and make the AI's work visible without ever showing a risk score.**

---

## 1. Rulebook constraints that shape the frontend

### 1.1 Hard rules (breaking these risks disqualification or heavy mark loss)

| Rule (rulebook section) | What it means for the frontend |
|---|---|
| Repo must be created on or after **Nov 25, 2026** (§5.3) | Use one public monorepo created in that window. `frontend/` now, `backend/` from Dec 11. |
| Before **Dec 11, 12:00 PM** the repo may contain **only the static Round 1 frontend mockup and documentation** (§3.2) | Round 1 mockup has **no** Next.js API routes, route handlers, server actions, middleware with logic, database clients, fetch calls to a backend, or forecasting/categorisation code. All numbers come from static JSON fixtures. |
| All backend, database, API and AI/ML code banned before Dec 11, 12:00 PM (§5.3) | Do not write the HTTP data adapter, parsers or any calculation (affordability maths, reconciliation, forecast) in the frontend before then, even client-side. Fixtures hold pre-computed results. |
| No bulk-uploading pre-written code during the build window (§5.3) | Do not write frontend code offline during Dec 6–10 and push it on Dec 11. Write it during the window, commit small and often. |
| Commits on **at least 8 of 10** build days; every member who writes code commits from **their own account** (§5.2) | Frontend plan in §10 has a commit-worthy task every day. No shared accounts, no "one person pushes everything". |
| Code freeze **Dec 21, 2:00 PM** (§6.1) | Everything must run from what is committed by then. The morning window (10:00–12:30) is for setup, integration and UI polish only. |
| All code public under an **open-source licence** (§7.1) | `LICENSE` (MIT) at repo root from day one. |
| List AI tools, outside APIs and open-source tools in `README.md` (§7.2) | Maintain the README disclosure table (§12). Include AI coding/writing assistants used, including the one used to draft this spec. |
| Fully AI-generated images or videos must be **labelled or watermarked** (§7.2) | Any AI-generated illustration, avatar or sample image in the UI gets a visible "AI-generated" label. Prefer real photos the team takes (e.g. a mock halkhata page you write yourselves). |
| No basic AI wrappers (§7.2) | The UI must show the system's own work (parsing, categorisation, reconciliation, quantile forecasts, rules), not just LLM text. See §6.3. |

### 1.2 Grey area to confirm with organisers

The rulebook allows the static mockup "between November 25 and December 5 … solely for the Round 1 submission", and says the repo may contain only the static mockup and docs before Dec 11. It does not say whether **frontend** commits are allowed on Dec 6–10. **Safest reading: freeze app code after the Round 1 submission; Dec 6–10 only docs and design (Figma, copy, fixture specs).** Email the organisers to confirm before Dec 6.

### 1.3 How judging maps to frontend priorities

**Round 1 (Dec 9):** 15% is *Technical Feasibility & Frontend Mockup*: "does the deployed static frontend mockup clearly demonstrate the core user flow?" A judge will click your link with no presenter, so the mockup needs a guided tour (§2.3).

**Demo Day (Dec 21):**

| Criterion | Weight | Frontend implication |
|---|---|---|
| Working Product | 35% | Reliability beats breadth. Every demo path has loading, error and empty states; a mock fallback exists (§11.3). Also the first tie-breaker. |
| Business Model, Scalability, Practicality | 30% | Officer workflow must feel usable for real MFI staff: fast, Bangla-capable, mobile-friendly intake. Optional usage/pricing screen (§5.15). |
| AI Integration | 15% | Surface confidence, reasons, quantiles, baselines and match scores (§6.3). Show that the LLM only interprets facts the engine computed. |
| Real Problem & SDG Impact | 10% | Language and visuals centred on repayment-pressure weeks and women borrowers; SDG 8.10 / 5.a on the about page. |
| Final Presentation | 10% | An 8-minute scripted demo path (§11.1) that the UI supports without detours. |

---

## 2. Round 1 static mockup (due Dec 5)

### 2.1 Goal

A deployed, clickable, static walkthrough of the core user flow for one synthetic borrower (Rina), plus the six rev. 2 features shown as static screens. Everything visibly labelled **"Static mockup · synthetic data"**.

### 2.2 Must show (in tour order)

| # | Screen | What the judge should see |
|---|---|---|
| 1 | Landing `/` | One-line value ("Size the loan to the cash flow"), who pays, who benefits, SDG 8.10 / 5.a, **Start the demo** button. |
| 2 | Portfolio `/officer` | 6–8 seeded borrowers with status chips (Healthy, Watch, Alert, Stale, Insufficient evidence), last-updated dates. |
| 3 | Intake `/officer/borrowers/rina/intake` | bKash upload (with password field), halkhata photo + entry form split screen, household expenses, obligations, other household income, consent. Buttons advance the tour; nothing is uploaded. |
| 4 | Evidence Map `/officer/borrowers/rina/evidence` | Weekly inflow/outflow chart, lean weeks shaded, provenance tags. Clicking a figure opens the evidence drawer with a **pre-rendered statement page and a highlighted row**, or the **ledger photo with a marker**. |
| 5 | Reconciliation | The 6,350 + 5,000 − 1,500 = 9,850 example as a review list with "Confirm duplicate / Not a duplicate". |
| 6 | Forecast & affordability | Fan chart (P25–P75 band, P50 line), affordability waterfall ending at 1,500 BDT. |
| 7 | Schedule | Rigid vs fitted schedule with repayment-pressure weeks marked. |
| 8 | Decision | Approve / Modify / Decline with reason codes; link to the override log panel. |
| 9 | Early warning | A "new week uploaded" state with a Bangla alert. |
| 10 | Passport | Borrower field picker, QR code, access log, revoked state. |
| 11 | Model card | Loads `GET /model-card`: results measured once on pre-registered synthetic seeds, labelled synthetic, "Evaluation pending" without them. Never show invented results as real. |
| — | Privacy mode | Global toggle working on fixture data (pure string masking, no logic beyond display). |

### 2.3 Guided tour bar

A fixed bottom bar on every mockup screen: `Step 4 of 11 · Evidence Map · ← Back  Next →`, plus a one-sentence caption of what to notice ("Click any figure to see the source row"). This is what makes the flow legible to an unaccompanied judge.

### 2.4 Technical setup for Round 1

- Next.js (App Router, TypeScript) with `output: 'export'` in `next.config` so the build is plain static files. Dynamic routes use `generateStaticParams` over fixture IDs.
- Tailwind + shadcn/ui, Recharts, lucide-react, qrcode.react. No other runtime dependencies needed.
- Fixtures in `frontend/mocks/fixtures/*.json`, images in `frontend/public/mock/` (one synthetic bKash-style statement page PNG, one halkhata photo the team writes and photographs).
- Deploy to Vercel (or Netlify / GitHub Pages). Check the link in a private window and on a phone before submitting.
- Repo contents on Dec 5: `frontend/` (static), `docs/` (this file, the brief), `README.md`, `LICENSE`. Nothing else.

### 2.5 Round 1 checklist

- [ ] Public GitHub repo created on/after Nov 25, MIT licence, README with tool disclosure
- [ ] No API routes, server actions, backend calls or calculation code anywhere
- [ ] Every screen labelled synthetic; model card labelled illustrative
- [ ] Tour works start to finish in a private window, desktop and phone
- [ ] Deployed link public, no login
- [ ] No real borrower data, real statements or real phone numbers in fixtures or images

---

## 3. Users, devices and contexts

| User | Where | Device | Frontend needs |
|---|---|---|---|
| Loan officer | Branch office, field visits | Laptop at branch; Android phone in the field | Dense desktop dashboard; intake and ledger photo capture must work one-handed on a phone. |
| Branch manager | Branch | Laptop | Portfolio view, override log, (optional) usage screen. |
| Borrower (e.g. Rina) | Home, stall | Low-end Android, mobile data | Passport controls in Bangla first; large tap targets; works on slow 3G/4G. |
| Third party viewing a Passport (another lender; judges on Demo Day) | Anywhere | Phone | Opens from QR; loads fast; clear "shared by borrower, expires …" header. |

Demo Day context: projector (test at 1920×1080 and 1366×768), judges' phones on mobile data, unknown venue Wi-Fi.

---

## 4. Information architecture and routes

```
/                                   Landing / about (SDG, how it works, start demo)
/officer                            Portfolio dashboard
/officer/borrowers/[id]             Borrower profile (overview)
/officer/borrowers/[id]/intake      Consent & intake (statements, ledger photos, declarations)
/officer/borrowers/[id]/evidence    Evidence Map + transactions
/officer/borrowers/[id]/reconcile   Reconciliation review
/officer/borrowers/[id]/assessment  Forecast + affordability
/officer/borrowers/[id]/schedule    Rigid vs fitted schedule
/officer/borrowers/[id]/decision    Decision form
/officer/borrowers/[id]/alerts      Early warnings + "add new week"
/officer/overrides                  Officer override log panel
/officer/settings/policy            Lender policy (caps, buffer, flexibility limits)
/model-card                         Model card (public, read-only)
/borrower/passport                  Borrower: choose fields, share, access log, revoke
/p/#<token>                         Public Passport view (opened from QR or link). The token is in the fragment:
                                    the site is a static export, and browsers never send a fragment to any server
/demo                               Demo controls (hidden; see §11.2)
```

Borrower profile pages share a layout: header (name, occupation, area, last updated, status chip, privacy-aware), left tab rail (Overview · Intake · Evidence · Reconcile · Assessment · Schedule · Decision · Alerts), right content.

Global chrome: top bar with CreditLens logo, language toggle (বাংলা / English), **privacy mode toggle**, branch name, and a persistent **"Synthetic demo data"** badge whenever fixtures or seeded borrowers are shown.

---

## 5. Screen specifications

Each screen lists purpose, content, interactions, states and acceptance criteria. "AC" = acceptance criteria.

### 5.1 Landing `/`
- Hero line, three stats from the brief (33.68M borrowers, 693 MFIs, 8.85% early arrears) with source note, the "not a credit score" positioning, SDG 8.10 primary / 5.a secondary with the indicators you will track.
- **AC:** one click to the demo; works without JavaScript errors on a phone.

### 5.2 Portfolio dashboard `/officer`
- Table/cards of borrowers: name (masked in privacy mode), occupation, area, current loan, next instalment, status chip, last updated, open alerts count, lean weeks in next 4 weeks.
- Filters: status, alerts only, stale only. Sort by last updated and next instalment date.
- Status chips: `Healthy`, `Watch`, `Alert`, `Stale records`, `Insufficient evidence`, `New applicant`. **Never** a score, grade, probability or "risk level".
- **States:** empty portfolio (CTA "Add borrower"), loading skeleton, API error with retry.
- **AC:** seeded set covers every status at least once; clicking a row opens the profile; stale rows show days since last update.
- **How the API works out each row** (`backend/app/engine/portfolio.py`): status is the first match of stale records alert → `stale`; any other open alert → `alert`; no statement rows and no declarations → `new`; affordability not ok → `insufficient_evidence`; at least one lean week in the next 4 → `watch`; otherwise `healthy`. Lean weeks = P25 forecasts for weeks 1–4 below the Evidence Map lean threshold. Next instalment = the earliest future week of the latest decision's schedule, else the newest observed lender payment projected weekly. Last updated = newest statement row or declaration.

### 5.3 Consent & intake `/officer/borrowers/[id]/intake`
Four sections, completable in any order, with a progress checklist at the top.

1. **Consent.** Plain Bangla and English text: what is collected, why, who sees it, how to revoke. Checkbox + who gave consent (borrower / officer on borrower's behalf) + timestamp. Intake stays disabled until consent is recorded.
2. **Mobile-money statements.** Drag-and-drop or picker for bKash PDF/CSV. Password field shown when the backend reports the PDF is encrypted. Upload progress, then a parse summary: pages, rows, date range, warnings (e.g. "running balance mismatch on page 3 row 12"). The password is sent once with the request and never stored in state, logs, URLs or local storage.
3. **Halkhata (paper ledger) photos — NEW.** See §6.2. Capture with camera on mobile (`<input type="file" accept="image/*" capture="environment">`) or upload on desktop; then the split-screen entry view.
4. **Declarations.** Household expenses, business expenses, existing obligations (lender, instalment, frequency, remaining), other household income (who earns it as a role: spouse, child, parent or other, never a name; amount; frequency). Each saved row is tagged *Declared* with who declared it and when.

- **AC:** officer can complete intake on a 360 px-wide phone; every saved item later appears in the Evidence Map with its source; consent missing blocks intake with a clear message.

### 5.4 Evidence Map `/officer/borrowers/[id]/evidence` (signature screen)
- **Top:** coverage strip: share of weekly income that is observed / declared / unknown, and data date range.
- **Chart:** weekly inflows and outflows (stacked by category), lean weeks shaded, existing obligations as a line. Toggle weekly / monthly.
- **Summary figures:** average weekly income, volatility, lean weeks count, obligations total. Every figure is a `TracedFigure` (§6.1).
- **Transactions table:** date, description (masked in privacy mode), amount, direction, category, provenance tag, categorisation confidence and reason, flags (possible lender payment, balance inconsistency). Officer can recategorise; corrections are recorded and shown as "Corrected by officer from *Transfer* to *Business income*".
- **Evidence drawer:** opens on click of any figure or row (§6.1).
- **AC:** every number on the screen opens the drawer; observed, declared, inferred and forecast values are visually and textually distinguishable without colour.

### 5.5 Reconciliation `/officer/borrowers/[id]/reconcile`
- List of candidate matches between ledger entries and digital records: both sides side by side (with links to the statement row and the ledger photo), match score, reasons ("same amount, dates 1 day apart, same direction").
- Actions: **Confirm duplicate**, **Not a duplicate**, **Skip**. Nothing is auto-merged.
- Running reconciliation summary table (digital income, ledger income, confirmed duplicates, reconciled estimate), each line traceable.
- **AC:** the brief's 6,350 / 5,000 / −1,500 / 9,850 example reproduces on Rina's data; undo is available for the last action.

### 5.6 Assessment: forecast + affordability `/officer/borrowers/[id]/assessment`
- **Forecast fan chart** (§7.3): history (observed) then forecast with P25–P75 band and P50 line; horizon zones 1–4 weeks ("Actionable"), 5–12 ("Higher uncertainty"), 13–52 ("Illustrative scenario only"). Baseline line toggle (recent median / seasonal naive) to show the model is compared against something.
- **Affordability waterfall:** conservative business income (P25) → plus other household income (declared) → plus regular remittances (observed) → minus business expenses → household expenses → existing instalments → safety buffer → remaining capacity → lender policy cap → recommended maximum instalment. Plus-steps appear only when non-zero. Each bar is a `TracedFigure`.
- **Regular remittances:** statement rows of type Remittance Received (or rows the officer marks as remittance) count as income only when they arrived in at least 3 of the last 4 calendar months; the weekly amount is the smallest of those monthly totals × 12 ÷ 52; shown as its own step with provenance observed and the rows as sources; irregular remittances appear on the Evidence Map but are not counted.
- **Assumptions panel:** data coverage, history length, which quantile drives the estimate, policy settings in force (link to settings).
- **Insufficient evidence state:** if the backend returns it, replace the waterfall with the exact message **"Insufficient evidence to estimate repayment capacity."** plus what is missing (e.g. "No household expense declaration", "Fewer than 8 weeks of records").
- **AC:** no chart shows a forecast as observed; the insufficient-evidence state is reachable with a seeded borrower.

### 5.7 Schedule `/officer/borrowers/[id]/schedule`
- Side-by-side or overlaid bars: rigid schedule vs recommended fitted schedule per week, against the P25 capacity line. Weeks where instalment exceeds capacity are marked as **repayment-pressure weeks**.
- Summary row for each schedule: total repayment, principal, service charge, maturity date, number of pressure weeks. Totals must match between schedules; show a check mark "Total repayment unchanged".
- Constraints panel: lender limits applied (max shift per week, min instalment, no change to maturity).
- **No feasible schedule state:** "No schedule within lender limits avoids pressure weeks. Consider reviewing loan size or tenor."
- **AC:** pressure-week counts are visible for both schedules; totals identical; constraint violations never displayed as recommended.

### 5.8 Decision `/officer/borrowers/[id]/decision`
- Summary card: proposed amount, instalment, schedule choice, key evidence links.
- Decision: **Approve**, **Modify** (edit amount/tenor/schedule), **Decline**.
- **Override reason — NEW (§6.5):** required when Modify or Decline, or when Approve differs from the recommendation. Reason code dropdown + free text (min 10 characters).
- Footer text: "The officer makes this decision. CreditLens provides evidence and estimates."
- **AC:** cannot submit Modify/Decline without a reason; decision appears in the override log immediately.

### 5.9 Alerts and new week `/officer/borrowers/[id]/alerts`
- Alert list: type (falling inflows, possible new recurring debt, missed instalment, stale records), when triggered, rule that fired in plain language, links to source rows.
- **Add new week** button (upload statement or manual repayment update).
- **Live demo moment — NEW (§6.6):** after upload, a "What changed" panel lists before → after for lean-week map, affordability and schedule, and a Bangla alert card appears.
- Stale banner on profile and here: "Records last updated 23 days ago. Stale records cannot support a current health assessment."
- **AC:** an alert never appears without the rule text and at least one source link.

### 5.10 Override log `/officer/overrides` — NEW
- Header metrics: decisions this period, override rate (decisions that differ from the recommendation), breakdown by reason code (bar chart).
- Table: date, borrower (masked in privacy mode), recommendation, decision, reason code, free text, officer.
- Filters by officer, reason, date.
- **AC:** counts match the decisions recorded; empty state explains what the log is for.

### 5.11 Lender policy settings `/officer/settings/policy`
- Fields: policy cap (% of remaining capacity or absolute), safety buffer rule, min/max instalment, max weekly shift for fitted schedules, allowed tenor range.
- Show "Applies to new assessments from now; existing assessments keep the policy they were made under."
- **AC:** values validate (no negative, min ≤ max); saved policy is shown on the assessment screen.

### 5.12 Model card `/model-card` — NEW (§6.4)
- Sections: what is forecast (weekly net cash inflow), data used (period, number of borrowers, number of weeks, real vs synthetic badge), models compared (baseline(s), quantile model), metrics table, calibration chart, known limits, last evaluated date.
- **AC:** the real/synthetic badge is always present; if metrics are not yet available the page says so instead of showing placeholders as numbers.

### 5.13 Borrower Passport controls `/borrower/passport`
- Bangla-first. Field picker with grouped checkboxes (income summary, lean weeks, obligations, repayment history, identity basics). Raw files and PII are never selectable.
- Expiry picker (24 hours, 7 days, 30 days). **Create link** → shows link and large QR code, with copy and print. The link and QR are shown only once, right after creation: the server keeps only a hash of the token, so earlier links are listed without their QR.
- Active shares list: fields shared, created, expires, views, **Revoke** button.
- Access log per share: time and "viewed". Nothing about the viewer is stored. The page polls every 5 s so a lender's view appears live.
- Printable Passport (Bangla + English), print stylesheet.
- Note shown before sharing: "Revoking stops future access. Copies already downloaded cannot be recalled."
- **AC:** revoke takes effect on next load of the public page; printable view fits A4.

### 5.14 Public Passport `/p/#<token>`
- Lightweight page (target under 150 KB JS, fast on 3G). Header: "Shared by the borrower · expires 11 Dec 2026, 3:00 PM".
- Only selected fields; each figure shows provenance tag (no drill-down into raw rows).
- States: **valid**, **expired**, **revoked** ("The borrower has withdrawn access"; also shown when statement consent is withdrawn), **invalid** (unknown or missing token).
- Each successful load records one view, so the page loads the Passport once and never refetches on focus.
- `<meta name="robots" content="noindex, nofollow">`; no analytics scripts.
- **AC:** opens from a QR scan on Android and iOS; revoked state appears within one refresh after revoke.

### 5.15 Optional (Could): Usage and plan `/officer/usage`
Active borrowers, assessments this month, Passport verifications, and the cost under the proposed pricing (BDT 3 / active borrower / month, BDT 25–40 / assessment). Labelled "Pricing hypothesis". Helps the 30% business-model criterion during the demo. Build only after all Must items are stable.

---

## 6. Feature deep-dives

### 6.1 `TracedFigure` and the evidence drawer (core component)

Every displayed number that comes from data is rendered through one component:

```tsx
<TracedFigure value={9850} unit="BDT" provenance="observed" refs={[...]} label="Reconciled weekly income" />
```

- Renders the formatted value, a small provenance icon, and an underline affordance. Keyboard focusable, opens on Enter.
- Click opens the **EvidenceDrawer** (right side sheet on desktop, full-screen sheet on mobile) listing every `SourceRef` behind the figure, grouped by kind:
  - **Statement row** → `StatementPageViewer`: page image with the row(s) boxed (§6.1.1).
  - **Ledger entry** → `LedgerPhotoViewer`: photo with marker (§6.2).
  - **Declaration** → who declared, when, value.
  - **Model output** → inputs (each itself traceable), assumptions, model id and version, quantile used.
  - **Corrections** → original value, corrected value, by whom, when.

#### 6.1.1 Source-row highlighting — NEW

- **Recommended approach:** the backend renders each statement page to PNG at a fixed DPI and returns the page size in PDF points plus each row's bounding box from pdfplumber (`x0`, `top`, `x1`, `bottom`, measured from the page's top-left). This avoids handling password-protected PDFs in the browser.
- The frontend positions overlay boxes **in percentages** so they stay aligned at any zoom:
  `left = x0 / pageWidth`, `top = top / pageHeight`, `width = (x1 − x0) / pageWidth`, `height = (bottom − top) / pageHeight`.
- Highlight style: 2 px teal outline + 15% teal fill; multiple rows numbered 1, 2, 3 matching the list in the drawer.
- Viewer controls: zoom (fit width / 100% / 200%), scroll to first highlight on open, previous/next highlight.
- **Privacy mode:** backend also returns `piiBoxes` per page (names, phone numbers, account numbers); the frontend draws solid redaction boxes over them when privacy mode is on.
- **Round 1:** one pre-rendered synthetic statement PNG with hand-entered boxes in the fixture.
- **AC:** boxes align within 2 px at fit-width on a 1366 px screen; works for multi-page statements.

### 6.2 Halkhata photo evidence, without OCR — NEW

- **Layout:** split screen. Left: photo with pinch/scroll zoom and pan, rotate 90°. Right: entry form (date, amount, type: income / expense / credit given / repayment received, note).
- **Tap to mark:** officer may tap the line on the photo; store marker as normalised coordinates `{x: 0–1, y: 0–1}` so it survives resizing. Marker shows the entry number.
- **Fast entry:** keyboard-first on desktop (Enter saves row and starts the next, date carries over); numeric keypad on mobile (`inputmode="decimal"`); Bangla digits accepted and normalised.
- **List of entries** under the form; clicking an entry highlights its marker.
- On mobile, the layout stacks: photo on top (collapsible), form below.
- Every entry is tagged **Declared · from paper ledger**, never *Observed*. Tooltip: "A photo shows what was written, not that it is true."
- Future OCR (stretch): the same form, pre-filled, with each pre-filled field marked "Suggested — check against the photo". No UI change needed beyond that marker.
- **AC:** an officer can enter 15 lines from one photo in under 3 minutes on a laptop; ledger figures in the Evidence Map open the photo with the marker.

### 6.3 Making the AI visible (AI Integration, 15%)

Show the system's work where it happens:

| Where | What to show |
|---|---|
| Transactions table | Category, confidence (e.g. "High / 0.86"), reason ("Recurring payee, weekly cadence"), and that the officer can correct it. |
| Reconciliation | Match score and the specific clues used. |
| Forecast | Quantile band, baseline comparison toggle, horizon uncertainty zones. |
| Affordability | Which quantile is used and why ("P25 = cautious estimate"). |
| Alerts | The rule that fired, threshold and the data window. |
| Ask CreditLens (Schedule screen) | The officer's question, how many profile facts Gemini read, any loan terms our engine calculated for it ("Tried loan terms: …"), the answer sentence by sentence with the facts each one cites, "Checker: 3 of 3 sentences verified", and proof of the call ("Live call · model · 1.1 s · 121 tokens"). Labelled "AI-written". No suggested questions and no stored answers. |
| Model card | Metrics versus baseline and calibration. |

Copy rules: never write "risk score", "creditworthy", "will default", "probability of default" or "AI decided". Use "estimated capacity", "repayment-pressure weeks", "evidence", "recommendation", "the officer decides".

### 6.4 Model card page — NEW

Content blocks:

1. **What we forecast:** weekly business income, 1–12 week horizons; 13–52 weeks only as illustrative scenarios.
2. **Data:** period, borrowers, weeks, share real vs synthetic (badge), how held-out weeks were chosen.
3. **Models:** baseline(s) and quantile model, with version.
4. **Accuracy table:** error metric for each model per horizon bucket (1–4, 5–12), lower is better, best cell highlighted.
5. **Calibration chart:** for P25, P50, P75, target coverage vs observed coverage (e.g. "actual income was above P25 in 74% of held-out weeks; target 75%"). Bar or dot chart with a target line.
6. **Known limits:** short history, no annual seasonality from six months, cash earnings partly unobserved, synthetic borrowers not real-world validation.
7. **Last evaluated:** date and commit hash.
8. **Halkhata reader:** each reader's dataset test score (unseen writers) and, if measured, its result on the team-written ledger photos, stated as a small team sample, not a benchmark. Which reader is in use and which is the fallback. The formats it was not trained on (English digits, ৳, “/-”, words, crossed-out numbers) and that decimals are not supported.

Data arrives from the backend as one JSON document (§8.2), written once by `python -m eval.run` (`backend/eval/README.md`). Without it the page shows "Evaluation pending" for each metric. A sixth table reports repayment-pressure weeks caught (recall) and correct flags (precision) for the P25 rule against the recent-median baseline.

### 6.5 Officer override log — NEW

Reason codes (initial set, editable in one constants file):

| Code | Label (EN) | Label (BN) |
|---|---|---|
| `EVIDENCE_INCOMPLETE` | Evidence incomplete | প্রমাণ অসম্পূর্ণ |
| `FIELD_VISIT_FINDING` | Field visit finding | মাঠ পরিদর্শনের তথ্য |
| `POLICY_LIMIT` | Lender policy limit | প্রতিষ্ঠানের নীতিমালা |
| `BORROWER_REQUEST` | Borrower request | ঋণগ্রহীতার অনুরোধ |
| `OTHER_OBLIGATIONS` | Other obligations found | অন্যান্য দায় পাওয়া গেছে |
| `OTHER` | Other (explain) | অন্যান্য (ব্যাখ্যা করুন) |

Bangla labels must be reviewed by a native speaker on the team before Demo Day.

### 6.6 Live new-week demo — NEW

Flow on stage:

1. Officer opens Rina's **Alerts** tab, clicks **Add new week**, uploads the prepared statement for the next week.
2. Upload progress → parse summary (rows, date range).
3. **"What changed"** panel animates in, each line traceable:
   - Lean-week map: "Week of 14 Dec now projected lean (P50 down 22%)"
   - Affordability: "Recommended max instalment 1,500 → 1,100 BDT"
   - Schedule: "Pressure weeks on the fitted schedule 1 → 2"
   - Detected: "New recurring outflow of 700 BDT weekly to an unregistered payee (inferred, confirm)"
4. A Bangla alert card appears (also as a toast) with the reason and **View source rows** link that opens the drawer on the new rows.
5. Portfolio status chip for Rina changes from *Healthy* to *Alert* (once a decision exists, the new week's pressure week opens an alert).

Animation: 200–300 ms fades and number count-ups only; respect `prefers-reduced-motion`.
Backup: see §11.2 (scripted replay if live parsing fails).

### 6.7 Privacy mode — NEW

- Global React context `PrivacyProvider` with `enabled` flag; toggle in top bar and keyboard shortcut `Shift+P`. Default **on** during Demo Day.
- One masking utility used everywhere (never ad-hoc):
  - Names → first letter + asterisks per word: `Rina Begum` → `R*** B****`
  - Phone numbers → keep first 3 and last 2: `017******89`
  - Account / wallet / transaction IDs → last 4 only: `••••4821`
  - Free-text descriptions → run phone/ID regexes and mask matches.
- Applies to: tables, headers, charts' tooltips, drawer, statement page images (via `piiBoxes`), ledger photos (officer can draw redaction boxes when uploading; stored with the photo), override log, printable views and the Passport.
- A visible "Privacy mode on" pill in the top bar so viewers know data is masked.
- **AC:** with privacy mode on, a full click-through of the demo shows no unmasked name, phone or account number anywhere (test with a Playwright text scan, §13).

---

## 7. Visual design system

### 7.1 Tokens (matching the product brief)

| Token | Value | Use |
|---|---|---|
| `--brand` | `#007F78` | Primary actions, highlights, observed data |
| `--ink` | `#132B3A` | Headings, table headers |
| `--text` | `#253A47` | Body text |
| `--muted` | `#526875` | Secondary text |
| `--surface-tint` | `#EDF5F4` | Callouts, stat tiles |
| `--border` | `#D8E4E5` | Dividers, table rules |
| `--warn` | amber (pick an AA-contrast shade) | Watch status, declared data accent |
| `--alert` | red (AA) | Alert status, pressure weeks |

Fonts: Lato (Latin) and Noto Sans Bengali (Bangla) via `next/font`, both open-licence (OFL). Base size 15–16 px; Bangla line-height 1.6.

### 7.2 Provenance styles (never colour alone)

| Provenance | Visual | Icon | Label |
|---|---|---|---|
| Observed | Solid fill | file-check | Observed · bKash statement |
| Declared | Outline, amber accent | notebook-pen | Declared · ledger / borrower |
| Inferred | Dashed outline | sparkles or help-circle | Inferred · confirm |
| Forecast | Hatched / translucent band | trending-up | Forecast · P25 / P50 |
| Corrected | Small badge on any of the above | pencil | Corrected by officer |

### 7.3 Charts (Recharts)

- **Weekly cash flow:** stacked bars (in / out), lean weeks as shaded background bands, obligations line.
- **Forecast fan:** observed line → vertical "Today" rule → P25–P75 area + P50 line; horizon zones as background bands with labels; dashed baseline line when toggled.
- **Affordability waterfall:** floating bars built from cumulative sums; final bar highlighted.
- **Schedule comparison:** grouped bars (rigid vs fitted) with P25 capacity line; pressure weeks get a red marker above the bar.
- **Calibration:** dots for observed coverage per quantile with target tick marks.
- All charts: accessible table alternative ("View as table"), tooltips with provenance, BDT formatting, readable on a projector (min 12 px tick labels).

### 7.4 Formatting

- Currency: `BDT 12,000` in English using `Intl.NumberFormat('en-IN')` (lakh grouping: `18,00,000`); Bangla UI uses `Intl.NumberFormat('bn-BD')` (Bangla digits). One `formatBDT()` helper.
- Dates: `14 Dec 2026` (EN) / `bn-BD` locale (BN). Weeks shown as "Week of 14 Dec".
- Percentages one decimal at most.

### 7.5 Accessibility and responsiveness

- WCAG AA contrast; all interactive elements keyboard reachable; visible focus ring.
- Breakpoints: 360 px (phone), 768 px (tablet), 1280 px+ (dashboard). Officer screens fully usable at 1366×768 at 100% zoom.
- Touch targets ≥ 44 px on borrower and intake screens.

---

## 8. Data layer

### 8.1 Architecture

```
UI components
   │  (typed hooks: useBorrower, useEvidence, useForecast, ...)
   ▼
DataSource interface  ──►  MockDataSource  (static JSON fixtures; Round 1 and demo fallback)
                      └─►  HttpDataSource  (FastAPI; added from Dec 11, 12:00 PM)
```

- Selected by env var `NEXT_PUBLIC_DATA_SOURCE=mock|http` (and `NEXT_PUBLIC_API_BASE_URL`).
- TanStack Query for caching, retries and loading states once the HTTP adapter exists.
- Types shared in `frontend/lib/data/types.ts`; validate API responses with zod at the adapter boundary so contract drift fails loudly in development.
- No Next.js API routes or server actions at any stage: FastAPI is the only backend.

### 8.2 Core types (frontend view of the contract)

```ts
type Provenance = 'observed' | 'declared' | 'inferred' | 'forecast';

type SourceRef =
  | { kind: 'statement_row'; documentId: string; page: number; rowIndex: number;
      bbox: [x0: number, top: number, x1: number, bottom: number] }      // PDF points, top-left origin
  | { kind: 'ledger_entry'; photoId: string; entryId: string; marker?: { x: number; y: number } } // 0–1
  | { kind: 'declaration'; declarationId: string; declaredBy: 'borrower' | 'officer'; declaredAt: string }
  | { kind: 'model'; modelId: string; version: string; quantile?: 'p25' | 'p50' | 'p75';
      inputs: SourceRef[]; assumptions: string[] };

interface DocumentWarning { code: string; page?: number; rowIndex?: number }  // totals_mismatch, pii_name_not_found, balance_inconsistency, possible_duplicate
interface DocumentSummary { documentId: string; pageCount: number; rowCount: number;
  dateFrom: string; dateTo: string; warnings: DocumentWarning[] }

interface Correction { from: string; to: string; by: string; at: string; note?: string }

interface TracedValue {
  value: number; unit: 'BDT' | 'weeks' | 'percent' | 'count';
  provenance: Provenance; refs: SourceRef[]; corrections?: Correction[];
}

type BorrowerStatus = 'healthy' | 'watch' | 'alert' | 'stale' | 'insufficient_evidence' | 'new';

interface BorrowerSummary {
  id: string; name: string; occupation: string; area: string;
  status: BorrowerStatus; lastUpdated: string;
  daysSinceUpdate: number; // server-derived: Dhaka today − lastUpdated
  openAlerts: number;
  nextInstalment?: { date: string; amount: number }; leanWeeksNext4: number;
  synthetic: boolean;
}

interface Transaction {
  id: string; date: string; description: string; amount: number;
  direction: 'in' | 'out'; category: string;           // category is the effective one: latest correction, else the original
  categoryConfidence: number | null; categoryReason: string | null;
  provenance: Provenance; source: SourceRef;
  flags: ('possible_lender_payment' | 'balance_inconsistency' | 'possible_duplicate')[];
  corrections: Correction[];                           // oldest first, [] when none
}

interface LedgerPhoto { id: string; width: number; height: number; takenAt: string; synthetic: boolean;
  url?: string }   // uploaded pages only (API path, stored without EXIF); seeded pages have none and are drawn as a labelled AI-generated placeholder

interface LedgerEntry { id: string; photoId: string; n: number;   // line number on the page
  date: string; amount: number;
  type: 'income' | 'expense' | 'credit_given' | 'repayment_received';
  note: string | null; marker: { x: number; y: number };          // 0–1 of the photo
  provenance: 'declared';                                          // never observed: a photo shows what was written
  reading?: { text: string; confidence: number; model: string } | null }  // what the digit model read; amount is what the officer confirmed

interface Ledger { photos: LedgerPhoto[]; entries: LedgerEntry[] }

interface LedgerRead {               // POST /ledger/photos/{id}/read; nothing is saved
  text: string; value: number | null; // '' / null when no digits were found
  confidence: number;                 // the weakest digit's, 0–1 (bangla_amounts: also low when a digit may be missing)
  digits: { digit: number; confidence: number; box: number[] }[];  // left to right; box 0–1 of the officer's box (bangla_amounts: full height)
  model: { name: string; testAccuracy: number } }                  // name 'bangla_amounts' (whole amount; testAccuracy = synthetic amounts read exactly)
                                                                   // or 'bangla_digits' (fallback; single digits right), both on writers the model never saw

interface ReconCandidate {            // same amount and direction, dates at most 2 days apart; nothing merges by itself
  id: string;                         // "<ledger entry id>:<transaction id>"
  score: number; daysApart: number;   // score ranks candidates (0–1), it is not a probability
  reasons: { en: string; bn: string }[];
  digital: { id: string; date: string; amount: number; direction: 'in' | 'out'; description: string;
    provenance: 'observed'; source: SourceRef };
  ledger: { id: string; n: number; date: string; amount: number; type: LedgerEntry['type']; note: string | null;
    provenance: 'declared'; source: SourceRef };
  status: 'pending' | 'confirmed' | 'rejected'; decidedBy: string | null; decidedAt: string | null }

interface Reconciliation {
  candidates: ReconCandidate[];       // best first
  summary: {                          // over the ledger's dates; null when there are no ledger pages
    dateFrom: string; dateTo: string;
    digitalIncome: TracedValue;       // bKash business income, observed
    ledgerIncome: TracedValue;        // ledger lines of type income, declared
    confirmedDuplicates: TracedValue; // positive; only confirmed matches whose bKash row is inside the dates
    reconciledIncome: TracedValue;    // digital + ledger − confirmed duplicates, inferred
  } | null }

interface Declaration { id: string; borrowerId: string;
  kind: 'household_expense' | 'business_expense' | 'obligation' | 'other_income';
  amount: number; frequency: 'weekly' | 'monthly';
  lender?: string; remainingInstalments?: number;     // obligation only
  earner?: 'spouse' | 'child' | 'parent' | 'other';   // other_income only: a role, never a name
  source?: 'wage' | 'remittance' | 'allowance' | 'other'; // other_income only; a declared remittance is never added to observed remittances
  declaredBy: 'borrower' | 'officer'; declaredAt: string }

interface StatementPage { documentId: string; page: number;
  imageUrl: string;   // relative to the API base; the masked image by default, append `?masked=false` for the raw one (never in privacy mode)
  widthPt: number; heightPt: number; piiBoxes: [number, number, number, number][] }

interface WeeklyPoint { weekStart: string; inflow: TracedValue; outflow: TracedValue;
  net: TracedValue; lean: boolean }   // lean: business income below 80% of the median week

interface MonthlyPoint { monthStart: string; inflow: TracedValue; outflow: TracedValue; net: TracedValue }

interface EvidenceMap {
  dateFrom: string | null; dateTo: string | null; weeksOfRecords: number;
  leanThreshold: number | null;                        // BDT; 80% of the median weekly business income
  coverage: { observed: number; declared: number } | null;  // shares of weekly income, 0–1; no unknown share until ledger data exists
  weekly: WeeklyPoint[];                               // complete Mon–Sun weeks only
  monthly: MonthlyPoint[];                             // calendar months fully inside the records
  summary: { avgWeeklyIncome: TracedValue | null; volatility: TracedValue | null;  // volatility in percent
    leanWeeks: TracedValue | null; obligations: TracedValue | null } }  // each null when it cannot be computed

interface ForecastPoint { weekStart: string; horizon: number;
  p25: number; p50: number; p75: number;       // BDT
  baseline: number; baselineSeasonal?: number | null;  // recent median; seasonal naive when available (BDT)
  zone: 'actionable' | 'higher_uncertainty' | 'illustrative';  // weeks 1–4 / 5–12 / 13+
  band: 'empirical' | 'insufficient_residuals';
  provenance: 'forecast' }

interface ForecastResponse { historyWeeks: number; model: { id: string; version: string };
  history: { weekStart: string; value: number; provenance: 'observed' }[];  // complete weeks of business income, BDT
  points: ForecastPoint[] }

interface PolicySettings { version: string;           // 'default-1' until the first PUT, then 'v1', 'v2', ...
  createdAt: string | null;                           // null for the built-in defaults
  bufferPct: number; capPct: number; capAbs: number | null;   // pct 0–1; BDT
  minInstalment: number; maxInstalment: number; maxWeeklyShift: number;  // BDT
  tenorMinWeeks: number; tenorMaxWeeks: number }

interface Affordability {
  status: 'ok' | 'insufficient_evidence';
  message?: string;                         // when insufficient: "Insufficient evidence to estimate repayment capacity."
  missing?: string[];                       // when insufficient
  steps?: { key: string; label: string; kind: 'start' | 'plus' | 'minus' | 'subtotal' | 'cap' | 'result';
    value: TracedValue; note?: string }[];  // waterfall order
  recommendedMaxInstalment?: TracedValue;
  instalmentLines?: { lender: string; weeklyAmount: number; provenance: 'observed' | 'declared';
    excluded: boolean; reason?: string }[];  // existing instalments, one line per lender
  policyVersion: string;
}

interface ScheduleOption { kind: 'rigid' | 'fitted';
  weeks: { weekStart: string; instalment: number; capacityP25: number; pressure: boolean }[];
  totals: { principal: number; serviceCharge: number; totalRepayment: number; maturity: string };
  pressureWeeks: number }

interface ScheduleResult { feasible: boolean; rigid: ScheduleOption; fitted?: ScheduleOption;
  constraints: string[];
  message?: string;        // when not feasible: "No schedule within lender limits avoids pressure weeks. …"
  policyVersion: string }
// capacityP25 = that week's P25 business income minus the affordability deductions (expenses, instalments, buffer).
// fitted is absent when the equal instalment already breaks the lender's min or max instalment.

interface Alert {                    // computed on each request, not stored; text from templates over computed facts
  id: string;                         // "<type>:<triggeredAt>"
  type: 'pressure_week' | 'stale_records';   // falling inflows, new recurring debt, missed instalment: not built
  triggeredAt: string;                // date
  message: { en: string; bn: string };
  rule: { en: string; bn: string };   // the rule that fired, with threshold and window
  facts: { en: string; bn: string }[];
  refs: SourceRef[];                  // at least one
  weeks?: { weekStart: string; instalment: number; capacityP25: number }[] }  // pressure_week only

// Ask CreditLens: Gemini reads the whole computed profile and answers live; our engine computes every figure and our
// checker verifies each sentence. Nothing is stored.
interface AskRequest { question: string;      // 1–300 characters; names, phone and account numbers are masked before Gemini
  lang: 'en' | 'bn';                          // language of the answer sentences
  loan: { principal: number; serviceCharge: number; tenorWeeks: number } }   // the loan on the Schedule screen
interface AskFact { id: string;               // "f1", "f2", …; f0 is always the loan under assessment
  text: { en: string; bn: string } }          // built by our code from engine output, never by the LLM
interface AskToolCall { name: 'try_loan_terms';   // other loan terms the question asked about
  label: { en: string; bn: string };          // e.g. "Tried loan terms: principal BDT 30,000, 46 weeks"
  factIds: string[] }                          // facts this call produced
interface AskAnswer {
  status: 'verified' | 'unverified' | 'declined';
  // verified: every sentence passed the checker. unverified: the answer was rejected twice, sentences is empty,
  //   reason says why, facts still show. declined: the question is outside this borrower's assessment; sentences
  //   hold Gemini's own words.
  reason?: 'UNCITED_SENTENCE' | 'UNKNOWN_FACT' | 'UNKNOWN_NUMBER' | 'NUMBER_WORD' | 'BANNED_PHRASE' | 'WRONG_LANGUAGE' | 'NO_ANSWER';
  lang: 'en' | 'bn';
  sentences: { text: string; factIds: string[] }[];   // in `lang`; a sentence with a figure cites at least one fact
  facts: AskFact[];                           // the whole profile Gemini was given, then facts from tool calls
  toolCalls: AskToolCall[];
  checks: { sentences: number; verified: number };
  model: string;                              // the model that wrote the answer, e.g. "gemini-3.5-flash-lite"
  latencyMs: number;                          // all Gemini calls for this answer
  tokens: number | null;
  answeredAt: string }                        // ISO datetime

interface ChangeLine {                 // "What changed" after the new week; demo controls only
  key: 'records' | 'recommended' | 'capacity' | 'pressure';   // 'pressure' only when a schedule is agreed
  area: { en: string; bn: string }; before: { en: string; bn: string }; after: { en: string; bn: string };
  tone: 'info' | 'warning' | 'critical' | 'positive';
  refs: SourceRef[];                   // at least one
  value: number | null; unit: 'BDT' | 'count' | 'weeks';      // the new figure, for the evidence drawer
}
interface WeekReplay { document: DocumentSummary; changes: ChangeLine[] }

interface Decision { id: string; borrowerId: string; at: string; officer: string;
  loan: { principal: number; serviceCharge: number; tenorWeeks: number };   // the loan the officer assessed
  recommendation?: { amount: number; instalment: number; schedule: 'rigid' | 'fitted' };  // computed server-side
                                                     // (amount = principal, instalment = recommended maximum);
                                                     // absent when evidence was insufficient
  outcome: 'approve' | 'modify' | 'decline';
  final?: { amount: number; instalment: number; schedule: 'rigid' | 'fitted' };  // modify only
  reasonCode?: string; reasonText?: string;          // required for modify and decline, and for an approve above the recommended maximum
  isOverride: boolean;                               // outcome !== 'approve', or an approve above the recommended maximum
  policyVersion: string }

type PassportField = 'income' | 'lean' | 'obligations' | 'history' | 'identity';
// Never carries the token; only the create response does, once. The server stores sha256(token).
interface PassportShare { id: string; fields: PassportField[]; createdAt: string; expiresAt: string;
  revokedAt: string | null; status: 'active' | 'expired' | 'revoked'; views: number;
  accessLog: { at: string }[] }                       // newest first; nothing about the viewer
interface PassportShareCreated extends PassportShare { token: string }  // 128-bit, URL-safe
// What a lender sees: summary figures with provenance, no rows, no phone or account numbers.
interface PublicPassport { synthetic: boolean; sharedAt: string; expiresAt: string; asOf: string | null;
  figures: { id: PassportField; provenance: 'observed' | 'declared' | 'inferred';
    value?: number | null;        // BDT a week (income, obligations) or a week count (lean, history); null = no records
    unit?: 'BDT' | 'weeks' | null; of?: number | null;   // of = weeks of records
    name?: string; area?: string }[] }                   // identity only, when the borrower chose it

// Synthetic evaluation only (backend/eval/results.json). evaluatedAt null = pending: show no numbers.
interface ModelCard { synthetic: boolean; evaluatedAt: string | null; commit: string | null;
  engineClean: boolean | null;              // false = app/engine had uncommitted changes at the run
  seeds: [number, number] | null;           // first and last pre-registered eval seed
  borrowers: number; weeks: number; forecastPoints: number; dataStart: string | null; dataEnd: string | null;
  models: { id: 'recent_median' | 'seasonal_naive_event' | 'residual_quantile_p50'; kind: 'baseline' | 'quantile'; version?: string }[];
  accuracy: { modelId: string; horizon: '1-4' | '5-12'; metric: 'mae_bdt'; value: number }[];
  // share of held-out weeks with actual income ABOVE the quantile (0–1): target 0.75 / 0.5 / 0.25
  calibration: { quantile: 'p25' | 'p50' | 'p75'; target: number; observed: number }[];
  pressure: { rule: 'p25' | 'recent_median'; horizon: '1-4' | '5-12'; recall: number | null; precision: number | null;
    pressureWeeks: number; flaggedWeeks: number }[];    // model names, notes and limits are page text (EN/BN)
  // halkhata reader: dataset scores (models/*.json) and the team-written photo test (models/halkhata_real_test.json)
  ledgerReader?: { evaluatedAt: string | null;           // photo test date; null = not measured, show "Evaluation pending"
    pages: number; amounts: number;
    readers: { model: 'bangla_amounts' | 'bangla_digits'; inUse: boolean;
      testUnit: 'amount' | 'digit'; test: number;          // share read exactly by writers the model never saw (synthetic amounts / single digits)
      realExact: number | null; realConfident: number | null; realConfidentRight: number | null }[] } | null }  // null = no reader model
```

### 8.3 Endpoints the frontend expects (proposed; backend owns the final shape)

Written here as documentation only; agree with the backend team on Dec 11.

| Method | Path | Used by |
|---|---|---|
| GET | `/borrowers` | Portfolio |
| GET | `/borrowers/{id}` | Profile header |
| POST | `/borrowers/{id}/consent` | Intake. Body `{ scope: 'statements' \| 'ledger' \| 'passport', givenBy: 'borrower' \| 'officer' }`; 201 `{ id, scope, givenBy, givenAt }` |
| DELETE | `/borrowers/{id}/consent/{scope}` | Revoke. Sets `revokedAt` on active consents of that scope; 204. Revoking `statements` stops forecast and affordability from using stored statements (they return insufficient evidence with "Statement consent was withdrawn"); nothing is deleted. Errors: `BORROWER_NOT_FOUND` 404, `CONSENT_NOT_FOUND` 404 (no active consent of that scope) |
| POST | `/borrowers/{id}/documents` (multipart, optional password) | Statement upload. Fields `file`, optional `password`; 201 `DocumentSummary`. Errors: `CONSENT_REQUIRED` 403, `FILE_TOO_LARGE` 413, `UNSUPPORTED_FILE` 415, `DUPLICATE_DOCUMENT` 409 (`details.documentId`), `PASSWORD_REQUIRED` / `WRONG_PASSWORD` / `UNREADABLE_PDF` / `UNRECOGNISED_LAYOUT` / `UNREADABLE_ROW` / `TOO_MANY_PAGES` / `RENDER_FAILED` 422 |
| GET | `/documents/{docId}/pages/{n}` | `StatementPage`: image URL, size, PII boxes. `PAGE_NOT_FOUND` 404 |
| GET | `/documents/{docId}/pages/{n}/image?masked=true` | PNG, `Cache-Control: no-store`. `masked=true` (default) serves the masked page, `masked=false` the raw one; masked never falls back to raw. `PAGE_NOT_FOUND` / `PAGE_IMAGE_NOT_FOUND` 404 |
| GET | `/borrowers/{id}/transactions` | Evidence table; plain `Transaction[]` ordered by date, document, page, row (empty without documents). Errors: `BORROWER_NOT_FOUND` 404 |
| PATCH | `/transactions/{txId}` | Recategorise. Body `{ category: <one of the fixed categories>, note?: string (max 500) }`; 200 updated `Transaction`. Appends a correction (from, to, by, at, note) and never overwrites the original; the same category again changes nothing. Forecast and affordability use the corrected category. Errors: `TRANSACTION_NOT_FOUND` 404, `VALIDATION_ERROR` 422 |
| GET | `/borrowers/{id}/ledger` | Intake ledger viewer, Evidence ledger card and drawer. 200 `Ledger`, entries ordered by date; `{ photos: [], entries: [] }` when there are none. Errors: `BORROWER_NOT_FOUND` 404, `CONSENT_WITHDRAWN` 403 once ledger consent is revoked (statement consent is separate) |
| POST | `/borrowers/{id}/ledger/photos` | Intake. Multipart `file` (JPEG, PNG or WebP, ≤ 10 MB); re-encoded without EXIF, longest side ≤ 2000 px. 201 `LedgerPhoto` with `url`. Errors: `BORROWER_NOT_FOUND` 404, `CONSENT_REQUIRED` 403 (ledger consent), `FILE_TOO_LARGE` 413, `UNSUPPORTED_FILE` 415 |
| GET | `/ledger/photos/{photoId}/image` | The stored JPEG, `Cache-Control: no-store`. Errors: `PHOTO_NOT_FOUND` 404, `CONSENT_WITHDRAWN` 403 |
| POST | `/ledger/photos/{photoId}/read` | Body `{ box: [x0, y0, x1, y1] }` (0–1). 200 `LedgerRead`; saves nothing. Errors: `PHOTO_NOT_FOUND` 404, `BAD_BOX` / `VALIDATION_ERROR` 422, `MODEL_UNAVAILABLE` 503 (no model file on the server; the officer types the amount) |
| POST | `/ledger/photos/{photoId}/entries` | Body `{ date, amount, type, note?, box, reading?: { text, confidence } }`. 201 `LedgerEntry`, always declared, `n` = next line on the photo, marker = box centre; `reading` is stored beside the officer's amount |
| POST | `/borrowers/{id}/declarations` | Expenses, obligations and other household income (body: `Declaration` without `id`, `borrowerId`, `declaredAt`; amount in BDT, at most 2 decimals; `lender` / `remainingInstalments` obligation only, `earner` / `source` other_income only, else `VALIDATION_ERROR` 422); 201 `Declaration`. Append-only |
| GET | `/borrowers/{id}/declarations` | Declarations, oldest first |
| GET | `/borrowers/{id}/evidence-map` | `EvidenceMap`: weekly chart, monthly totals, summary figures, coverage. A week is lean when its business income is below 80% of the median week. 200 with `weeksOfRecords: 0` and null summary values when there are no records |
| GET | `/borrowers/{id}/reconciliation` | Reconcile screen. 200 `Reconciliation`; `{ candidates: [], summary: null }` without ledger pages. Errors: `BORROWER_NOT_FOUND` 404, `CONSENT_WITHDRAWN` 403 (ledger or statement consent revoked) |
| POST | `/reconciliation/{matchId}` | Body `{ action: 'confirm' \| 'reject' \| 'undo' }`; 200 the whole `Reconciliation`. Append-only officer actions; the latest per match is its status (`undo` → pending). Skip is client-only. Errors: `MATCH_NOT_FOUND` 404, `ALREADY_MATCHED` 409 (`details.matchId`: the bKash row or ledger line is already confirmed in another match), `VALIDATION_ERROR` 422 |
| GET | `/borrowers/{id}/forecast` | Fan chart; 200 `ForecastResponse`. Under 8 complete weeks of records: `INSUFFICIENT_EVIDENCE` 422 with `details.missing` |
| GET | `/borrowers/{id}/affordability` | Waterfall / insufficient evidence (200 with `status: 'insufficient_evidence'`, not an error) |
| GET | `/borrowers/{id}/schedule?principal=&serviceCharge=&tenorWeeks=` | Rigid vs fitted; 200 `ScheduleResult`. Amounts in BDT; first instalment is the Monday after today. Lender policy supplies min/max instalment and max weekly shift. Errors: `BORROWER_NOT_FOUND` 404, `INSUFFICIENT_EVIDENCE` 422 with `details.missing` (same rules as affordability), `VALIDATION_ERROR` 422 (missing terms, principal ≤ 0, tenor outside the policy range) |
| POST | `/borrowers/{id}/decisions` | Decision form. Body `{ loan: {principal, serviceCharge, tenorWeeks}, outcome, final?, reasonCode?, reasonText?, officer }`; 201 `Decision`. The server computes `recommendation` (a client-sent one is refused). Modify and Decline need `reasonCode` (§6.5 codes) and `reasonText` of 10–500 characters; `final` with Modify only. Approve without enough evidence → `INSUFFICIENT_EVIDENCE` 422 (Modify and Decline still allowed). Append-only: no update or delete. Errors: `BORROWER_NOT_FOUND` 404, `VALIDATION_ERROR` 422 (including tenor outside policy) |
| GET | `/decisions/overrides` | Override log: every `Decision`, newest first; `isOverride` marks those that differ from the recommendation |
| GET | `/borrowers/{id}/alerts` | Alerts tab. 200 `Alert[]`: `pressure_week` when an instalment agreed in the latest Approve/Modify decision is above that week's P25 repayment capacity in the next 4 weeks (the agreed weekly schedule is stored with the decision); `stale_records` when the newest statement row is over 14 days old. Errors: `BORROWER_NOT_FOUND` 404, `CONSENT_WITHDRAWN` 403 (statement consent) |
| POST | `/borrowers/{id}/ask` | Ask CreditLens panel (Schedule screen). Body `AskRequest`; 200 `AskAnswer`. Every request calls Gemini live with the borrower's computed profile; nothing is stored. Errors: `BORROWER_NOT_FOUND` 404, `VALIDATION_ERROR` 422, `AI_UNAVAILABLE` 503 (no key configured, too many questions in a minute, or Gemini failed) |
| GET/PUT | `/policy` | Policy settings. GET returns the latest `PolicySettings` (defaults if none stored); PUT appends a new version (body: `PolicySettings` without `version`, `createdAt`; min ≤ max, else `VALIDATION_ERROR` 422) and applies to new assessments only |
| POST | `/borrowers/{id}/passport/shares` | Body `{ fields: PassportField[] (1+, no repeats), expiresIn: '24h' \| '7d' \| '30d' }`; 201 `PassportShareCreated`. Errors: `BORROWER_NOT_FOUND` 404, `VALIDATION_ERROR` 422 |
| GET | `/borrowers/{id}/passport/shares` | 200 `PassportShare[]`, newest first, no tokens |
| DELETE | `/passport/shares/{shareId}` | Revoke; 200 `PassportShare`. Revoking twice keeps the first time. `SHARE_NOT_FOUND` 404 |
| POST | `/p/view` | Public Passport. Body `{ token }` (max 64 chars): POST keeps the token out of URLs and access logs, and a view is recorded. 200 `PublicPassport`. Errors: `PASSPORT_NOT_FOUND` 404, `PASSPORT_REVOKED` 410, `PASSPORT_EXPIRED` 410, `CONSENT_WITHDRAWN` 403 (statement consent) |
| GET | `/model-card` | Model card. 200 `ModelCard` from `backend/eval/results.json`; without that file, a pending card (`evaluatedAt: null`, empty `accuracy`/`calibration`/`pressure`). `ledgerReader` from `backend/models/` (counts only, written by `train_digits/eval_photos.py`). No borrower data, public |
| POST | `/demo/replay-week` → `WeekReplay` · POST `/demo/reset` → `{ borrowers }` | Demo controls. 404 unless the API has `DEMO_CONTROLS=1`. Replay adds Rina's prepared synthetic week (the 17th, held back by the seed) through the parser; `WEEK_ALREADY_ADDED` 409 the second time, `DEMO_NOT_SEEDED` 409 without her statement. Reset deletes every row and loads the seed again. |

With statement consent withdrawn, the transactions, evidence-map, page and image endpoints and PATCH return `CONSENT_WITHDRAWN` 403 ("Statement consent was withdrawn.").

Error shape expected: `{ "error": { "code": "INSUFFICIENT_EVIDENCE", "message": "...", "details": {...} } }`. Frontend maps known codes to friendly bilingual messages.

---

## 9. Internationalisation (Bangla / English)

- Lightweight in-house i18n (context + `useT()` + `en.json` / `bn.json`). Works with static export; no locale routing needed.
- Language toggle persists in `localStorage` (wrapped in try/catch; default English for officer screens, Bangla for borrower and Passport screens).
- No hard-coded user-facing strings in components; CI check fails if a key is missing in either dictionary.
- Ask CreditLens answers come from the backend, written live by the LLM in the officer's language. The frontend never sends prompts and never generates text itself.
- A Bangla-speaking team member reviews every Bangla string before Dec 19.

---

## 10. Build plan (Dec 11 – Dec 21)

Aligned with the brief's milestones. Each day has at least one meaningful, separately committed task per frontend developer. Commit small (one component or screen per commit), from your own account, with clear messages.

| Day | Frontend work | Brief milestone |
|---|---|---|
| **Fri Dec 11** (from 12:00 PM) | Agree contract with backend; add `HttpDataSource`, zod schemas, TanStack Query; CI (lint, typecheck, build); remove `output: 'export'` if switching to standard Vercel deploy. | Parser, transactions, categorisation, reconciliation, ledger photo, Evidence Map |
| **Sat Dec 12** | Intake: consent, statement upload with password flow, declarations forms. Halkhata split-screen entry (photo viewer, markers, fast entry). | ″ |
| **Sun Dec 13** | Evidence Map chart, transactions table (confidence, reasons, corrections), `TracedFigure`, EvidenceDrawer, `StatementPageViewer` with highlights, `LedgerPhotoViewer`. Reconciliation review screen. | ″ |
| **Mon Dec 14** | Forecast fan chart with baseline toggle and horizon zones; affordability waterfall; insufficient-evidence state; assumptions panel. | Forecast, affordability, schedule, dashboard, override log, model card |
| **Tue Dec 15** | Schedule comparison; decision form with override reasons; policy settings. | ″ |
| **Wed Dec 16** | Portfolio dashboard; override log panel; model card page (wired, "evaluation pending" state). **End-to-end checkpoint with seeded data.** | ″ (checkpoint) |
| **Thu Dec 17** | Passport controls, QR, access log, revoke; public Passport page (all four states); print stylesheet; Bangla explanation card with "Based on these facts". | Consent/Passport, early warnings, Bangla, privacy mode |
| **Fri Dec 18** | Alerts tab, "Add new week" flow and "What changed" panel; privacy mode everywhere incl. PII boxes and ledger redactions; demo controls page. | ″ |
| **Sat Dec 19** | **Frontend feature freeze.** Playwright demo-path test; privacy text scan; projector and phone pass; Bangla review; a11y fixes. Model card fills in as evaluation lands. | Freeze, evaluate |
| **Sun Dec 20** | Bug fixes only; three full demo rehearsals; record backup video; verify mock fallback build; README disclosure complete. Build window closes 11:59 PM. | Rehearse, backup recording |
| **Mon Dec 21** | 10:00–12:30 setup and UI polish only; final smoke test; **2:00 PM code freeze**. | Demo Day |

Priority if time runs short (cut from the bottom):

- **Must:** intake, Evidence Map + highlighting + ledger photo, reconciliation, assessment, schedule, decision, portfolio, privacy mode, new-week alert.
- **Should:** override log panel, model card, Passport with revoke, Bangla explanations.
- **Could:** usage/pricing screen, printable Passport polish, animations.

---

## 11. Demo Day readiness

### 11.1 Eight-minute live demo path (frontend view)

| Time | Screen | Beat |
|---|---|---|
| 0:00–0:40 | Portfolio | Privacy mode on. Statuses, one stale borrower, one alert. Open Rina. |
| 0:40–2:00 | Evidence Map | Click income figure → statement row highlighted. Click ledger figure → halkhata photo with marker. Point out provenance tags. |
| 2:00–2:40 | Reconciliation | Confirm the duplicate; reconciled estimate updates. |
| 2:40–3:40 | Assessment | Fan chart vs baseline, horizons; waterfall to recommended instalment. |
| 3:40–4:30 | Schedule | Default loan (BDT 20,000, 16 weeks) fits with no pressure weeks. Change the principal to 30,000 and the service charge to 3,600 (changing only the principal shows nothing): rigid 16 pressure weeks vs fitted 1, total and maturity unchanged, and the screen says no schedule within lender limits avoids them all. Set it back to 20,000 + 2,400 before the Decision. |
| 4:30–5:10 | Decision + override log | Modify with reason; show it in the log. |
| 5:10–6:10 | Alerts | Record Rina's decision first (Add new week stays off until she has one). Then upload next week live; "What changed"; Bangla alert with source rows. Then go back to Schedule and set 19,000 + 2,280: rigid 1 pressure week, fitted 0. |
| 6:10–7:20 | Passport | QR on screen; judges scan; access log updates; revoke; judges refresh. |
| 7:20–8:00 | Model card | Accuracy vs baseline and calibration; real vs synthetic stated plainly. |

### 11.2 Demo controls (`/demo`, demo builds only)

- **Reset demo state** (calls `/demo/reset`): restores seeded borrowers, clears shares and decisions. Asks for a second click first.
- **Replay new week** (calls `/demo/replay-week`): applies the prepared week server-side if a live upload fails.
- **Data source switch:** shows whether the app is on `http` or `mock`.
- Hidden from navigation; reachable by URL (`/demo`).

### 11.3 Fallbacks

| Risk | Fallback |
|---|---|
| Venue Wi-Fi fails | Phone hotspot; backend and frontend deployed publicly so judges' phones reach the Passport over mobile data. |
| Backend down | Frontend build with `NEXT_PUBLIC_DATA_SOURCE=mock` running locally, fixtures mirroring the seeded demo (label stays "synthetic"). |
| Live upload/parse fails | "Replay new week" demo control. |
| LLM unavailable | The backend tries a second Gemini model, then the panel says AI is not available. Every other screen works without the LLM. |
| Projector resolution | Tested at 1366×768 and 1920×1080; browser zoom 100%/110% preset noted in the run sheet. |
| QR not scanning | QR at least ~250 px on screen, high contrast, plus a short link printed below it. |
| Everything fails | Backup screen recording from Dec 20. |

---

## 12. Repository, tooling and README

```
/                         (public repo, created ≥ Nov 25, MIT licence)
├─ README.md              overview, run instructions, AI and tool disclosure
├─ LICENSE                MIT
├─ docs/                  FRONTEND.md, product brief, API contract
├─ frontend/
│  ├─ app/                routes (§4)
│  ├─ components/
│  │  ├─ evidence/        TracedFigure, EvidenceDrawer, StatementPageViewer, LedgerPhotoViewer
│  │  ├─ charts/          CashFlowChart, ForecastFan, AffordabilityWaterfall, ScheduleCompare, CalibrationChart
│  │  ├─ intake/          ConsentForm, StatementUpload, LedgerEntrySplit, DeclarationsForm
│  │  ├─ passport/        FieldPicker, ShareCard, AccessLog, PublicPassport
│  │  ├─ privacy/         PrivacyProvider, Masked
│  │  └─ ui/              shadcn components
│  ├─ lib/
│  │  ├─ data/            types.ts, source.ts, mock/, http/ (http/ only from Dec 11)
│  │  ├─ i18n/            en.json, bn.json, useT.ts
│  │  ├─ format.ts        formatBDT, formatDate
│  │  └─ mask.ts          maskName, maskPhone, maskId, maskText
│  ├─ mocks/fixtures/     synthetic JSON
│  ├─ public/mock/        synthetic statement page PNG, team-made halkhata photo
│  └─ tests/              Playwright
└─ backend/               (from Dec 11, 12:00 PM)
```

**Tooling:** pnpm or npm (pick one), ESLint, Prettier, TypeScript `strict`, Playwright. GitHub Actions: lint, typecheck, build, Playwright against mock data on every push.

**`.gitignore` must exclude:** `.env*`, any `data/private/`, real statements, real ledger photos, exported reports. Never commit real borrower data; the public repo is public.

**README disclosure table (keep current):**

| Item | Type | Where used |
|---|---|---|
| Next.js, React, Tailwind, shadcn/ui, Recharts, lucide-react, qrcode.react, TanStack Query, zod, Playwright | Open-source libraries | Frontend |
| Lato, Noto Sans Bengali | Open-licence fonts (OFL) | UI type |
| Google Gemini API | Outside API | Backend; Ask CreditLens answers, written live |
| AI coding / writing assistants the team used (name each) | AI tools | e.g. code assistance, this specification |
| Any AI-generated images | AI-generated media | Labelled in UI |

---

## 13. Testing and quality checks

- **Playwright demo-path test:** runs §11.1 end to end on mock data (and on http data from Dec 16). Must pass before every rehearsal.
- **Privacy scan test:** with privacy mode on, crawl every demo screen and fail if any fixture name, phone or account number appears in page text.
- **Contract tests:** zod parse of every endpoint response in development; fail on unknown shapes.
- **States review:** for each screen, check loading, empty, error, stale and insufficient-evidence states exist.
- **Device pass:** 360 px Android Chrome, iOS Safari (Passport), 1366×768 and 1920×1080 laptop/projector.
- **Lighthouse on `/p/[token]`:** mobile performance ≥ 85.
- **Copy review:** no banned terms (§6.3); Bangla strings reviewed.

---

## 14. Definition of done (frontend)

- [ ] All Must screens built, wired to FastAPI, with all states.
- [ ] Every number on officer screens opens its evidence; provenance readable without colour.
- [ ] Statement highlighting aligned; ledger photo markers working on phone and laptop.
- [ ] New-week flow works live and via replay.
- [ ] Privacy mode masks everything, verified by the scan test.
- [ ] Model card shows real evaluation results or says "pending"; real vs synthetic labelled.
- [ ] Passport share, scan, access log and revoke work on a judge's phone over mobile data.
- [ ] Playwright demo path green; mock fallback build tested.
- [ ] README disclosure complete; MIT licence present; no private data in repo.
- [ ] Commits on at least 8 of 10 build days from each coding member's own account.

---

## 15. Open questions

1. Are frontend-only commits allowed on Dec 6–10? (Ask organisers; default: no.)
2. Will the backend serve rendered statement page images and PII boxes (recommended), or should the frontend render PDFs with pdf.js?
3. Which forecast error metric goes on the model card (e.g. MAE in BDT, or a scaled error), and which quantile loss/coverage figures?
4. Final list of reason codes and Passport fields: confirm with someone who has MFI field experience if possible.
5. Is there reliable internet at the venue, and can judges' phones reach a public URL? Plan as if not.
