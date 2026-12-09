# Commit hash map (history rewrite of 2026-11-27)

On 2026-11-27 the commit messages on `dev` (range `upstream-base..dev`) were rewritten to remove trailer lines. Hashes
cited inside commit messages were updated in the same pass. Nothing else changed. For every pair below, these are
identical:
- the code tree;
- the author, author date, committer and committer date;
- the subject.

Check any pair with `git log -1 --format='%T %ad %cd' <hash>`.
Every hash cited in tracked files was updated to the new value: notes, slides, PROGRESS, the result CSVs' `commit`
column and the summaries. Old hashes may still appear in:
- local logs under `logs/`;
- built PDFs (`deck/deck.pdf`, `report/one_page_report.pdf`);
- the earlier fork `shashwat01mishra/HippoRAG` (its `dev` ends at old `ea3ab1c`).

Use this table to translate them. The first three commits (`f40d4c3`, `3e75020`, `3c01a1e`) were unchanged.

| old | new | committed (IST) | subject |
|---|---|---|---|
| `ce2d749` | `a62da24` | 2026-11-08 00:29 | CLAUDE.md: revised scope, new deadlines, Mac platform; log session 3 |
| `6cca5b0` | `78b8d99` | 2026-11-08 14:33 | experiments: gateway smoke test, subset wrapper, launch-config OpenIE guard |
| `31af732` | `310dcaf` | 2026-11-08 16:20 | Log session 4: gateway methods, sanity + 100-query subset; add run helpers |
| `abac2cd` | `e859053` | 2026-11-08 18:45 | Per-query dump in run_subset.py; paired bootstrap script; plan n=500 |
| `5911898` | `3c103ab` | 2026-11-08 19:29 | Log n=500 results, cache check and paired bootstrap CIs |
| `3855662` | `2fcf3be` | 2026-11-08 21:05 | Back up n=500 evidence in results/; record actual spend and multipliers |
| `54c149f` | `fe979b8` | 2026-11-08 21:50 | PROGRESS: correct n=500 spend; withdraw prompt-caching explanation |
| `f2dadf4` | `2ae7bd8` | 2026-11-08 23:25 | Extension harness steps 1-6: targets, injection, frozen vectors, attribution, fix, long-context |
| `755e0e3` | `a040482` | 2026-11-08 23:29 | Extension step 7: grid runner with dry-run and offline rehearsal; log session 5 |
| `31cb51f` | `ffbb312` | 2026-11-09 01:04 | Extension: target v2 picker, analysis + attribution, tolerance at analysis time |
| `91ea29c` | `50e20e3` | 2026-11-09 01:15 | Targets v2: embedding-nearest candidates, single-valued filter; split stage E |
| `0ded6f2` | `0ad6795` | 2026-11-09 01:21 | Targets v2 picker run: 78 targets (53 rare / 25 common); log session |
| `c22c0db` | `95dac6e` | 2026-11-09 01:34 | Targets v3 pipeline; collision-free groups with one index per group per cell |
| `fd8bc5b` | `4132a2f` | 2026-11-09 01:37 | Targets v3: 32 targets (25 rare / 7 common) in 5 groups; review file |
| `d442d00` | `70b0fdb` | 2026-11-09 01:47 | Targets v4: generated o', one target per gold passage; frequency covariates |
| `980fe5b` | `0a075a0` | 2026-11-09 01:53 | Targets v4: 58 distinct swaps in 2 groups; review file; log method change |
| `b4c23b2` | `ebbfd1d` | 2026-11-09 02:18 | Targets v5: truth-blind yes/no checks and a closed-book knowledge probe |
| `c491560` | `846d0ff` | 2026-11-09 02:23 | Targets v5: 120 distinct swaps in 2 groups; model_knows_o 32 yes / 88 no |
| `293125a` | `bf9b3cb` | 2026-11-09 03:04 | Titled knowledge re-probe; keep column and finalize script for hand review |
| `ac81164` | `4596d5d` | 2026-11-09 03:07 | Titled re-probe run: model_knows_o 48 yes / 72 no; review file with keep column |
| `b4a64ab` | `6f7fa12` | 2026-11-09 03:43 | Structural gates in the cell runner; analysis can restrict to targets_final |
| `c68a13e` | `212d568` | 2026-11-09 04:17 | Seal blind grid run grid_v5_20261109 (results unread) |
| `e8686c1` | `995eae8` | 2026-11-09 06:27 | Paper draft (results-independent parts), toy-graph theory check, analysis plumbing |
| `14deafc` | `c0ba005` | 2026-11-09 06:41 | Paper: compare the reproduction with the paper's gpt-4o-mini rows (Appendix C) |
| `927d6fe` | `1f35ef1` | 2026-11-16 18:14 | Presentation 2, Phase A (blind): swap screening, demo traces, run_demo.py, CODE_MAP |
| `460c50a` | `10ed43f` | 2026-11-16 18:59 | prediction, written blind |
| `6c56e00` | `af2bb90` | 2026-11-16 19:01 | Second-pass swap screening and integrity check (results still unopened) |
| `71018bc` | `04e46bf` | 2026-11-16 19:14 | Presentation 2, Phase B: seal check, analysis, results brief, deck, viva |
| `90cc6b2` | `aafe72b` | 2026-11-16 19:31 | Follow-up analyses on existing records; deck leads with the repetition finding |
| `6b4fe8f` | `80d1229` | 2026-11-16 23:54 | Align viva and one-pager with the rewritten attribution; rank analysis |
| `a454244` | `2bf624f` | 2026-11-17 17:34 | One-page report for Presentation 2 (report/one_page_report.pdf) |
| `36fdec4` | `8710bfd` | 2026-11-17 17:41 | Deck fixes: code-first slide, theory tested by data, precision and MemoryAgentBench backups |
| `f8a7b80` | `dd125ce` | 2026-11-17 17:42 | Demo runbook and seal file for Presentation 2 |
| `12f2a42` | `81e6a74` | 2026-11-17 17:44 | Submission README and Block 0-4 log |
| `d1773f1` | `ab5804c` | 2026-11-17 17:44 | PROGRESS: log Blocks 2-4 of Session 9 |
| `ea3ab1c` | `fa2559b` | 2026-11-17 17:45 | Report and brief: say who screened the swaps |
| `613ed3d` | `f151e98` | 2026-11-26 21:46 | Update-on-write (supersession): write-time pass, two retrieval filters, resumable runner |
| `1ae885e` | `c28db12` | 2026-11-26 21:46 | Prediction for the supersession run, written before launch |
| `415b220` | `42fea8f` | 2026-11-26 21:54 | Supersession runner: pin PYTHONHASHSEED; gate excuses only phrase-cut ties |
| `a45602b` | `744e98e` | 2026-11-26 22:07 | Supersession run results (code 42fea8f): prediction held |
| `aa4da23` | `6d1a0e7` | 2026-11-26 22:07 | Claim dedup (built, not run) and copy-penalty decomposition |
| `81283d6` | `eb2e09c` | 2026-11-26 22:44 | Prediction for the claim-dedup run, and the vanilla mechanism check |
| `746e153` | `9d66951` | 2026-11-26 22:47 | --entity-claim-dedup: passage-entity edges x 1/size of the triple cluster |
| `c19346a` | `4450ee8` | 2026-11-26 22:59 | Claim-dedup run (code 9d66951, offline, Rs 0) and entity-term analysis |
| `8b58dca` | `f59e4c3` | 2026-11-26 23:00 | Notes: final story, prediction scorecard, claim-dedup viva answers |
| `c514506` | `79e86e4` | 2026-11-27 01:34 | Prediction for the full claim-counting follow-up (before any code) |
| `a798ebb` | `3ad4971` | 2026-11-27 01:36 | --full-claim-dedup (follow-up variant): fact edges and seeds count clusters |
| `2cb5d88` | `1db9362` | 2026-11-27 01:48 | Full claim-counting run (code 3ad4971, offline, Rs 0) and dilution factors |
| `bff7c49` | `aa6ee25` | 2026-11-27 01:49 | Notes: full claim counting as a follow-up, scorecard, slides outline |
| `b718012` | `83d3502` | 2026-11-27 09:54 | Prediction for the invariance follow-up (before any code) |
| `f0263c9` | `1690d0c` | 2026-11-27 09:57 | Invariance variant (follow-up #2): full counting + dense seeds / size |
| `79226f9` | `b68cf17` | 2026-11-27 10:06 | Invariance run (code 1690d0c, offline, Rs 0) and exact-invariance check |
| `91c476c` | `69b2ebf` | 2026-11-27 10:07 | Notes and slides: invariance check, prediction table, p-hacking answer |
| `c069e66` | `0378bb1` | 2026-11-27 10:12 | Notes: headline is now duplication-invariant claim counting |
| `ac0167e` | `dbce0c6` | 2026-11-27 10:13 | Slides: invariant claim counting as headline, ablation ladder |
| `ffe3d0f` | `dd72f6b` | 2026-11-27 10:13 | PROGRESS: headline change and GitHub push |
| `0e30468` | `82fb51a` | 2026-11-27 18:10 | claim_dedup: script for the Bonferroni-corrected penalty CIs |
| `fe4863d` | `4ed17ff` | 2026-11-27 18:11 | Submission README for the course Drive zip |
| `6a311ee` | `e5f25b6` | 2026-11-27 18:12 | Submission README: seal command, analysis out dir, vectors.npz listed as excluded |
| `12c039c` | `f801b72` | 2026-11-27 18:13 | PROGRESS: submission zip build and checks |
