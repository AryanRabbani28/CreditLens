# 0001: How to add AI to the live product

Status: **option A is built** (Ask CreditLens, pushed 19 Dec 2026); **option C is built** and merged to `main` (20 Dec 2026)

## Why this matters

AI Integration is 15% of the Demo Day score. `FRONTEND.md` §6.3 lists what to show for it. Everything on that list is built (category confidence and reasons, match scores, forecast quantiles and baselines, the alert rule, the model card) except one row: **Bangla explanations written by an LLM, with a "Based on these facts" list**. That row was cut and replaced by fixed templates (`backend/app/engine/text.py`), so the running product had no AI model in it when this note was first written. Ask CreditLens (Gemini) now fills that gap.

AI and ML code must be committed by **20 Dec, 11:59 PM**. Option C is only worth building if it does not put the working product at risk.

## Option A: LLM explanations in Bangla and English (built, as Ask CreditLens)

- The backend already computes the facts (instalment, pressure weeks, why an alert fired). An LLM turns them into a short explanation on the Alerts and Assessment screens.
- Under it: "Based on these facts" (the facts it was given), an "AI-written" label and a "Cached response" badge.
- Our own checks before anything is shown: every number in the text must match a computed fact, and banned words ("risk score", "will default", …) are rejected. If a check fails or the provider is down, the existing template text is shown, so the demo cannot break.
- Each answer is generated once and stored, so the whole demo needs only a few dozen calls.
- Fits `AGENTS.md` §2 as written: the LLM only rephrases facts and never produces a number or a recommendation.
- **Needs:** an API key from one provider (Claude, OpenAI or Gemini), set as an environment variable on Render. Never commit it. Mock mode serves saved responses.
- About half a day: pure `engine/explain.py` with tests first, an endpoint, the explanation card, the README disclosure.

### Provider and cost for option A

| Provider | Cost |
|---|---|
| Google Gemini | Has offered a free tier with usage limits, enough for a demo. Check the current terms at aistudio.google.com first. |
| Claude (Anthropic) or OpenAI | Paid in advance by card, usually with a small minimum top-up. Some new accounts get small free credits. |

- One short explanation costs a fraction of a cent. With saved answers the whole demo needs about 20–50 calls, well under one US dollar. The minimum top-up is the real cost.
- If the key stops working on Demo Day, saved explanations still show and anything new falls back to the template text.
- Cheapest path: ask the team whether anyone already has a key or credits; if not, try Gemini's free tier. Whoever creates the key keeps it private (Render environment variable and a local `.env`, never in the repo or a chat).
- The code can be built for any of these providers, so the build doesn't need to wait for the key.

### Change (21 Dec 2026): full profile, live answers only

The first version gave Gemini only what its tools returned, answered "should I approve?" and off-topic questions with fixed text, offered four fixed questions, and served a stored answer when the live call failed. In our own test, a question about income stability and lean weeks got an answer about something else, because those facts never reached the model. Now:

- Every question carries the whole computed profile (affordability, schedule, lean weeks, forecast, declarations, alerts, decisions, lender limits). Names, lender names, notes and statement rows are still left out.
- Gemini weighs strengths, concerns and weak evidence and writes every reply itself. It still never calculates a figure and never says approve or decline.
- There are no fixed questions or answers and nothing is stored. The cost is that a Gemini outage now shows "AI is not available" instead of an old answer; a second model is tried first.
- The checker still matches every figure to a cited fact. A rejected answer gets one correction, then is not shown.

This replaces the "Cached response", saved-answer and template-fallback points in option A above.

## Option B: a small classifier we train ourselves (free, no key)

- A text classifier (for example scikit-learn TF-IDF plus logistic regression) suggests a category for rows the rules leave as "Other". The officer confirms each suggestion, as with reconciliation.
- Small enough to run on Render's free plan. No outside service, no cost.
- **Weakness:** we only have synthetic data. If the training labels come from our own rules, the model just copies the rules. Judges are likely to ask "what was it trained on?"
- Bends the `AGENTS.md` §2 rule that the AI never changes facts, because a category changes the income figure. Even with officer confirmation, the team should agree to this first.

## Option C: a halkhata digit reader we train ourselves (free, no key)

The officer uploads a ledger photo on the Intake screen and draws a box around one amount. Our model reads it ("৬,৩৫০" becomes 6,350) with a confidence, and the officer confirms or edits it. The entry stays **declared**, is marked "read by model, confirmed by officer", keeps its position on the photo, and then flows into the Evidence Map and Reconciliation.

1. **Data:** public handwritten Bangla digits (for example NumtaDB) plus handwritten English digits. Check each licence first.
2. **Train:** a small CNN, on a laptop. The training script is committed.
3. **Export:** ONNX, small enough for Render's free plan.
4. **Read an amount:** clean the cropped box, split it into digits, skip commas, read each, join them. Tests first.
5. **Screen:** photo upload, the box, and the Confirm / Edit panel, in live and mock mode.
6. **Real test:** the team writes and photographs 10–20 pages by hand. Report the measured accuracy on the model card, next to the dataset test score.
7. **Paperwork:** README disclosure (dataset, libraries), `FRONTEND.md`, `schemas.py` and types.

- **Estimate:** 11–14 hours.
- **Rule change to agree on:** `AGENTS.md` §2 keeps AI away from numbers. Here the model only proposes one and nothing is saved until the officer confirms.
- **Privacy:** write no real names on the test pages.
- **Risks:** splitting touching or joined digits is the fragile part, and accuracy on real handwriting will be below the dataset score.
- **Where it is built:** on a separate branch. Merge into `main` only if it reads the team's test pages well and all checks pass. **Stop at 6 PM on 20 Dec** if it is not ready.

### Result (20 Dec 2026)

Splitting the box into digits was the weak point, as expected: on 27 amounts the team wrote on 3 phone photos, the digit reader read 16 exactly, and 10 of its misses were wrong digit counts (shadow, touching digits). So we added a second model that reads the whole box at once: a small CNN + BiLSTM trained with CTC on 120,000 synthetic amounts composed from BanglaLekha-Isolated digits (touching digits, commas, slant, ruled lines, shadows, blur, JPEG), with the same writer split. It reads 93.7% of synthetic amounts exactly in unseen handwriting, and **23 of the 27 real amounts** (9 of 9 on the shadowed page, where the digit reader got 2). It is now the main reader; the digit model stays as the fallback when the amount model is not installed. Taking whichever of the two is more confident scored 24/27, one box more, which is within noise on 27 samples, so we kept the simpler single model.

Limits: 27 amounts from 3 writers is a small sample, not a benchmark, and we saw those photos while designing the synthetic data. The officer still confirms every reading.

## Not recommended now

- **Reading a whole halkhata page with an outside vision model:** sends private data to an outside service and saves numbers nobody checked. Option C is different: our own model, one cropped amount at a time.
- **Replacing the forecast with LightGBM:** no real training data, and the evaluation was run once on purpose (`backend/eval/`). A new model needs a new, clearly labelled evaluation.
- **Running an open-source LLM ourselves:** Render's free plan has about 0.5 GB of memory, too little to load one, and small models write weak Bangla.

## Decision

- **A:** built by Aryan, commits `d56fa5e` and `c6ce50b`.
- **C:** Oishu wants to build it. The team still has to agree to the rule change above.
- **B:** not planned.
