# Does graph memory accept a correction? HippoRAG 2, reproduced and stress-tested

A reproduction of **HippoRAG 2** ("From RAG to Memory: Non-Parametric Continual Learning for LLMs", ICML 2025,
[arXiv 2502.14802](https://arxiv.org/abs/2502.14802)) on MuSiQue, plus an extension that asks what happens when a
fact in its memory is corrected: does the correction get retrieved, or does the old fact keep winning?

Shashwat Mishra, CS F429 (Natural Language Processing) project, BITS Pilani. Solo.

The upstream project's README is kept in [`README_UPSTREAM.md`](README_UPSTREAM.md). `src/` and `main.py` are
byte-identical to upstream (tag `upstream-base`); all of my code is in `experiments/` and `demo/`.

## Results in brief

Every number below links to the file it was read from in [`docs/ONE_PAGER_FACTS.md`](docs/ONE_PAGER_FACTS.md) and
[`RESULTS_BRIEF.md`](RESULTS_BRIEF.md). Intervals are 95 % paired-bootstrap CIs (10,000 resamples).

**1. Reproduction.** With gpt-4o-mini and text-embedding-3-small on the first 500 MuSiQue questions, HippoRAG 2
beats dense retrieval on the same passage vectors:

| Metric | HippoRAG 2 | Dense | Gap | Paper's gap (gpt-4o-mini rows) |
|---|---|---|---|---|
| Recall@5 | 62.00 | 56.10 | +5.90 [+3.73, +8.00] | +4.5 |
| F1 | 44.93 | 40.27 | +4.66 [+1.52, +7.69] | +3.3 |

Both of the paper's gaps fall inside these intervals. Absolute numbers are lower than the paper's because of the
smaller models; the gap is what was reproduced.

**2. Stale copies hurt graph memory, not dense retrieval.** I injected 75 counterfactual corrections (a fact *o*
replaced by *o′*) into the index, on a grid of old-fact copies n ∈ {1, 3} × corrections k ∈ {0, 1, 2, 3, 5}.
Going from 1 to 3 old copies changes correction@5 by **−11.7 pts [−17.0, −6.7] for HippoRAG 2** and −0.7 pts for
dense. The difference between the two, −11.0 pts, excludes 0 at every k. Pooled over all cells, the two systems
are not reliably different (+2.5 pts [−6.7, +11.3]).

**3. The mechanism is top-5 crowding.** A closed-form analysis of Personalized PageRank on a toy graph (checked
against igraph to 2.2e-16) gives three possible sources of resistance: no seed for the correction, graph
asymmetry, and top-5 crowding. The records point to crowding by old copies, ordered by passage similarity
(ρ = +0.91), not by node degree (ρ = +0.14).

**4. A contradiction-aware seeding fix works where it fires, but rarely fires.** Dropping the older of two seeded
facts with the same subject and relation makes the correction outrank the old passage in 7 of 7 questions where
it applies and cuts stale passages in the top 5 (contamination@5 0.61 → 0.41 at n = 3, k = 5), with 0 non-target
facts dropped. It does not move correction@5 (+0.2 pts), because 178 of 249 retrieved corrections never had a
seed for it to act on.

**5. My blind prediction was mostly wrong, and that is recorded.** The grid results were sealed by sha256 before
the prediction was committed (`10ed43f`; seal matched 26/26). Of 8 predicted items: 1 hit, 5 misses, 1
untestable, 1 untested. I predicted the filter stage would be the bottleneck; it drops almost nothing.

## Limits

The filter and fix findings rest on 9 and 7 questions. Swaps are synthetic, contradiction detection is an
oracle, passages carry no dates, and injected copies are exact duplicates. One dataset, one LLM.

## Start here

| File | What it is |
|---|---|
| [`RESULTS_BRIEF.md`](RESULTS_BRIEF.md) | All results in plain language, each number with its source |
| [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md) | Clean clone → every number, with the cost of each paid step |
| [`CODE_MAP.md`](CODE_MAP.md) | Every file I added, with its purpose and inputs/outputs |
| [`PROGRESS.md`](PROGRESS.md) | Session log: every run, decision, cost and the seal |
| [`deck/deck.pdf`](deck/deck.pdf) | Presentation slides |
| [`paper/`](paper/) | IEEE paper draft and figures |

Most numbers recompute offline with no API key, from the per-query records in `results/`. Re-running retrieval
needs an OpenAI key; the whole project cost about ₹90 in API usage.
