# Prediction: claim dedup run (cosine, triples seed-only, entity-edge)

Written 2026-11-26 before any dedup config was run. Seen at this point: vanilla decomposition
(`results/claim_dedup/decomposition.md`), the vanilla mechanism check (`results/claim_dedup/mechanism_vanilla_k5.md`),
cluster counts, and toy tests. No retrieval result of a dedup config.

## Prediction (Shashwat)

> cosine dedup: penalty stays ≈ −16 or 1-copy worsens.
> entity-edge claim dedup: 3-copy correction@5 recovers toward the 1-copy value (52), penalty shrinks well below k=10's −12.

## Separate note (Claude), written after the mechanism check and before the run

The mechanism check splits the seeded shared entities' lost mass into two near-equal factors: the correction's share
of the entity's edges (×0.58) and the entity's own mass (×0.59, tracking the seed division by passage count, ×0.586).
Entity-edge dedup restores only the first. Expectation: partial recovery, with a penalty between vanilla's −16 and
about −8, and at 1 copy the result identical to vanilla (no triple clusters of size > 1 there).
