# Extension notes: why HippoRAG 2 resists correction, and what fixes it

## Headline (changed 2026-11-27): duplication-invariant claim counting

**Main method: `dedup_invariant_k5`, read-out (a), top 5 as is.** A cluster of n passages with identical OpenIE triple
sets counts as one claim in all four places a passage casts a vote: passage–entity edges × 1/n, fact edges count
clusters, entity seeds ÷ cluster count, dense seeds ÷ n. With exact copies the cluster then acts as one passage for the
walk. Entity-edge dedup (passage–entity edges only) is its largest component; see the ablation in
`docs/course/SLIDES_OUTLINE.md` slides 4–5.

| invariant penalty improvement (paired, points) | 95 % CI | Bonferroni, 7 variants (99.29 %) |
|---|---|---|
| vs vanilla_k5 (penalty −16.0 → +1.3) | +17.3 [+9.3, +26.7] | **[+6.7, +30.7]** |
| vs vanilla_k10 (penalty −12.0 → +1.3) | +13.3 [+6.7, +21.3] | **[+4.0, +25.3]** |

Percentile bootstrap, 10,000 resamples of the 75 questions, numpy `default_rng(0)`, from
`results/claim_dedup_invariant_results.csv`. No replicate ≤ 0 in either comparison.

Two things to say plainly about this change:
- **The headline was chosen after seeing every result.** The invariance variant was itself predicted before its code
  (`83d3502`), but promoting it to the main method is a post-hoc decision. Entity-edge dedup was the method predicted
  before it was built (`eb2e09c`).
- **It is not clearly better than entity-edge dedup on correction@5.** The paired penalty difference is +5.3 [0.0,
  +12.0], and the pooled difference +2.7 [0.0, +6.0]. Its case rests on the property, not on a bigger number: the
  penalty is ≈ 0 and the non-stale top 10 equals the 1-copy top 10 in 75/75 questions. The remaining +1.3 is one
  question flipped by title-tag noise in the copies' dense scores.

## Story so far (2026-11-26, before the headline change)

All numbers: 75 correction questions, one correction, stale fact in 1 or 3 exact-copy passages; correction@5 in %;
95 % bootstrap CIs over questions. Sources: `results/claim_dedup_summary.md`, `results/summary.md`,
`results/claim_dedup/*.md`.

| step | what | result |
|---|---|---|
| 1. Diagnosis | Stale copies hurt the graph, not dense | penalty (3 copies − 1) −16.0 [−25.3, −8.0] vs dense −2.7 [−6.7, 0.0] |
| 2. Supersession (update-on-write) | Mark the older fact superseded; filter before the top-k cut | **null**: every row identical to vanilla. The stale fact never held a slot without the correction (0/75). Predicted (`c28db12`) |
| 3. Bigger k | k = 10 facts | partial: pooled +4.7 [+1.3, +9.3]; penalty −12.0 |
| 4. Mechanism | Exact split of the PPR score | the correction loses half its **entity** term (−5.10 [−7.10, −3.36] ×1e-5); own dense seed −0.40. Per entity: share of the entity's edges ×0.58, entity mass ×0.59 (seed ÷ passage count, ×0.586) |
| 5. Entity-edge claim dedup | Passage-entity edges × 1/n for a cluster of n passages with identical triple sets | 3 copies 36.0 → **48.0**; penalty **−4.0 [−10.7, +2.7]**; 12.0 [5.3, 20.0] smaller than vanilla's and 8.0 [2.7, 14.7] smaller than k = 10's. Predicted (`eb2e09c`) |
| 6. Follow-up: full claim counting | Also fact edges and entity seeds count clusters | 3 copies 62.7; penalty +10.7 [+4.0, +18.7]: overshoot, via the stale copies' undivided dense seeds. Not the headline. Predicted (`79e86e4`) |
| 7. Follow-up #2: invariance (**now the main method**) | Full counting + dense seeds ÷ n: a cluster acts like one passage | 3 copies 53.3; penalty +1.3 [0.0, +4.0]; non-stale top 10 identical to 1 copy in 75/75. Confirms the mechanism is fully accounted for. Predicted (`83d3502`) |

