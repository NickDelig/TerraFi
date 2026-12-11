<!-- LOVABLE:BEGIN -->
> [!IMPORTANT]
> This project is connected to [Lovable](https://lovable.dev). Avoid rewriting
> published git history — force pushing, or rebasing/amending/squashing commits
> that are already pushed — as it rewrites history on Lovable's side and the
> user will likely lose their project history.
>
> Commits you push to the connected branch sync back to Lovable and show up in
> the editor, so keep the branch in a working state.
<!-- LOVABLE:END -->
- All ESG score, tier and forecast numbers come from src/lib/snappi/scoring.ts (computeScore) and merchant ratings only from MERCHANTS in data.ts; why: screens must never disagree.
- Use scoring.ts for fixed-calendar eligibility, dated aggregate history and purchase-mix proxies; why: visitor time and undated data must not silently alter scores.
- Keep planned transactions and swap economics in forecast.ts, and preference state in AiProvider separate from SnappiProvider purchases; why: saving a suggestion must not award rewards or record a payment.
- Reuse TierSummary and ImpactHistory across screens for tier status and recorded-spending proxies; why: financial thresholds and simulated impact explanations must stay consistent.
- Use InfoDisclosure for native keyboard-accessible, closed-by-default detail sections; why: screens stay concise without deleting methodology or assumptions.
