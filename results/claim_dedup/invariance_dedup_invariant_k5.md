# Exact-invariance check (dedup_invariant_k5)

Per question: ranking of non-stale passages at 3 copies vs at 1 copy, same config. Non-stale = in the 1-copy index and not in a triple cluster of size > 1 in the 3-copy index. Offline, network blocked.

| check | questions (of 75) |
|---|---|
| same passage set compared | 75 |
| whole ranking identical (~11.6k passages) | 0 |
| top 10 identical | 75 |
| top 5 identical | 75 |
| dense fallback in either condition | 2 |

First differing rank where the whole ranking differs (0-based): min 15, median 115, max 4170.
Largest relative score change among the top 20 non-stale passages: median 2.07e-04, max 9.02e-03.
