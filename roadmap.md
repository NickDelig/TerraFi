# V2 premium density refinement
- [x] Introduce accessible closed-by-default information disclosures and compact tier status.
- [x] Simplify Dashboard, ESG, Snappies, forecast/swaps, transaction and payment sheets without changing calculations.
- [x] Verify progressive disclosures, payment/save/undo, mobile/desktop density, tests and build/lint signals.

Verified at 320px, 393px and 1280px: compact swap cards, prices/tier effects/demo captions visible, details closed by default and keyboard-accessible. Banking comparisons, methodology, forecast assumptions, reward rules and proxy limitations remain available. Save/undo leaves purchases and rewards unchanged; €60 EcoWear Pay awards six Snappies; transaction readback and redemption confirmations work without page errors. All 28 tests passed; harness build OK; application lint has zero errors and 14 existing non-blocking fast-refresh warnings (platform caches excluded).
