# Entity-dilution mechanism (dedup_invariant_k5)

Exact identity used: entity_term(correction) = d · Σ_e π_E(e) · share(e), share = w(e, correction) / strength(e). Checked against the decomposition for every record (rtol 1e-3). Units: ×1e-5 for π_E, seeds are raw reset values.

Examples: the first 3 (by target ID) of the 0 questions whose correction leaves the top 5 at 3 copies. Shared entities only (in both the correction and the stale passage).

## All questions (N = 73; 958 shared-entity pairs)

- Correction's entity term, change 1 → 3 copies (×1e-5): +0.030 [+0.006, +0.064]; through shared entities: +0.020 [+0.006, +0.038].
- Per shared entity, 3-copy / 1-copy ratio (geometric mean; median): share 1.000 (1.000); π_E 1.001 (1.000); contribution 1.001 (1.000). Unweighted: most shared entities carry almost no mass.

## Where the lost mass goes (contribution-weighted, shared entities)

| entities | pairs | Σ contribution ×1e-5, 1 → 3 copies | share factor | π_E factor | seed factor | share of passage edges factor | passage-edge strength factor | entity-entity strength factor |
|---|---|---|---|---|---|---|---|---|
| seeded at 1 copy | 68 | 388.87 → 389.99 | 1.000 | 1.003 | 1.000 | 1.000 | 1.000 | 1.000 |
| not seeded | 890 | 184.64 → 185.00 | 1.000 | 1.002 | - | 1.000 | 1.000 | 1.000 |

Factors are contribution-weighted geometric means of the 3-copy / 1-copy ratio; share × π_E = contribution factor exactly. Strength(e) = passage-edge strength + entity-entity strength (fact and synonym edges; a fact edge's weight is the number of passages asserting the triple).
