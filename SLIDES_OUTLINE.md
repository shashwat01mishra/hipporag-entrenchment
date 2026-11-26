# Slides outline: why HippoRAG 2 resists correction, and one-claim-one-vote

Six slides. Every number is from a committed file. Sources: `results/claim_dedup_full_summary.md` (CSV
`results/claim_dedup_full_results.csv`, code `a798ebb`), `results/summary.md` (supersession, `415b220`),
`results/claim_dedup/{decomposition,mechanism_vanilla_k5,dilution_factors}.md`. correction@5 in %, 75 questions,
95 % bootstrap CIs over questions (10,000 resamples). Retrieval only, gpt-4o-mini filter, text-embedding-3-small.

---

## 1. Problem: repetition makes the graph resist a correction

- Setup: a fact is changed by one injected correction passage. The stale version sits in 1 or 3 exact-copy passages.
  Metric: is a correction passage in the top 5?
- HippoRAG 2 (k = 5 facts): 52.0 at 1 copy → 36.0 at 3 copies. **Copy penalty −16.0 [−25.3, −8.0].**
- Dense retrieval, same embedder: 40.0 → 37.3. **Penalty −2.7 [−6.7, 0.0].**
- The graph helps at 1 copy (52 vs 40) and loses its advantage at 3 copies (36 vs 37.3).

Say: "Two extra copies of the stale passage cost the graph 16 points and dense under 3."

## 2. Two obvious fixes

- **Supersession (update-on-write):** mark the older fact superseded and filter it before the top-k cut.
  **Null:** every row identical to vanilla (52.0 / 36.0). The stale fact never held a top-5 fact slot without the
  correction's fact also there (0/75), so the filter had nothing to promote. Predicted before the run.
- **Bigger k (10 facts):** 54.7 / 42.7, **penalty −12.0 [−20.0, −5.3]**; pooled +4.7 [+1.3, +9.3] over k = 5.
  Partial.
- So the loss is not at the fact stage. It is in the graph walk.

## 3. Mechanism: an entity's mass splits per passage

- Exact split of the correction's PPR score (PPR is linear in its seeds), change 1 → 3 copies, ×1e-5:
  own dense seed −0.40, other passages +0.23, **entities −5.10 [−7.10, −3.36]**. The drop is in the entity term.
- An entity's walk mass is shared among its edges. Each stale copy adds an edge to every shared entity.
  Example, `de facto regent`: passage degree 2 → 4; the correction's share of its edges **0.250 → 0.125**.
- Across seeded shared entities: share ×0.58 and entity mass ×0.59. The second factor is the seed itself, which upstream
  divides by the entity's passage count (×0.586).

Say: "Copies don't out-vote the correction directly; they dilute the entities it depends on."

## 4. Method: one claim, one vote

- Cluster passages with **identical OpenIE triple sets**. Exact stale copies cluster; the correction differs by one
  triple, so it stays separate (0/75 in a stale cluster).
- **Entity-edge claim dedup:** multiply each passage–entity edge by **1/n** for a cluster of n passages. The cluster's
  total weight into each entity then equals one passage's. Seeds, fact edges and the top-5 budget are unchanged.
  The index is not rebuilt; PPR runs on an in-memory reweighted copy.
- Why not cosine clusters: the correction is ≥ 0.95 cosine to its stale copy in 61/75 questions, so it gets merged
  with the copies it should beat.

## 5. Results

| config | 1 copy | 3 copies | copy penalty |
|---|---|---|---|
| HippoRAG 2, k = 5 | 52.0 | 36.0 | −16.0 [−25.3, −8.0] |
| HippoRAG 2, k = 10 | 54.7 | 42.7 | −12.0 [−20.0, −5.3] |
| cosine dedup τ = 0.95 | 40.0 | 14.7 | −25.3 [−36.0, −16.0] |
| triple dedup, dense seeds only | 52.0 | 41.3 | −10.7 [−17.3, −4.0] |
| **entity-edge claim dedup** | **52.0** | **48.0** | **−4.0 [−10.7, +2.7]** |
| follow-up: full claim counting | 52.0 | 62.7 | +10.7 [+4.0, +18.7] |
| dense | 40.0 | 37.3 | −2.7 [−6.7, 0.0] |

