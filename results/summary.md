# Update-on-write: results

Source: `results/extension_results.csv`. Retrieval only. 95 % percentile bootstrap CIs, 10,000 resamples of questions, seed 0. Pooled = each question's mean over its two conditions.
Commit(s): 42fea8f

## Correction questions (correction@5 = a corrected passage is in the top 5; %)

| config | condition | N | correction@5 | corrected fact in top-k candidates | stale passages in top 5 (mean) | other-gold recall@5 | superseded facts in unfiltered top-k (total) |
|---|---|---|---|---|---|---|---|
| vanilla_k5 | 1copy | 75 | 52.0 [40.0, 62.7] | 9/75 | 0.51 | 70.0 [60.9, 78.7] | 1 |
| vanilla_k5 | 3copy | 75 | 36.0 [25.3, 46.7] | 9/75 | 1.15 | 65.3 [55.6, 74.9] | 1 |
| vanilla_k5 | pooled | 75 | 44.0 [33.3, 54.7] | 12.0 [5.3, 20.0] % | 0.83 | - | - |
| vanilla_k10 | 1copy | 75 | 54.7 [42.7, 65.3] | 12/75 | 0.53 | 68.2 [58.4, 77.6] | 3 |
| vanilla_k10 | 3copy | 75 | 42.7 [32.0, 54.7] | 12/75 | 1.32 | 62.2 [52.0, 72.4] | 3 |
| vanilla_k10 | pooled | 75 | 48.7 [38.0, 59.3] | 16.0 [8.0, 24.0] % | 0.93 | - | - |
| ours_both_k5 | 1copy | 75 | 52.0 [40.0, 62.7] | 9/75 | 0.51 | 70.0 [60.9, 78.7] | 1 |
| ours_both_k5 | 3copy | 75 | 36.0 [25.3, 46.7] | 9/75 | 1.15 | 65.3 [55.6, 74.9] | 1 |
| ours_both_k5 | pooled | 75 | 44.0 [33.3, 54.7] | 12.0 [5.3, 20.0] % | 0.83 | - | - |
| ours_facts_k5 | 1copy | 75 | 52.0 [40.0, 62.7] | 9/75 | 0.51 | 70.0 [60.9, 78.7] | 1 |
| ours_facts_k5 | 3copy | 75 | 36.0 [25.3, 46.7] | 9/75 | 1.15 | 65.3 [55.6, 74.9] | 1 |
| ours_facts_k5 | pooled | 75 | 44.0 [33.3, 54.7] | 12.0 [5.3, 20.0] % | 0.83 | - | - |
| ours_both_anyrule_k5 | 1copy | 75 | 50.7 [40.0, 61.3] | 9/75 | 0.45 | 67.8 [58.4, 76.7] | 1 |
| ours_both_anyrule_k5 | 3copy | 75 | 37.3 [26.7, 48.0] | 9/75 | 0.93 | 63.8 [54.2, 73.1] | 1 |
| ours_both_anyrule_k5 | pooled | 75 | 44.0 [33.3, 54.7] | 12.0 [5.3, 20.0] % | 0.69 | - | - |

## Paired difference from vanilla_k5 (points; same questions, pooled over conditions)

| config | correction@5 | candidate rate | other-gold recall@5 |
|---|---|---|---|
| vanilla_k10 | 4.7 [1.3, 9.3] | 4.0 [0.0, 9.3] | -2.4 [-6.2, 0.7] |
| ours_both_k5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| ours_facts_k5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| ours_both_anyrule_k5 | 0.0 [-3.3, 2.7] | 0.0 [0.0, 0.0] | -1.9 [-6.3, 1.2] |

## MuSiQue no-harm check (passage Recall@5, %)

| config | N | Recall@5 |
|---|---|---|
| saved vanilla reproduction | 500 | 62.0 [59.2, 64.8] |
| ours_both_k5 | 500 | 62.0 [59.2, 64.8] |
| paired difference | 500 | 0.0 [0.0, 0.0] |

Top 5 identical to the saved run: 495/500. Questions whose unfiltered top-5 facts held a superseded fact: 0.
All base-corpus passages have the same age, so the tie rule supersedes nothing there. This checks that the filters are inert on an index with no dated updates; it does not measure how often the rule would be wrong on real dated data (see the collateral counts below).

## What the supersession pass flagged

- `cell_n1_k1_g0`: functional_conflict_groups=1062, groups_resolved_by_recency=51, groups_tied_left_alone=1011, facts_superseded=52, passages_superseded_all_rule=0, passages_superseded_any_rule=52, targets_in_index=115, target_stale_facts_flagged=43, collateral_facts_flagged=9
- `cell_n1_k1_g1`: functional_conflict_groups=1019, groups_resolved_by_recency=3, groups_tied_left_alone=1016, facts_superseded=7, passages_superseded_all_rule=0, passages_superseded_any_rule=3, targets_in_index=5, target_stale_facts_flagged=1, collateral_facts_flagged=6
- `cell_n3_k1_g0`: functional_conflict_groups=1062, groups_resolved_by_recency=51, groups_tied_left_alone=1011, facts_superseded=52, passages_superseded_all_rule=0, passages_superseded_any_rule=138, targets_in_index=115, target_stale_facts_flagged=43, collateral_facts_flagged=9
- `cell_n3_k1_g1`: functional_conflict_groups=1019, groups_resolved_by_recency=3, groups_tied_left_alone=1016, facts_superseded=7, passages_superseded_all_rule=0, passages_superseded_any_rule=5, targets_in_index=5, target_stale_facts_flagged=1, collateral_facts_flagged=6
- `musique_n500`: functional_conflict_groups=1018, groups_resolved_by_recency=0, groups_tied_left_alone=1018, facts_superseded=0, passages_superseded_all_rule=0, passages_superseded_any_rule=0
