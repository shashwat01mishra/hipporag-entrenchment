# HippoRAG 2: reproduction, entrenchment diagnosis, duplication-invariant claim counting

CS F429, Group 6: Shashwat Mishra (2024A1PS1260P). Private repo: https://github.com/shashwat01mishra/hipporag-entrenchment
(branch `dev`; access on request). The commit this zip was built from is in `COMMIT.txt`.

## Summary
1. **Reproduction.** HippoRAG 2 vs dense retrieval on MuSiQue with gpt-4o-mini and text-embedding-3-small, n = 500.
   Recall@5 62.0 vs 56.1, gap +5.9 [+3.7, +8.0]; F1 44.9 vs 40.3, gap +4.7 [+1.5, +7.7] (paper: +5.0 R@5, +2.9 F1).
2. **Entrenchment diagnosis.** One injected correction, with the stale fact in 1 or 3 exact-copy passages (75 questions).
   - HippoRAG 2's correction@5 drops 52.0 → 36.0 (penalty −16.0 [−25.3, −8.0]). Dense: −2.7 [−6.7, 0.0].
   - Supersession (filtering stale facts) is a null; top 10 facts only partly helps (−12.0).
   - An exact PPR decomposition puts the loss in the entity term (−5.10 of −5.28 ×1e-5). Copies dilute the entities the correction depends on.
3. **Duplication-invariant claim counting** (`dedup_invariant_k5`). Passages with identical OpenIE triple sets form a
   cluster, and a cluster of n counts as one claim on passage–entity edges, fact edges, entity seeds and dense seeds.
   - Penalty +1.3 [0.0, +4.0]. Non-stale top 10 at 3 copies = 1-copy top 10 in 75/75 questions.
   - vs vanilla +17.3, Bonferroni (7 variants) CI [+6.7, +30.7]. Entity-edge dedup alone gives +12.0 of that.
   - Limits: exact copies only; MuSiQue no-harm check is vacuous (0 clusters); headline chosen post hoc.
   - See `docs/EXTENSION_NOTES.md` and `docs/course/SLIDES_OUTLINE.md`.

## Layout
| Path | Contents |
|---|---|
| `src/`, `main.py`, `setup.py`, `pyproject.toml`, `LICENSE` | Upstream HippoRAG 2, byte-identical to tag `upstream-base` |
| `experiments/` | All our code: `run_subset.py`, `bootstrap_gap.py`, `launch_run.zsh` (reproduction); `extension/` (entrenchment grid, attribution, analysis); `theory/`; `supersession/` (update-on-write, and `run_all.py`, the runner for every retrieval config); `claim_dedup/` (clusters, `rag.py` method, `decompose.py`, `mechanism.py`, `invariance.py`, `bonferroni.py`). Tests in each `tests/` |
| `tests/` | Upstream unit tests |
| `results/` | All result CSVs, summaries, per-query JSON and the sealed grid records (`extension/grid_v5_20261109`, `SEAL.sha256`) |
| `PREDICTION*.md`, `notes/prediction.md` | Predictions, each committed before its run |
| `docs/EXTENSION_NOTES.md`, `docs/course/SLIDES_OUTLINE.md`, `PROGRESS.md`, `REPRODUCIBILITY.md` | Method notes, slides and viva answers, session log with costs, full paid-step guide |
| `docs/HASH_MAP.md` | Old → new commit hashes after the 2026-11-27 commit-message rewrite (code and dates unchanged) |
| `reproduce/dataset/musique*.json`, `outputs/musique/openie_results_ner_gpt-4o-mini.json` | MuSiQue data and upstream's released OpenIE extractions (shipped by upstream) |
| `requirements.txt`, `env/requirements-lock.txt` | Upstream requirements; exact versions used (includes `-e .`) |

## Setup (Python 3.10.22, macOS/APFS)
```zsh
uv venv --python 3.10 .venv && uv pip install --python .venv/bin/python -r env/requirements-lock.txt
.venv/bin/python -m pytest tests -q --ignore=tests/integration      # upstream, 93 pass
.venv/bin/python -m pytest experiments -q                           # ours, 72 pass
printf 'OPENAI_API_KEY=<key>\n' > .env && chmod 600 .env             # only for paid steps; gateway https://api.aicredits.in/v1
```

