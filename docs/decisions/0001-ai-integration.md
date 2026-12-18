# 0001: How to add AI to the live product

Status: **proposed, needs a team decision** (19 Dec 2026)

## Why this matters

AI Integration is 15% of the Demo Day score. `FRONTEND.md` §6.3 lists what to show for it. Everything on that list is built (category confidence and reasons, match scores, forecast quantiles and baselines, the alert rule, the model card) except one row: **Bangla explanations written by an LLM, with a "Based on these facts" list**. That row was cut and replaced by fixed templates (`backend/app/engine/text.py`), so the running product has no AI model in it today.

AI and ML code must be committed by **20 Dec, 11:59 PM**. There is time for one option, not two.

## Option A: LLM explanations in Bangla and English (recommended)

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

## Option B: a small classifier we train ourselves (free, no key)

- A text classifier (for example scikit-learn TF-IDF plus logistic regression) suggests a category for rows the rules leave as "Other". The officer confirms each suggestion, as with reconciliation.
- Small enough to run on Render's free plan. No outside service, no cost.
- **Weakness:** we only have synthetic data. If the training labels come from our own rules, the model just copies the rules. Judges are likely to ask "what was it trained on?"
- Bends the `AGENTS.md` §2 rule that the AI never changes facts, because a category changes the income figure. Even with officer confirmation, the team should agree to this first.

## Not recommended now

- **Reading halkhata photos with a vision model:** a large feature, no real photos, sends private data to an outside service, and it would produce numbers.
- **Replacing the forecast with LightGBM:** no real training data, and the evaluation was run once on purpose (`backend/eval/`). A new model needs a new, clearly labelled evaluation.
- **Running an open-source LLM ourselves:** Render's free plan has about 0.5 GB of memory, too little to load one, and small models write weak Bangla.

## Before either option

The live API (`creditlens-8hrm.onrender.com`) has been returning 502 since 18 Dec. It is on the Render account that created it. Fix that first: open the service, check Events and Logs, add `DEMO_CONTROLS=1`, then deploy the latest commit.

## Decision

_To be filled in by the team: A, B or neither, who builds it, and which provider (and whose key) if A._
