# Slides outline: why HippoRAG 2 resists correction, and duplication-invariant claim counting

Six slides plus 9 viva answers. Every number is from a committed file. Sources: `results/claim_dedup_invariant_summary.md` (CSV
`results/claim_dedup_invariant_results.csv`, code `f0263c9`; full variant also in `results/claim_dedup_full_summary.md`), `results/summary.md` (supersession, `415b220`),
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

## 3. Mechanism: an entity's mass splits per passage, and that accounts for all of it

- Exact split of the correction's PPR score (PPR is linear in its seeds), change 1 → 3 copies, ×1e-5:
  own dense seed −0.40, other passages +0.23, **entities −5.10 [−7.10, −3.36]**. The drop is in the entity term.
- An entity's walk mass is shared among its edges, and each stale copy adds edges. Example, `de facto regent`:
  passage edges 2 → 4 and fact-edge weight 2 → 4, so the correction's share of its edges is **0.250 → 0.125**.
- Three places count passages instead of claims. Dilution factors (3 copies ÷ 1, seeded shared entities):

| factor | vanilla | count claims in all three |
|---|---|---|
| correction's share of passage edges | 0.559 | **1.000** |
| fact-edge strength (grows) | ×1.702 | **×1.000** |
| entity seed (÷ passage count) | 0.586 | **1.000** |
| correction's entity term, change | **−5.10** | **−0.17** |

- When dense seeds also count claims, the copy penalty is +1.3 [0.0, +4.0] (slide 4). The mechanism is fully
  accounted for.

Say: "Copies don't out-vote the correction directly; they dilute the entities it depends on. Count claims instead of
passages everywhere and the effect is gone."

## 4. Method: duplication-invariant claim counting

- Cluster passages with **identical OpenIE triple sets**. Exact stale copies cluster; the correction differs by one
  triple, so it stays separate (0/75 in a stale cluster).
- A cluster of n passages counts as **one claim** everywhere a passage casts a vote:
  passage–entity edges × 1/n · fact edges count clusters, not passages · entity seed ÷ number of clusters · dense
  seed ÷ n.
- **Property: a cluster of n identical-triple passages ≡ one passage.** A walk enters the cluster with the 1-copy
  probability and leaves it with the 1-copy distribution, and its seeds sum to one passage's.
- **Check:** at 3 copies, the ranking of every non-stale passage matches the 1-copy ranking in the top 10 in
  **75/75** questions (top 5: 75/75). The full ~11.6k ranking differs below rank 15, because each copy's title tag
  shifts its dense score slightly.
- The index is not rebuilt and the top-5 budget is unchanged; PPR runs on an in-memory reweighted copy of the graph.
- Why not cosine clusters: the correction is ≥ 0.95 cosine to its stale copy in 61/75 questions, so it gets merged
  with the copies it should beat.

## 5. Results: ablation ladder

| step | 1 → 3 copies | copy penalty | step change (paired) | prediction (commit), written before | held? |
|---|---|---|---|---|---|
| HippoRAG 2, k = 5 | 52.0 → 36.0 | −16.0 [−25.3, −8.0] | — | — | — |
| + passage–entity edges × 1/n (entity-edge dedup) | 52.0 → 48.0 | −4.0 [−10.7, +2.7] | **+12.0 [+5.3, +20.0]** | "toward 52, well below −12" (`81283d6`), code | held |
| + fact edges and entity seeds count clusters | 52.0 → 62.7 | +10.7 [+4.0, +18.7] | +14.7 [+6.7, +22.7] | "≥ 48, toward 0" (`c514506`), code | overshot |
| + dense seeds ÷ n (**full method**) | 52.0 → **53.3** | **+1.3 [0.0, +4.0]** | −9.3 [−16.0, −4.0] | "≈ 52, CI contains 0" (`b718012`), code | held |
| dense retrieval | 40.0 → 37.3 | −2.7 [−6.7, 0.0] | — | — | — |

- Overshoot in one line: with only the graph de-duplicated, the stale copies' 3 undivided dense seeds flow through
  the entities they share with the correction and lift it.
- **+1.3 is one question** (`2hop__12039_11957`), flipped by title-tag noise: the copies' dense scores are lower, so
  the cluster sums to 13.01 against 13.61 for the single stale passage, and the correction (13.10) gets past it.
- Full method vs vanilla: penalty **+17.3 [+9.3, +26.7]**, Bonferroni for 7 variants [+6.7, +30.7]. vs k = 10: +13.3
  [+6.7, +21.3], Bonferroni [+4.0, +25.3]. The 1-copy result is unchanged (75/75 top 5 identical to vanilla).
- Entity edges are the largest single step (+12.0 of +17.3). The ladder is one order; fact edges and seeds without
  entity edges were not run.
