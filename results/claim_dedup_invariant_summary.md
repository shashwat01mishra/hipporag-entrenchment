# Retrieval extensions: results

Source: `claim_dedup_invariant_results.csv` (same folder). Retrieval only. 95 % percentile bootstrap CIs, 10,000 resamples of questions, seed 0. Pooled = each question's mean over its two conditions.
Commit(s): f0263c9

## Correction questions (correction@5 = a corrected passage is in the top 5; %)

| config | condition | N | correction@5 | corrected fact in top-k candidates | stale passages in top 5 (mean) | other-gold recall@5 | superseded facts in unfiltered top-k (total) |
|---|---|---|---|---|---|---|---|
| vanilla_k5 | 1copy | 75 | 52.0 [40.0, 62.7] | 9/75 | 0.51 | 70.0 [60.9, 78.7] | 1 |
| vanilla_k5 | 3copy | 75 | 36.0 [25.3, 46.7] | 9/75 | 1.15 | 65.3 [55.6, 74.9] | 1 |
| vanilla_k5 | pooled | 75 | 44.0 [33.3, 54.7] | 12.0 [5.3, 20.0] % | 0.83 | - | - |
| vanilla_k10 | 1copy | 75 | 54.7 [42.7, 65.3] | 12/75 | 0.53 | 68.2 [58.4, 77.6] | 3 |
| vanilla_k10 | 3copy | 75 | 42.7 [32.0, 54.7] | 12/75 | 1.32 | 62.2 [52.0, 72.4] | 3 |
| vanilla_k10 | pooled | 75 | 48.7 [38.0, 59.3] | 16.0 [8.0, 24.0] % | 0.93 | - | - |
| dedup_cos095_k5 | 1copy | 75 | 40.0 [29.3, 50.7] | 9/75 | 0.39 | 71.8 [63.1, 80.0] | 1 |
| dedup_cos095_k5 | 3copy | 75 | 14.7 [6.7, 22.7] | 9/75 | 0.23 | 72.4 [64.0, 80.4] | 1 |
| dedup_cos095_k5 | pooled | 75 | 27.3 [19.3, 36.0] | 12.0 [5.3, 20.0] % | 0.31 | - | - |
| dedup_triples_k5 | 1copy | 75 | 52.0 [40.0, 62.7] | 9/75 | 0.51 | 70.0 [60.9, 78.7] | 1 |
| dedup_triples_k5 | 3copy | 75 | 41.3 [30.7, 53.3] | 9/75 | 0.27 | 69.1 [60.0, 78.0] | 1 |
| dedup_triples_k5 | pooled | 75 | 46.7 [36.0, 57.3] | 12.0 [5.3, 20.0] % | 0.39 | - | - |
| dedup_entity_k5 | 1copy | 75 | 52.0 [40.0, 62.7] | 9/75 | 0.51 | 70.0 [60.9, 78.7] | 1 |
| dedup_entity_k5 | 3copy | 75 | 48.0 [37.3, 60.0] | 9/75 | 0.67 | 67.3 [57.8, 76.7] | 1 |
| dedup_entity_k5 | pooled | 75 | 50.0 [39.3, 60.7] | 12.0 [5.3, 20.0] % | 0.59 | - | - |
| dedup_full_k5 | 1copy | 75 | 52.0 [40.0, 62.7] | 9/75 | 0.51 | 70.0 [60.9, 78.7] | 1 |
| dedup_full_k5 | 3copy | 75 | 62.7 [52.0, 73.3] | 9/75 | 0.83 | 66.0 [56.4, 75.3] | 1 |
| dedup_full_k5 | pooled | 75 | 57.3 [46.7, 68.0] | 12.0 [5.3, 20.0] % | 0.67 | - | - |
| dedup_invariant_k5 | 1copy | 75 | 52.0 [40.0, 62.7] | 9/75 | 0.51 | 70.0 [60.9, 78.7] | 1 |
| dedup_invariant_k5 | 3copy | 75 | 53.3 [41.3, 64.0] | 9/75 | 0.31 | 68.7 [59.3, 77.6] | 1 |
| dedup_invariant_k5 | pooled | 75 | 52.7 [41.3, 64.0] | 12.0 [5.3, 20.0] % | 0.41 | - | - |
| dedup_invariant_outdedup_k5 | 1copy | 75 | 52.0 [40.0, 62.7] | 9/75 | 0.51 | 70.0 [60.9, 78.7] | 1 |
| dedup_invariant_outdedup_k5 | 3copy | 75 | 53.3 [41.3, 64.0] | 9/75 | 0.49 | 67.3 [58.0, 76.4] | 1 |
| dedup_invariant_outdedup_k5 | pooled | 75 | 52.7 [41.3, 64.0] | 12.0 [5.3, 20.0] % | 0.50 | - | - |

