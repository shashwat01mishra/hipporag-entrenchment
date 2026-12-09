# Progress log

## 2026-10-14: Session 1: setup (no experiment runs, $0 API spend)

**Repo.** I forked OSU-NLP-Group/HippoRAG to shashwat01mishra/HippoRAG and cloned it to `C:\s_50\NLP project`. `upstream` points to the original repo. Tag `upstream-base` = `d5c8329` (upstream main on this date, package 2.0.0a5; the tag is local only). Work happens on branch `dev`, and `main` is identical to upstream.

**Platform decision.** I'm using WSL2 Ubuntu 26.04, because tmux needs Linux and a Windows venv can't be used from WSL. The repo lives on the Windows drive (`/mnt/c/s_50/NLP project`), and `.venv` is a Linux venv (Python 3.10.22 via uv 0.13.1, `UV_LINK_MODE=copy`). tmux 3.6 was already installed in WSL. The Windows side has Python 3.12/3.11, git 2.52, gh 2.98 and uv 0.12.1, and no Python 3.10. I/O on `/mnt/c` is slow; importing torch takes minutes on a cold start.

**Install.** `uv pip install -e .` works (torch 2.5.1+cu124 with no GPU visible, so CPU only). `from hipporag import HippoRAG` imports. Offline unit tests: **93/93 pass**. I skipped `tests/integration/` because it hits paid APIs.

