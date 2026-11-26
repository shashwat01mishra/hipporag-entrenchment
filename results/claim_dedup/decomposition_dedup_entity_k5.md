# Copy penalty, decomposed (dedup_entity_k5, k = 1 correction)

Questions with graph retrieval in both conditions: 73 of 75. Correction in the top 5 at 1 copy but not at 3: 5.
Terms in units of 1e-5 PPR probability. Change = 3 copies minus 1 copy, mean over questions, 95 % bootstrap CI (10,000 resamples of questions, seed 0). Largest relative error of own + passages + entities vs the PPR score: 5.4e-05.

## Correction's score, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 11.596 | 11.262 | -0.333 [-0.359, -0.307] |
| passages | 0.892 | 1.349 | +0.457 [+0.404, +0.513] |
| entities | 10.678 | 6.163 | -4.515 [-6.329, -2.925] |
| total | 23.166 | 18.775 | -4.392 [-6.193, -2.820] |

## Best stale passage's score, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 11.491 | 11.088 | -0.402 [-0.465, -0.340] |
| passages | 0.896 | 0.468 | -0.428 [-0.476, -0.385] |
| entities | 10.880 | 1.415 | -9.465 [-13.739, -5.811] |
| total | 23.267 | 12.971 | -10.297 [-14.592, -6.624] |

## Margin: correction minus rank-5 passage, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | -1.481 | -1.513 | -0.032 [-0.447, +0.374] |
| passages | 0.285 | 0.675 | +0.390 [+0.182, +0.538] |
| entities | 9.442 | 4.591 | -4.851 [-6.881, -3.077] |
| total | 8.246 | 3.753 | -4.493 [-6.597, -2.638] |

## Correction's score, lost at 3 copies (N = 5)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 8.034 | 7.817 | -0.217 [-0.248, -0.187] |
| passages | 0.592 | 0.797 | +0.204 [+0.144, +0.263] |
| entities | 7.969 | 3.653 | -4.317 [-4.871, -3.710] |
| total | 16.596 | 12.267 | -4.329 [-4.878, -3.712] |

## Best stale passage's score, lost at 3 copies (N = 5)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 7.891 | 7.687 | -0.204 [-0.323, -0.001] |
| passages | 0.589 | 0.290 | -0.298 [-0.332, -0.264] |
| entities | 7.953 | 1.274 | -6.680 [-7.608, -5.775] |
| total | 16.433 | 9.251 | -7.182 [-8.209, -6.293] |

## Margin: correction minus rank-5 passage, lost at 3 copies (N = 5)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | -5.134 | -3.411 | +1.723 [+0.210, +3.986] |
| passages | 0.294 | -0.627 | -0.921 [-3.193, +0.357] |
| entities | 7.968 | 3.516 | -4.452 [-5.113, -3.727] |
| total | 3.129 | -0.522 | -3.651 [-4.243, -3.130] |

Reading: the copy penalty is carried by the term whose change in the margin table is most negative. Why the entity term moves is checked per entity in mechanism_<config>.md.