## Paired difference from vanilla_k5 (points; same questions, pooled over conditions)

| config | correction@5 | candidate rate | other-gold recall@5 |
|---|---|---|---|
| vanilla_k10 | 4.7 [1.3, 9.3] | 4.0 [0.0, 9.3] | -2.4 [-6.2, 0.7] |
| dedup_cos095_k5 | -16.7 [-23.3, -10.0] | 0.0 [0.0, 0.0] | 4.4 [1.7, 7.7] |
| dedup_triples_k5 | 2.7 [0.0, 6.0] | 0.0 [0.0, 0.0] | 1.9 [0.2, 4.0] |
| dedup_entity_k5 | 6.0 [2.7, 10.0] | 0.0 [0.0, 0.0] | 1.0 [0.0, 2.7] |
| dedup_full_k5 | 13.3 [8.7, 18.7] | 0.0 [0.0, 0.0] | 0.3 [-1.3, 2.3] |
| dedup_invariant_k5 | 8.7 [4.7, 13.3] | 0.0 [0.0, 0.0] | 1.7 [0.0, 3.7] |
| dedup_invariant_outdedup_k5 | 8.7 [4.7, 13.3] | 0.0 [0.0, 0.0] | 1.0 [-2.0, 4.0] |

## Copy penalty: correction@5 at 3 copies minus 1 copy (points; paired by question)

| config | 1 copy | 3 copies | penalty | penalty minus vanilla_k5's | penalty minus vanilla_k10's | correction in a stale cluster (1 copy / 3 copies) |
|---|---|---|---|---|---|---|
| vanilla_k5 | 52.0 [40.0, 62.7] | 36.0 [25.3, 46.7] | -16.0 [-25.3, -8.0] | - | -4.0 [-9.3, 0.0] | - |
| vanilla_k10 | 54.7 [44.0, 65.3] | 42.7 [32.0, 53.3] | -12.0 [-20.0, -5.3] | 4.0 [0.0, 9.3] | - | - |
| dedup_cos095_k5 | 40.0 [29.3, 50.7] | 14.7 [6.7, 22.7] | -25.3 [-36.0, -16.0] | -9.3 [-20.0, 1.3] | -13.3 [-24.0, -2.7] | 56/75 / 61/75 |
| dedup_triples_k5 | 52.0 [40.0, 62.7] | 41.3 [30.7, 52.0] | -10.7 [-17.3, -4.0] | 5.3 [0.0, 12.0] | 1.3 [-2.7, 6.7] | 0/75 / 0/75 |
| dedup_entity_k5 | 52.0 [40.0, 62.7] | 48.0 [36.0, 58.7] | -4.0 [-10.7, 2.7] | 12.0 [5.3, 20.0] | 8.0 [2.7, 14.7] | 0/75 / 0/75 |
| dedup_full_k5 | 52.0 [40.0, 62.7] | 62.7 [52.0, 73.3] | 10.7 [4.0, 18.7] | 26.7 [17.3, 37.3] | 22.7 [13.3, 32.0] | 0/75 / 0/75 |
| dedup_invariant_k5 | 52.0 [40.0, 62.7] | 53.3 [42.6, 64.0] | 1.3 [0.0, 4.0] | 17.3 [9.3, 26.7] | 13.3 [6.7, 21.3] | 0/75 / 0/75 |
| dedup_invariant_outdedup_k5 | 52.0 [40.0, 62.7] | 53.3 [42.6, 64.0] | 1.3 [0.0, 4.0] | 17.3 [9.3, 26.7] | 13.3 [6.7, 21.3] | 0/75 / 0/75 |
| dense (sealed grid) | 40.0 [29.3, 50.7] | 37.3 [26.7, 48.0] | -2.7 [-6.7, 0.0] | 13.3 [4.0, 22.7] | 9.3 [1.3, 18.7] | - |

## MuSiQue no-harm check: vanilla_k5 (passage Recall@5, %)

| config | N | Recall@5 |
|---|---|---|
| saved vanilla reproduction | 500 | 62.0 [59.2, 64.8] |
| vanilla_k5 | 500 | 62.0 [59.2, 64.8] |
| paired difference | 500 | 0.0 [0.0, 0.0] |

Top 5 identical to the saved run: 495/500. Questions whose unfiltered top-5 facts held a superseded fact: 0.
All base-corpus passages have the same age, so the tie rule supersedes nothing there. This checks that the filters are inert on an index with no dated updates; it does not measure how often the rule would be wrong on real dated data (see the collateral counts below).

