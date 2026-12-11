# Audit: AI Forecast and Smart Swaps (read-only)

No files were changed. "Verified" means read directly in the code. "Hypothesis" means inferred and not run.

## Files involved
- `src/components/snappi/ai.tsx`: `SWAPS`, `AiProvider`, `useAi`, `useForecast`, `ForecastToggle`, `ForecastPanel`, `SwapCard`, `SmartSwaps`, `SwapAlertSheet`, `CelebrateSheet`
- `src/components/snappi/Shell.tsx`: mounts `AiProvider` inside the Snappi store provider
- `src/components/snappi/Sheets.tsx` (demo controls, around lines 191–234): "Trigger Recommender Alert", "Simulate Month-End Drop", "Reset demo data"
- `src/routes/index.tsx` (`HomePage`): the toggle, the panel (`key={String(monthEndDrop)}`), `SmartSwaps`, and a `useEffect` that switches to the forecast view
- `src/lib/snappi/store.tsx` (`computeScore`, `paymentsBalance`) and `data.ts` (`TIERS`, `SNAPPIE_RATE`, `MERCHANTS`)

## 1. How the forecast is calculated (verified)
`useForecast()` takes just two live inputs: `score` and `paymentsBalance`. Everything else is a fixed number:
- `drop` = 15, or 60 during the month-end scenario. `gain` = the sum of `esgGain` over applied swaps. `net = gain - drop`.
- `spend` = €820, or €1,450 during month-end. It's spread evenly over 30 days.
- `salary` = +€1,650 from day 25 on. Nothing on screen labels it.
- `wobble = sin(d*1.3)*3`. That's ±30 € on the balance and ±3 on the ESG score.
- ESG for day d = `score + net*t + wobble`. During month-end it uses `t^0.7`, so the drop comes earlier.
- Your real transactions, merchants and tiers don't affect the forecast at all.

## 2. Month-end drop scenario (verified)
- `setMonthEndDrop(true)` sets the flag and **clears all applied swaps**. The Home `useEffect` then switches to the forecast view, and the panel remounts so the chart animates again.
- The only way to turn it off is "Reset demo data" (`resetAi`). There's no "off" toggle.

## 3. Smart Swaps (verified)
- **Generated:** never. `SWAPS` is a fixed list of two items, and both are always shown, whatever you've bought.
- **Applied:** `applySwap(id)` adds the id to `applied` (without duplicates), opens `CelebrateSheet`, and hides the alert.
- **Tracked:** only in memory, in `applied: string[]`. It isn't saved anywhere, so a page reload clears it.
- **Scope:** a swap changes only the forecast's `net`. It never touches the store's score, Snappies, transactions or tier.

## 4. Is it AI? (verified)
No. It's entirely hard-coded and deterministic: there are no network calls, no model and no randomness, since the wobble is a sine wave. The "AI" labels describe a mock. The demo tags reduce this risk but don't remove it.

## 5. Bugs, edge cases and UX gaps

### Verified
1. **Wrong tier claims.** The insight text says "Tier-1 loan discount at risk", but no tier is called Tier-1 (tiers are STARTER, GREEN, IMPACT and SUSTAINER). The starting score is 742 (IMPACT, 600–799). Neither a −15 nor a −60 drop leaves IMPACT (682 is still IMPACT), so the "at risk" warning is false with the default data.
2. **"Great choice" isn't reliable.** With one swap in the default scenario, net is 10 − 15 = −5. The panel stays red even though the celebration says "forecast updated". During month-end, both swaps give 25 − 60 = −35, so it still warns. That makes "Apply a Smart Swap below to fix it" untrue.
3. **The headline number and the chart disagree.** The day-30 value includes the wobble (`sin(39)*3` ≈ +3), so `end.esg` ≠ `score + net`, while the delta badge shows `net`.
4. **A claimed reward doesn't match the rates.** "Earn 2.5× Snappies" doesn't follow from `SNAPPIE_RATE`: HIGH is €10 and LOW is €30, which works out to 3×.
5. **A swap target is missing.** "GreenPower Grid" isn't in `MERCHANTS`, and nothing records that you switched energy.
6. **The pop-up alert ignores what you've done.** `SwapAlertSheet` always shows `SWAPS[0]`, even after you've already swapped it.
7. **Reset is incomplete.** `resetAi` doesn't clear `celebrate` or `alert`.
8. **The forecast view can't stay off.** While month-end is on, leaving Home and coming back reopens the forecast view through the `useEffect`.
9. **Balances can go negative.** The projected balance isn't capped at zero. (I haven't tested how that looks.)
10. **The ESG chart's vertical range is fixed** at score −80 to +40. Today's values fit, but larger mock drops would be cut off.
11. **The provider isn't memoized.** The `AiProvider` value object is rebuilt on every render. It's minor, but every consumer re-renders.
12. **There are no tests** for any of this logic.

### Hypotheses (not checked)
- The two sheets render with `absolute` positioning inside the phone frame. On very small screens, the alert might cover the top bar.
- The Recharts `formatter` type cast may hide type mismatches.

### Security and data
Nothing is sent or stored, so there's no risk of exposing data. The main integrity issue is **misleading financial claims** in a banking demo: the false tier risk and the unreliable "fix it" text.

## Prioritized improvements
1. Get the tier wording from `tierFor(score)` and `tierFor(score + net)`. Only warn when the projected tier is lower than the current one.
2. Make the "fix it" promise true: tune the drop and gain values, or say how many swaps you'd still need.
3. Set the day-30 wobble to zero, or show `end.esg - score` as the delta.
4. Base "N× Snappies" on `SNAPPIE_RATE`, and add GreenPower Grid to `MERCHANTS`.
5. Have the alert show the first swap not yet applied, and hide it if none remain.
6. Clear `alert` and `celebrate` in `resetAi`, and add an off switch for month-end.
7. Move `useForecast`'s maths into a pure function, e.g. `computeForecast({score, balance, monthEndDrop, applied})`, so it can be tested.
8. Label the salary bump on the chart and cap the balance at zero.

## Suggested tests (Vitest, after step 7)
- Default scenario, no swaps: net = −15, and the tier stays IMPACT at 742.
- Month-end with no swaps: net = −60.
- Default scenario with both swaps: net = +10 and the "up" state.
- Applying the same swap twice leaves `applied` with a single entry.
- Turning on month-end clears applied swaps.
- Day 0 equals the live score and balance exactly.
- After the fix, the day-30 ESG equals `score + net`.
- The alert picks the first swap not yet applied.