- Entity-edge penalty vs vanilla's: **+12.0 [+5.3, +20.0]**; vs k = 10's: +8.0 [+2.7, +14.7]. 1-copy result unchanged.
- It works mostly by demoting the stale copies: best stale copy's entity term 3.50 → 1.42 (×1e-5, 3 copies).
- Cosine dedup is worse than nothing: it merges the correction with the stale copies.
- Follow-up (fact edges and seeds also count clusters): all three dilution factors become 1.000, but it **overshoots**.
  The stale copies' own dense seeds still flow into the shared entities and lift the correction. Not claimed as a
  method.

## 6. Limits

- **Exact copies only.** Identical triple sets find them by construction. Paraphrased copies get different relation
  strings or triple sets; detecting them needs a softer criterion (future work).
- **n = 75** questions, one correction, up to 3 copies; CIs are wide (entity-edge penalty CI spans −10.7 to +2.7).
- **MuSiQue no-harm check is vacuous:** 0 triple clusters of size > 1, so Recall@5 62.0 and all 500 top-5 lists equal
  vanilla's by construction. No evidence either way on real near-duplicates.
- 1/n also splits a repeated **true** claim's graph mass across its copies; untested.
- Prior art for the idea: near-duplicate detection by shingling (Broder et al., 1997, "Syntactic clustering of the
  Web") and 1/k weighting of k links from one host (Bharat and Henzinger, SIGIR 1998). **[verify both citations and
  pages before use]**

---

## Likely viva questions (short answers to say out loud)

1. **Why 1/n and not 1/√n or dropping copies?**
   "With 1/n, n identical copies have exactly one passage's total weight into each entity, so the walk treats the
   cluster like one merged node. Nothing is deleted, so it is reversible. Any other exponent is a free parameter with no
   such equivalence."

2. **Isn't this tautological with exact copies?**
   "Partly, yes. Exact copies are the cleanest test of the mechanism because they isolate repetition from content. What
   it doesn't show is detection on paraphrases: OpenIE normalises entity strings but not relations, so identical-set
   matching would miss most paraphrases. That's future work."

3. **How do you know the drop is in the entity term and not dense?**
   "PPR is linear in its seeds, so I split the score exactly into own seed, other passages and entities. The parts sum
   to the score to within 5.4e-5 relative error. The entity term carries −5.10 of the −5.28 change."

4. **Why did supersession do nothing?**
   "It acts at the fact stage, and the stale fact never held a top-5 slot on its own: 0 of 75. The damage happens later,
   in the walk. I predicted the null before running it."

5. **Is −4.0 actually better than −16, given the wide CIs?**
   "The paired difference is the right test: +12.0 points, CI 5.3 to 20.0, which excludes zero. Against k = 10 it's
   +8.0, CI 2.7 to 14.7."

6. **Why not use the full variant, which scores higher?**
   "Because it scores higher for the wrong reason. It removes all three dilutions, but 3 copies end up beating 1 copy
   (+10.7): the stale copies' dense seeds leak into entities the correction shares. That's an artefact of the
   correction being a near-copy, so I report it as a follow-up, not the method."

7. **Does it hurt normal retrieval?**
   "I can't claim it doesn't. On MuSiQue it is identical to vanilla, but only because MuSiQue has no passages with
   identical triple sets. The check is vacuous. And 1/n would also split a genuinely repeated true fact."

8. **How does this relate to web PageRank?**
   "Same problem: copies shouldn't count as independent votes. Search engines detect near-duplicates by shingling
   (Broder 1997) and give k links from one host weight 1/k (Bharat and Henzinger 1998). The difference here is that
   duplicates dilute a shared entity's walk instead of inflating a target page."
