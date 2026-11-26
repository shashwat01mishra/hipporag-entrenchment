# Copy penalty, decomposed (dedup_full_k5, k = 1 correction)

Questions with graph retrieval in both conditions: 73 of 75. Correction in the top 5 at 1 copy but not at 3: 0.
Terms in units of 1e-5 PPR probability. Change = 3 copies minus 1 copy, mean over questions, 95 % bootstrap CI (10,000 resamples of questions, seed 0). Largest relative error of own + passages + entities vs the PPR score: 5.4e-05.

## Correction's score, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 11.596 | 11.373 | -0.222 [-0.241, -0.204] |
| passages | 0.892 | 1.757 | +0.865 [+0.767, +0.969] |
| entities | 10.678 | 10.506 | -0.172 [-0.253, -0.106] |
| total | 23.166 | 23.637 | +0.471 [+0.374, +0.566] |

## Best stale passage's score, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 11.491 | 11.123 | -0.368 [-0.427, -0.307] |
| passages | 0.896 | 0.618 | -0.278 [-0.324, -0.236] |
| entities | 10.880 | 3.567 | -7.313 [-10.479, -4.615] |
| total | 23.267 | 15.308 | -7.959 [-11.148, -5.247] |

## Margin: correction minus rank-5 passage, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | -1.481 | -1.132 | +0.349 [-0.096, +0.772] |
| passages | 0.285 | 0.977 | +0.692 [+0.550, +0.837] |
| entities | 9.442 | 7.630 | -1.812 [-2.905, -0.933] |
| total | 8.246 | 7.476 | -0.771 [-1.783, +0.066] |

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