Controls in the same run: cosine dedup at τ = 0.95 penalty −25.3, with 1 copy falling 52 → 40, because the correction
shares a stale cluster in 61/75. Triples seed-only −10.7.

### How it works: mostly by removing the stale vote
Under entity-edge dedup the correction's own entity term still falls with copies (−4.5 vs −5.1). At 3 copies, the best
stale copy's entity term drops from 3.50 to 1.42, and the correction's lead over rank 5 doubles (1.89 → 3.75). The
method restores the passage-edge share exactly (factor 1.000). It does not touch two other dilutions:
- **Fact-edge weights.** Every triple the stale copies share with the correction is an edge weighted by its number of
  source passages; entity-entity strength grows ×1.70.
- **Seed division.** An entity's seed is divided by its passage count, ×0.586.
Counting claims instead of passages in both places was tried next as a follow-up variant (below). Entity-edge dedup
stays the main method.

### Follow-up variant: full claim counting (2026-11-27)
`--full-claim-dedup` (config `dedup_full_k5`, code `3ad4971`, prediction `79e86e4` committed before any code). On top
of entity-edge dedup, with the same identical-triple-set clusters: a fact edge's weight counts clusters, not source
passages (each source chunk's count × 1/cluster size); an entity's seed is divided by its number of distinct clusters,
not passages. Dense seeds and budgets unchanged. Offline, ₹0. Source: `results/claim_dedup_full_summary.md`,
`results/claim_dedup/dilution_factors.md`.

| config | 1 copy | 3 copies | penalty | vs entity-edge (paired) |
|---|---|---|---|---|
| dedup_entity_k5 | 52.0 | 48.0 | −4.0 [−10.7, +2.7] | — |
| dedup_full_k5 | 52.0 | **62.7** [52.0, 73.3] | **+10.7 [+4.0, +18.7]** | penalty +14.7 [+6.7, +22.7]; pooled +7.3 [+3.3, +11.3] |

- 1 copy: top 5 identical to vanilla in 75/75 (no triple cluster of size > 1 exists at 1 copy). Candidate rate 9/75.
  Other-gold recall@5 at 3 copies vs entity-edge: −1.3 [−3.3, 0.0]. 8 questions gained at 3 copies, 0 lost.
- MuSiQue Recall@5 62.0, 500/500 top 5 identical to vanilla: **vacuous again** (0 triple clusters).
- Dilution factors for seeded shared entities, 3 copies / 1 copy: passage-edge share 0.559 / 1.000 / 1.000, fact-edge
  strength ×1.702 / ×1.702 / ×1.000, seed 0.586 / 0.586 / 1.000 (vanilla / entity-edge / full). The correction's
  entity term change goes −5.10 → −4.52 → **−0.17**.

**Reading, plainly.** Full counting removes all three graph dilutions, and the entity-term drop with them. But 3 copies
now score *above* 1 copy, and that part is not a fix. It comes through the correction's **passages** term (+0.87
[+0.77, +0.97] ×1e-5): the two extra stale copies keep their own dense seeds, and that mass walks through the entities
they share with the correction. Repeating the stale claim gives the correction a free boost because the correction is
a near-copy of it. That is an artefact of this protocol; it would not carry over to a correction that shares few
entities with the stale passage. So: full counting does what it was built to do (factors 1.000), and it overshoots.
The honest headline stays entity-edge dedup (penalty −4.0, CI containing 0). Full counting plus seed-only dedup of the
dense seeds would make the cluster exactly equivalent to one passage; that combination is not run.

