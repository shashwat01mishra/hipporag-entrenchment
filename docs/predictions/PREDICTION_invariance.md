# Prediction: invariance variant (follow-up #2, not the headline method)

Written 2026-11-27, before any code for `dedup_invariant_k5` existed. Seen at this point: every result in
`results/claim_dedup_full_summary.md` (code 3ad4971) and `results/claim_dedup/dilution_factors.md`. No result of the
invariant variant.

## Prediction (Shashwat)

> full claim counting + seed-only dedup (cluster of n identical-triple passages ≡ one passage): 3-copy correction@5 ≈
> 52.0 (the 1-copy value), penalty CI contains 0; 1-copy unchanged 75/75.

Two read-outs will be reported against it: (a) top 5 as is, (b) top 5 over distinct claims ("output dedup").

## Design choice fixed before the run (Claude)

In (b) a cluster is scored by the **sum** of its members' PPR scores and takes one slot. Under exact lumping that sum
equals the single passage's 1-copy score, so (b) is the read-out that the equivalence is about. Scoring a cluster by its
best member instead would rank it at about 1/n of that.

## Separate note (Claude), before the code

If the lumping argument holds, every vertex outside the stale cluster gets its 1-copy PPR score up to solver tolerance.
Expect (b) 3-copy = 52.0 exactly, with non-stale rankings identical in (nearly) all 75 questions. A mismatch would come
from a stale copy that OpenIE did not cluster, or from a solver-level near-tie. Expect (a) at or above 52: each stale copy
holds 1/3 of the cluster's score, so the copies rank lower than the single stale passage did.
