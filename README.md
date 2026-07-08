# NY Reversal Day (Range/Manipulation/Expansion)

Direct extension of `seven-hour-profile-falsification`, reusing its
already-collected 1h data (BTC/SOL/XAU/XAG) resampled into 4-hour
blocks — no new data collection. Part of a public portfolio of
pre-registered falsification studies; see prior work in profile/repo.

**Status: Both scenarios falsified per the pre-registered decision
rule.** Full methodology in `PREREGISTRATION.md`.

## What this tests

A recurring ICT-derived claim: three consecutive 4-hour candles in a
day follow a Range -> Manipulation -> Expansion pattern — the first
ranges tightly, the second makes a false break beyond the range that
reverses back inside it, and the third expands opposite the false
break direction. Two specific timings tested (`America/New_York`):

- **Scenario 1:** 05:00 = Range, 09:00 = Manipulation, 13:00 = Expansion
- **Scenario 2:** 01:00 = Range, 05:00 = Manipulation, 09:00 = Expansion

Structurally identical to Profile 3 ("Judas Swing") in the parent
study, just on fixed 4h candles instead of 7h session blocks — and
because the Manipulation candle is fully closed before Expansion
starts, this is a clean block-level test, no lookahead.

## Result

Decision rule (locked before analysis): a scenario survives only if it
clears the Bonferroni-adjusted threshold (p < 0.0042, correcting for
2 scenarios x 4 instruments x 3 threshold bundles = 24 cells) on at
least 2/3 bundles and 2/4 instruments with consistent sign.

**Nothing clears this bar.** Lowest p-value anywhere in the sweep:
XAU Scenario 1, Loose bundle, p=0.024 — passes the unadjusted p<0.10
threshold used elsewhere in this portfolio, an order of magnitude
short of the corrected bar.

## The bigger story: this setup is rare

Even more striking than the null result: **the joint Range+Manipulation
condition almost never fires.** No-match rates by threshold bundle,
averaged across instruments and both scenarios:

| Bundle | No-match rate |
|---|---|
| Strict | 99.4% – 99.9% |
| Medium | 97.0% – 99.3% |
| Loose | 90.9% – 95.7% |

Even the loosest thresholds leave 90%+ of days matching neither
scenario — compare this to the parent study's 6 profiles, where the
loosest bundle still classified 60-67% of days. Requiring a
tight-range candle *and* a subsequent false-break-and-reverse is a
much narrower joint condition than any single profile in the parent
study. Sample sizes reflect this: even on the Loose bundle, per-cell
counts run 95-228 instances; on Strict, most cells have single-digit
to low-teens counts (n=3 to n=15), which alone limits how much
statistical power this specific formulation of the pattern can ever
have without either a much longer history or a looser definition of
"Range."

## What's mildly interesting but explicitly not confirmed

Two cells showed a same-direction pattern across two of the three
bundles for a single instrument:

- **BTC Scenario 2**: p = 0.0435 (Strict) / 0.0895 (Medium) / 0.2365
  (Loose). Same positive sign on Strict/Medium, breaks down on Loose.
- **XAU Scenario 1**: p = 0.059 (Medium) / 0.024 (Loose) / 0.251
  (Strict). Same positive sign on Medium/Loose, breaks down on Strict.

Neither is close to the Bonferroni bar, and neither holds consistently
across all three bundles — reported here because the pre-registration
commits to reporting every cell, not because either is a finding.

## XAG: a third independent study now, same pattern

XAG's mean return is negative in 7 of 8 cells across both scenarios
and all three bundles — the only instrument with no positive result
anywhere in the sweep. This is the third study in this portfolio
(after `xau-ny-session-forward-test` and `seven-hour-profile-falsification`)
to find XAG behaving systematically differently from XAU on
session-timing/liquidity-driven signals, using three different signal
constructions. At this point it's a standing pattern across this
portfolio, not a coincidence worth re-litigating each time.

## What this does and doesn't rule out

- This falsifies both pre-registered timing scenarios, across
  BTC/SOL/XAU/XAG, under three threshold bundles, per the locked
  Bonferroni-adjusted decision rule.
- The rarity of the joint Range+Manipulation condition means this
  specific formulation is inherently underpowered relative to the
  parent study's profiles — a looser or differently-parameterized
  definition of "Range" might surface more instances, but that's a new
  pre-registration, not a retroactive loosening of this one.
- The XAG anomaly, now observed three times with three different
  signal constructions, is worth investigating directly rather than
  treated as noise going forward.

## Structure

- `PREREGISTRATION.md` — locked methodology.
- `scripts/run_reversal_day_analysis.py` — 4h resampling (reusing
  parent study's 1h data), Range/Manipulation classification,
  block-level permutation test, full 24-cell sweep.
- `results/reversal_day_results.csv` — all 24 cells.
- `results/no_match_counts.csv` — no-match accounting.
- `results/run_metadata.json` — Bonferroni threshold and cell count.

## License

MIT
