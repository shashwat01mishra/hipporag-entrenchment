# Copy penalty, decomposed (vanilla HippoRAG 2, k = 1 correction)

Questions with graph retrieval in both conditions: 73 of 75. Correction in the top 5 at 1 copy but not at 3: 12.
Terms in units of 1e-5 PPR probability. Change = 3 copies minus 1 copy, mean over questions, 95 % bootstrap CI (10,000 resamples of questions, seed 0). Largest relative error of own + passages + entities vs the PPR score: 5.4e-05.

## Correction's score, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 11.596 | 11.196 | -0.400 [-0.434, -0.366] |
| passages | 0.892 | 1.117 | +0.225 [+0.198, +0.255] |
| entities | 10.678 | 5.574 | -5.104 [-7.100, -3.355] |
| total | 23.166 | 17.887 | -5.279 [-7.277, -3.533] |

## Best stale passage's score, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 11.491 | 11.245 | -0.246 [-0.297, -0.193] |
| passages | 0.896 | 1.153 | +0.257 [+0.228, +0.288] |
| entities | 10.880 | 3.500 | -7.380 [-11.109, -4.257] |
| total | 23.267 | 15.899 | -7.368 [-11.089, -4.242] |

## Margin: correction minus rank-5 passage, all (N = 73)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | -1.481 | -1.321 | +0.161 [-0.312, +0.637] |
| passages | 0.285 | 0.216 | -0.069 [-0.278, +0.091] |
| entities | 9.442 | 2.990 | -6.452 [-8.999, -4.259] |
| total | 8.246 | 1.885 | -6.361 [-8.898, -4.140] |

## Correction's score, lost at 3 copies (N = 12)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 10.759 | 10.463 | -0.296 [-0.366, -0.227] |
| passages | 0.918 | 1.067 | +0.149 [+0.106, +0.203] |
| entities | 7.945 | 3.498 | -4.447 [-5.468, -3.308] |
| total | 19.622 | 15.028 | -4.595 [-5.604, -3.480] |

## Best stale passage's score, lost at 3 copies (N = 12)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | 10.739 | 10.604 | -0.135 [-0.241, -0.016] |
| passages | 0.908 | 1.101 | +0.193 [+0.145, +0.250] |
| entities | 7.956 | 3.563 | -4.393 [-5.435, -3.240] |
| total | 19.604 | 15.269 | -4.335 [-5.384, -3.186] |

## Margin: correction minus rank-5 passage, lost at 3 copies (N = 12)

| term | 1 copy | 3 copies | change |
|---|---|---|---|
| own | -3.231 | -1.854 | +1.377 [+0.193, +2.803] |
| passages | 0.326 | -0.216 | -0.543 [-1.518, +0.097] |
| entities | 6.261 | 1.454 | -4.807 [-6.651, -3.192] |
| total | 3.356 | -0.616 | -3.972 [-6.251, -2.258] |

Reading: the copy penalty is carried by the term whose change in the margin table is most negative. A drop in the correction's entity term with copies is the entity-seed rescaling (an entity's seed is divided by the number of passages containing it, and three stale copies add passages).