## Reproducing each table
**Offline from this zip (₹0, no key):**
| Result | Command |
|---|---|
| Reproduction gap CIs (`results/musique_n500/bootstrap_n500.txt`) | `.venv/bin/python experiments/bootstrap_gap.py --hipporag results/musique_n500/hipporag_per_query_n500.json --dense results/musique_n500/dense_per_query_n500.json` (add `--first 100` for n = 100) |
| Entrenchment grid tables, dense penalty, attribution | `.venv/bin/python experiments/extension/analysis.py --results results/extension/grid_v5_20261109 --targets experiments/extension/data/targets_v5.jsonl --final experiments/extension/data/targets_final.jsonl --out analysis/grid_v5_final` (byte-identical to our committed copy) |
| Grid seal (25 records) | `cd results/extension/grid_v5_20261109 && grep jsonl SEAL.sha256 \| sed 's#results/##' \| shasum -a 256 -c -` |
| Bonferroni CIs (headline) | `.venv/bin/python -m experiments.claim_dedup.bonferroni` |
| PPR theory check | `.venv/bin/python experiments/theory/verify_margin.py` |

**Needs the indexes, which are not in the zip (see below):**
| Result | Command | Cost given the indexes |
|---|---|---|
| Supersession (`results/summary.md`, `extension_results.csv`) | `zsh experiments/supersession/launch.zsh --scope decisive --passage-rules all any` | ≈ ₹3.6 (113 labels, ~78 filter calls) |
| Claim-dedup table (`results/claim_dedup_invariant_{results.csv,summary.md}`) | `zsh experiments/supersession/launch.zsh --offline --scope decisive --configs vanilla_k5 vanilla_k10 dedup_cos095_k5 dedup_triples_k5 dedup_entity_k5 dedup_full_k5 dedup_invariant_k5 dedup_invariant_outdedup_k5 --musique-configs vanilla_k5 dedup_invariant_k5 dedup_invariant_outdedup_k5 --out results/claim_dedup_invariant_results.csv --summary results/claim_dedup_invariant_summary.md` | ₹0 from the LLM caches (`--offline` blocks the network; run `run_all.py --cache-check` first). Earlier tables: same with `claim_dedup_results` / `claim_dedup_full_results` and the configs in `PROGRESS.md` |
| Decomposition, mechanism, invariance (`results/claim_dedup/*`) | `PYTHONHASHSEED=0 .venv/bin/python -m experiments.claim_dedup.decompose --config <cfg>`; same for `mechanism`; `invariance --config dedup_invariant_k5` | ₹0 |

`--scope decisive` matters: the default `all` would label about 30,000 relations (≈ ₹18.7).

## Excluded, and how to regenerate
| Excluded | Size | Regenerate |
|---|---|---|
| Reproduction indexes `outputs/{hipporag,dense}_n{100,500}_musique` (embeddings, graph pickle, LLM cache) | ~3 GB | `launch_run.zsh` runs in `REPRODUCIBILITY.md` §2: n = 100 ₹17.4 + ₹3.1, n = 500 ₹36.4 (paid) |
| Grid cell indexes `outputs/extension/grid_v5_20261109` | ~30 GB (APFS clones) | `REPRODUCIBILITY.md` §4: vectors + `run_cells.py` (paid, ≈ ₹33.3 incl. long-context arm; targets ≈ ₹3.6) |
| `runs/supersession/` working clones and filter/label LLM caches | 7.4 GB (caches 1.5 MB) | Made from the two above by `supersede.py --prepare` (offline) and the supersession run |
| Grid embeddings `outputs/extension/grid_v5_20261109/vectors.npz` (in `SEAL.sha256`) | 7.9 MB | `experiments/extension/vectors.py` (paid, ≈ ₹0.22) |
| `runs/supersession/musique_query_vectors.npz` | 3 MB | Built by the supersession run (500 query embeddings, < ₹0.05) |
| `.env`, `.venv/`, `logs/`, `.git/`, caches, `__pycache__`, upstream's Llama OpenIE file and HotpotQA/2Wiki data | — | Not needed; key lines of logs are in `PROGRESS.md` |

Rebuilt indexes will not be bit-identical: the API re-embeds queries and passages. The committed CSVs and per-query files are the record. Every run's commit hash is in its summary.
