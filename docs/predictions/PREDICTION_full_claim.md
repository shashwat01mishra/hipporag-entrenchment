# Prediction: full claim counting (follow-up variant, not the headline method)

Written 2026-11-27, before any code for `--full-claim-dedup` existed. Seen at this point: every result in
`results/claim_dedup_summary.md` (code 9d66951), the entity-term decomposition and mechanism files for vanilla_k5 and
dedup_entity_k5, and upstream's edge-weight and seed code (`add_fact_edges`, `graph_search_with_fact_entities`).
No result of the full variant.

## Prediction (Shashwat)

> full claim counting (passage-edge + fact-edge + seed): 3-copy correction@5 ≥ entity-edge dedup's 48.0; copy penalty
> moves from −4.0 toward 0; 1-copy result stays 52.0 (method should not act when there's 1 stale copy... note: if it
> does act at 1 copy, report why).

## Separate note (Claude), written before the code

Reasoning, not a result: with all three counts made per cluster, a cluster of n identical stale copies whose edges are
each scaled by 1/n is lumpable into one vertex with the 1-copy weights (a walk enters the cluster with the 1-copy
probability and leaves it with the 1-copy distribution). Entity seeds and fact-edge weights also take their 1-copy
values. The only remaining differences from the 1-copy index are (a) the stale cluster has n dense seeds instead of
one, and (b) its graph mass is split n ways, so each copy individually scores lower than the single stale passage did.
Expectation: 3-copy correction@5 within a few points of 52.0 (possibly above it, since (b) frees slots), penalty CI
containing 0; 1-copy rows identical to vanilla, since no triple cluster has size > 1 at 1 copy; MuSiQue identical and
vacuous (0 clusters). This holds only for copies OpenIE gave identical triple sets; any copy it did not cluster still
dilutes.
