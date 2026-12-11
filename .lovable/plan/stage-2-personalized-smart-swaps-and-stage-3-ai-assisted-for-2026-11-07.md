# Stage 2 (Personalized Smart Swaps) and Stage 3 (AI-assisted Forecasting): Architecture and Phased Plan

This document is a plan only. Nothing gets implemented until it's approved. The current screens and look stay the same. Only the data behind the forecast and swap areas changes.

## 0. Current state

These facts were checked in the code:

- **No backend.** There's no Lovable Cloud and no database. All state lives in React memory, and a page reload resets it.
- `src/lib/snappi/data.ts`
  - `MERCHANTS` holds 7 merchants with fields `id, name, category, esg, e, s, g, description`. There are no sources and no dates.
  - `esgCategory`, `SNAPPIE_RATE` (HIGH €10, MEDIUM €20, LOW €30 per Snappie), `snappiesFor`, `TIERS`, `tierFor`, `BASE_SAVINGS`/`BASE_LOAN`.
  - `INITIAL_TRANSACTIONS` has 7 rows with fields `merchantId, amount, date` (the date is a label like "Today"), `method` and `isNew`.
  - `REWARDS`, `TREE_STAGES`/`treeStage`.
- `src/lib/snappi/store.tsx`
  - `computeScore` returns a spend-weighted average of merchant ESG × 10, blended with a made-up history (`HISTORY_WEIGHT`, `HISTORY_AVG`, `TARGET_INITIAL_SCORE = 742`).
  - `SnappiProvider` exposes `addPurchase`, `previewPurchase`, `redeem`, `reset`.
  - Some values are fixed offsets: `paymentsBalance`, `monthlySnappies`, `lifetimeSnappies`, `monthDelta`.