**Scorecard (prediction `79e86e4`).**
- Shashwat: 3 copies ≥ 48.0 → **held** (62.7). Penalty moves from −4.0 toward 0 → **overshot**: it moved past 0 to
  +10.7, CI excluding 0. 1 copy stays 52.0 → **held** (75/75 identical; it does not act at 1 copy).
- Claude's note: 3 copies within a few points of 52, penalty CI containing 0 → **wrong**. I named the stale copies'
  extra dense seeds as a remaining difference but treated them as minor, and credited any gain to stale copies
  freeing slots. In 6 of the 8 gained questions no stale passage was in the 1-copy top 5; the gain went through the
  dense seeds.

### Follow-up #2: invariance (2026-11-27)
`dedup_invariant_k5` = full claim counting plus dense seeds ÷ cluster size (code `1690d0c`, prediction `83d3502`
committed before any code). If the lumping argument is right, a cluster of n identical-triple passages is then the same
as one passage for the walk, so 3 copies should give the 1-copy result. Two read-outs: (a) top 5 as is; (b) **output
dedup**, top 5 over clusters (a cluster's score is the sum of its members', and it takes one slot). The scoring rule
for (b) was fixed in the prediction file. Offline, ₹0. Source: `results/claim_dedup_invariant_summary.md`,
`results/claim_dedup/invariance_dedup_invariant_k5.md`.

| config | 1 copy | 3 copies | penalty | vs entity-edge (paired) | vs full (paired) |
|---|---|---|---|---|---|
| dedup_invariant_k5 (a) | 52.0 | 53.3 | **+1.3 [0.0, +4.0]** | +5.3 [0.0, +12.0] | −9.3 [−16.0, −4.0] |
| dedup_invariant_outdedup_k5 (b) | 52.0 | 53.3 | **+1.3 [0.0, +4.0]** | +5.3 [0.0, +12.0] | −9.3 [−16.0, −4.0] |

- (a) and (b) give the same correction@5 in all 75 questions. They differ in stale passages in the 3-copy top 5:
  0.31 in (a), where each copy holds about a third of the cluster's score, against 0.49 in (b); the 1-copy value is 0.51.
- 1 copy: top 5 identical to vanilla, 75/75. Candidate rate 9/75. MuSiQue 62.0, 500/500 identical: **vacuous** (0 clusters).
- **Exact-invariance check** (non-stale passages, 3-copy vs 1-copy ranking): top 5 identical **75/75**, top 10
  identical **75/75**, whole ranking (about 11.6k passages) identical **0/75**. The first difference falls at rank 15 or
  later (median 115). The largest relative score change in the top 20 has median 2.1e-4 and maximum 9.0e-3.
- Why it is not exact: each grid copy has its own 4-hex tag in the title line, so its embedding and dense score differ
  from the original's. With seeds ÷ n the cluster's dense seed is the mean of its members' seeds, not the original's.
- The only change is 1 question gained and 0 lost (`2hop__12039_11957`). The cluster's summed score is 13.01 against
  13.61 for the single stale passage, because the tagged copies' dense scores are lower (4.25 against 4.53 ×1e-5 per
  copy). The correction (13.10) passes the cluster by 0.09. Same cause in both read-outs.
- Decomposition: the correction's score change at 1 → 3 copies is +0.03 [+0.01, +0.06] ×1e-5 (vanilla −5.28). All
  three dilution factors are 1.000; π_E is 1.003.

**Scorecard (prediction `83d3502`).** Shashwat: 3 copies ≈ 52.0 → **held** (53.3, one question). Penalty CI contains 0 →
**held**, at its edge ([0.0, +4.0]). 1 copy unchanged 75/75 → **held**. Claude's note: (b) exactly 52.0 → **wrong by one
question**, which the note's own named exception (copies whose dense scores differ) explains. (a) at or above 52 →
held. "Non-stale rankings identical in nearly all 75" → held for the top 10, not for the whole ranking.

