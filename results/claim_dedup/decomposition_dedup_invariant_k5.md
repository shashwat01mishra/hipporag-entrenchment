# Copy penalty, decomposed (dedup_invariant_k5, k = 1 correction)

Questions with graph retrieval in both conditions: 73 of 75. Correction in the top 5 at 1 copy but not at 3: 0.
Terms in units of 1e-5 PPR probability. Change = 3 copies minus 1 copy, mean over questions, 95 % bootstrap CI (10,000 resamples of questions, seed 0). Largest relative error of own + passages + entities vs the PPR score: 5.5e-05.

## Correction's score, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 11.596 | 11.594 | -0.002 [-0.002, -0.001] |
| passages | 0.892 | 0.894 | +0.002 [+0.001, +0.003] |
| entities | 10.678 | 10.708 | +0.030 [+0.006, +0.064] |
| total | 23.166 | 23.197 | +0.030 [+0.006, +0.064] |

## Best stale passage's score, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 11.491 | 3.780 | -7.711 [-8.275, -7.149] |
| passages | 0.896 | 0.408 | -0.488 [-0.537, -0.443] |
| entities | 10.880 | 3.636 | -7.244 [-10.379, -4.570] |
| total | 23.267 | 7.824 | -15.443 [-18.786, -12.518] |

## Margin: correction minus rank-5 passage, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | -1.481 | -0.619 | +0.862 [+0.300, +1.482] |
| passages | 0.285 | 0.295 | +0.010 [-0.077, +0.095] |
| entities | 9.442 | 8.262 | -1.180 [-2.325, -0.262] |
| total | 8.246 | 7.938 | -0.308 [-1.033, +0.247] |

## Correction's score, lost at 3 copies (N = 0)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | nan | nan | - |
| passages | nan | nan | - |
| entities | nan | nan | - |
| total | nan | nan | - |

## Best stale passage's score, lost at 3 copies (N = 0)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | nan | nan | - |
| passages | nan | nan | - |
| entities | nan | nan | - |
| total | nan | nan | - |

## Margin: correction minus rank-5 passage, lost at 3 copies (N = 0)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | nan | nan | - |
| passages | nan | nan | - |
| entities | nan | nan | - |
| total | nan | nan | - |

Reading: the copy penalty is carried by the term whose change in the margin table is most negative. Why the entity term moves is checked per entity in mechanism_<config>.md.