- `src/components/snappi/ai.tsx`
  - The fixed `SWAPS` list (2 items, including "GreenPower Grid", which isn't in `MERCHANTS`).
  - `AiProvider` with the `applied` list and the `monthEndDrop`, `alert` and `celebrate` flags.
  - `useForecast` builds the chart from fixed numbers: drop/spend/salary values plus a sine-wave wiggle.
  - UI: `ForecastPanel`, `ForecastToggle`, `SmartSwaps`, `SwapCard`, `SwapAlertSheet`, `CelebrateSheet`.
- **Where it's used:** `src/routes/index.tsx` (`HomePage`) and `src/components/snappi/Sheets.tsx` (the demo controls "Trigger Recommender Alert", "Simulate Month-End Drop", "Reset demo data").
- **Tests:** none exist.

The earlier audit found these problems: the "Tier-1" wording is false, a swap can't really "fix" the forecast, the Snappies multiplier is inconsistent, the day-30 number doesn't match the change shown, and the alert ignores swaps already applied.

## 1. Guiding principles

1. **Deterministic code is the authority.** Code alone computes every number shown: score, tier, rates, Snappies, euros and forecast values. AI only writes explanation text, and that text quotes numbers the code already computed.
2. **No made-up ESG claims.** Every ESG value used in a swap must come from a merchant rating with a source, a date and a confidence level. If there's no rating, there's no claim: the card shows "Not enough evidence" or isn't shown at all.
3. **A suggestion is not an action.** Accepting a swap records an intent ("Planned"). Nothing counts as done until a real later purchase at the suggested merchant matches it ("Verified"). Only verified swaps feed the score, and only through the normal purchase path, so nothing is counted twice.
4. **Projected and earned are kept apart.** Projected Snappies and savings are labelled "projected" and never added to balances.
5. **One shared calculation library.** Pure functions in `src/lib/snappi/engine/*` run the same way in the browser (demo mode) and on the server (Cloud mode).

## 2. Target architecture

```text
UI (unchanged look)
  HomePage -> ForecastPanel / SmartSwaps / SwapCard / sheets
        |  hooks: useRecommendations(), useForecastV2()
        v
Data source switch  ---- demo mode ---> in-browser synthetic data + engine (no network)
        |
        +--------------- cloud mode ---> server functions (createServerFn, signed in)
                                              |
                                  engine/* (pure, shared, versioned)
                                              |
                       Lovable Cloud database (row-level security per user)
                                              |
                       optional: AI Gateway (narration only, strict JSON in/out)
```

Proposed new modules (none exist today):

- `src/lib/snappi/engine/normalize.ts`: cleans up transactions and assigns categories.
- `src/lib/snappi/engine/esg.ts`: score, tier and evidence helpers, moved out of `store.tsx` without changing behaviour.
- `src/lib/snappi/engine/swaps/{candidates,eligibility,score,lifecycle}.ts`
- `src/lib/snappi/engine/forecast/{baseline,seasonal,scenario,intervals,backtest}.ts`
- `src/lib/snappi/engine/quality.ts`: data-quality checks.
- `src/lib/snappi/source.ts`: the switch between demo data and Cloud data.
- `src/server/snappi.functions.ts`: server functions with sign-in checks.
- `src/server/narrate.functions.ts`: optional AI explanations.

## 3. Stage 2: Personalized Smart Swaps

### 3.1 Transaction normalization and categories

- **Clean transaction format:** `{id, userId, merchantId|null, rawDescriptor, amountCents (integer), currency, bookedAt (ISO), method, categoryId, categorySource: 'merchant'|'rule'|'user'|'unknown', recurring: {groupId, cadence}|null}`.
- **Matching merchants:** first an exact merchant id, then an alias table (`merchant_aliases`, lower-cased descriptor patterns), otherwise `unknown`.
- **Categories:** a small fixed list (groceries, fashion, energy, fuel, coffee, electronics, travel, other), mapped from `MERCHANTS[].category`.
- **Detecting recurring payments:** at least 3 payments to the same merchant, gaps within 7, 30 or 365 days ± 20%, and amounts within ± 25%.
- **Fix:** replace text dates like "Today" with real timestamps. Demo data gets generated dates relative to now.

### 3.2 Merchant sustainability data and evidence

- `merchants`: `id, name, categoryId, active`
- `merchant_esg_ratings`: `merchantId, e, s, g, overall, methodVersion, sourceType ('curated_manual'|'self_reported'|'third_party'), sourceRef (URL/doc id), assessedAt, validUntil, confidence (0–1), reviewer`
- **Rules:**
  - Ratings older than `validUntil` are flagged and their confidence lowered.
  - A missing rating means "ineligible as a swap target".
  - The current numbers are carried over as `curated_manual`, confidence 0.5, labelled "Demo rating".
- **Optional later:** imports from external ESG data. None is assumed to exist, so this is a manual, curated seed list first.

### 3.3 Customer preferences

- `user_preferences`:
  - `excludedMerchants[]`, `excludedCategories[]`
  - `priceSensitivity (low|med|high)`, `maxPriceIncreasePct`
  - `locationArea` (optional; only with consent)
  - `personalizationConsent` (boolean, with timestamp)
- **Signals derived from history:** category share of spend, recurring merchants, typical basket size per category, and swap feedback history.
- **Without consent:** only general, category-level suggestions; no use of the person's own history.

### 3.4 Finding candidates

For each low or medium-ESG merchant in the person's last 90 days (weighted by spend), list other merchants in the same category that:

- have a valid rating at least 15 ESG points higher, and
- are active, not excluded, and meet the confidence threshold (≥ 0.4).

Template swaps per category (energy and fuel → green tariff or EV charging) are allowed only if the target merchant exists with a rating. "GreenPower Grid" must be added with a source, or dropped.

### 3.5 Eligibility rules

A swap is dropped if any of these apply:

- no consent and the swap needs personal history
- the target merchant's rating has expired
- the person dismissed this pair within the cooldown
- the swap was accepted and is still pending
- the price difference is above `maxPriceIncreasePct`
- the person's spend at the source merchant over 90 days is below €20 (too small to matter)

### 3.6 Scoring and ranking (explainable)

`score = w1·esgImpact + w2·snappiesDelta + w3·costFit + w4·convenience + w5·confidence`

Each factor is scaled to 0–1. The weights are versioned settings (`rankerVersion`).

- **esgImpact:** the projected change in the personal score if the next 30 days of matching spend moved to the target. It's computed with the same `computeScore` used everywhere else, so the effect on the score is consistent. The rating difference alone isn't used.
- **snappiesDelta:** `snappiesFor(spend, target) - snappiesFor(spend, source)`, using `SNAPPIE_RATE`. This replaces the fixed "2.5×" text.
- **costFit:** a typical price index per merchant (curated value, 1.0 = category average). Unknown means neutral 0.5, and the card says "price unknown".
- **convenience:** online/offline availability, plus the area if the person shared it.
- **confidence:** the lower of the rating confidence and the history confidence (based on the number of transactions).

Each card stores its top 3 factor contributions, which drive the "Why this?" text.

### 3.7 Duplicates and cooldowns

- At most one active card per (source merchant, category) and at most 3 cards in total.
- Each card has a unique key: `(userId, sourceMerchantId, targetMerchantId, rankerVersion, weekBucket)`.
- After a dismissal, the pair is hidden for 30 days. After a failed or expired swap, it's hidden for 14 days.

### 3.8 Swap representation and life cycle

`swap_recommendations`:
- `id, userId, sourceMerchantId, targetMerchantId, categoryId`
- `basisSpendCents, projectedEsgDelta, projectedSnappiesDelta, priceIndexDelta`
- `factors (jsonb), evidenceRatingIds[], rankerVersion, createdAt, expiresAt`
- `status: suggested → accepted(planned) → verified | expired | undone | dismissed`

`swap_events`: an append-only log with `(recommendationId, type, at, payload)`.

- **Accepting:** sets status to `accepted`. The card shows "Planned". The forecast scenario may include it as a "projected" layer. Real Snappies, score and balance don't change.
- **Verifying:** the first real purchase at the target merchant within 30 days, in the same category, links `matchedTransactionId` to the recommendation. The score and Snappies change only through that purchase's normal path. The swap record is never counted itself.
- **Undo:** possible before verification. The status becomes `undone` and the projection is removed.
- **Expiry:** an accepted swap that isn't matched within 30 days becomes `expired`. A plain suggestion expires after 14 days.
- **Wording:** the celebration sheet changes from "Switched to X" to "Planned: switch to X". "Switched" appears only once the swap is verified.
- **Idempotency:** accept and undo take a client-generated key and are enforced with a unique key in the database. Status changes run as a single conditional update (`where status = 'suggested'`).

### 3.9 Feedback and learning

- Record shown, opened, accepted, dismissed (with a reason: price, location, dislike, already do this), verified, and expired.
- **Phase 1 learning is rule-based:** a dismissal for "price" lowers that person's `maxPriceIncreasePct`. A category with 2+ dismissals is deprioritised.
- **Phase 2 learning (optional):** adjust the weights per category from overall acceptance and verification rates. These are offline reviewed changes, not live per-user AI.

### 3.10 Fallbacks

| Missing | Behaviour |
|---|---|
| No history or no consent | General category tips, labelled "General tip", with no personal numbers |
| No rated alternative | No card; an empty state saying "You're already choosing well here" |
| Unknown merchant | Excluded from candidates; counted in the data-quality warnings |
| Price unknown | Neutral cost score; "Price comparison unavailable" |
| Engine error | The swaps area hides itself; the rest of Home still loads |

## 4. Stage 3: Forecasting

### 4.1 Layers (code is the authority)

1. **Baseline (deterministic):** the current balance, plus recurring payments and income on their predicted dates, plus non-recurring spend per day by category (a 90-day median, with weekday weighting).
2. **Statistical layer:** a seasonal-naive or exponential-smoothing model on day-of-week and day-of-month amounts. It's chosen per person by backtest error. With little history, it falls back to the baseline only.
3. **ESG projection:** the projected transaction list goes through the same `computeScore`. Each future day's score comes from real plus projected spend.
4. **Uncertainty ranges:** empirical 80% and 95% ranges from the person's past day-to-day spending variation. They widen with √horizon. With little history, they're wider and labelled "low confidence".
5. **Optional AI narration:** gets only the computed summary JSON (`{endBalance, band, endScore, tierNow, tierProjected, drivers[]}`) and returns 1–2 sentences. Any number in the output that isn't in the input causes a fallback to fixed template text.

**Horizon:** 30 days (as today), with daily points. 60 to 90 days is a later option with wider ranges.

### 4.2 Inputs

- Recurring payment groups, income detection (repeated credits), category spend by weekday and day of month.
- Merchant ESG for the projected recurring payments, the current tier limits from `TIERS`, and accepted swaps (as an optional scenario layer only).

### 4.3 Scenarios

- **Baseline:** as computed.
- **With planned swaps:** recurring or projected spend at the source merchant is moved to the target (same amount, unless a price index is known).
- **Month-end stress:** recurring bills shift to the last 5 days and discretionary spend at month end rises by +30%. A low-ESG energy bill counts at its real amount from history; only demo mode uses synthetic values. This replaces the fixed values "60" and "1450".
- **Warning rule:** a tier warning shows only when `tierFor(projectedScoreLowerBand) < tierFor(currentScore)`, and the warning names the real tier (e.g. "IMPACT → GREEN"). The made-up "Tier-1" wording is removed.
- **"Fix" wording:** a swap is described as protecting the tier only when the "with swaps" scenario keeps the projected tier. Otherwise the card says "reduces the drop by N".

### 4.4 Evaluation, drift and data quality

- **Backtest:** a rolling origin over the last 6 cutoff points. Measures: balance error (MAE/MAPE) at day 7 and 30, range coverage (target about 80%), and ESG score error.
- **Drift:** weekly, compare each person's recent error with their backtest error. If it's more than 1.5× worse, fall back to the baseline and log it.
- **Data quality** (`quality.ts`):
  - missing dates, duplicate transaction ids, negative or zero amounts, wrong currency
  - unknown merchant share above 20%
  - expired ratings in use
  - history shorter than 30 days, which switches to low-confidence mode

  The results become chips on the forecast panel ("Limited history").

### 4.5 Where AI helps and where it doesn't

- **AI is useful for:** plain-language explanations, scenario narration, tidying up merchant names to suggest aliases (reviewed by a person), and summarising feedback reasons.
- **Code must stay in charge of:** score, tier, rates, Snappies, balances, forecast values, ranges, eligibility and verification.

## 5. Proposed data model (Lovable Cloud)

- `profiles(userId, displayName)`
- `user_preferences` (see 3.3)
- `consents(userId, kind, granted, at)`
- `merchants`, `merchant_aliases`, `merchant_esg_ratings`, `merchant_price_index(merchantId, index, sourceRef, at)`
- `transactions(id, userId, merchantId, rawDescriptor, amountCents, currency, bookedAt, method, categoryId, recurringGroupId, source ('demo'|'manual'|'import'))`
- `swap_recommendations`, `swap_events`, `swap_feedback`
- `forecast_runs(id, userId, modelVersion, horizon, inputsHash, summary jsonb, createdAt)`, `forecast_points(runId, day, balance, lo80, hi80, esg)`
- `model_metrics(modelVersion, userId|null, metric, value, at)`
- `user_roles` (a separate table for curators and admins)

**Access rules:** people read and write only their own rows. Merchants and ratings are readable by everyone signed in and writable only by curators. Roles are checked with a database function, never through a column on the profile.

## 6. Server functions and service boundaries

All of these require sign-in:

- `getRecommendations()`
- `acceptSwap({id, idemKey})`, `undoSwap`, `dismissSwap({id, reason})`
- `getForecast({scenario})`
- `narrateForecast({runId})` (optional, rate-limited)
- `recordPurchase` (replaces local `addPurchase` in Cloud mode; also runs the swap-verification match)
- **Curator only:** `upsertMerchantRating`
- **Cache:** forecasts are cached per `inputsHash` for 24 hours or until a new transaction arrives. Recommendations are rebuilt when a transaction is added or once a day.

## 7. Privacy, consent and security

- Personalisation and AI narration each need their own opt-in, and each can be withdrawn. Withdrawing deletes the stored profile signals.
- The AI service receives only summary numbers. It never gets merchant names unless the person consents, and never names, card numbers or raw descriptors.
- Access is kept to the minimum: the privileged database client only for curator jobs, after a role check. Inputs are validated with zod. There are no public endpoints for personal data.
- **Retention:** swap events for 12 months, forecast points for 90 days.
- Every screen keeps the "Demo values" labels in demo mode, and shows rating sources ("Rated by … on …") in Cloud mode.

## 8. Performance and cost

- The engine is pure TypeScript with roughly O(transactions × candidates) work. That's under 10 ms for 1,000 transactions, so no ML infrastructure is needed.
- AI calls are optional, cached per forecast run, and limited to one per person per day. If AI fails, template text is shown.

## 9. Moving off the in-memory mock

1. Pull the calculations out of `store.tsx` and `ai.tsx` into `engine/*` without changing behaviour. Tests lock in today's outputs: a score of 742 and the current Snappies totals.
2. Add `source.ts` with a demo adapter that wraps today's data. The UI reads through hooks.
3. Switch the swaps and forecast to the engine while still in demo mode.
4. Enable Cloud and add the tables, seed and server functions. The Cloud adapter sits behind a setting.
5. Add sign-in and Cloud mode. Demo mode stays as a switch for presentations.

## 10. Demo-safe synthetic data mode

- A seeded random generator (fixed seed) produces 120 days of realistic transactions for 2–3 personas: green-leaning, mixed, and high-fuel.
- Merchants are labelled "Demo rating", and all the demo buttons stay.
- "Simulate Month-End Drop" runs the real stress scenario on synthetic data. "Trigger Recommender Alert" shows the highest-ranked swap that's still eligible.
- "Reset demo data" restores the seed exactly and clears all swap and forecast state, including `alert` and `celebrate`.

## 11. Phased milestones

| Phase | Scope | Depends on | Acceptance criteria |
|---|---|---|---|
| P0: Engine extraction | engine/esg, normalize, quality; demo adapter; tests | none | Same score (742), tier and Snappies as today; tests pass; UI pixel-identical |
| P1: Deterministic forecast | baseline, ranges, stress scenario, real tier warnings | P0 | Day 0 equals the live values; the warning shows only when the tier really drops; the shown change equals day-30 minus today |
| P2: Rule-based swaps (demo) | candidates, eligibility, ranking, factors, life cycle in memory | P0 | No card without a rated target; Snappies difference matches `SNAPPIE_RATE`; accepting doesn't change score or Snappies; verified only after a matching purchase |
| P3: Cloud persistence | tables, access rules, seed, server functions, idempotency | P2 | Accepting twice gives one record; another user's rows can't be read; demo mode still works offline |
| P4: Sign-in and consent | sign-in, preferences, consent screens | P3 | Without consent, only general tips |
| P5: Statistical forecast and backtesting | seasonal models, model selection, metrics, drift fallback | P1, P3 | Backtest error is at least 10% lower than the baseline on synthetic personas; 80% range coverage between 70% and 90% |
| P6: AI narration (optional) | narration server function, number checks, template fallback | P5 | Any number in the text that isn't in the input triggers the fallback; works with AI turned off |
| P7: Feedback learning | dismissal reasons, rule changes, weight review | P3 | A price dismissal lowers the price-sensitive score as expected |

## 12. Automated tests

- **Unit tests (Vitest, `src/lib/snappi/engine/**/*.test.ts`):**
  - `computeScore` stays the same
  - `snappiesFor` per category
  - recurring detection (cadence edges: 28 and 31 days, a skipped month)
  - candidate filtering (expired rating, excluded merchant, low confidence)
  - ranking order and factor totals
  - every allowed and disallowed life-cycle status change
  - idempotent accept
  - verification match within and outside the 30-day window
  - no double counting: one verified swap plus its purchase changes the score exactly as the purchase alone would
  - forecast day 0 equals the live values
  - range width grows with the horizon
  - the stress scenario lowers the projected score
  - tier warning true and false cases at the 599/600 limits
  - fallback with little history
  - narration number checks
- **Integration tests:** server functions against a test database; access rules (user A can't read user B); unique keys; cooldown enforcement.
- **End-to-end tests (Playwright):**
  - demo flow: Home → forecast → Simulate Month-End → real warning → accept swap → "Planned" → simulate a matching purchase → "Verified" → reset restores everything
  - undo, then the card comes back
  - with personalisation consent off, only general tips
- **Edge cases:**
  - zero transactions
  - only refunds or negative amounts
  - a single very large purchase
  - all merchants already HIGH
  - mixed currencies
  - a time-zone change at month end
  - a leap-year February
  - a duplicate transaction id
  - a rating that expires mid-forecast

## 13. Risks and mitigations

- **Greenwashing or misleading claims:** sourced ratings with confidence, "Demo rating" labels, no claim without evidence, curator review.
- **Double counting:** swaps never change balances or scores directly; only verified purchases do.
- **AI hallucinating numbers:** narration only, number checks, template fallback.
- **Little history:** baseline only with wide ranges and a visible "low confidence" label.
- **Growing scope:** the MVP below keeps Cloud and AI optional.

## 14. Recommended MVP

P0 + P1 + P2 in demo mode only:

- a real deterministic forecast with honest tier warnings and a real stress scenario
- personalised rule-based swaps with evidence, planned/verified status and undo
- full unit tests, plus one end-to-end demo flow
- no backend, sign-in or AI needed

Add P3 and P4 (Cloud and sign-in) when the move to production starts, P5 after that, and P6 last.
