# Entity-dilution mechanism (vanilla_k5)

Exact identity used: entity_term(correction) = d · Σ_e π_E(e) · share(e), share = w(e, correction) / strength(e). Checked against the decomposition for every record (rtol 1e-3). Units: ×1e-5 for π_E, seeds are raw reset values.

Examples: the first 3 (by target ID) of the 12 questions whose correction leaves the top 5 at 3 copies. Shared entities only (in both the correction and the stale passage).

## 2hop__161151_42429

| entity | passage degree 1→3 | passage-edge strength 1→3 | entity-entity strength 1→3 | correction's share 1→3 | seed 1→3 | π_E(e) ×1e-5 1→3 | contribution ×1e-5 1→3 |
|---|---|---|---|---|---|---|---|
| 15 february 1763 | 2 → 4 | 2.0 → 4.0 | 5.4 → 7.4 | 0.135 → 0.088 | 0.000 → 0.000 | 0.26 → 0.27 | 0.018 → 0.012 |
| britain | 60 → 62 | 60.0 → 62.0 | 83.9 → 85.9 | 0.007 → 0.007 | 0.000 → 0.000 | 0.19 → 0.19 | 0.001 → 0.001 |
| british | 52 → 56 | 52.0 → 56.0 | 82.8 → 86.8 | 0.007 → 0.007 | 0.000 → 0.000 | 0.18 → 0.18 | 0.001 → 0.001 |
| canada | 253 → 257 | 253.0 → 257.0 | 313.8 → 317.8 | 0.002 → 0.002 | 0.000 → 0.000 | 0.39 → 0.36 | 0.000 → 0.000 |
| caribbean | 17 → 21 | 17.0 → 21.0 | 22.6 → 28.6 | 0.025 → 0.020 | 0.000 → 0.000 | 0.14 → 0.17 | 0.002 → 0.002 |
| continental north american possessions | 2 → 4 | 2.0 → 4.0 | 2.0 → 4.0 | 0.250 → 0.125 | 0.000 → 0.000 | 0.06 → 0.08 | 0.008 → 0.005 |
| cuba | 18 → 20 | 18.0 → 20.0 | 18.0 → 20.0 | 0.028 → 0.025 | 0.000 → 0.000 | 0.07 → 0.09 | 0.001 → 0.001 |
| florida | 130 → 136 | 130.0 → 136.0 | 200.0 → 206.0 | 0.003 → 0.003 | 0.000 → 0.000 | 0.08 → 0.10 | 0.000 → 0.000 |
| france | 237 → 243 | 237.0 → 243.0 | 323.0 → 339.0 | 0.002 → 0.002 | 0.000 → 0.000 | 1.77 → 1.28 | 0.002 → 0.001 |
| french and indian war | 15 → 17 | 15.0 → 17.0 | 35.9 → 37.9 | 0.020 → 0.018 | 0.000 → 0.000 | 6.69 → 6.35 | 0.066 → 0.058 |
| guadeloupe | 6 → 8 | 6.0 → 8.0 | 9.0 → 13.0 | 0.067 → 0.048 | 0.000 → 0.000 | 0.19 → 0.18 | 0.006 → 0.004 |
| gulf of st lawrence | 2 → 4 | 2.0 → 4.0 | 3.0 → 5.0 | 0.201 → 0.112 | 0.000 → 0.000 | 0.07 → 0.10 | 0.007 → 0.005 |
| louisiana | 32 → 38 | 32.0 → 38.0 | 43.6 → 51.6 | 0.013 → 0.011 | 0.000 → 0.000 | 0.16 → 0.17 | 0.001 → 0.001 |
| martinique | 2 → 4 | 2.0 → 4.0 | 4.0 → 8.0 | 0.167 → 0.083 | 0.000 → 0.000 | 0.06 → 0.09 | 0.005 → 0.004 |
| miquelon | 4 → 6 | 4.0 → 6.0 | 4.0 → 6.0 | 0.125 → 0.083 | 0.000 → 0.000 | 0.13 → 0.14 | 0.008 → 0.006 |
| new france | 6 → 8 | 6.0 → 8.0 | 10.0 → 12.0 | 0.062 → 0.050 | 0.000 → 0.000 | 0.31 → 0.30 | 0.010 → 0.007 |
| new orleans | 27 → 31 | 27.0 → 31.0 | 41.7 → 45.7 | 0.015 → 0.013 | 0.000 → 0.000 | 0.08 → 0.10 | 0.001 → 0.001 |
| saint pierre | 4 → 6 | 4.0 → 6.0 | 6.9 → 10.9 | 0.092 → 0.059 | 0.000 → 0.000 | 0.15 → 0.16 | 0.007 → 0.005 |
| seven years war | 14 → 16 | 14.0 → 16.0 | 16.8 → 18.8 | 0.032 → 0.029 | 0.000 → 0.000 | 1.71 → 1.23 | 0.028 → 0.018 |
| spain | 125 → 129 | 125.0 → 129.0 | 195.0 → 203.0 | 0.003 → 0.003 | 0.000 → 0.000 | 1.41 → 0.95 | 0.002 → 0.001 |
| treaty of hubertusburg | 2 → 4 | 2.0 → 4.0 | 4.0 → 8.0 | 0.167 → 0.083 | 0.000 → 0.000 | 0.15 → 0.19 | 0.012 → 0.008 |
| treaty of paris | 7 → 9 | 7.0 → 9.0 | 15.0 → 19.0 | 0.045 → 0.036 | 0.141 → 0.109 | 48.33 → 37.74 | 1.098 → 0.674 |
| voltaire | 6 → 8 | 6.0 → 8.0 | 6.0 → 8.0 | 0.083 → 0.062 | 0.000 → 0.000 | 0.14 → 0.15 | 0.006 → 0.005 |
Entity term: 1.347 → 0.856 (shared entities 1.290 → 0.819).