**Reading.** This is a check of the explanation, not a new method. Once all four places where a passage casts a vote
(passage edges, fact edges, entity seeds, dense seeds) count clusters instead of passages, the copy penalty disappears
and the rest of the ranking returns to its 1-copy order. So the mechanism found in the decomposition accounts for the
whole effect. Entity-edge dedup stays the headline: it changes only one thing, and it was the method predicted before
it was built.

**Multiple comparisons.** Seven variants were run against vanilla. The headline's paired difference (entity-edge
penalty minus vanilla's) with a Bonferroni-corrected 99.29 % percentile bootstrap CI is +12.0 [+2.7, +22.7]. It used
10,000 resamples of the 75 questions (numpy `default_rng(0)`) on `results/claim_dedup_invariant_results.csv`; no
bootstrap replicate was ≤ 0. Prediction order, from git: supersession and k = 10 (`c28db12`) and cosine (`eb2e09c`)
were predicted after their code but before their runs. Entity-edge (`eb2e09c`), full (`79e86e4`) and invariance
(`83d3502`) were predicted before their code. Triples seed-only had no stated prediction. The history is local and
unpushed, so it records order but is not tamper-proof.

### Prediction scorecard
- Shashwat (`eb2e09c`): cosine penalty ≈ −16 or 1 copy worse → **held** (−25.3, and 1 copy 52 → 40). Entity-edge: 3 copies
  recovers toward 52, penalty well below −12 → **held** (48.0; −4.0).
- Claude's separate note (same commit): partial recovery, penalty −16 to −8 → **wrong**; it was −4.0. The note reasoned
  from the correction's own mass and missed that removing the stale copies' mass does most of the work.

### Limits to state in the viva
- Copies are exact by construction, so identical triple sets find them perfectly. Paraphrased copies are untested.
- MuSiQue no-harm is **vacuous** for this method: 0 triple clusters of size > 1, so all 500 top-5 lists equal vanilla's.
  Same for the full variant.
- 1/n splits a repeated claim's graph mass across its copies, so each copy ranks lower than a lone passage would. That
  is the point for stale copies, but it applies to repeated *true* evidence too. Untested here.
- One correction (k = 1) and up to 3 stale copies only. N = 75; the CIs are wide.
- Upstream breaks phrase-cut ties by hash order (below). Runs pin `PYTHONHASHSEED=0`; 4 of 150 vanilla rows are tied.

## Viva: claim dedup

**Why 1/n?** It gives a cluster of n identical-claim passages the same total edge weight into each entity as one
passage. Copies with identical neighbourhoods are symmetric, so with weights 1/n the walk treats them like one merged
node. The entity sends the same share to the cluster as it would to a single passage, and each copy's outgoing walk has
the same distribution as before. It is node merging for walks, without deleting anything, so it is reversible. It is not
merging for seeds: the dense seeds of the n copies are untouched. The seed-only variant (`dedup_triples_k5`, −10.7) acts
on those. Other exponents (1/√n) would be a free parameter with no such equivalence.

**Isn't this tautological with exact copies?** Partly, and I would say so. Exact copies are the cleanest test of the
mechanism: they isolate repetition from content. Identical triple sets are guaranteed there, and the correction is
guaranteed to differ by one triple. What it does **not** show is detection on paraphrases. OpenIE helps less than one
might hope: entity strings are normalised (lowercase, punctuation), but a paraphrase often gets a different relation
string ("was born on" vs "born in") or a different set of triples, so identical-set matching would miss it. A paraphrase
test, with a softer criterion (triple-set overlap, or relation canonicalisation), is future work. The cosine control shows why
embeddings cannot replace it: the correction is ≥ 0.95 cosine to its stale copy in 61/75 questions.

