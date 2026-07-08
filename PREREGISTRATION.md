# Pre-Registration: NY Reversal Day (Range/Manipulation/Expansion)

**Date registered:** 2026-07-08
**Author:** Mykola-Quant
**Status:** Locked prior to any analysis. No new data collection required —
this reuses 1h OHLCV already collected in `seven-hour-profile-falsification`
(BTC, SOL, XAU, XAG), resampled into 4-hour blocks.

## 1. Motivation

A recurring ICT-derived claim: within a trading day, three consecutive
4-hour candles follow an Accumulation/Manipulation/Distribution-style
pattern — the first candle ranges (no direction), the second
"manipulates" (a false break beyond the range candle's extreme that
reverses back inside it), and the third expands in the direction
opposite the manipulation (the real move). Two specific timing
scenarios are tested, both `America/New_York` local time:

- **Scenario 1:** 05:00 candle = Range, 09:00 candle = Manipulation,
  13:00 candle = Expansion.
- **Scenario 2:** 01:00 candle = Range, 05:00 candle = Manipulation,
  09:00 candle = Expansion.

This is structurally the same archetype as Profile 3 ("Judas Swing") in
`seven-hour-profile-falsification`, applied to fixed 4-hour candles
instead of 7-hour session blocks. Because the Manipulation candle is
fully closed before the Expansion candle begins, classification uses
only Range+Manipulation data — this is a block-level test, not
execution-level, with no lookahead by construction.

## 2. Instruments and Data

BTC, SOL, XAU, XAG — reusing the already-collected 1h OHLCV parquet
files from `seven-hour-profile-falsification/data/`. 4-hour blocks are
constructed by resampling those 1h bars; no new network requests.

## 3. Block Construction

Each 4-hour block's OHLC = first bar's open, max high, min low, last
bar's close over the 4 hourly bars in that window, in
`America/New_York` local time (timezone-aware, DST-safe). `range_pct`
and trailing `ATR_pct_14` (per block-slot type: e.g. trailing 14
"05:00 blocks" for the 05:00 slot) computed identically to the parent
study's `build_blocks()`, strictly on prior blocks of the same slot,
no lookahead.

## 4. Classification Rule (locked, three threshold bundles — same
values as `seven-hour-profile-falsification` for consistency)

| Parameter | Strict | Medium | Loose |
|---|---|---|---|
| `T_consolidation` (Range candle: range_pct below this x ATR_pct) | 0.4 | 0.5 | 0.6 |
| `T_sweep` (Manipulation candle must exceed Range's extreme by this x ATR_pct) | 0.3 | 0.2 | 0.1 |

**Range candle:** `range_pct < T_consolidation x ATR_pct_trailing` for
that slot.

**Manipulation candle:** exceeds the Range candle's high (or low) by
`>= T_sweep x ATR_pct`, then **closes back inside** the Range candle's
[low, high] — a false break that reverses, matching the source
material's "manipulation" framing. Direction of the sweep = direction
of the false move (up-sweep or down-sweep).

**Predicted Expansion direction:** opposite of the Manipulation
candle's sweep direction (the reversal-and-continue logic explicit in
the source material and identical to Profile 3's convention in the
parent study).

**No-match:** any Range+Manipulation pair not meeting the above under a
given bundle. Reported as a count, not a trade, same convention as the
parent study.

## 5. Test Construction

Block-level, non-circular: classification uses Range+Manipulation only,
both fully closed before the Expansion candle starts. Permutation test:
null = randomly reassigning the predicted direction among all classified
instances of that scenario (preserving count and actual Expansion
returns, permuting only which direction was "predicted") — identical
method to `test_block_level_profile()` in the parent study.

## 6. Cost Model (unchanged from parent study)

- BTC/SOL: 0.04% taker fee per side + 2.5bps slippage per side.
- XAU/XAG: 3.0 pip spread + 1.0 pip slippage per side.

Exit: end of the Expansion candle, or a stop-loss at `1.5 x ATR_pct`
(Expansion candle's own ATR), whichever comes first — same convention
as the parent study.

## 7. Statistical Procedure

2 scenarios x 4 instruments x 3 threshold bundles = 24 cells.
Bonferroni-adjusted alpha = 0.10 / 24 ~= 0.0042. Bootstrap CI (10,000
resamples) and permutation test (2,000 permutations) for every cell,
regardless of outcome — all 24 reported.

## 8. Decision Rule

A scenario "survives" only if it clears the Bonferroni-adjusted
threshold (p < 0.0042) on at least 2 of 3 threshold bundles, on at
least 2 of 4 instruments, with consistent effect sign. Anything else —
falsified, including cells that clear unadjusted p<0.10 but not the
corrected bar, which are noted as suggestive, not confirmed.

## 9. What Would Change This Registration

Nothing, once resampling begins. If 4h resampling from existing 1h data
reveals gaps or quality issues, they're logged in `results/DEVIATIONS.md`
with a timestamp before any classification runs, not after.