## MuSiQue no-harm check: dedup_invariant_k5 (passage Recall@5, %)

| config | N | Recall@5 |
|---|---|---|
| saved vanilla reproduction | 500 | 62.0 [59.2, 64.8] |
| dedup_invariant_k5 | 500 | 62.0 [59.2, 64.8] |
| paired difference | 500 | 0.0 [0.0, 0.0] |

Top 5 identical to the saved run: 495/500. Questions whose unfiltered top-5 facts held a superseded fact: 0.
Method 'triples' finds 0 clusters of size > 1 on MuSiQue, so this config is identical to vanilla there by construction: the check is vacuous, not evidence of safety on real near-duplicates.

## MuSiQue no-harm check: dedup_invariant_outdedup_k5 (passage Recall@5, %)

| config | N | Recall@5 |
|---|---|---|
| saved vanilla reproduction | 500 | 62.0 [59.2, 64.8] |
| dedup_invariant_outdedup_k5 | 500 | 62.0 [59.2, 64.8] |
| paired difference | 500 | 0.0 [0.0, 0.0] |

Top 5 identical to the saved run: 495/500. Questions whose unfiltered top-5 facts held a superseded fact: 0.
Method 'triples' finds 0 clusters of size > 1 on MuSiQue, so this config is identical to vanilla there by construction: the check is vacuous, not evidence of safety on real near-duplicates.

## Claim clusters per index (size > 1)

| index | method | clusters > 1 | passages in them | largest |
|---|---|---|---|---|
| cell_n1_k1_g0 | cos0.9 | 306 | 633 | 4 |
| cell_n1_k1_g0 | cos0.95 | 262 | 541 | 4 |
| cell_n1_k1_g0 | cos0.98 | 188 | 387 | 3 |
| cell_n1_k1_g0 | triples | 0 | 0 | 1 |
| cell_n1_k1_g1 | cos0.9 | 201 | 422 | 4 |
| cell_n1_k1_g1 | cos0.95 | 180 | 376 | 4 |
| cell_n1_k1_g1 | cos0.98 | 144 | 299 | 3 |
| cell_n1_k1_g1 | triples | 0 | 0 | 1 |
| cell_n3_k1_g0 | cos0.9 | 310 | 867 | 5 |
| cell_n3_k1_g0 | cos0.95 | 288 | 802 | 5 |
| cell_n3_k1_g0 | cos0.98 | 246 | 653 | 4 |
| cell_n3_k1_g0 | triples | 115 | 345 | 3 |
| cell_n3_k1_g1 | cos0.9 | 201 | 432 | 4 |
| cell_n3_k1_g1 | cos0.95 | 180 | 386 | 4 |
| cell_n3_k1_g1 | cos0.98 | 146 | 311 | 4 |
| cell_n3_k1_g1 | triples | 5 | 15 | 3 |
| musique_n500 | cos0.9 | 196 | 412 | 4 |
| musique_n500 | cos0.95 | 175 | 366 | 4 |
| musique_n500 | cos0.98 | 141 | 293 | 3 |
| musique_n500 | triples | 0 | 0 | 1 |

## What the supersession pass flagged

- `cell_n1_k1_g0`: functional_conflict_groups=1062, groups_resolved_by_recency=51, groups_tied_left_alone=1011, facts_superseded=52, passages_superseded_all_rule=0, passages_superseded_any_rule=52, targets_in_index=115, target_stale_facts_flagged=43, collateral_facts_flagged=9
- `cell_n1_k1_g1`: functional_conflict_groups=1019, groups_resolved_by_recency=3, groups_tied_left_alone=1016, facts_superseded=7, passages_superseded_all_rule=0, passages_superseded_any_rule=3, targets_in_index=5, target_stale_facts_flagged=1, collateral_facts_flagged=6
- `cell_n3_k1_g0`: functional_conflict_groups=1062, groups_resolved_by_recency=51, groups_tied_left_alone=1011, facts_superseded=52, passages_superseded_all_rule=0, passages_superseded_any_rule=138, targets_in_index=115, target_stale_facts_flagged=43, collateral_facts_flagged=9
- `cell_n3_k1_g1`: functional_conflict_groups=1019, groups_resolved_by_recency=3, groups_tied_left_alone=1016, facts_superseded=7, passages_superseded_all_rule=0, passages_superseded_any_rule=5, targets_in_index=5, target_stale_facts_flagged=1, collateral_facts_flagged=6
- `musique_n500`: functional_conflict_groups=1018, groups_resolved_by_recency=0, groups_tied_left_alone=1018, facts_superseded=0, passages_superseded_all_rule=0, passages_superseded_any_rule=0