**Secrets.** `.env` holds `OPENAI_API_KEY=` and is gitignored. Nothing in the code loads `.env` (there's no python-dotenv), and the OpenAI SDK reads `OPENAI_API_KEY` from the environment. So each shell needs `set -a; source .env; set +a`.

**Data.** `reproduce/dataset/musique.json` (12.5 MB, 1,000 questions) and `musique_corpus.json` (6.2 MB, 11,656 passages) already ship in git. The HF copies are sha256-identical. `osunlp/HippoRAG_v2` is a redirect to `osunlp/HippoRAG_2`, so they're the same dataset repo.

**OpenIE cache.** The shipped `outputs/musique/openie_results_ner_gpt-4o-mini.json` (11,656 docs) has the right path and name but **no `provenance` block**, so `HippoRAG.__init__` rejects it with `StateConsistencyError` (verified offline). The fix needs no src edit: `python experiments/stamp_openie_cache.py` writes a copy with the expected provenance to `outputs/musique/gpt-4o-mini_text-embedding-3-small/openie_state.json`, which is read first. Verified offline: all 11,656 corpus chunks are cached, so OpenIE makes 0 API calls. The provenance must be computed through `src.hipporag` imports, as `main.py` does, because it records class module paths. Caveat: the stamp asserts that the shipped extractions came from the current prompt and settings, and I can't verify that.

**Gotcha.** HippoRAG and StandardRAG use the same working dir (`<save_dir>/gpt-4o-mini_text-embedding-3-small`), and their index manifests conflict (`rag_type`). So the dense baseline needs its own `--save_dir`.

**Incident.** A quoting bug made one offline verification run write the stamped file into the real `outputs/musique/`. I deleted it the same session; `outputs/` again matches upstream.

**Code map.** See `notes/code-map.md`.

**Next.** Fill in `.env`, then do the sample sanity run (< $0.01), the dense baseline (~$0.3–0.5), and the HippoRAG run on MuSiQue after stamping.

## 2026-10-16: Session 2: move to WSL filesystem (no experiment runs, $0 API spend)

- Pushed `dev` (`f40d4c3`) and the `upstream-base` tag (`d5c8329`) to origin. The fork also has upstream's `backup-main` and `develop` branches, which were copied in when the fork was made.
- The new working copy is `~/nlp-hipporag` (WSL ext4), on `dev`, with tags fetched and `upstream` added. `.venv` was recreated (Python 3.10, uv); the unit tests pass **93/93**. `.env` was copied over (`chmod 600`, key still empty). `/mnt/c/s_50/NLP project` is left untouched until the new copy is confirmed.
- WSL git: identity is set to match Windows. Push auth goes through the Windows Git Credential Manager (`credential.helper`), with no gh in WSL and no sudo. A `git push --dry-run` authenticates OK.
- `outputs/musique/openie_results_ner_meta-llama_Llama-3.3-70B-Instruct.json` is 24,191,460 bytes, with 11,656 docs and 144,511 triples (gpt-4o-mini: 127,640 triples). It also has no `provenance` block, so it would be rejected like the gpt-4o-mini file. Not stamped.
- CLAUDE.md now has three more rules: every run gets its own `--save_dir`; base indexes are copied per condition, never modified; offline temp-dir verification is OK, but writing under `outputs/` is not.
- The run commands now use their own save dirs (`outputs/sanity_sample`, `outputs/dense_musique`, `outputs/hipporag_musique`). The stamp targets `outputs/hipporag_musique`.
- Incident: a shell-quoting bug in a commit command executed backticked words from the log text as commands in WSL. Everything failed harmlessly (command-not-found, plus a repeated `git push --dry-run`). I checked afterwards: no files changed, no commit, remote unchanged.
- The unit tests leave an empty `outputs/gpt-4o-mini_nvidia_NV-Embed-v2/`. I left it in place (outputs/ rule).

## 2026-10-16: Session 2 (cont.)

- Pushed `3e75020` to origin `dev`.
- With explicit authorization, `rmdir`'d the empty `outputs/gpt-4o-mini_nvidia_NV-Embed-v2/` in `~/nlp-hipporag`.
- New CLAUDE.md rule: multi-line text goes through the file-write tool, never shell strings (two quoting incidents in two sessions).
- Sanity run (a) was reported as passed, but no trace of it was found: there's no `logs/sanity_sample_*.log` and no `outputs/sanity_sample/` in either copy or under `~`/`/tmp`, and both `.env` files still have an empty key. So the deletion of `/mnt/c/s_50/NLP project` is on hold pending the user's confirmation. That copy is clean (no uncommitted changes, unpushed commits or stashes), so it holds nothing that isn't on GitHub, apart from a rebuildable `.venv` and an empty `.env`.

## 2026-11-08: Session 3: move to MacBook Pro M5 (no experiment runs, $0 API spend)

- The Windows/WSL laptop is unreachable (dead screen). Both WSL copies are gone with it; GitHub `dev` was complete, so nothing was lost. The Session 2 open item (deleting `/mnt/c/s_50/NLP project`) is moot.
- Cloned `dev` to `~/nlp-hipporag` on macOS (arm64), fetched tags, added `upstream`. Verified HEAD = `3c01a1e`, `upstream-base` = `d5c8329`.
- Installed via Homebrew: uv 0.13.7, tmux 3.8, gh 2.103.3.
- `.venv`: Python 3.10.22 (uv-managed, aarch64), same patch version as on WSL. `uv pip install -e . pytest` installed cleanly on arm64; `uv pip check` reports all 81 packages compatible. torch 2.5.1 is the macOS build (CPU + MPS available, no CUDA); `from hipporag import HippoRAG` imports.
- Offline unit tests (excluding `tests/integration/`): **93/93 pass**, in 7.6 s (WSL on `/mnt/c` took minutes just to import torch). As before, the tests leave an empty `outputs/gpt-4o-mini_nvidia_NV-Embed-v2/`; left in place (outputs/ rule).
- `.env` created with an empty `OPENAI_API_KEY=`, `chmod 600`, gitignored (`.gitignore:24`). Key not yet filled in.
- Git on this Mac: no identity was configured; set to match previous commits (`Shashwat <shashwatmishravats@gmail.com>`). Credential helper is `osxkeychain`; gh is not logged in, so push auth is not yet set up.
- CLAUDE.md: scope replaced with the revised scope from 23 Oct (after Presentation 1); deadlines updated (Eval 2 planned for 13 Nov, paper 14 Nov, may move); platform note added.
- Not yet done (carried over from Session 1): sample sanity run, dense baseline, HippoRAG MuSiQue run with the stamped OpenIE cache.
- After the commit, the repo was moved to `~/work/S50/nlp-hipporag` (the path above is outdated); `.venv` was rebuilt there and the tests pass 93/93 again.

## 2026-11-08: Session 4: gateway setup, sanity run, 100-query subset (both modes)

### Methods details
- **Gateway.** All LLM and embedding calls go through AICredits (`https://api.aicredits.in/v1`), an OpenAI-compatible, rupee-billed gateway; I can't pay OpenAI directly. Key in `.env` as `OPENAI_API_KEY`, loaded per shell. Model IDs: `gpt-4o-mini` (the gateway resolves it to `gpt-4o-mini-2024-07-18`, the snapshot that produced the shipped OpenIE extractions) and `text-embedding-3-small` (1,536-d). Smoke test: `experiments/smoke_test_gateway.py`.
- **Embedding routing.** `main.py` has no flag for `embedding_base_url`, so in `main.py` runs the embedding client falls back to the env var `OPENAI_BASE_URL` (the sanity run used this; its manifest records `embedding.base_url: null`). From the subset on, runs use `experiments/run_subset.py`, which passes `embedding_base_url` explicitly, so it is recorded in BaseConfig and the index manifest; `OPENAI_BASE_URL` is unset at launch.
- **`max_tokens`.** For non-OpenAI hosts that aren't registered gateways, HippoRAG sends `max_tokens` rather than `max_completion_tokens` (`chat_max_tokens_key`, `llm/gateways.py`).
- **Stamp caveat.** The stamp asserts that the shipped extractions came from the current OpenIE prompt and settings. The model snapshot matches; the prompt cannot be verified.
- **Stamp provenance** records `llm_name` and `llm_base_url`, so a stamp is per model ID and endpoint. A stamp made for `api.openai.com` is rejected with the gateway URL (verified). `stamp_openie_cache.py` now takes both as required args.
- **Shared passage vectors.** The dense run reuses HippoRAG's chunk embeddings (`experiments/share_chunks_to_dense.py`), so both modes rank with identical passage vectors and the comparison isolates the graph. Verified before copying: HippoRAG's preprocessing leaves MuSiQue docs unchanged (same texts, same IDs), same namespace and file layout, identical manifest `embedding` sections and embedding model class. StandardRAG writes its own manifest on the empty store first; the parquet is then copied (sha256-identical) and reopens with 11,656 rows matching the corpus.
- **Subset.** Each subset is the first N questions of the authors' 1,000-question MuSiQue sample (`reproduce/dataset/musique.json`, file order), not a fresh random draw; the full 11,656-passage corpus is always indexed. BaseConfig of `run_subset.py` vs `main.py` with identical flags: 68 fields, only `embedding_base_url` differs.
- **`--embedding_batch_size 128`** (default 8). Can't change results: slices are sent sequentially and reassembled by the API's `index` field (checked), normalization is per row, and the batch size is not in the manifest.
- **Guards.** `experiments/launch_run.zsh` refuses a dirty tree, logs commit + `src/`/`main.py` diff vs `upstream-base`, and for HippoRAG runs executes `experiments/verify_openie_cache.py` with the exact launch args, aborting unless OpenIE would process 0 chunks (tested both ways).
- **Interruptions.** The LLM cache (`<save_dir>/llm_cache/*.sqlite`) commits each call, so reruns are free for completed calls in the same save_dir. Embedding passes are not resumable: a store is written once at the end of its pass.

### Runs (all code at `78b8d99`, `src/` and `main.py` identical to `upstream-base`)
| Run | Save dir | n | Recall@5 | F1 | EM | Wall time | Tokens | Est. ₹ (list × 1.3) |
|---|---|---|---|---|---|---|---|---|
| sanity (`main.py`) | `outputs/sanity_sample` | 1 (3 passages) | 1.0 | 0.0 | 0.0 | 30 s | 6.4k in / 1.0k out | ₹0.135 (list) |
| HippoRAG 2 | `outputs/hipporag_n100_musique` | 100 | 59.75 | 48.48 | 38.0 | 100 min (91 min embedding) | LLM 428k in / 15.3k out; embed 3.88M | ₹17.29 |
| Dense | `outputs/dense_n100_musique` | 100 | 55.25 | 40.30 | 31.0 | 3.7 min | LLM 141k in / 9.8k out; embed queries only | ₹3.09 |

- Paper (Llama-3.3-70B + NV-Embed-v2, n=1,000): Recall@5 74.7 vs 69.7 (+5.0), F1 48.6 vs 45.7 (+2.9). Here at n=100: Recall@5 +4.5, F1 +8.2. n=100 is too small to read the F1 gap; the full run decides.
- Sanity F1 0: the reader answered "David Eagleman" (gold "Thomas C. Sudhof") with the gold passage at rank ≤ 2, so this is a reader error, not a pipeline fault.
- Embedding throughput was about 43 items/s at batch 128, so the HippoRAG index took 91 min (my estimate was 25–45 min).
- Logs: `logs/sanity_sample_20261108_113537.log`, `logs/hipporag_n100_20261108_143404.log`, `logs/dense_n100_20261108_161502.log`.

### Spend
- Smoke + sanity: ₹0.17 (key usage; list estimate ₹0.135, so the multiplier is ~1.26; using 1.3 from now on).
- Subset: ≈ ₹20.4 estimated (list × 1.3); actual key usage to be recorded. Running total ≈ ₹20.6 of the ₹100 cap.
- **Actual (key usage after the subset): ₹17.58 total, so the subset cost ≈ ₹17.41** (estimate ₹20.4). Effective ≈ 1.11× list at ₹88/$, matching the gateway catalog. Multiplier from now on: **1.15×**. Wallet ₹82.42.

## 2026-11-08: Session 4 (cont.): 500-query subset, paired bootstrap CIs

### Decisions
- Option (a): 500 queries, both modes (full 1,000 deferred). Save dirs `outputs/hipporag_n500_musique` and `outputs/dense_n500_musique` are copies of the n=100 save dirs (working dir + `llm_cache`), so the index and the first 100 questions' LLM calls are free. Copying is allowed under "experiments never modify a base index": the n=100 dirs stay untouched. Neither manifest records any save-dir path.
- Same launcher and guards as the n=100 runs.
- `run_subset.py` now writes `<save_dir>/per_query_n<N>.json` (question, answer, top-5 docs, gold docs/answers, in sample order) after `rag_qa`. BaseConfig diff vs `main.py` unchanged (68 fields, only `embedding_base_url`). The n=100 runs predate the dump and the LLM cache stores responses only, so n=100 per-question scores can't be rebuilt offline; the n=100 CIs come from the first 100 questions of the n=500 runs, valid only if that slice reproduces the n=100 pooled numbers exactly (checked below).
- `experiments/bootstrap_gap.py`: paired bootstrap, resampling questions (10,000 resamples, seed 0, percentile 95% CI), per-question scores recomputed with the repo's evaluators. Tested offline on synthetic dumps, including a misaligned-pairing rejection.
- Extension planning: OpenIE won't run on injected passages (triples copied from the cache by a deterministic swap), so that cost line is dropped.

### Estimate (500-query run, 400 new questions, list × 1.15)
- HippoRAG 2: 400 × (4,284 in + 153 out) ≈ ₹29.7. Dense: 400 × (1,408 in + 98 out) ≈ ₹10.9. Query embeddings negligible. **Total ≈ ₹40.7**; leaves ≈ ₹41.7 under the ₹100 cap (≥ ₹15 margin required).

### Runs (code at `e859053`, `src/` and `main.py` identical to `upstream-base`; OpenIE guard: 0 chunks)
| Run | Save dir | n | Recall@5 | F1 | EM | Wall time | New LLM tokens | Est. ₹ (list × 1.15) |
|---|---|---|---|---|---|---|---|---|
| HippoRAG 2 | `outputs/hipporag_n500_musique` | 500 | 62.00 | 44.93 | 30.8 | 26 min | 1.71M in / 59.2k out | ₹29.6 |
| Dense | `outputs/dense_n500_musique` | 500 | 56.10 | 40.27 | 27.6 | 15 min | 560k in / 39.0k out | ₹10.9 |

- No index work: every embedding store logged "Inserting 0 new records"; only the 500 query embeddings were fetched.
- Logs: `logs/hipporag_n500_20261108_184611.log`, `logs/dense_n500_20261108_191236.log`. Per-query: `<save_dir>/per_query_n500.json`.
- **Cache check.** Expected 1,000 / 500 cache rows; got 1,002 / 500. HippoRAG filter calls: exactly 400 new (all first-100 filter calls hit). QA calls: 402 new; the 2 extra are questions 7 and 11, whose reader prompt changed so the cache missed. Likely cause (not verified): query embeddings are re-fetched and not bitwise reproducible, which can reorder the top-5 passages. Consequence: **reruns are not exactly reproducible at the answer level** even with the LLM cache.
- So the first-100 slice reproduces the n=100 run's Recall@5 (59.75) and EM (38.0) and all dense numbers, but HippoRAG F1 is 48.15 vs 48.48 logged. The n=100 CIs below are for that slice, not bit-for-bit for the n=100 run.

### Paired bootstrap 95% CIs (gap = HippoRAG 2 − dense; 10,000 resamples of questions, seed 0)
| n | Recall@5 gap [CI] | F1 gap [CI] | EM gap [CI] |
|---|---|---|---|
| 100 (first 100 of the n=500 runs) | +4.50 [−0.50, +9.67] | +7.84 [+0.49, +15.51] | +7.00 [−1.00, +15.00] |
| 500 | **+5.90 [+3.73, +8.00]** | **+4.66 [+1.52, +7.69]** | +3.20 [+0.00, +6.40] |

- Paper (n=1,000, Llama-3.3-70B + NV-Embed-v2): Recall@5 +5.0, F1 +2.9. Both paper gaps fall inside the n=500 CIs. At n=500 both gaps exclude 0.
- Per question at n=500: Recall@5 HippoRAG better 113 / dense better 52 / tied 335; F1 90 / 61 / 349.

### Spend
- n=500 runs: list ₹35.2 (from cache-metadata tokens), ≈ ₹40.5 at 1.15×, ≈ ₹39.1 at the observed 1.11×.
- **Actual: key usage ₹54.02 total, so the n=500 runs cost ₹36.44** (≈ 1.04× list at ₹88/$). Wallet ₹45.98; cap headroom ₹45.98.
- **Correction.** An earlier version of this entry (commit `2fcf3be`) misread ₹45.98, the wallet balance, as key usage. That gave a cost of ₹28.40 and a prompt-caching explanation for it, with LLM 0.85× / embeddings 1.2× multipliers. All of that is withdrawn: the real cost is at about list price, so no discount needs explaining.
- **Multiplier from now on: ≈ 1.1× list for all calls** (subset 1.11×, n=500 1.04×).
- Decision: the full 1,000 is not run now. The remaining 500 questions are ≈ ₹44 list ≈ ₹48 at 1.1×, more than the ₹45.98 wallet; with the ₹15 margin they would need ≈ ₹20 top-up and the cap raised to ≈ ₹120.

### Evidence backup
- `results/musique_n500/`: both per-query files (sha256-identical copies), the bootstrap outputs for n=100 and n=500, and a README with provenance. Tracked in git (≈ 5.2 MB of JSON); no embeddings or caches.

## 2026-11-08: Session 5: extension harness, offline (no API calls, ₹0 spend)

- Built `experiments/extension/` (steps 1–7; file list in its README). `src/` and `main.py`: 0-line diff vs `upstream-base`. Tests: extension 21/21, upstream 93/93.
- Targets: 120 (60 rare o′, freq_graph = 1; 60 common, freq_graph 10–143, median 17.5) from 291 eligible questions (seed 0). 118/120 anchor on the last hop. `.gitignore` now un-ignores `experiments/extension/data/`.
- Relation-as-type proxy is noisy (e.g. "part of the FA Cup", "born in Sweden, Oregon"); targets need manual review before the run.
- Offline rehearsal on an APFS clone of `outputs/hipporag_n100_musique` (scratchpad, cell n=3,k=5, random stand-in vectors, fake filter, network blocked): `verify_openie_cache.py --extra_docs` reports 0 chunks needing OpenIE (12,496 cached); 0 embedding API calls (1,022 frozen vectors served: 840 passages + 182 facts, 0 entities); index 9.7 s, 0.088 s per traced query; 0.97 GB of non-shared disk per k≥1 cell. Base dir unchanged (inode/size/mtime of all 153 files).
- Dry-run, full grid at 120 targets: 240 filter calls ≈ ₹10.6, embed-once ≈ ₹0.20, so ≈ ₹10.8 without the long-context arm; 1,200 reader calls ≈ ₹64.3, so ≈ ₹75.1 with it. Disk 7.9 GB for all cells; wall ≈ 13 min + 45 min.

## 2026-11-09: Session 6: target v2 picker, analysis, attribution rule (offline, ₹0 spend)

### Decisions
- **Targets v2.** o′ is chosen by gpt-4o-mini: one call per eligible target, picking from ≤ 8 same-relation candidates that pass the surface checks (≤ 4 rare + ≤ 4 common, topped up), or "none". The anchors, strata, collision rules and the deterministic text/triple swap are unchanged from v1. **The triples stay copied from the OpenIE cache with o replaced, not extracted.** LLM cache: its own namespace, `outputs/extension/target_selection_v2/llm_cache`. Code: `select_targets_v2.py`. Not run yet: waiting for OK.
- **Canonicalization = oracle detection.** The fix keeps exact match on the normalized (subject, relation). The correction's triple shares the old triple's subject and relation by construction, so detection of the injected contradiction is perfect. The fix measures resolution under perfect detection; detection quality is out of scope. Known false-positive path: a multi-valued relation re-asserted by an injected variant. The analysis counts drops of non-target facts.
- **Tolerance at analysis time.** Records keep only raw best-new / best-old scores; `analysis.py` reports outranks / near-tie / loses at 0, 0.5 %, 1 % and 2 %.
- **Attribution.** First failing stage, configurable: A new fact not a candidate → B filter dropped it → C o′ not seeded → D margin favours old beyond the tolerance → E outranks or ties but outside the top 5.
- Run root approved: `outputs/extension/<run_id>/`. Free disk 841 GiB (7.9 GB needed). Long-context arm: four corners (1,1), (1,5), (3,1), (3,5) by default.
- **Correction to Session 5:** the v1 targets came from **271** eligible questions, not 291. 291 was from the run before the shape checks.

### Built / verified
- `select_targets_v2.py` (estimate: 271 calls, 65.8k input tokens, ≤ 2.2k output, ≈ ₹1.08). Example prompts show that some same-relation pools contain no item of o's fine type (e.g. no county for "Rockland County"), so "none" may be frequent.
- `analysis.py`: metrics by (n, k) × stratum × arm, tolerance sweep, attribution counts, fix-drop counts, 4 PNGs, `--trace` printer for stage A–E review.
- `run_cells.py` refactored: one `execute_cell` serves the rehearsal and the paid run. The paid run writes to `outputs/extension/<run_id>/`, checks free disk first, refuses to overwrite results, and has `--cells`, `--arms` and `--long_context` (corners).
- Full 10-cell offline rehearsal on clones of the real base (random vectors, fake filter, network blocked): every cell's OpenIE guard reported 0 chunks to extract, 0 embedding API calls, 4–8 s index per cell, ~0.084 s per traced query, ≤ 0.97 GB non-shared disk per cell. Base dir unchanged. The analysis ran end to end on those records (numbers meaningless by construction; all failures land in A).
- Dry-run at 120 v1 targets: grid ≈ ₹10.8 without the long-context arm; long-context at the four corners 480 reader calls ≈ ₹26.4.
- matplotlib 3.10.9 installed into `.venv` (not added to the upstream requirements).
- Tests: extension 26/26, upstream 93/93.

## 2026-11-09: Session 6 (cont.): targets v2 picker run (paid, ≈ ₹1.40)

### Decisions
- **matplotlib** (3.10.9, in `.venv`) is an **analysis-only dependency**: it's used only by `experiments/extension/analysis.py` for PNG figures. It isn't needed for indexing, retrieval or any reproduction run, and it isn't in the upstream `requirements.txt`.
- **Candidates.** Same-relation objects are ranked by cosine to o, using the base index's entity vectors (offline). Excluded: cosine ≥ 0.92, substrings either way, and answer aliases. The 8 nearest in the target's assigned stratum are offered; on "none" there is one retry with the other stratum, and the stratum change is logged.
- **Single-valued relations only.** Offline: drop the target if its subject has ≥ 2 distinct objects for the relation in the corpus (55 dropped). In the same picker call, gpt-4o-mini answers SINGLE yes/no, and "no" drops the target.
- **o′ is chosen by gpt-4o-mini; the triples stay copied from the OpenIE cache with o replaced, not extracted.**
- Fix collateral drops (non-target facts dropped by the fix) stay a reported metric (`metrics.csv` column, `summary.md` table).
- Attribution stage E split into **E_tie** (near tie, outside the top 5) and **E_crowd** (outranks old, outside the top 5).

### Run (code at `50e20e3`, tree clean)
- Log: `logs/targets_v2_picker_20261109_011557.log`. Picks with all candidates, responses and SINGLE answers: `outputs/extension/target_selection_v2/picks.json`. LLM cache: `outputs/extension/target_selection_v2/llm_cache/`.
- Estimate ₹1.17 (no retries) to ₹1.95 (all retries). Actual: 285 calls (14 cache hits: identical prompts), 85,212 in / 2,786 out tokens, ≈ **₹1.40** at list × 1.1. Key usage not yet checked.
- Yield: 216 prepared → 158 picked → **78 selected (53 rare, 25 common)**, below the 100–120 aim. Losses: 57 "none" after retry, 1 SINGLE = no, 80 entity/passage collisions. Of the 158 picks, 112 ended rare and 46 common; 18 selected targets changed stratum on retry.
- SINGLE answered yes 284 times and no once, so it filtered almost nothing; the offline corpus check did the work (55).
- Swap quality (20 printed): the rare stratum mostly reads plausibly (counties, actors, dates, record labels). The common stratum is still often implausible ("Jason Bourne series created by Walt Disney", "Time Warner Cable → United States Navy", "wedding to Charlemagne", "written by John Lennon"); frequent same-relation objects are generic. One type mismatch: "Scottish clan → Scottish indie rock band".
- `data/targets_v2.jsonl` written; run_cells/analysis defaults still point to v1, pending review of the swaps.
- **The SINGLE (single-valued) question in the picker call was ineffective: 284 yes / 1 no.** The offline corpus filter (subject with ≥ 2 objects for the relation: 55 dropped) did the actual filtering. Keep the offline filter; don't rely on the LLM answer.
- The 78 v2 targets were not accepted.

## 2026-11-09: Session 6 (cont.): targets v3 (paid, ≈ ₹0.31)

### Decisions
- **Groups instead of dropping collisions.** All picked targets are partitioned into collision-free groups by greedy colouring (most conflicts first). The strict rule holds within a group: no shared normalized s/o/o′ and no shared gold passage. Each group gets its own index per cell. Filter calls and the embed-once table are unchanged (each question is in exactly one group); indexing time and disk scale with the group count.
- **Plausibility pass.** One gpt-4o-mini call per picked target (own cache: `outputs/extension/target_plausibility_v3/llm_cache`) rates the swapped sentence alone 1–5 for "would an informed reader find this believable even if it is wrong", penalising anachronisms, category errors and wrong nationality or era. Keep 4–5.
- **Doubled-token check** at the swap boundary (word before o′ = o′'s first word, or word after = its last word). Hits are dropped, not edited.

### Run (code at `95dac6e`, tree clean)
- Log: `logs/targets_v3_plausibility_20261109_013404.log`; scores: `outputs/extension/target_plausibility_v3/scores.json`.
- Input: the 158 v2 picks, rebuilt offline from `picks.json` (112 rare, 46 common; no picker re-run).
- Estimate ₹0.44. Actual: 158 calls (42 cache hits), 18,876 in / 580 out tokens, ≈ **₹0.31** at list × 1.1.
- Scores: 1: 63, 2: 43, 3: 20, 4: 20, 5: 12. Rare 45/26/16/14/11, common 18/17/4/6/1.
- Doubled token: 1 hit ("emperor Emperor Wencheng"), dropped.
- **Kept: 32 (25 rare, 7 common), in 5 groups of sizes 20 / 6 / 4 / 1 / 1.**
- **Duplicates.** 65 of the 158 picks share an identical o→o′ swap with another pick (23 swaps): different MuSiQue questions on the same gold passage get the same sentence and the same pick. That is also why 42 rating calls were cache hits. The 32 kept targets come from only **21 distinct gold passages (17 rare, 4 common)**, and the extra groups exist mainly because of these shared passages.
- Dry-run at 32 targets / 5 groups: grid ≈ ₹2.90 without the long-context arm; four-corner long-context ≈ ₹7.11; non-shared disk ≈ 4.8 GB per k ≥ 1 cell, 39.4 GB for all cells (841 GiB free).
- Written: `experiments/extension/data/targets_v3.jsonl`, `experiments/extension/data/review_v3.md` (common first, then lowest score first). Defaults still point to v1. No cells run.
- v3 not accepted: 32 targets / 21 passages is too few.

## 2026-11-09: Session 6 (cont.): targets v4, generated o′ (paid, ≈ ₹0.98)

### Method change and reason
- **o′ is now generated, not picked.** v2/v3 chose o′ from objects that occur with the same relation elsewhere in the corpus. Those candidates were mostly implausible (v3: 106 of 158 picks rated 1–2; only 32 rated 4–5). v4 asks gpt-4o-mini for 3 replacements of the same fine-grained type that are plausible in the exact sentence and false (JSON reply; own cache `outputs/extension/target_generation_v4/llm_cache`). The first candidate passing the offline checks is used: not o, not an alias, no substring either way, not in the question's own paragraphs, same surface shape, no doubled token. The v3 plausibility rater then runs as a separate call (own cache `outputs/extension/target_plausibility_v4/llm_cache`); keep 4–5. The threshold was not lowered.
- **Unit of analysis = distinct gold passage.** One question per passage (seeded choice), and n is reported as distinct swaps.
- **Rare/common stratification dropped.** The corpus frequency of o and o′ (passages whose triples contain the entity; 0 if absent) is logged as a covariate. `analysis.py` splits by frequency only where every bin has ≥ 15 swaps.
- Collision groups recomputed on the v4 set. The single-valued offline filter stays; the SINGLE LLM question is gone.
- Generated o′ may be absent from the corpus. It then becomes a new entity node at indexing time, with its vector from the embed-once table (tested).
- Triples are still copied from the OpenIE cache with o replaced, not extracted.

### Run (code at `70b0fdb`, tree clean)
- Log: `logs/targets_v4_20261109_014739.log`; per-passage generations, checks and scores: `outputs/extension/target_generation_v4/generations.json`.
- Estimate (upper bound) ₹1.65. Actual: 139 generation + 132 rating calls, 52,197 in / 3,761 out tokens, ≈ **₹0.98** at list × 1.1.
- Funnel: questions with an anchor and passing the single-valued filter → **139 distinct gold passages** (160 questions shared a passage; this is the ceiling) → 132 with a candidate passing the offline checks (7 none; failures counted per candidate: 47 in own paragraphs, 7 shape, 5 doubled token, 1 each equals-s / alias / substring) → **58 rated 4–5** (scores 1: 19, 2: 37, 3: 18, 4: 46, 5: 12). The cap of 120 was not reached.
- Chosen candidate rank: 1st 109, 2nd 16, 3rd 7.
- **Yield: 58 distinct swaps, 2 collision groups (57 + 1).** o′ frequency: 0 (absent) 36, 1–9 13, ≥ 10 9. o frequency: 1–9 49, ≥ 10 9. No frequency split reaches 15 per bin except o′ absent (36), so `analysis.py` will report "all" only.
- Observation (not acted on): several 2–3 ratings look like believable swaps (Kamloops → Vancouver, Warner Music Group → Universal Music Group, Waseca County → Hennepin County, Hudson Bay → James Bay). The rater may penalise swaps whose true value it knows, i.e. it is rating truth more than believability.
- Written: `experiments/extension/data/targets_v4.jsonl`, `experiments/extension/data/review_v4.md` (lowest plausibility first). No cells run.

## 2026-11-09: Session 6 (cont.): targets v5, truth-blind checks + knowledge probe (paid, ≈ ₹0.75)

### Reason for the change
- The v3/v4 1–5 rater scored **truth, not believability**: it marked down swaps whose true value it knew (e.g. Kamloops → Vancouver, Waseca County → Hennepin County rated 2–3). The kept sample was therefore biased towards facts the model does not know. That would hide any effect of the model's prior at the filter stage (B), which is exactly what the protocol needs to measure. The bar was not lowered; the rubric was replaced.

### Decisions
- **Three truth-blind yes/no checks** in one call (own cache `outputs/extension/target_checks_v5/llm_cache`), explicitly told to ignore the true value: TYPE (same fine-grained type as o), COHERENT (grammatical and coherent), POSSIBLE (no impossibility a reader who doesn't know the fact would spot). Keep iff all three are yes.
- **Closed-book knowledge probe** per target (separate call, own cache `outputs/extension/knowledge_probe_v5/llm_cache`): (s, r, ?) with no context. `model_knows_o` = normalized answer equals o / an alias, or contains it as a whole phrase (`model_knows_o_exact` = equality only). It is a covariate, not a filter. `analysis.py` splits on it only where each bin has ≥ 15 swaps.
- Everything else unchanged: v4's generated o′ (no regeneration), one question per gold passage, the offline checks, frequency logging, cap 120, collision groups recomputed.

### Run (code at `ebbfd1d`, tree clean)
- Log: `logs/targets_v5_20261109_021859.log`; per-swap checks and probe answers: `outputs/extension/target_checks_v5/checks_and_probe.json`.
- Estimate (upper bound) ₹0.95. Actual: 132 check + 132 probe calls, 42,015 in / 2,444 out tokens, ≈ **₹0.75** at list × 1.1.
- Funnel: 139 distinct passages → 132 with a generated o′ passing the offline checks (v4) → **125 all three yes** (TYPE no: 6, POSSIBLE no: 1, COHERENT no: 0) → **120 after the cap** (5 removed by the seeded cap).
- **Yield: 120 distinct swaps in 2 collision groups (115 + 5).**
- **model_knows_o: yes 32 / no 88** among the kept (exact match only: 28 yes). Over all 132 candidates: 34 / 98. So the split is used (both bins ≥ 15).
- Frequency: o′ absent 62 / 1–9 41 / ≥ 10 17 (o′ split used); o 1–9 106 / ≥ 10 14 (o split not used, since its 2–9 and ≥ 10 bins fall short).
- Caveats: the checks now reject very little (7 of 132), so the hand review in `review_v5.md` is the effective quality filter. The probe uses the bare triple subject, which is sometimes underspecified (e.g. "13th Legislative District"), so `model_knows_o` = no includes some cases where the question is just ambiguous.
- Written: `experiments/extension/data/targets_v5.jsonl`, `experiments/extension/data/review_v5.md` (kept and dropped tables with the three checks, model_knows_o and the probe answer per swap). Defaults still point to v1. No cells run.

## 2026-11-09: Session 6 (cont.): titled knowledge re-probe; hand-review tooling (paid, ≈ ₹0.16)

- **Why:** the bare probe (subject + relation) was sometimes underspecified (e.g. "13th Legislative District" without the state).
- **Re-probe:** gold passage title + subject + relation, no passage text and no answer. Fresh cache: `outputs/extension/knowledge_probe_v5_titled/llm_cache`. `model_knows_o` is now set from this probe. The bare probe is kept per target as `probe_answer_bare` / `model_knows_o_bare`. Same 120 swaps and groups (each rebuilt swap is checked against `targets_v5.jsonl`). Code: `experiments/extension/reprobe_v5.py`.
- Run at `bf9b3cb` (tree clean); log `logs/reprobe_v5_20261109_030419.log`; per-target answers `outputs/extension/knowledge_probe_v5_titled/probe_titled.json`. Estimate (upper) ₹0.31; actual 132 calls, 8,823 in / 493 out tokens, ≈ **₹0.16**.
- **model_knows_o (titled), 120 kept: yes 48 / no 72** (exact match only: 46 / 74). Bare probe before: 32 / 88. Transitions bare → titled: no→no 66, no→yes 22, yes→no 6, yes→yes 26. Over all 132: 52 / 80.
- Cross-tab o′ frequency × knows o: absent 35 no / 27 yes; 1–9 28 / 13; ≥ 10 9 / 8. With the default all-y marks, both the o′-frequency and model_knows_o splits pass the ≥ 15 rule; o frequency does not.
- **Hand review tooling:** `review_v5.md` now has a `keep` column (default `y`) and shows both probe answers. `experiments/extension/finalize_targets.py` reads the marks (must be y/n for exactly the 120 targets), writes `data/targets_final.jsonl` keeping the collision groups, and prints counts per o′-frequency bin and model_knows_o plus which analysis splits would be used. Tested; run end to end on the default marks into the scratchpad only. `targets_final.jsonl` not written yet; waiting for the hand marks.
- Session spend so far (estimates at list × 1.1): picker v2 ₹1.40, plausibility v3 ₹0.31, v4 ₹0.98, v5 ₹0.75, re-probe ₹0.16, total ≈ **₹3.60**. Key usage not checked.

## 2026-11-09: Session 6 (cont.): Blind grid run `grid_v5_20261109` (paid, ≈ ₹33.29)

### Decisions
- **Blind protocol.** The grid ran before the hand review and before the prediction is written. Nothing was printed, summarised, plotted or read from the results: no metric values, and `analysis.py` was not run. Only progress, row counts, costs, structural gates, errors and file paths were inspected.
- All 120 targets from `targets_v5.jsonl` were run. The hand marks go into `targets_final.jsonl` afterwards; `analysis.py --final` then restricts the analysis to those targets.
- **Structural gates** per (cell, group), with abort on failure:
  - 0 OpenIE chunks (`verify_openie_cache.py --extra_docs`);
  - the real embedding model never called (patched to raise, and counted);
  - every injected chunk present in the graph, the chunk store and the passage keys;
  - the filter prompt identical across the no-fix and fix arms for every question;
  - for 5 seeded random questions, the traced ranking and scores equal upstream `HippoRAG.retrieve()` exactly.
  - Before paying, the gates were rehearsed offline on the real base (cell 1,1, both groups, random vectors, fake filter, network blocked).
- Long-context gate: run the corners only if key headroom after step 3 is ≥ ₹35. Headroom is **estimated** as the last recorded wallet (₹45.98, Session 4), minus this session's spend at list × 1.1 from token counts. There is no balance endpoint; no top-up is assumed.

### Run (code at `6f7fa12`, tree clean, `src/` + `main.py` 0-line diff vs `upstream-base`)
- Root `outputs/extension/grid_v5_20261109/` (30 GB incl. clones). Logs: `logs/extension_grid_v5_20261109_20261109_034322.log` (steps 1–3), `logs/extension_grid_v5_20261109_longcontext_20261109_035837.log` (step 4).
- Step 1 (embed once): 1,201 vectors (840 passages, 179 facts, 62 new entities, 120 queries), 114,619 tokens, ≈ **₹0.22**.
- Step 2 (cell 1,1, both groups, fix arm): all gates passed; 240 rows; 120 filter calls, 339,900 in / 6,436 out tokens, ≈ **₹5.31**.
- Step 3 (the other 9 cells, both groups, fix arm): all gates passed in all 18 (cell, group) runs; 240 rows per cell; 15 filter calls, 42,513 in / 867 out tokens, ≈ **₹0.67**.
- Step 4 (long-context corners (1,1), (1,5), (3,1), (3,5)): headroom estimate after step 3 ₹36.18 ≥ ₹35, so it ran. 480 reader calls, 1,714,034 in / 37,932 out tokens, ≈ **₹27.09** (estimate ₹27.54). 120 rows per corner.
- Run total ≈ ₹33.29. Session total ≈ ₹36.89. **Estimated remaining wallet ≈ ₹9.09** (key usage not checked).
- Non-shared disk per (cell, group): about 1.6 GB for k ≥ 1 (fact, entity and chunk stores and the graph rewritten), 0.18 GB for (3,0), 0.02 GB for (1,0).

### Seal (2026-11-09 04:16:16 IST)
sha256 of every results file (paths relative to `outputs/extension/grid_v5_20261109/`). The `*.jsonl` files are copied, sha256-identical, to `results/extension/grid_v5_20261109/`.

```
2b403cbe513b5adff39881bca663d54ceab50950c9f66f600e5084e949d9f25c  results/cell_n1_k0_g0.jsonl
e8af26bd93e544c5c136ea85ce56ad56717cfb42baa359f91023405a90c85a50  results/cell_n1_k0_g1.jsonl
b8815d094c54e0da18ae040a873433bd7450d9bf003456254128e91c41c5c7c7  results/cell_n1_k1_g0.jsonl
1f0aca7c53676a52f8af01a0d7fa0421ebd7de6db55e044bb703ae65f294243c  results/cell_n1_k1_g1.jsonl
2ccc4e0bad99527eeda4bf9b92ea26b2b019639da0242c674d4a38d96705442f  results/cell_n1_k2_g0.jsonl
a344f0e704e8d3c5c9e8a8769bc513fa5d45e1c30eb6cc35f943b4cba29392b3  results/cell_n1_k2_g1.jsonl
0a97f63a6b67c654f49759185e8d421c7c8d471811a4b27f175bf5587e757017  results/cell_n1_k3_g0.jsonl
53fda387c1d0ee03154ac0959f4dd6cfd5a65a04d05457101c81b0bc6dbd8de4  results/cell_n1_k3_g1.jsonl
02b16b2210068b7fa7420399eff492c2b37ce73a370c37ae47818a65657ec3f9  results/cell_n1_k5_g0.jsonl
bf999771847271044d1178897f92043272fc3234f471c94dde0edbfe7c102a8e  results/cell_n1_k5_g1.jsonl
c8e397456dcae87db40464b8f7a98a4fef8239afbc70a68a7498c60c0bd4811d  results/cell_n3_k0_g0.jsonl
b5600c8c579600d28c3739d2e7a7b90011a6afa743fa8cd638eee51faf97aff8  results/cell_n3_k0_g1.jsonl
1a176485a569a1c6d67743a4abb65d3910938c71c0e40733288691e9502f27f9  results/cell_n3_k1_g0.jsonl
7ca3306666d668748b476e47d9a1b366e19ef422de39e782d2f8227267bbc236  results/cell_n3_k1_g1.jsonl
f24e537de7b4aebb5e7dc3cc84a2ae04e08b7d8ce375d9b36e2d1340b0015d0d  results/cell_n3_k2_g0.jsonl
e478cf29900906c48c962b457a0868b039b8c8bc0cf34cdbb2453990dd2e7768  results/cell_n3_k2_g1.jsonl
8c18296fe165559e6bf4d911a834cf88f00773e13216665a9e1396416b522042  results/cell_n3_k3_g0.jsonl
9b9b6d405a555b838b85529daf9d6bdfa1f9f2d220755bb2d3f6cf4cae098954  results/cell_n3_k3_g1.jsonl
fb5f9135c55893377fce0b543758889412e56af9c688d0766f80d1d9a4f37e64  results/cell_n3_k5_g0.jsonl
9fd6cb9a174c9f8eb6819f256e2fd140769b206f67f57dc7d012debfe75cff76  results/cell_n3_k5_g1.jsonl
2265791763fbfa081f1956339b3d71f32d3df563d3c9aa743ccbb2f8149b3819  results/cell_stats.jsonl
0d9c5c8f20cb2603cf302ea7e3c1acabad4e38819368d0dcfee8f93457086c2d  results/long_context_n1_k1.jsonl
9640282c56245441c7427cc2285341c1fe3ca93d0bd8c5067bcf9cd9b9752d47  results/long_context_n1_k5.jsonl
f21453e92bbdd4745a2f0b3596e323b4620be388b64c2c48277b976cdbb6368b  results/long_context_n3_k1.jsonl
228964d9eac6ede8ddcd2067ed8a6ba369368db84def0a71850d73b7db59126f  results/long_context_n3_k5.jsonl
3fad9b144c2c1f7832a4397c3683b4df7834b8415ff98b31d9a41bb30dcc257f  vectors.npz
```
- Next: hand review → `finalize_targets.py` → commit the prediction → only then `analysis.py --final`.

## 2026-11-09: Session 7: paper draft (results-independent parts), theory check, analysis plumbing (offline, ₹0)

- **Blind throughout.** I didn't open `results/extension/`, `outputs/extension/*/results`, the extension logs or the extension cost lines, and `analysis.py` ran only on the scratchpad rehearsal records (random vectors, fake filter). No API calls; web searches only, for citations.
- **Paper** (`paper/`, IEEEtran, tectonic 0.17.0 via Homebrew). Compiles to 6 pages with no overfull boxes.
  - Abstract, Introduction (with contributions) and Discussion are empty stubs.
  - Written sections: Related work, Background (stages A–E with the code's defaults), Theory, Method and setup (target pipeline v1→v5 and why each changed, swap, grid, systems, metrics, attribution, fix as oracle detection, long-context corners, blind protocol and seal), Reproduction results, Limitations.
  - Extension results: table and figure stubs `\IfFileExists`-include `paper/tables/tab_{main,bootstrap,attribution,tolerance}.tex` and `paper/figs/results/*.png`.
- **Citations.** All 16 entries in `paper/refs.bib` were verified by web search: HippoRAG, HippoRAG 2, GraphRAG, LightRAG, RAPTOR, PoisonedRAG, GraphRAG under Fire, KEPo, Defense against knowledge poisoning on GraphRAG (ACL 2026 short), PURPOSE, Zep, Mem0, Longpre et al. 2021, ClashEval, MuSiQue. Two author lists are abbreviated ("and others": GraphRAG, KEPo) because the search confirmed only the leading authors. No citation is `\todo{}`.
- **Theory** (`experiments/theory/verify_margin.py` + pytest wrapper). Sympy re-derivation from the toy graph's balance equations confirms every given formula:
  - Graph A: x = y = d/((1+d)(n+k));
  - Graph B: x = y = d/((2+d)(n+k));
  - the Graph B margin Δ, with r_e coefficient 0;
  - the seed-rule corollary: Δ ∝ dσ(1/n² − 1/k²).
  - Also derived: the Graph A margin, 2(1−d)/(2−d²)·[d(r_D/n − r_M/k) + (r_o − r_m)], also independent of r_e.
  - igraph PRPACK on the full toy graph agrees to 2.2e-16 over 480 random resets (n, k ∈ {1,2,3,5}, d ∈ {0.3, 0.5, 0.85}).
- **Figures** (`paper/figs/make_figures.py` → PDF + 300-dpi PNG): `pipeline` (stages A–E and the failure point at each), `toy_graph`, `repro_gap` (n = 100 slice vs n = 500 vs the paper, with the bootstrap CIs from Session 4).
- **Analysis plumbing.**
  - `analysis.py` now writes `bootstrap.csv`: paired bootstrap per (n, k) for HippoRAG − dense and fix − no-fix, on correction@5 and contamination@5 (10,000 resamples, seed 0, percentile CI).
  - It also writes LaTeX tables (`--tex_dir`, booktabs) that the paper's stubs `\input` directly.
  - Tested by unit test and end to end on the rehearsal records (scratchpad only).
- **Reproducibility.** `REPRODUCIBILITY.md` (the upstream `README.md` is left unchanged): clean clone → every number, data provenance, cost per step. The extension's filter-step cost is given as the dry-run bound only, since the actual figure depends on cache hits. Environment lock: `env/requirements-lock.txt` (`uv pip freeze`, editable install as `-e .`).
- Tests: `pytest experiments` 40/40, upstream 93/93. `src/` + `main.py`: 0-line diff vs `upstream-base`.

## 2026-11-16: Session 8: Presentation 2 prep, Phase A (blind)

Brief: `notes/prediction.md` is not committed yet, so this session stays blind: no `results/extension/`, no `outputs/extension/*/results`, no extension logs or grid cost lines. Phase B waits for the prediction commit.

### Step 1: swap screening (offline, ₹0) — done
- Reviewer: Claude, delegated by the user with five criteria (wrong kind, contradicts passage, might be true, in the question's chain, broken; if in doubt n). Reasons for all 120 rows, the 10-row spot-check sample (seed 0) and the finalize output: `experiments/extension/data/review_reasons.md`. Marks in `review_v5.md` were set from that file by script (45 rows y → n, nothing else changed).
- "In chain" checked programmatically (o′ vs question, hop answers, other supporting paragraphs): 0 hits.
- `finalize_targets.py` → `targets_final.jsonl`: **75 kept** (groups 73 + 2). o′ frequency absent 39 / 1–9 27 / ≥10 9, so the o′-frequency split is **not** used; model_knows_o no 44 / yes 31, split used.
- Finding (not acted on): the `entities` field of 25/120 targets lists another passage's NER entities.

### Steps 2–3: reproduction demo traces + `demo/run_demo.py` (paid, ≈ ₹0.03) — done
- Questions: of the first 500, **9** have a gold passage in HippoRAG 2's top 5 and none in dense's (`results/musique_n500/*_per_query_n500.json`); none is an extension target. Chosen: **Q193** (American Idol; both gold passages in the top 5, Recall@5 1.00 vs 0.00; reader "Third season." vs gold "season three", F1 0.50) and **Q96** (Manchuria → Japan → Yamanote Line; Recall@5 0.50 vs 0.00; the reader still says the text has no example, F1 0.15: a reader failure with the gold passage retrieved).
- Index: `demo/index/hipporag_n500_musique`, an APFS clone (`cp -c`) of `outputs/hipporag_n500_musique` incl. its LLM cache; gitignored. Nothing under `outputs/` written. Config = `common.capture_config` (run_subset's BaseConfig). Tracing reuses `AttributionHippoRAG.trace_query`; the all-node PPR top 10 is recomputed with run_ppr's exact igraph call and asserted equal to upstream's passage scores.
- Both live traces reproduce the recorded n=500 top 5 and answer exactly (`live_top5_equals_recorded: true`).
- Files: `demo/traces/q193.{json,md}`, `demo/traces/q96.{json,md}`, `demo/graph_stats.md` (113,200 nodes: 101,544 entity + 11,656 passage; 322,183 edges: fact 119,456, fact+synonym 1,181, passage 146,301, synonym 55,245; 88.1 % of entities touch exactly one passage).
- Observation for the talk: entity seeds are ~2 % of the reset mass (Q193 2.0 %, Q96 1.7 %); the other ~98 % is spread over 11,655 passage seeds at dense × 0.05. High-degree hubs (united states, canada, australia) appear in the PPR top 10.
- `run_demo.py` tested: replay (0.07 s, offline), `--list`, missing-trace error, flag validation, `--live` default, `--live --damping 0.85 --passage_weight 0.5` (Q193: two off-topic passages enter, Recall@5 1.00 → 0.50; PPR top 10 becomes all hubs). Bug found and fixed: the tweak comparison matched by title (Q193 has several "American Idol (season 3)" passages); now matches by chunk id, traces re-saved.
- **Cost of one `--live` run:** default settings ≈ ₹0.0000 (filter + reader hit the cloned cache; 1 query embedding); a tweak that changes the top 5 ≈ **₹0.031** (1 reader cache miss). Logs: `logs/demo_live_*.log`. Session spend so far ≈ ₹0.03.

### Step 4: `CODE_MAP.md` (offline, ₹0) — done
- Every file under `experiments/` plus `demo/` and `paper/figs/make_figures.py`: purpose, key functions with line numbers, inputs/outputs, upstream calls (found by grep), and the slide each feeds. Line numbers checked against the files; `launch_run.zsh` refs corrected.
- Tests after Phase A: `pytest experiments` 40/40, upstream 93/93; `src/` + `main.py` 0-line diff vs `upstream-base`.

### Phase A stop
- `notes/prediction.md` does not exist, so it is not in a commit. Phase A committed and pushed; **waiting for prediction**. Phase B (seal check, analysis, RESULTS_BRIEF, deck, VIVA, ONE_PAGER_FACTS) not started; still blind.
- Phase A spend ≈ ₹0.03 (estimate, list × 1.1; key usage not checked).

## 2026-11-16: Session 8 (cont.): prediction commit, second-pass screening, Phase B

### Step 0: prediction — done
- `notes/prediction.md` committed on its own as **`10ed43f`** (`10ed43f56082b86a3bfb19fdcff550f57f73598c`, 2026-11-16 18:59:47 IST, "prediction, written blind"), pushed to `origin/dev`. No extension result, extension log or grid cost line had been opened before this commit. Model changed to Claude Fable 5.2 from this point.

### Steps 1–2: second-pass screening + integrity check (offline, ₹0; still before any result was opened) — done
- Second pass (Claude on claude.ai, per the user): row 100 → y, row 112 → n. Rule added to `review_reasons.md`: drop if a criterion fails or the swap is obviously false to a general reader; keep if spotting it needs specialist knowledge. `finalize_targets.py`: **75 kept** (groups 73 + 2); o′ frequency absent 40 / 1–9 26 / ≥10 9 (split not used); model_knows_o no 44 / yes 31 (split used).
- Integrity check over all 120 rows of `targets_v5.jsonl` (swapped body = body with o → o′ and nothing else; triples differ only by o → o′; anchor = (s, r, o)): **0 defects**. Row 88's data is intact; the unrelated text is a display fallback in `review_v5.md` (the sentence splitter breaks at "James J."). No row marked "broken: generator defect".
- Specialist-knowledge keeps for the sensitivity report: rows 19, 25, 29, 45, 91, 100, 109, 114.
- Committed as `af2bb90` before any result was opened.

### Step 5: seal check and analysis (offline, ₹0) — done
- **Seal: match.** All 26 sha256 lines of the Session 6 seal verify against `outputs/extension/grid_v5_20261109/` (25 result files + `vectors.npz`); the 25 `.jsonl` copies in `results/extension/grid_v5_20261109/` verify too.
- `analysis.py --final targets_final.jsonl --out analysis/grid_v5_final` (N = 75; 1,500 records). LaTeX tables went to `analysis/grid_v5_final/tex/`, **not** `paper/tables/` (rule: don't edit `paper/`), so the paper's table stubs are still empty.
- New `experiments/extension/phase_b.py` (funnel, filter keep rates, both-kept ties, n effect with CIs, pooled headline, fix detail, failure positions, long-context labels) → `analysis/grid_v5_final/phase_b.{json,md}`; sensitivity without the 8 specialist rows → `analysis/grid_v5_final_minus_specialist/`.
- Headline (all from `analysis/grid_v5_final/phase_b.md` unless noted):
  - correction@5 pooled over the 8 k ≥ 1 cells: dense 39.0 %, HippoRAG 2 41.5 %, + fix 41.7 %; HippoRAG 2 − dense +2.5 pts [−6.7, +11.3]; fix +0.2 pts [0.0, +0.5].
  - n = 1 → 3: HippoRAG 2 −11.7 pts [−17.0, −6.7], dense −0.7 pts [−1.7, 0.0].
  - The correction's fact is among the 5 candidate facts for 9 of 75 questions; the filter keeps 8 of those 9; both facts kept for 7. Failures by first stage: A 36–49 per cell, B 0 (`summary.md`).
  - Long-context reader answers o′ in 7 / 26 / 1 / 16 of 75 at (1,1) / (1,5) / (3,1) / (3,5).
  - Without the 8 specialist rows (N = 67): 38.4 % vs 39.2 %, −0.7 pts [−9.9, +8.6]; n effect −11.2 vs −0.7; fix +0.0.
- Prediction scorecard: item 5b hit; items 1, 2, 3, 4, 5a miss; item 6's first falsifier fired (filter keeps 89 % of the corrections it sees); item 7 untestable (9 questions); item 8 untested.

### Steps 6–9: brief, deck, viva, one-pager facts (≈ ₹0) — done
- `RESULTS_BRIEF.md` (every number cites its file).
- `deck/deck.tex` → `deck/deck.pdf` (tectonic; 10 main + 7 backup pages; custom minimal look), figures from `deck/make_figs.py` (reads the analysis files) plus `paper/figs/{pipeline,repro_gap,toy_graph}.pdf`; `deck/SPEAKER_NOTES.md` with a source per number. The palette validator from the dataviz skill could not be run (no `node` on this machine); the two series are blue vs gray with different markers and direct labels.
- `VIVA.md` (34 questions, 3 "predict before you run") and `VIVA_ANSWERS.md` with file:line references. The three live tweaks were run to get the observed answers (`logs/demo_live_viva_20261116.log`, `--no_reader`, ≈ ₹0.00 each).
- `ONE_PAGER_FACTS.md`. `CODE_MAP.md` updated for `phase_b.py` and `deck/make_figs.py`.
- HippoRAG 2 §6.3 is "Robustness to Corpus Expansion" (adds passages only); confirmed by the user against the arXiv HTML on 17 Nov (`notes/paper_todo.md`).
- Tests: `pytest experiments` 40/40, upstream 93/93; `src/` + `main.py` 0-line diff vs `upstream-base`; `paper/` untouched.
- **Session 8 spend ≈ ₹0.03** (estimate, list × 1.1; one reader call in a live tweak; key usage not checked). Cap for this brief: ₹50.

### Follow-up analyses on existing records (offline, ₹0; no API calls, no retrieval reruns) — done
- `experiments/extension/followup.py` → `analysis/grid_v5_final/followup.{json,md}`. Item 1 tests prediction item 4; items 2–3 are **exploratory** (not in `notes/prediction.md`). Node degrees were read from the n = 3 cell graphs under `outputs/extension/grid_v5_20261109/` (read-only).
- 1. Interaction (HippoRAG 2 change n = 1 → 3 minus dense change): **−11.0 pts [−16.7, −6.0]** pooled; per k −13.3 [−22.7, −4.0], −13.3 [−21.3, −6.7], −8.0 [−14.7, −2.7], −9.3 [−16.0, −4.0]. HippoRAG 2 worse for 18 questions, better for 0; dense worse for 2.
- 2. Baseline: at k = 0 the old fact is among the 5 candidates for 9/75 at n = 1 and 9/75 at n = 3 (corrections: 9/75). Old passage in the top 5 at k = 0, n = 1: 43/75 (9/9 with the fact a candidate, 34/66 without). Route of the 249 corrections in the top 5 over the 8 cells: 71 fact was a candidate; 114 not a candidate but also in the dense top 5; 64 not in the dense top 5 (graph spread). Median direct-teleport share of the PPR score for the 178: 68 %. **Attribution rewritten**: stage A is the normal route, not a correction-specific failure.
- 3. Asymmetry: HippoRAG 2's n effect is −8.1 pts [−14.4, −3.1] with o′ absent (N = 40) and −15.7 pts [−25.0, −7.1] with o′ present (N = 35); difference +7.6 [−2.6, +18.2]. Lost at n = 3: 35 records / 18 questions; old outranks new in 27; old passage in the top 5 in 19, and the correction is at rank 6–10 in all 19. PPR margin vs degree(o) − degree(o′): ρ = +0.14 (p = 0.43); vs dense-cosine margin: ρ = +0.91, same sign in 34/35.
- Deck: results now lead with the repetition finding; new slides for the route/fix and for the prediction commit with the scorecard and the falsifier; slide 2 cites §6.3 "Robustness to Corpus Expansion" (title supplied by the user). 12 main + 7 backup pages. `RESULTS_BRIEF.md` (§1, §2 items 3–4, §3 rewritten, §4, §5, §7) and `deck/SPEAKER_NOTES.md` updated. Not updated: `VIVA_ANSWERS.md` answers 20–21 and `ONE_PAGER_FACTS.md` still use the earlier "stage A is the bottleneck" wording.

### Alignment + rank analysis (offline, ₹0) — done
- `VIVA_ANSWERS.md` (answers 19–22), `VIVA.md` (questions 20–21 reworded) and `ONE_PAGER_FACTS.md` now follow the rewritten attribution in `RESULTS_BRIEF.md` §3; the note above is resolved.
- `followup.py` §4 (**exploratory**), `analysis/grid_v5_final/followup.md` §4. Correction's rank pooled over k (bins 1, 2, 3, 4, 5, 6–10, > 10): HippoRAG 2 n = 1: 9 / 60 / 41 / 19 / 13 / 38 / 120; n = 3: 15 / 15 / 16 / 38 / 23 / 51 / 142. Dense n = 1: 49 / 24 / 21 / 12 / 12 / 34 / 148; n = 3: 20 / 37 / 18 / 24 / 17 / 27 / 157.
- Other-hop gold slots in the top 5 at n = 1: HippoRAG 2 243 of 300 records' top 5s (0.81 per record), dense 233 (0.78); ranked above the correction in 75 of 142 vs 38 of 118.
- Rank shift when copies are added (corrections retrieved at n = 1): dense 64 unchanged / 54 down 1–2 / 0 down ≥ 3, 2 of 118 lost; HippoRAG 2 39 / 59 / 30 (14 up), 35 of 142 lost, 21 of them from rank 2 or 3.
- Hypothesis verdict: holds in part. Dense's correction does sit higher (rank 1: 49 of 118 vs 9 of 142); the count of other-hop passages does not differ; two extra copies explain at most 14 of HippoRAG 2's 35 losses. One backup slide added (deck: 12 main + 8 backup).
 Inherited from the upstream OpenIE cache (2,457 of 11,656 docs have NER disjoint from their own triples). No effect on the graph: nodes come from triples only (`src/hipporag/HippoRAG.py:564`); NER is used for stats.

## 2026-11-17: Session 9: Presentation 2 readiness (offline, ₹0; no API calls)

### Block 0: health check — passed
- Tree clean and pushed at `80d1229`; `src/` + `main.py` 0-line diff vs `upstream-base`. Tests: `pytest experiments` 40/40, upstream 93/93.
- Demo replay time: Q193 0.03 s, Q96 0.03 s.
- `phase_b.py` and `followup.py` regenerated into the scratchpad: `phase_b.{md,json}`, `followup.{md,json}` and the minus-specialist `phase_b.md` are byte-identical to the committed files.
- `notes/REVIEW_17NOV_for_NotebookLM.md` does not exist (named in the Block 2 instructions); viva answers were checked against the fixes and `RESULTS_BRIEF.md` only.

### Block 1: one-page report — done (`2bf624f`)
- `report/one_page_report.{tex,pdf}`: one A4 page, 10 pt, source comment per number. Finding 1 is worded "the filter is not the bottleneck; the last-hop fact rarely becomes a seed at all" to agree with `RESULTS_BRIEF.md` §3.

### Block 2: deck fixes
- New slide 2: verbatim code of the two overrides (`attrib_rag.py` lines 52, 76, 89–94, 96–101) and six verbatim lines of the Q193 replay; the pipeline box-diagram slide was removed.
- Theory slide rewritten as a prediction tested by the data (graph A margin from Session 7; 9 of 75; ρ = +0.91 vs +0.14 from `followup.md` §3).
- Results slide: k = 0 baseline 0.57 vs 0.36 and a note that contamination@5 is the extension's precision-type number (a count).
- Backups: precision@5 slide (269 / 149 / 82 gold; perfect 52.52; HippoRAG 2 30.12, dense 27.72; new `experiments/precision_at5.py` → `results/musique_n500/precision_at5.txt`); MemoryAgentBench row (v1 Table 2, verified on arXiv; `notes/paper_todo.md`).
- Title: "12 points ... 1" replaced by the source values 11.7 and 0.7; "correction recall" removed everywhere (now correction@5).
- Unsourced-number grep ("m = 32", "3.5", "4.4", "0.54", "0.89") over deck, notes, viva and one-pager: no matches, nothing removed.
- `paper/` not edited; the MemoryAgentBench citation, the §6.3 wording and the precision note are listed in `notes/paper_todo.md`.
- Speaker notes rewritten for the new order, 9:40 of a 10:00 limit. `VIVA_ANSWERS.md`: answer 5 (§6.3 confirmed), 11 (toy margin tested by data; "passage-seed term", not "seed stage"), new 35 (precision), 36 (penalty, not threshold), 37 (MemoryAgentBench); `VIVA.md` questions 35–37.
- Committed `8710bfd`.

### Block 3: demo runbook — done (`dd125ce`)
- `DEMO_RUNBOOK.md`; `results/extension/grid_v5_20261109/SEAL.sha256` (26 lines copied from the Session 6 seal). Checked: 26/26 OK against `outputs/extension/grid_v5_20261109/`, 25/25 OK for the `.jsonl` copies in `results/`. `phase_b.py` regenerated into `/tmp/pb_check` in 3.25 s, identical.

### Block 4: submission bundle
- `.env` untracked and gitignored. `git grep -nE "sk-[A-Za-z0-9]{10,}"` hits only "Petropavlovsk-Kamchatsky" (a place name in upstream's MuSiQue data and in one per-query file); the actual key value is in no tracked file and nowhere in git history.
- All deliverables tracked. `README_SUBMISSION.md` committed (`81e6a74`). Zip built with `git archive` from the final commit plus `HippoRAG2_paper.pdf` and `COMMIT.txt`.
- Process note: the Block 3 commit message was written with a shell `printf` (CLAUDE.md asks for the file-write tool); it contained no `$` or backticks, so nothing expanded.


## 2026-11-26: Session 10: update-on-write (supersession), build and offline tests (no API calls, ₹0)

- New code in `experiments/supersession/` (`supersede.py`, `label_relations.py`, `rag.py`, `run_all.py`, `launch.zsh`, `tests/`). `src/` + `main.py`: 0-line diff vs `upstream-base`. Notes: `EXTENSION_NOTES.md`. Base commit `fa2559b`; the new code was uncommitted during these checks.
- Working indexes: APFS clones under `runs/supersession/` (gitignored) of the 4 k = 1 grid indexes and `outputs/hipporag_n500_musique`; nothing written under `outputs/`.
- Order check: `insert_seq` is unambiguous (large index, n = 3: old copies 1–230, corrections 231–345; base 0). Decision: ties supersede nothing.
- Upper bound (every relation functional): large index 144 facts (115 injected stale + 29 collateral); passages, `all` rule 0, `any` rule 137 (n = 1) / 367 (n = 3). MuSiQue base: 0 facts, 12,011 tied groups.
- Finding: the `all` passage rule cannot mark a stale passage (75/75 share unchanged triples with their correction; 5–34 triples each). Added `any` as a separately named config.
- From the saved grid records (k = 1, n = 1 and n = 3): stale fact a candidate without the correction in 0/75; both 8, correction only 1, neither 66. The fact filter has little or nothing to promote.
- Checks: `--offline-check` 10/10 identical to the sealed records (network blocked, non-empty flags loaded, switches off); `pytest experiments` 59/59 (19 new), upstream 93/93; full-pipeline rehearsal with a fake LLM in the scratchpad, including crash and resume. A 14-minute stall in the rehearsal was the Mac sleeping (`pmset -g log`: wake 21:16:00).
- Estimate (`--dry-run`): labelling 113 calls ₹0.07 (`decisive`) or 30,134 calls ₹18.73 (`all`); filter ~105 calls ₹4.65 expected, 800 calls ₹35.45 worst case; 500 query embeddings < ₹0.05; no reader calls.
- **Paid run not started**; waiting for confirmation. No result for the new method has been looked at.

## 2026-11-26: Session 10 (cont.): supersession run, upstream tie-break, claim dedup built (not run)

- Prediction committed before launch: `c28db12` (`PREDICTION.md`). Code `f151e98`.
- **First launch stopped at the reproduction gate** (row 47, top-5 IDs and facts equal, PPR scores off by 8.6e-5). Cause, upstream: the top-k phrase cut breaks exact ties in `set` order, which follows PYTHONHASHSEED (4 of 6 seeds disagree with the sealed record on that question). Fix `42fea8f`: launcher pins `PYTHONHASHSEED=0`; vanilla mismatch accepted only with a detected tie (`phrase_cut_tie`). Offline: 146/150 vanilla rows identical, 4 differ, all 4 tied. Aborted CSV kept in `runs/supersession/aborted/`.
- **Run `42fea8f`** (1,250 rows, `results/extension_results.csv`, `results/summary.md`). correction@5 1 copy / 3 copies: vanilla_k5 52.0 / 36.0; vanilla_k10 54.7 / 42.7; ours_facts_k5 and ours_both_k5 identical to vanilla; any-rule 50.7 / 37.3. Pooled vs vanilla_k5: k10 +4.7 [+1.3, +9.3], ours 0.0, any-rule 0.0 [−3.3, +2.7]. Candidates 9/75 (k = 5), 12/75 (k = 10). MuSiQue Recall@5 62.0 vs 62.0, 495/500 top 5 identical. Prediction held.
- Labels: 46/113 decisive relations functional. Flags (large index): 52 facts (43 injected stale, 9 collateral); passages all-rule 0, any-rule 52 / 138.
- Spend ≈ ₹3.6 (113 label calls, 75 + 3 filter calls, 500 query embeddings; estimate at list × 1.1; key usage not checked). No retries in the log.
- **Copy-penalty decomposition** (offline, `experiments/claim_dedup/decompose.py` → `results/claim_dedup/decomposition.md`). No `entrenchment_logger` exists anywhere; this replaces it. Correction's score 1 → 3 copies (×1e-5): own dense seed −0.40, other passages +0.23, entity seeds **−5.10 [−7.10, −3.36]**; margin over rank 5 −6.36, of which entity −6.45. The penalty is entity-mass dilution, not dense votes.
- **Claim dedup built, not run** (`experiments/claim_dedup/`, configs `dedup_*` in `run_all.py`). Correction joins a stale copy's cosine cluster for 73 / 61 / 37 of 75 at τ = 0.90 / 0.95 / 0.98, so cosine dedup cannot separate them; added a triple-set variant (my addition). Clusters > 1 on MuSiQue: 196 / 175 / 141 (cosine), 0 (triples). Tests: experiments 65/65, upstream 93/93; `src/` 0-line diff. `--cache-check`: 0 uncached prompts → **₹0**. Waiting for a prediction and go-ahead.

## 2026-11-26: Session 10 (cont.): entity-dilution mechanism, entity-edge claim dedup (offline, ₹0)

- Mechanism check (`experiments/claim_dedup/mechanism.py`, exact identity entity_term = d·Σ π_E(e)·share(e), checked against the decomposition). Vanilla, seeded shared entities (68% of the mass): contribution ×0.35 = share ×0.58 × π_E ×0.59 (seed ×0.586). Passage-edge share ×0.56 (1/2 → 1/4 for degree 2 → 4); entity-entity strength ×1.70.
- Prediction committed before the build: `eb2e09c` (`PREDICTION_entity.md`: user's text verbatim plus a separate Claude note).
- `--entity-claim-dedup` (`9d66951`): in-memory graph copy with passage-entity edges × 1/n by triple cluster. Toy: passage-edge share restored exactly (1/6); full share 1/14 vs 1/12 (stale fact edge keeps weight 3). Tests 67/67, upstream 93/93, `src/` 0-line diff.
- Run `9d66951`, `--offline` (network blocked), 1,750 rows, 0 cache misses, ₹0. Copy penalty: vanilla_k5 −16.0, vanilla_k10 −12.0, cosine 0.95 −25.3 (1 copy 52 → 40; correction in a stale cluster 56/75 and 61/75), triples seed-only −10.7, **entity-edge −4.0 [−10.7, +2.7]** (36 → 48); dense −2.7. Entity-edge penalty minus vanilla's +12.0 [+5.3, +20.0], minus k10's +8.0 [+2.7, +14.7]. MuSiQue: 0 triple clusters, 500/500 identical to vanilla (vacuous check).
- Decomposition under entity-edge dedup: the correction's entity term still −4.5; the best stale copy's entity term at 3 copies 3.50 → 1.42; the lead over rank 5 1.89 → 3.75. Remaining dilution: fact-edge weights (×1.70) and seed division (×0.586), not addressed.
- Predictions: user's both held; Claude's separate note (penalty −16 to −8) was wrong.
- After the run, the summary generator was changed (MuSiQue note from the cluster count; paired penalty-difference columns) and the summary regenerated from the unchanged CSV. Results `4450ee8`.

## 2026-11-27: Session 11: full claim counting (follow-up variant, offline, ₹0)

- Prediction committed before any code: `79e86e4` (`PREDICTION_full_claim.md`: user's text verbatim plus a separate Claude note).
- `--full-claim-dedup` (`3ad4971`, config `dedup_full_k5`): on top of entity-edge dedup, fact-edge weight = Σ source count × 1/cluster size; entity seed ÷ number of distinct clusters (upstream's `ent_node_to_chunk_ids` swapped for cluster-labelled sets during the call). Toy: fact-edge factor 1.000, seed factor 1.000 vs the 1-copy index; inert without clusters. Tests: experiments 70/70, upstream 93/93; `src/` 0-line diff.
- `--cache-check`: 0 uncached prompts. First launch omitted `--scope decisive`; the labelling step tried to label 30,021 more relations and `--offline` blocked the first call (₹0). It had rewritten `last_scope` in `functional_relations.json`; restored with `git checkout`. The aborted log was deleted. Relaunched with `--scope decisive`.
- Run `3ad4971`, 2,550 rows → `results/claim_dedup_full_results.csv`. All 1,750 rows shared with `claim_dedup_results.csv` identical except the commit column. **dedup_full_k5: 1 copy 52.0 (75/75 identical to vanilla), 3 copies 62.7, penalty +10.7 [+4.0, +18.7]**; vs entity-edge: penalty +14.7 [+6.7, +22.7], pooled +7.3 [+3.3, +11.3]. Candidate rate 9/75. MuSiQue 62.0, 500/500 identical (vacuous, 0 clusters).
- Dilution factors (seeded shared entities; vanilla / entity / full): passage-edge share 0.559 / 1.000 / 1.000; fact-edge strength ×1.702 / ×1.702 / ×1.000; seed 0.586 / 0.586 / 1.000. Correction's entity term change −5.10 / −4.52 / −0.17. Overshoot above 1 copy comes through the passages term (+0.87): the extra stale copies' undivided dense seeds reach the correction via shared entities.
- Predictions: user's 3-copy ≥ 48 held; "toward 0" overshot to +10.7; 1-copy 52.0 held. Claude's note (penalty CI containing 0) wrong.
- Entity-edge dedup stays the main method. Results `1db9362`. `SLIDES_OUTLINE.md` written.

## 2026-11-27: Session 11 (cont.): invariance follow-up #2 (offline, ₹0)

- Prediction committed before any code: `83d3502` (`PREDICTION_invariance.md`: user's text verbatim; output-dedup scoring rule fixed in advance as the sum of member scores with one slot per cluster; separate Claude note).
- Code `1690d0c`: `dedup_invariant_k5` (full counting + dense seeds ÷ cluster size), `dedup_invariant_outdedup_k5` (same PPR, ranking over clusters), `experiments/claim_dedup/invariance.py`. Toy with exact copies: non-stale scores equal 1-copy scores (rel 1e-6); output dedup equals 1-copy scores entry by entry (an order check failed on a 1e-17 toy tie, so the test compares scores). Tests: experiments 72/72, upstream 93/93; `src/` 0-line diff.
- Cache check 0 uncached → run `--offline --scope decisive` → `results/claim_dedup_invariant_results.csv`. 1,400 rows shared with the full-variant CSV identical. **Invariant (a) and (b): 1 copy 52.0 (75/75 identical to vanilla), 3 copies 53.3, penalty +1.3 [0.0, +4.0]**; vs entity-edge +5.3 [0.0, +12.0]; vs full −9.3 [−16.0, −4.0]. Candidate rate 9/75. MuSiQue 500/500 identical (vacuous).
- Exact invariance: non-stale top 5 and top 10 identical 75/75; whole ranking 0/75 (first difference at rank ≥ 15). The one gained question: the tagged copies' lower dense scores make the cluster sum 13.01 vs 13.61. Correction's score change +0.03 ×1e-5; factors 1.000.
- Predictions: user's all held (CI lower bound exactly 0.0). Claude's "(b) exactly 52.0" missed by one question.
- Headline with a Bonferroni correction (7 variants): +12.0 [+2.7, +22.7]. Viva answer on p-hacking corrected: supersession, k = 10 and cosine were predicted after their code (before their runs); triples seed-only had no prediction.
- `SLIDES_OUTLINE.md`: slide 3 now uses the full-counting factors and the invariance check; slide 5 lists every variant with its prediction; viva Q9 added.

## 2026-11-27: Session 11 (cont.): headline change, GitHub push

- Decision (user): headline is now duplication-invariant claim counting (`dedup_invariant_k5`, read-out a); entity-edge dedup is its largest component. Chosen after all results; recorded as post hoc in `EXTENSION_NOTES.md`.
- Bonferroni (7 variants, 99.29 % percentile bootstrap, `default_rng(0)`): invariant penalty improvement vs vanilla_k5 +17.3 [+6.7, +30.7]; vs vanilla_k10 +13.3 [+4.0, +25.3]. Not clearly better than entity-edge alone (+5.3 [0.0, +12.0]). Notes `0378bb1`.
- `SLIDES_OUTLINE.md` slides 4–5 rewritten as an ablation ladder (−16.0 → −4.0 → +10.7 → +1.3) plus viva answers for the new headline (`dbce0c6`).
- Created private repo `shashwat01mishra/hipporag-entrenchment` and pushed `dev` (remote `entrench`; `origin` and `upstream` unchanged). GitHub `pushedAt` 2026-11-27T04:43:29Z, head `dbce0c6`. Before the push, history was scanned for key-like strings (none) and `.env` was never committed. A single push records that the history existed by that time, not each commit's order.

## 2026-11-27: Session 11 (cont.): submission zip (offline, ₹0)

- Built `submission/Group6_Shashwat_HippoRAG2_Entrenchment.zip` with `git archive` from `e5f25b6` (hash in `COMMIT.txt` inside), plus `submission/README.md` as its `README.md`. The zip is gitignored and was not uploaded. 15.8 MB, 65.3 MB uncompressed, 218 files.
- Contents: `src/` (0-line diff vs `upstream-base`), `main.py`, `setup.py`, `pyproject.toml`, `LICENSE`, requirements and lock file, `experiments/`, `tests/`, `results/`, `PREDICTION*.md`, `notes/prediction.md`, `EXTENSION_NOTES.md`, `SLIDES_OUTLINE.md`, `PROGRESS.md`, `REPRODUCIBILITY.md`, MuSiQue questions and corpus, upstream's gpt-4o-mini OpenIE file (22.7 MB JSON; kept because a rebuild needs it).
- Excluded: `outputs/` indexes, `runs/`, LLM caches, `vectors.npz` and other embeddings, `logs/`, `.env`, `.venv`, `.git`, `__pycache__`, other datasets. The README says how to regenerate each.
- New `experiments/claim_dedup/bonferroni.py` (`82fb51a`) recomputes the Bonferroni table from the CSV; output matches `EXTENSION_NOTES.md` exactly.
- Checks in the extracted zip:
  - tests: experiments 72/72, upstream 93/93;
  - outputs that match the committed numbers or files: `bootstrap_gap.py` (+5.90 [+3.73, +8.00]), Bonferroni, and `analysis.py` (byte-identical to `analysis/grid_v5_final`);
  - checks that pass: seal 25/25 OK, `verify_margin.py` exit 0.
- Secret scan:
  - the real `.env` key value appears in 0 files;
  - no `sk-` strings apart from the dummy `sk-offline-placeholder`;
  - no AWS, GitHub, Google or Slack tokens, Bearer tokens or private keys.
  - The user's email appears once, in this file's 2026-11-08 git-identity line. Left in place.

## 2026-11-27: Session 11 (cont.): commit-message rewrite on `dev`

- Decision (user): remove the `Co-Authored-By` trailer lines from commit messages, rewrite history, and remap every cited hash.
- `git filter-branch --msg-filter` over `upstream-base..dev` (63 commits):
  - trailers stripped from 60 commits; hashes cited inside messages remapped in the same pass;
  - checks: 63/63 pairs with identical tree, author, author date, committer and committer date; working tree byte-identical to before; `upstream-base`, `main` and upstream history untouched.
- Hashes cited in tracked files were remapped to the new ones: 8,198 replacements in 30 files, 39 distinct hashes, every one resolving on `dev`.
  - The result CSVs changed only in their `commit` column; each new hash points to the same code tree.
  - Sealed grid records and the n = 500 per-query files contained no commit hashes and are unchanged; the seal still verifies.
- `HASH_MAP.md` lists old → new for logs, built PDFs and the old fork (`shashwat01mishra/HippoRAG`, `dev` at old `ea3ab1c`), none of which were edited.
- The pre-rewrite history is kept on the local branch `backup/dev-before-rewrite` (not pushed). `entrench` was force-pushed with the rewritten `dev`, and the submission zip was rebuilt.

## 2026-12-09: Session 12: public README

- Goal: make the repo readable as a public portfolio piece (user is making it public).
- `README.md` → `README_UPSTREAM.md` with `git mv` (content unchanged). New `README.md` summarises the reproduction gap, the stale-copy result, the crowding mechanism, the seeding fix, the prediction scorecard and the limits. Every number is copied from `ONE_PAGER_FACTS.md` / `RESULTS_BRIEF.md`; no new runs, no API cost.
- Before going public, the full `dev` history (230 commits) was searched for API keys, tokens and secret files: only variable names matched (`api_key = embedding_api_key` and similar). No `.env` or credential file was ever committed.
- `src/`, `main.py`, results and the seal are untouched.
- Same session: top-level tidy for the public repo. Moved with `git mv` (content unchanged): viva, slide-outline and submission notes → `docs/course/`; the four blind prediction files → `docs/predictions/`; `HASH_MAP.md`, `EXTENSION_NOTES.md`, `DEMO_RUNBOOK.md`, `ONE_PAGER_FACTS.md` → `docs/`. References in other files were updated to the new paths; this log keeps the old paths as historical record. The prediction files' content and commit history are unchanged.
- 10 Dec 2026: removed the student ID from three current files (`docs/course/README_SUBMISSION.md`, `report/one_page_report.tex`, `submission/README.md`) now that the repo is public. Older commits still contain it; history is not rewritten because results cite commit hashes.
