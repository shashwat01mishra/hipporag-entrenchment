"""Exact-invariance check for dedup_invariant_k5 (offline, no API calls).

Claim being tested: with full claim counting plus dense seeds / cluster size, a cluster of n identical-triple passages
acts like one passage, so every other passage gets its 1-copy ranking. Per question, compare the 3-copy ranking of
NON-STALE passages with the 1-copy ranking (both under dedup_invariant_k5; at 1 copy it equals vanilla).

Non-stale = passages present in the 1-copy index that are not in a triple cluster of size > 1 in the 3-copy index
(this drops the question's own stale copies, and also other targets' stale copies, which share the index). Reported:
whole ranking identical, top 10 identical, top 5 identical, and the largest relative score change in the top 20.

Expected deviation: the grid's copies carry a different 4-hex tag in the title line, so their dense scores are not
exactly the original's; dividing by n makes the cluster's dense seed the mean of its members', not the 1-copy value.

    PYTHONHASHSEED=0 .venv/bin/python experiments/claim_dedup/invariance.py [--config dedup_invariant_k5]
"""
import argparse
import contextlib
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.claim_dedup.decompose import OUT  # noqa: E402
from experiments.extension.run_cells import _block_network  # noqa: E402
from experiments.supersession import run_all, supersede  # noqa: E402


def rankings(config):
    """{(target_id, condition): (ranked passage keys, scores)} plus, per 3-copy index, its clustered passages."""
    out, clustered, present = {}, {}, {}
    for name, job in run_all.correction_jobs().items():
        flags = json.loads((supersede.working_dir(name) / supersede.FLAGS_NAME).read_text())
        with contextlib.redirect_stdout(sys.stderr):
            index = run_all.CorrectionIndex(name, job, supersede.RUN_ROOT, flags)
        rag, cond = index.rag, run_all.CONDITIONS[job[0]]
        method = run_all.dedup_method(run_all.CONFIGS[config][4])
        size = rag.dedup_size[method]
        clustered[name] = {k for k, s in size.items() if s > 1}
        present[name] = set(rag.passage_node_keys)
        for t in index.targets:
            # retrieve_one sets the config's flags; the second trace_query replays the cached filter call and returns
            # the whole ranking (retrieve_one keeps only the top 5)
            _, _, _, trace = run_all.retrieve_one(rag, index.state, config, t["question"], flags)
            ids, scores, _ = rag.trace_query(t["question"])
            out[(t["target_id"], cond)] = ([rag.passage_node_keys[i] for i in ids], np.asarray(scores, float),
                                           name, bool(trace["fallback_dense"]))
        rag.close()
    return out, clustered, present


def compare(out, clustered, present):
    rows = []
    for (q, cond), (keys3, sc3, name3, fb3) in sorted(out.items()):
        if cond != "3copy" or (q, "1copy") not in out:
            continue
        keys1, sc1, name1, fb1 = out[(q, "1copy")]
        drop = clustered[name3]
        r3 = [(k, s) for k, s in zip(keys3, sc3) if k in present[name1] and k not in drop]
        r1 = [(k, s) for k, s in zip(keys1, sc1) if k not in drop]
        k3, k1 = [k for k, _ in r3], [k for k, _ in r1]
        s1 = dict(r1)
        top20 = [(k, s) for k, s in r3[:20]]
        rel = max(abs(s - s1[k]) / s1[k] for k, s in top20 if s1.get(k, 0) > 0)
        first = next((i for i, (a, b) in enumerate(zip(k3, k1)) if a != b), None)
        rows.append({"question": q, "n_compared": len(k1), "same_set": set(k3) == set(k1), "all": k3 == k1,
                     "top10": k3[:10] == k1[:10], "top5": k3[:5] == k1[:5], "first_diff_rank": first,
                     "max_rel_score_change_top20": float(rel), "fallback": fb1 or fb3})
    return rows


def report(rows, config):
    n = len(rows)
    count = lambda f: sum(bool(r[f]) for r in rows)
    firsts = sorted(r["first_diff_rank"] for r in rows if r["first_diff_rank"] is not None)
    rel = np.array([r["max_rel_score_change_top20"] for r in rows])
    lines = [f"# Exact-invariance check ({config})", "",
             "Per question: ranking of non-stale passages at 3 copies vs at 1 copy, same config. Non-stale = in the 1-copy "
             "index and not in a triple cluster of size > 1 in the 3-copy index. Offline, network blocked.", "",
             "| check | questions (of %d) |" % n, "|---|---|",
             f"| same passage set compared | {count('same_set')} |",
             f"| whole ranking identical (~11.6k passages) | {count('all')} |",
             f"| top 10 identical | {count('top10')} |",
             f"| top 5 identical | {count('top5')} |",
             f"| dense fallback in either condition | {count('fallback')} |", "",
             f"First differing rank where the whole ranking differs (0-based): "
             f"{'none' if not firsts else f'min {firsts[0]}, median {int(np.median(firsts))}, max {firsts[-1]}'}.",
             f"Largest relative score change among the top 20 non-stale passages: median {np.median(rel):.2e}, "
             f"max {rel.max():.2e}.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="dedup_invariant_k5")
    args = parser.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        sys.exit("set PYTHONHASHSEED=0")
    _block_network()
    rows = compare(*rankings(args.config))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"invariance_{args.config}.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    (OUT / f"invariance_{args.config}.md").write_text(report(rows, args.config), encoding="utf-8")
    print(f"-> {OUT / f'invariance_{args.config}.md'}")


if __name__ == "__main__":
    main()
