# Three dilution factors: vanilla / entity-edge dedup / full claim counting

Assembled by hand from `mechanism_{vanilla_k5,dedup_entity_k5,dedup_full_k5}.md` and
`decomposition{,_dedup_entity_k5,_dedup_full_k5}.md` (same folder). Offline, code a798ebb.

Shared entities that are seeded at 1 copy (68 entity–question pairs). Each factor is the 3-copy / 1-copy ratio,
contribution-weighted geometric mean (1.000 = no dilution).

| factor | vanilla_k5 | dedup_entity_k5 | dedup_full_k5 |
|---|---|---|---|
| passage-edge share (correction's weight / entity's passage-edge strength) | 0.559 | **1.000** | **1.000** |
| fact-edge (entity–entity strength; growth makes the share smaller) | ×1.702 | ×1.702 | **×1.000** |
| entity seed (fact score ÷ passage count, or ÷ cluster count) | 0.586 | 0.586 | **1.000** |
| correction's share of the entity, all edges | 0.578 | 0.666 | 1.000 |
| entity's PPR mass π_E | 0.590 | 0.602 | 0.984 |
| contribution (share × π_E), Σ ×1e-5, 1 → 3 copies | 388.87 → 137.73 | 388.87 → 160.90 | 388.87 → 382.59 |

What remains under full counting: π_E 0.984. The 2 extra stale copies keep their own dense seeds (nothing scales
those), so the normalised reset has slightly less entity mass.

## Exact PPR split (×1e-5; change 3 copies − 1 copy; N = 73 graph-retrieval questions)

| term | vanilla_k5 | dedup_entity_k5 | dedup_full_k5 |
|---|---|---|---|
| correction: entity term | −5.104 [−7.100, −3.355] | −4.515 [−6.329, −2.925] | **−0.172 [−0.253, −0.106]** |
| correction: total | −5.279 [−7.277, −3.533] | −4.392 [−6.193, −2.820] | **+0.471 [+0.374, +0.566]** |
| best stale copy: total | −7.368 [−11.089, −4.242] | −10.297 [−14.592, −6.624] | −7.959 [−11.148, −5.247] |
| margin over rank 5: total | −6.361 [−8.898, −4.140] | −4.493 [−6.597, −2.638] | −0.771 [−1.783, +0.066] |

The correction's total rises under full counting through its **passages** term (+0.865 [+0.767, +0.969]). The extra
stale copies' dense seeds pass through the entities the correction shares with them. In the 8 questions the full
variant gains at 3 copies (0 lost): correction +0.87, of which the passages term is +1.14; the rank-5 passage +0.06.

Best stale copy under full counting: entity term 10.88 → 3.57, about one third of the single stale passage's
(10.88 / 3 = 3.63), as lumping the cluster predicts.
