# Claim dedup ("one claim, one vote"): built and tested; NOT RUN

Status 2026-11-26: code, toy test and cost check done. The run has not been launched. No retrieval result of a dedup
config has been looked at; only cluster counts and the vanilla decomposition below.

## Method
`--claim-dedup` (config names `dedup_*_k5` in `experiments/supersession/run_all.py`), default off. Passages are grouped
into claim clusters. Before PPR, every passage's dense seed is divided by its cluster's size, so a cluster of n
copies has the seed mass of one passage. Entity seeds, edges and the top-5 budget are unchanged.

- `clusters.py`: `cosine_labels` (single linkage at cosine >= τ, for τ in 0.90, 0.95, 0.98) and `triple_labels`
  (identical non-empty set of extracted triples; **my addition**, not in the spec; reason below).
- `rag.py`: `ClaimDedupHippoRAG.prepare_dedup` builds a 1/size factor per passage vertex; `run_ppr` multiplies
  the finished seed vector by it. With `claim_dedup = None`, every call goes straight to upstream (tested
  against `HippoRAG.retrieve`).
- `decompose.py`: the diagnosis (below).

## Diagnosis: where the copy penalty comes from (vanilla, offline, `results/claim_dedup/decomposition.md`)
PPR is linear in its seed. A passage's score splits exactly into three terms: its **own** dense seed, **other
passages'** dense seeds arriving by walks, and the **entity** seeds arriving by walks. They sum to the score within
5.4e-5 relative, which is PRPACK solver precision. 73 questions; 12 lose the correction from 1 to 3 copies.

| correction's score (×1e-5) | 1 copy | 3 copies | change [95 % CI] |
|---|---|---|---|
| own dense seed | 11.60 | 11.20 | −0.40 [−0.43, −0.37] |
| other passages | 0.89 | 1.12 | +0.23 [+0.20, +0.26] |
| **entity seeds** | 10.68 | 5.57 | **−5.10 [−7.10, −3.36]** |

The margin over the rank-5 passage falls by 6.36 [−8.90, −4.14]. The entity term accounts for −6.45 of that. The own
term moves by +0.16 [−0.31, +0.64]. **The penalty is entity-mass dilution.** Upstream divides each entity's seed by the
number of passages containing it, and the walk out of an entity is split across its passages. Two extra stale copies
add passages to every shared entity. The stale copies do not win by dense votes: they also lose entity mass.

There was no `entrenchment_logger` in the repo, git history or `~/work`. This decomposition replaces it.

## Why the spec's method is unlikely to work (structure only, no dedup result seen)
1. **It acts on the wrong term.** It divides dense seeds; the penalty is in the entity term.
2. **Cosine does not separate a correction from its stale copies.** A correction is the stale passage with one value
   swapped:

   | τ | correction joins a stale copy's cluster | the 3 stale copies all clustered |
   |---|---|---|
   | 0.90 | 73/75 | 75/75 |
   | 0.95 | 61/75 | 72/75 |
   | 0.98 | 37/75 | 56/75 |

   When it joins, all 4 seeds are divided by 4. The 3:1 ratio is unchanged, and at 1 copy the correction's seed is halved.
3. **Reading trap.** The penalty (3 copies minus 1) can shrink because 1 copy gets *worse*. The summary prints both
   levels and how often the correction shared a stale cluster (`correction_in_stale_cluster`).

`dedup_triples_k5` avoids point 2 by construction: the copies are exact, so their triple sets are identical and the
correction's differs. On this data that is close to tautological. It would be properly tested on paraphrased copies.

A method aimed at the diagnosis would count claim clusters rather than passages in the entity term: divide an
entity's seed by the number of distinct clusters containing it, and/or merge duplicate passage nodes in the walk.
That is not built.

## Clusters of size > 1 (from the indexes, no retrieval)
| index | cos 0.90 | cos 0.95 | cos 0.98 | triples |
|---|---|---|---|---|
| MuSiQue base (11,656 passages) | 196 | 175 | 141 | 0 |
| correction index, 1 copy | 306 | 262 | 188 | 0 |
| correction index, 3 copies | 310 | 288 | 246 | 115 |

Largest cluster: 4 on MuSiQue, 5 at 3 copies. Single linkage can chain; the sizes stay small here. The float32 and
float64 similarities give identical labels.

## Tests (offline)
`pytest experiments/claim_dedup`: 5 passed. Toy test (3 stale copies with identical vectors and triples, 1
correction with a different body): the stale cluster's total seed equals one passage's seed; nothing else in the
seed vector changes; the correction moves up and above every stale copy, for both `cos0.95` and `triples`.
The toy is built so the correction is **not** near the stale copies. Point 2 says the real data mostly are.

## Cost and launch (not launched)
`run_all.py --cache-check`: all 800 filter prompts needed are cached; MuSiQue query vectors exist. **0 new calls,
₹0.** Command (PYTHONHASHSEED is pinned by the launcher):

```
nohup zsh experiments/supersession/launch.zsh --scope decisive \
  --configs vanilla_k5 vanilla_k10 dedup_cos090_k5 dedup_cos095_k5 dedup_cos098_k5 dedup_triples_k5 \
  --musique-configs vanilla_k5 dedup_cos090_k5 dedup_cos095_k5 dedup_cos098_k5 dedup_triples_k5 \
  --out results/claim_dedup_results.csv --summary results/claim_dedup_summary.md >> logs/claim_dedup_run.log 2>&1 &
```
Commit a prediction first. The headline is the "Copy penalty" table in `results/claim_dedup_summary.md`; dense
(sealed grid, k = 1) is 40.0 → 37.3, penalty −2.7 [−6.7, 0.0].
