# Entity-dilution mechanism (dedup_entity_k5)

Exact identity used: entity_term(correction) = d · Σ_e π_E(e) · share(e), share = w(e, correction) / strength(e). Checked against the decomposition for every record (rtol 1e-3). Units: ×1e-5 for π_E, seeds are raw reset values.

Examples: the first 3 (by target ID) of the 5 questions whose correction leaves the top 5 at 3 copies. Shared entities only (in both the correction and the stale passage).

## 2hop__249867_557232

| entity | passage degree 1→3 | passage-edge strength 1→3 | entity-entity strength 1→3 | correction's share 1→3 | seed 1→3 | π_E(e) ×1e-5 1→3 | contribution ×1e-5 1→3 |
|---|---|---|---|---|---|---|---|
| 2010 united states census | 11 → 13 | 11.0 → 11.0 | 14.6 → 16.6 | 0.039 → 0.036 | 0.000 → 0.000 | 3.33 → 2.66 | 0.065 → 0.048 |
| 3 363 | 2 → 4 | 2.0 → 2.0 | 4.8 → 8.8 | 0.147 → 0.093 | 0.000 → 0.000 | 13.06 → 10.59 | 0.960 → 0.490 |
| arizona | 47 → 49 | 47.0 → 47.0 | 68.6 → 70.6 | 0.009 → 0.008 | 0.021 → 0.020 | 54.02 → 49.51 | 0.234 → 0.210 |
| carefree | 3 → 5 | 3.0 → 3.0 | 9.9 → 17.9 | 0.078 → 0.048 | 0.321 → 0.193 | 150.06 → 102.26 | 5.827 → 2.449 |
| united states | 967 → 985 | 967.0 → 967.0 | 1211.6 → 1229.6 | 0.000 → 0.000 | 0.000 → 0.000 | 14.58 → 11.81 | 0.003 → 0.003 |
Entity term: 7.289 → 3.292 (shared entities 7.088 → 3.200).

## 2hop__358582_189042

| entity | passage degree 1→3 | passage-edge strength 1→3 | entity-entity strength 1→3 | correction's share 1→3 | seed 1→3 | π_E(e) ×1e-5 1→3 | contribution ×1e-5 1→3 |
|---|---|---|---|---|---|---|---|
| 1988 | 71 → 73 | 71.0 → 71.0 | 77.0 → 79.0 | 0.007 → 0.007 | 0.000 → 0.000 | 0.76 → 0.36 | 0.003 → 0.001 |
| appice | 2 → 4 | 2.0 → 2.0 | 2.0 → 4.0 | 0.250 → 0.167 | 0.000 → 0.000 | 6.38 → 4.84 | 0.798 → 0.403 |
| ca | 5 → 7 | 5.0 → 5.0 | 5.0 → 7.0 | 0.100 → 0.083 | 0.000 → 0.000 | 0.39 → 0.20 | 0.020 → 0.008 |
| carmine appice | 2 → 4 | 2.0 → 2.0 | 8.0 → 16.0 | 0.100 → 0.056 | 0.000 → 0.000 | 0.88 → 0.57 | 0.044 → 0.016 |
| david michael phillips | 2 → 4 | 2.0 → 2.0 | 8.8 → 16.8 | 0.092 → 0.053 | 0.000 → 0.000 | 1.22 → 0.76 | 0.056 → 0.020 |
| edwards | 4 → 6 | 4.0 → 4.0 | 5.8 → 7.8 | 0.102 → 0.085 | 0.000 → 0.000 | 6.51 → 4.92 | 0.332 → 0.208 |
| first and last album | 2 → 4 | 2.0 → 2.0 | 2.0 → 4.0 | 0.250 → 0.167 | 0.000 → 0.000 | 0.72 → 0.34 | 0.090 → 0.028 |
| hart | 3 → 5 | 3.0 → 3.0 | 5.0 → 7.0 | 0.125 → 0.100 | 0.000 → 0.000 | 6.66 → 5.01 | 0.416 → 0.250 |
| jeff northrup | 2 → 4 | 2.0 → 2.0 | 6.0 → 12.0 | 0.125 → 0.071 | 0.000 → 0.000 | 1.12 → 0.77 | 0.070 → 0.028 |
| johnny edwards | 2 → 4 | 2.0 → 2.0 | 6.0 → 12.0 | 0.125 → 0.071 | 0.000 → 0.000 | 1.12 → 0.77 | 0.070 → 0.028 |
| king kobra | 3 → 5 | 3.0 → 3.0 | 12.9 → 22.9 | 0.063 → 0.039 | 0.282 → 0.169 | 95.72 → 60.58 | 3.017 → 1.171 |
| king kobra iii | 2 → 4 | 2.0 → 2.0 | 6.9 → 12.9 | 0.113 → 0.067 | 0.000 → 0.000 | 3.25 → 1.37 | 0.183 → 0.046 |
| larry hart | 2 → 4 | 2.0 → 2.0 | 6.0 → 12.0 | 0.125 → 0.071 | 0.000 → 0.000 | 1.12 → 0.77 | 0.070 → 0.028 |
| michael phillips | 3 → 5 | 3.0 → 3.0 | 4.6 → 6.6 | 0.131 → 0.104 | 0.000 → 0.000 | 6.49 → 4.89 | 0.424 → 0.253 |
| northrup | 2 → 4 | 2.0 → 2.0 | 10.0 → 20.0 | 0.083 → 0.045 | 0.000 → 0.000 | 6.83 → 5.21 | 0.285 → 0.118 |
| sacramento | 10 → 12 | 10.0 → 10.0 | 22.7 → 26.7 | 0.031 → 0.027 | 0.000 → 0.000 | 1.00 → 0.68 | 0.015 → 0.009 |
Entity term: 5.912 → 2.624 (shared entities 5.892 → 2.616).

