"""Paired copy-penalty comparisons with Bonferroni-corrected bootstrap CIs (offline, reads a results CSV only).

Copy penalty of a config for one question = correction@5 at 3 copies minus at 1 copy (0/1 values, so -1, 0 or +1).
The improvement of config A over config B is the mean over questions of (penalty_A - penalty_B), in points.
CIs: percentile bootstrap, 10,000 resamples of questions, numpy default_rng(0); 95 % and 1 - 0.05/m
(m = number of variants compared, default 7).

    .venv/bin/python -m experiments.claim_dedup.bonferroni
    .venv/bin/python -m experiments.claim_dedup.bonferroni --pairs dedup_invariant_k5:vanilla_k5 dedup_entity_k5:vanilla_k5
"""
import argparse
import csv
from collections import defaultdict

import numpy as np

DEFAULT_CSV = "results/claim_dedup_invariant_results.csv"
DEFAULT_PAIRS = ["dedup_invariant_k5:vanilla_k5", "dedup_invariant_k5:vanilla_k10",
                 "dedup_entity_k5:vanilla_k5", "dedup_invariant_k5:dedup_entity_k5"]


def penalties(path):
    """{config: {question_id: penalty}} for the correction questions."""
    c5 = defaultdict(dict)
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["dataset"] == "correction":
                c5[(r["config"], r["question_id"])][r["condition"]] = int(r["correction_at5"])
    out = defaultdict(dict)
    for (config, q), by_cond in c5.items():
        if {"1copy", "3copy"} <= by_cond.keys():
            out[config][q] = by_cond["3copy"] - by_cond["1copy"]
    return out


def paired_ci(diff, n_variants, n_boot=10_000, seed=0):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(diff), size=(n_boot, len(diff)))
    boot = diff[idx].mean(axis=1) * 100
    a = 0.05 / n_variants
    return (diff.mean() * 100, np.percentile(boot, [2.5, 97.5]),
            np.percentile(boot, [100 * a / 2, 100 * (1 - a / 2)]), int((boot <= 0).sum()))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--csv", default=DEFAULT_CSV)
    p.add_argument("--pairs", nargs="+", default=DEFAULT_PAIRS, help="A:B, improvement of A's penalty over B's")
    p.add_argument("--n-variants", type=int, default=7)
    args = p.parse_args()
    pen = penalties(args.csv)
    level = 100 * (1 - 0.05 / args.n_variants)
    print(f"| A vs B | n | A penalty | B penalty | improvement [95 % CI] | Bonferroni {level:.2f} % CI | replicates <= 0 |")
    print("|---|---|---|---|---|---|---|")
    for pair in args.pairs:
        a, b = pair.split(":")
        qs = sorted(pen[a].keys() & pen[b].keys())
        da = np.array([pen[a][q] for q in qs], float)
        db = np.array([pen[b][q] for q in qs], float)
        mean, ci, bci, nonpos = paired_ci(da - db, args.n_variants)
        print(f"| {a} vs {b} | {len(qs)} | {da.mean()*100:+.1f} | {db.mean()*100:+.1f} | "
              f"{mean:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}] | [{bci[0]:+.1f}, {bci[1]:+.1f}] | {nonpos} |")


if __name__ == "__main__":
    main()