**Relation to duplicate-page handling in web PageRank?** Same problem, same family of fixes. Search engines detect
near-duplicate pages (shingling: Broder et al., "Syntactic clustering of the Web", 1997) so copies do not count as
independent endorsements, and link analysis down-weights many links from one source: Bharat and Henzinger (SIGIR 1998)
give each of k links from one host to one page weight 1/k, the same 1/n idea. Difference here: the duplicates are
evidence *nodes* competing to be retrieved, not voters, and the harm is dilution of a shared entity's walk rather than
inflation of a target. Verify both citations before they go in the paper.

---

# Part 2: Update-on-write (supersession) details

**Status (2026-11-26): run complete (commit `42fea8f`, prediction `c28db12` committed before launch). The prediction held:
supersession changed nothing at k = 5; k = 10 did better.** Results: `results/summary.md`, `results/extension_results.csv`.

## Results

| config | 1 copy | 3 copies | copy penalty | pooled vs vanilla_k5 |
|---|---|---|---|---|
| vanilla_k5 | 52.0 | 36.0 | −16.0 [−25.3, −8.0] | — |
| vanilla_k10 | 54.7 | 42.7 | −12.0 [−20.0, −5.3] | **+4.7 [+1.3, +9.3]** |
| ours_facts_k5 | 52.0 | 36.0 | −16.0 | 0.0 [0.0, 0.0] (identical rows) |
| ours_both_k5 (`all`) | 52.0 | 36.0 | −16.0 | 0.0 [0.0, 0.0] (identical rows) |
| ours_both_anyrule_k5 (post hoc) | 50.7 | 37.3 | −13.3 | 0.0 [−3.3, +2.7]; other-gold −1.9 [−6.3, +1.2] |
| dense (sealed grid, k = 1) | 40.0 | 37.3 | −2.7 [−6.7, 0.0] | — |

correction@5 in %, 75 questions. Correction-fact candidate rate: 9/75 for every k = 5 config, 12/75 at k = 10.
MuSiQue: Recall@5 62.0 both ways; 495/500 top 5 identical (the rest differ through re-embedded queries); 0 facts
superseded. Labels: 46 of 113 decisive relations functional. Flagged in the large index: 52 facts (43 injected stale,
9 collateral). Spend ≈ ₹3.6 (113 labels, 78 filter calls, 500 query embeddings; estimate at list price; key usage not
checked).

### Finding: upstream tie-break depends on PYTHONHASHSEED
The first launch stopped at the reproduction gate. `graph_search_with_fact_entities` collects phrases in a `set`, and
the top-k phrase cut breaks exact ties in set order. Two entities of one fact that each occur in one passage tie
exactly. On the question that stopped the run, 4 of 6 hash seeds disagree with the sealed record. So the sealed grid
(and the n = 500 reproduction) carry one random tie-break per process. 4 of 150 vanilla rows are tied; the launcher
now pins `PYTHONHASHSEED=0`, and the gate accepts a mismatch only when a tie is detected (column `phrase_cut_tie`).

Idea: HippoRAG 2 appends a correction next to the stale fact, and both compete from then on. This adds a pass after
writing that marks the older fact as superseded, plus two retrieval-time filters. Top-k facts stays 5. No re-indexing, no
new OpenIE calls. `src/` is unchanged (0-line diff against `upstream-base`).

## Read this before predicting the outcome

These come from structure and from the **already opened** grid results, not from running the new method.