## 2hop__249867_557232

| entity | passage degree 1→3 | passage-edge strength 1→3 | entity-entity strength 1→3 | correction's share 1→3 | seed 1→3 | π_E(e) ×1e-5 1→3 | contribution ×1e-5 1→3 |
|---|---|---|---|---|---|---|---|
| 2010 united states census | 11 → 13 | 11.0 → 13.0 | 14.6 → 16.6 | 0.039 → 0.034 | 0.000 → 0.000 | 3.33 → 2.77 | 0.065 → 0.047 |
| 3 363 | 2 → 4 | 2.0 → 4.0 | 4.8 → 8.8 | 0.147 → 0.078 | 0.000 → 0.000 | 13.06 → 10.18 | 0.960 → 0.397 |
| arizona | 47 → 49 | 47.0 → 49.0 | 68.6 → 70.6 | 0.009 → 0.008 | 0.021 → 0.020 | 54.02 → 48.99 | 0.234 → 0.205 |
| carefree | 3 → 5 | 3.0 → 5.0 | 9.9 → 17.9 | 0.078 → 0.044 | 0.321 → 0.193 | 150.06 → 101.95 | 5.827 → 2.228 |
| united states | 967 → 985 | 967.0 → 985.0 | 1211.6 → 1229.6 | 0.000 → 0.000 | 0.000 → 0.000 | 14.58 → 11.34 | 0.003 → 0.003 |
Entity term: 7.289 → 2.964 (shared entities 7.088 → 2.880).

## 2hop__263728_705527

| entity | passage degree 1→3 | passage-edge strength 1→3 | entity-entity strength 1→3 | correction's share 1→3 | seed 1→3 | π_E(e) ×1e-5 1→3 | contribution ×1e-5 1→3 |
|---|---|---|---|---|---|---|---|
| 1748 | 5 → 7 | 5.0 → 7.0 | 34.8 → 36.8 | 0.025 → 0.023 | 0.000 → 0.000 | 2.80 → 2.52 | 0.035 → 0.029 |
| 1754 | 6 → 8 | 6.0 → 8.0 | 26.9 → 28.9 | 0.030 → 0.027 | 0.000 → 0.000 | 2.79 → 2.52 | 0.043 → 0.034 |
| de facto regent | 2 → 4 | 2.0 → 4.0 | 2.0 → 4.0 | 0.250 → 0.125 | 0.000 → 0.000 | 2.72 → 2.46 | 0.341 → 0.154 |
| india | 184 → 190 | 184.0 → 190.0 | 322.0 → 330.0 | 0.002 → 0.002 | 0.000 → 0.000 | 3.14 → 2.84 | 0.003 → 0.003 |
| mughal emperor | 3 → 5 | 3.0 → 5.0 | 6.4 → 8.4 | 0.107 → 0.075 | 0.000 → 0.000 | 19.58 → 17.06 | 1.043 → 0.637 |
| muhammad shah | 3 → 5 | 3.0 → 5.0 | 7.9 → 11.9 | 0.092 → 0.059 | 0.333 → 0.200 | 190.39 → 129.63 | 8.768 → 3.845 |
| qudsia begum | 2 → 4 | 2.0 → 4.0 | 14.0 → 28.0 | 0.062 → 0.031 | 0.000 → 0.000 | 21.13 → 18.75 | 0.660 → 0.293 |
Entity term: 11.230 → 5.146 (shared entities 10.893 → 4.995).

## All questions (N = 73; 958 shared-entity pairs)

- Correction's entity term, change 1 → 3 copies (×1e-5): -5.104 [-7.100, -3.355]; through shared entities: -4.903 [-6.852, -3.211].
- Per shared entity, 3-copy / 1-copy ratio (geometric mean; median): share 0.626 (0.555); π_E 1.036 (1.011); contribution 0.649 (0.684). Unweighted: most shared entities carry almost no mass.

## Where the lost mass goes (contribution-weighted, shared entities)

| entities | pairs | Σ contribution ×1e-5, 1 → 3 copies | share factor | π_E factor | seed factor | share of passage edges factor | passage-edge strength factor | entity-entity strength factor |
|---|---|---|---|---|---|---|---|---|
| seeded at 1 copy | 68 | 388.87 → 137.73 | 0.578 | 0.590 | 0.586 | 0.559 | 1.790 | 1.702 |
| not seeded | 890 | 184.64 → 77.88 | 0.548 | 0.727 | - | 0.531 | 1.884 | 1.790 |

Factors are contribution-weighted geometric means of the 3-copy / 1-copy ratio; share × π_E = contribution factor exactly. Strength(e) = passage-edge strength + entity-entity strength (fact and synonym edges; a fact edge's weight is the number of passages asserting the triple).