## 2hop__632234_122868

| entity | passage degree 1→3 | passage-edge strength 1→3 | entity-entity strength 1→3 | correction's share 1→3 | seed 1→3 | π_E(e) ×1e-5 1→3 | contribution ×1e-5 1→3 |
|---|---|---|---|---|---|---|---|
| canada | 253 → 257 | 253.0 → 253.0 | 313.8 → 317.8 | 0.002 → 0.002 | 0.000 → 0.000 | 21.10 → 18.64 | 0.019 → 0.016 |
| klondike mining camps | 2 → 4 | 2.0 → 2.0 | 3.7 → 5.7 | 0.177 → 0.131 | 0.000 → 0.000 | 10.50 → 8.60 | 0.928 → 0.561 |
| pierre berton | 3 → 5 | 3.0 → 3.0 | 13.0 → 25.0 | 0.062 → 0.036 | 0.333 → 0.200 | 147.87 → 111.43 | 4.621 → 1.990 |
| second world war | 23 → 27 | 23.0 → 23.0 | 26.0 → 30.0 | 0.020 → 0.019 | 0.000 → 0.000 | 10.69 → 8.76 | 0.109 → 0.083 |
| the ubyssey | 2 → 4 | 2.0 → 2.0 | 2.0 → 4.0 | 0.250 → 0.167 | 0.000 → 0.000 | 10.40 → 8.54 | 1.300 → 0.711 |
| vancouver | 15 → 17 | 15.0 → 15.0 | 19.8 → 21.8 | 0.029 → 0.027 | 0.000 → 0.000 | 10.72 → 8.78 | 0.154 → 0.119 |
Entity term: 8.437 → 4.051 (shared entities 7.131 → 3.481).

## All questions (N = 73; 958 shared-entity pairs)

- Correction's entity term, change 1 → 3 copies (×1e-5): -4.515 [-6.329, -2.925]; through shared entities: -4.329 [-6.091, -2.795].
- Per shared entity, 3-copy / 1-copy ratio (geometric mean; median): share 0.740 (0.707); π_E 0.873 (0.913); contribution 0.646 (0.674). Unweighted: most shared entities carry almost no mass.

## Where the lost mass goes (contribution-weighted, shared entities)

| entities | pairs | Σ contribution ×1e-5, 1 → 3 copies | share factor | π_E factor | seed factor | share of passage edges factor | passage-edge strength factor | entity-entity strength factor |
|---|---|---|---|---|---|---|---|---|
| seeded at 1 copy | 68 | 388.87 → 160.90 | 0.666 | 0.602 | 0.586 | 1.000 | 1.000 | 1.702 |
| not seeded | 890 | 184.64 → 96.58 | 0.683 | 0.726 | - | 1.000 | 1.000 | 1.790 |

Factors are contribution-weighted geometric means of the 3-copy / 1-copy ratio; share × π_E = contribution factor exactly. Strength(e) = passage-edge strength + entity-entity strength (fact and synonym edges; a fact edge's weight is the number of passages asserting the triple).