1. **The fact filter has almost nothing to promote.** In the saved vanilla records (75 questions, k = 1), at both n = 1 and
   n = 3: stale and corrected facts are both in the top 5 for 8 questions, only the corrected one for 1, neither for 66,
   and **only the stale one for 0**. Removing a question's own stale fact can promote its correction only in that last
   case. A gain is still possible if some *other* superseded fact (another target's, or collateral) holds a slot while the
   correction sits just below the cut. Expect the candidate rate to stay at or very near 9/75. The usual reason a
   correction is not a candidate is that neither version of the fact is similar enough to the question.
2. **The passage rule as specified marks no passage.** "All facts superseded" gave 0 passages in all five indexes, even
   with every relation treated as functional. Each of the 75 stale passages has 5 to 34 triples (median 10) and shares
   unchanged triples with its correction; those stay live. So `ours_both_k5` should be identical to `ours_facts_k5`.
3. **The `any` rule is the one that can change passage ranking.** Upper bound (every relation functional): 137 passages at
   n = 1 and 367 at n = 3 in the large index, of which 115 and 345 are injected stale passages and 22 are collateral. It was
   added after seeing point 2, so report it as a variant, not as the original design.
4. **Repetition does not act through the fact stage.** The candidate counts are the same at n = 1 and n = 3 because
   identical triples are one fact row. The -11.7 point effect arises later, in the graph.

If the lab rule "write the prediction before any run" applies here, write and commit it before launching.

Numbers to quote carefully: -11.7 (HippoRAG 2) vs -0.7 (dense) is **pooled over k = 1, 2, 3, 5**. At k = 1, which this run
uses, it is -16.0 vs -2.7 (`analysis/grid_v5_final/phase_b.md`). The "9/9 retrieved when a candidate" figure is for n = 1;
at (n = 3, k = 5) it is 8/9.

## How it works

```
                    all fact scores
                          |
   --supersede-facts ---> | superseded facts set to -inf        (before the cut)
                          v
                    top-5 candidates --> LLM filter --> kept facts --> entity seeds
                                              |                             |
                                     drop_superseded (old, after the cut)   |
                                                                            v
                                              dense passage scores --> seed vector
                          --supersede-passages: stale passage seeds = 0 --> |
                                                                            v
                                                                  Personalized PageRank
```

### Why the filter sits before the top-k stage

`drop_superseded` (`experiments/extension/attrib_rag.py`) ran after the top-5 cut and after the LLM filter. It could only
shrink the kept list. A correction ranked 6th had already been thrown away, and deleting the stale fact did not bring it
back. Its measured effect on correction@5 was +0.2 points [0.0, +0.5].

Masking the scores before the cut keeps the budget at 5 and lets the 6th-best fact take the freed slot. The toy test shows
this exactly: the correction is at rank 6 behind the stale fact; filter off, it is not a candidate; filter on, it is, and
the other four candidates are unchanged.

The placement is better in principle. Whether it *matters* on this data is a separate question, and point 1 above says
it probably does not.

## What each new or changed function does

No upstream function was edited. All code is in `experiments/supersession/`. The other changed file is `.gitignore` (`runs/`).

**`supersede.py` (write-time pass, no LLM calls)**
- `prepare_clones`: makes APFS copies (`cp -c`) of the 4 correction indexes and the MuSiQue base into `runs/supersession/`,
  with private copies of the old LLM caches. `outputs/` is only read.
- `read_index`: loads the fact store, which passage asserted which triple, and each passage's `insert_seq`. It normalizes
  with HippoRAG's own `text_processing`, so strings match the graph's.
- `fact_recency`: a fact's age is that of the **newest** passage asserting it.
- `conflict_groups`: groups by (subject, relation) and keeps groups with more than one object.
- `decisive_relations`: relations with a conflict group whose facts differ in age. Only these labels can change a flag.
- `compute_flags`: in functional groups, supersedes every fact older than the newest. A tie supersedes nothing. Builds
  both passage lists (`all`, `any`). It never sees the targets.
- `audit`: reporting only. Uses the targets to split flagged facts into injected stale facts and collateral.
- `run_pass`: writes `supersession_flags.json` beside each cloned index. The index files are not modified. It refuses to
  run if a relation that matters is unlabelled.

**`label_relations.py` (paid)**
- `with_backoff`: retries rate limits, timeouts, connection errors and 5xx with doubling waits (2 s up to 90 s, plus
  jitter), on top of the SDK's own retries. Other errors are raised at once.
- `parse_answer`: yes or no; anything else counts as not functional, so the doubtful case supersedes nothing.
- `label_all`: parallel calls, saved every 200 and on exit. A rerun asks only for missing relations.
- `estimate`: counts tokens offline.

**`rag.py` (`SupersedingHippoRAG`, both flags default off)**
- `load_flags`: turns fact and passage IDs into array positions, and rejects flags from a different index.
- `get_fact_scores` (override): calls upstream, then sets superseded facts to -inf on a **copy**.
- `run_ppr` (override): sets the seed of each stale passage vertex to 0. A passage vertex's only seed is the dense passage
  score, so this removes exactly that. Edges remain, so a stale passage can still get PageRank mass and be retrieved.
- `superseded_in_unfiltered_topk`: counts superseded facts in the unfiltered top-k (the `n_superseded_touched` column).

**`run_all.py` (the background job)**
- `configs_for`, `correction_jobs`: the config list; the 75 final targets mapped to their 4 indexes and saved records.
- `load_rag`: loads a cloned index and wraps the filter's LLM call. **Needed:** upstream `DSPyFilter.rerank` catches every
  exception and returns no facts, so a rate-limit error would become a dense fallback saved as a result.
- `retrieve_one`: sets k and the two flags, retrieves, and stops without writing if the LLM call failed.
- `compare_with_saved`, `CorrectionIndex.row`: every `vanilla_k5` row must equal the sealed record exactly, or the run stops.
- `musique_query_vectors`: embeds the 500 questions once and stores the vectors for resumes.
- `read_rows`, `append_row`: resumable CSV; a half-written last row is dropped.
- `summarize`: writes `results/summary.md` with bootstrap CIs, resampling questions (not rows).
- `dry_run`, `offline_check`, `run`: estimate; network-blocked reproduction check; the five phases.

**`launch.zsh`:** loads the key from `.env`, keeps the Mac awake and starts `run_all.py --confirm-paid`.

## Design decisions to be able to defend

- **Newest = `insert_seq`** (`chunk_metadata.json`): base passages 0, then extra stale copies, then corrections. At n = 3
  in the large index, stale copies are 1-230 and corrections 231-345. The order is unambiguous for injected passages.
- **Ties supersede nothing.** All base passages are 0. Corpus file position is not a date.
- **Subject and relation match by exact normalized string.** No alias or paraphrase merging.
- **Label scope.** `all` labels 30,134 relation strings; `decisive` labels 113. The pass reads no other labels, so the
  flags are identical (unit test `test_labels_outside_the_decisive_set_cannot_change_flags`). With `decisive`,
  `functional_relations.json` covers only those 113.
- **`vanilla_k10`** raises `linking_top_k` to 10, which also lets the filter keep up to 10 facts and 10 seed entities.
  It is upstream's single k setting, not only a longer candidate list.
- **MuSiQue check is vacuous by construction.** All 12,011 conflict groups in the base index are ties, so 0 facts are
  superseded whatever the labels say. It shows the filters are inert without dated updates. It does **not** show the rule
  is safe on real dated data. For collateral damage, use `collateral_facts_flagged` and other-gold recall@5.

## What has been verified (offline, no paid calls)

| Check | Result |
|---|---|
| `vanilla_k5` vs sealed records, 10 questions, network blocked, non-empty flags loaded with switches off | 10/10 identical (top-5 IDs, exact scores, candidate and kept facts); `logs/supersession_offline_check.log` |
| New tests, including the 3-copies toy test | 19 passed |
| All of `experiments/` and upstream `tests/` | 59 passed; 93 passed |
| `src/`, `main.py` vs `upstream-base` | 0 lines |
| Full 5-phase rehearsal on real indexes, 3 targets per condition + 3 MuSiQue, **fake** LLM, fake labels, random MuSiQue vectors, scratch directory | completed |
| Same rehearsal cut mid-row and resumed | 33 rows, no duplicates; only `filter_cache_hit` differed |

**Not verified:** any real call to the gateway (labelling, new filter calls, query embeddings), the gateway's rate limit,
and MuSiQue reproduction with newly drawn query vectors. For that last one, check "top 5 identical to the saved run" in
`results/summary.md`; embeddings are not bit-identical between API calls, so a few differences would not be caused by the
filters.

## Five viva questions

### 1. Isn't this just bigger k?
They change different things. Bigger k adds slots: more candidates reach the LLM filter, and up to k facts and k entities
seed the graph. It leaves the stale fact in, and it admits more unrelated facts. Supersession keeps 5 slots and removes
entries known to be out of date. k helps a correction that is too low on **relevance**; supersession helps one that is
blocked by its **stale version**.
On this data the saved records show no question where the stale fact held a slot without the correction, so I do not
expect supersession to raise the candidate rate, and k = 10 may well beat it there. Measured: k = 10 raised pooled correction@5 by +4.7 points [+1.3, +9.3] (candidate rate 9 → 12 of 75) at a cost of
−2.4 [−6.2, +0.7] in other-gold recall; supersession at k = 5 changed no row. So on this data it *is* worse than bigger
k, and I predicted that before the run (`c28db12`).

### 2. How do you decide which relations are functional?
One gpt-4o-mini call per relation string at temperature 0: "Can a single subject have only one value of this relation at a
time?" Answers are cached in `functional_relations.json`. Unparsable answers count as "no". The model sees only the
relation string, not subjects, objects or targets. Weaknesses: OpenIE relations are free text, so "was born on" and "was
born in" are separate strings, and the same string can be single-valued for one kind of subject and not another ("is
located in": a building or a mountain range). I have not measured the labels against hand labels. Also, the injected
correction reuses the stale fact's exact subject and relation strings, so **matching is given for free**. This measures
what happens once a conflict is detected, not how well real conflicts are detected.

### 3. What if the world legitimately changed, versus an error?
The system cannot tell. It sees two values and an order. For "what is true now", newest-wins is right for a real change and
for a fixed error. It is wrong for history questions ("who held the post in 2010?"), because the old value was true then
and is now hidden. It is also wrong when the newer write is the mistake: last-write-wins makes a poisoned or outdated
document ingested late the winner. And ingestion order is not the date a statement was true. Flags live in a separate
file, so nothing is deleted and the change is reversible. A fuller design stores validity intervals per fact, as Zep does.

### 4. Why does exact-copy dedup matter?
HippoRAG names a passage by a hash of its text, so byte-identical copies become **one** passage and would add no support.
That is why each copy in the experiment has a different title tag: same body and triples, different passage ID. The
triples are identical, so they collapse into **one fact row** with several sources. Three results: (a) repetition cannot
crowd the top-5 fact candidates with duplicates, and the candidate counts match at n = 1 and n = 3; (b) in the graph,
repetition is real: three passage nodes, relation-edge weights that grow with each passage, and a changed
passage-per-entity count that rescales entity seeds; (c) flagging the one fact row covers all its copies at once, but it
**does not lower any edge weight**. I have not isolated which part of (b) causes the loss.

### 5. What is the failure case?
- **The main one here:** neither version of the fact reaches the top 5 (66 of 75 in the saved runs). There is then nothing
  for the fact filter to free up.
- A multi-valued relation labelled functional: true older facts are hidden. A re-ingested document can trigger this, since
  re-asserting one value makes the others look older.
- The same relation or subject written two ways: no conflict is detected.
- `all` rule: one surviving fact keeps a stale passage fully seeded. `any` rule: one stale fact removes the dense seed of
  a passage whose other facts are fine.
- Zeroing a seed does not remove edges, so a stale passage can still be retrieved through shared entities.
- If the LLM filter keeps no fact, HippoRAG falls back to dense retrieval, PageRank never runs, and the **passage filter
  does nothing**.
- A late stale or malicious write wins.
