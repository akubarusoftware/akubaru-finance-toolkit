# Methodology and limits

## Replay
Quotes are (nonnegative integer timestamp, positive bid, positive ask) triples, monotonic in time. Equal timestamps are allowed for replay if source ordering is known. Buy enters at ask and exits at bid; sell is reversed. The caller supplies the path available from the hypothetical entry until the fixed horizon. Stop gaps use the first executable quote, target fills are capped at the target. Slippage is a nonnegative price-unit allowance per side and cost is a round-trip price-unit equivalent. Results are price units, not account P&L. A barrier already crossed at the initial quote is rejected. No partial fills, queue position, order latency, market impact, funding, currency conversion, or broker rules are simulated. There is no guarantee that a stop fills at its specified price.

## Bootstrap
Supply at least two contiguous blocks with identical sample offsets, from strictly prior verified observations of the same instrument, session and sampling interval. Steps must be divisible by block length minus one. Resampling uses relative bid and ask paths around the first midpoint. It preserves ordering within blocks, not across block boundaries; regime shifts and intra-grid crossings can be missed. Fan percentiles are unconditional paths, not confidence intervals or calibrated forecasts. The seed is deterministic. The caller must prevent look-ahead and data leakage; the primitive cannot certify provenance. Never evaluate simulated outcomes as real market results.

## Risk input
A dictionary with all these fields:
- side: buy or sell; entry, bid, ask, stop, target in price units.
- lot, lot_min, lot_max, lot_step, unit_value (account currency per price unit per lot).
- roundtrip_cost (account currency), slippage (price units per side).
- trade_cap, daily_cap, used_risk, open_risk (account currency, nonnegative).
- quote_age_seconds (nonnegative, maximum 5); session_open, verified, duplicate (booleans).
- margin_required, free_margin (account currency); entry_count, entry_limit (integers); min_rr.
The calculation is illustrative and assumes caller-provided contract, costs, margin and currency are correct. It does not prove affordability or bound gap losses. Passing is arithmetic only: execution_allowed is always false.

## Evaluation protocol
Freeze asset, data archive digest, timezone, session, quote source, horizon, costs, seed, baseline and metrics before looking at test results. Use chronological train/validation/test with nonoverlapping outcome windows. Score predicted three-way probabilities against recorded real outcomes and compare mean Brier score against a historical-frequency baseline frozen before test. Report sample size, confidence intervals with day-level block resampling, and cost stress; do not tune on holdout. No validation results are claimed here.

## Provenance
Original standalone adaptation of Akubaru research primitives. The block-resampling and independent-risk ideas were informed by the publicly documented MIT project https://github.com/Jakeschincariol/day-trader-skill; no upstream code incorporated. No external dependencies or proprietary dataset included.