- Controls, each with its prediction: supersession −16.0, rows identical ("no gain", `1ae885e`, held); k = 10 −12.0
  ("may beat it", `1ae885e`, held); cosine dedup −25.3 with 1 copy 52 → 40 ("≈ −16 or 1 copy worse", `81283d6`,
  held); triples seed-only −10.7 (no stated prediction). A post-hoc "any" passage rule was labelled post hoc in advance.

## 6. Limits

- **Exact copies only.** Identical triple sets find them by construction. Paraphrased copies get different relation
  strings or triple sets; detecting them needs a softer criterion (future work).
- **n = 75** questions, one correction, up to 3 copies; CIs are wide. The headline was chosen after all results were in.
- **MuSiQue no-harm check is vacuous:** 0 triple clusters of size > 1, so Recall@5 62.0 and all 500 top-5 lists equal
  vanilla's by construction. No evidence either way on real near-duplicates.
- Counting a cluster once also splits a repeated **true** claim's graph mass across its copies; untested.
- Prior art for the idea: near-duplicate detection by shingling (Broder et al., 1997, "Syntactic clustering of the
  Web") and 1/k weighting of k links from one host (Bharat and Henzinger, SIGIR 1998). **[verify both citations and
  pages before use]**

---

## Likely viva questions (short answers to say out loud)

1. **Why 1/n and not 1/√n, or deleting copies?**
   "1/n is the only weight that makes n identical passages behave exactly like one: the walk enters the cluster with
   one passage's probability, and the cluster's seeds sum to one passage's. I check that directly: the non-stale top
   10 matches the 1-copy top 10 in all 75 questions. Nothing is deleted, so it is reversible. Any other exponent is a
   free parameter with no such equivalence."

2. **Isn't this tautological with exact copies?**
   "Partly, yes. Exact copies are the cleanest test of the mechanism because they isolate repetition from content. What
   it doesn't show is detection on paraphrases: OpenIE normalises entity strings but not relations, so identical-set
   matching would miss most paraphrases. That's future work."

3. **How do you know the drop is in the entity term and not dense?**
   "PPR is linear in its seeds, so I split the score exactly into own seed, other passages and entities. The parts sum
   to the score to within 5.4e-5 relative error. The entity term carries −5.10 of the −5.28 change, and once every
   count is per claim it shrinks to −0.17."

4. **Why did supersession do nothing?**
   "It acts at the fact stage, and the stale fact never held a top-5 slot on its own: 0 of 75. The damage happens later,
   in the walk. I predicted the null before running it."

5. **Is the full method better than entity-edge dedup alone?**
   "Not clearly on this metric: the paired penalty difference is +5.3 points, CI 0 to 12. Its case is the property.
   The penalty goes to about zero, +1.3, and that +1.3 is one question flipped by title-tag noise. Against vanilla it is
   +17.3 points, CI 9.3 to 26.7; entity edges are the largest step of that, +12.0."

6. **Why did step 3 of the ladder overshoot to +10.7?**
   "It de-duplicated the graph but not the dense seeds. Three stale copies kept three dense seeds, and that mass flowed
   through the entities they share with the correction. Dividing the dense seeds too removes it: +1.3."

7. **Does it hurt normal retrieval?**
   "I can't claim it doesn't. On MuSiQue it is identical to vanilla, but only because MuSiQue has no passages with
   identical triple sets. The check is vacuous. And counting a cluster once would also split a genuinely repeated true
   fact."

8. **How does this relate to web PageRank?**
   "Same problem: copies shouldn't count as independent votes. Search engines detect near-duplicates by shingling
   (Broder 1997) and give k links from one host weight 1/k (Bharat and Henzinger 1998). The difference here is that
   duplicates dilute a shared entity's walk instead of inflating a target page."

9. **You tried many variants. Isn't this p-hacking?**
   "Each prediction is committed in git before the run it predicts. For entity-edge, full counting and the invariant
   method it was also committed before any of their code. For supersession, k = 10 and cosine the code existed first,
   but the run didn't. One variant, triples seed-only, had no stated prediction, and one rule was labelled post hoc in
   advance. Every variant is reported, including the null and the one that made things worse. Two things I'd volunteer.
   First, I chose the invariant method as the headline after seeing all the results; the method I predicted before
   building it was entity-edge dedup. Second, both survive a Bonferroni correction for 7 variants: the invariant method
   +17.3, CI 6.7 to 30.7, and entity-edge +12.0, CI 2.7 to 22.7. One limit: the whole history was pushed to GitHub at
   once on 27 November, so GitHub records that all of it existed by then. The order inside it comes from the commit
   chain, which could have been rewritten before that push. From now on each prediction is pushed before its run."
