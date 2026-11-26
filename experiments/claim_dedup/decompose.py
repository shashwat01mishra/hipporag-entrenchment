"""Diagnosis (offline, no API calls): which part of the PPR score carries the copy penalty?

PPR is linear in its seed vector. igraph normalizes the seed to sum 1, so for a seed r split into parts r = sum_c r_c:
    PPR(r) = sum_c (|r_c| / |r|) * PPR(r_c / |r_c|)
Three parts, each an exact share of the passage's score (they sum to it up to PRPACK's solver precision;
checked to 1e-4 relative, largest error reported):
    own      the passage's own dense seed (includes the direct teleport (1 - d) r_p / |r| and its returns)
    passages every OTHER passage's dense seed, arriving by walks
    entities the entity seeds from the kept facts, arriving by walks
For each question and condition (1 copy / 3 copies, one correction) this is computed for the correction, the
best-scoring stale passage, and the passage at rank 5 (the bar a passage must clear to be in the top 5).

Kept facts come from the cached filter responses (network blocked: an uncached prompt stops the script).
PYTHONHASHSEED should be 0, as in the paid run (see supersession/run_all.phrase_cut_tie).

    PYTHONHASHSEED=0 .venv/bin/python experiments/claim_dedup/decompose.py
"""
import contextlib
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.extension.phase_b import boot_ci  # noqa: E402
from experiments.extension.run_cells import _block_network, ids_for  # noqa: E402
from experiments.supersession import run_all, supersede  # noqa: E402

OUT = run_all.REPO_ROOT / "results" / "claim_dedup"
TERMS = ("own", "passages", "entities")
MAX_REL_ERROR = [0.0]


def effective_graph(rag):
    """The graph PPR actually runs on: the edge-reweighted copy under --entity-claim-dedup, else the index graph."""
    return rag.ppr_graph() if hasattr(rag, "ppr_graph") else rag.graph


def unit_ppr(rag, part):
    """Vertex scores of PPR with seed `part` normalized, exactly upstream's igraph call (HippoRAG.run_ppr)."""
    return np.asarray(effective_graph(rag).personalized_pagerank(
        vertices=range(len(rag.node_name_to_vertex_idx)), damping=rag.global_config.damping, directed=False,
        weights="weight", reset=part / part.sum(), implementation="prpack"))


def decompose(rag, reset, chunks):
    """{chunk: {own, passages, entities, total}} for the given passage IDs."""
    r = np.where(np.isnan(reset) | (reset < 0), 0, reset).astype(np.float64)
    total = r.sum()
    passage_v = np.asarray(rag.passage_node_idxs)
    p_part = np.zeros_like(r); p_part[passage_v] = r[passage_v]
    e_part = r - p_part
    full = unit_ppr(rag, r)
    from_passages = unit_ppr(rag, p_part) * (p_part.sum() / total)
    from_entities = unit_ppr(rag, e_part) * (e_part.sum() / total) if e_part.sum() > 0 else np.zeros_like(r)
    out = {}
    for c in chunks:
        v = rag.node_name_to_vertex_idx[c]
        own_part = np.zeros_like(r); own_part[v] = r[v]
        own = unit_ppr(rag, own_part)[v] * (r[v] / total) if r[v] > 0 else 0.0
        terms = {"own": float(own), "passages": float(from_passages[v] - own), "entities": float(from_entities[v])}
        terms["total"] = float(full[v])
        rel = abs(sum(terms[t] for t in TERMS) - full[v]) / full[v]
        MAX_REL_ERROR[0] = max(MAX_REL_ERROR[0], rel)
        if rel > 1e-4:
            raise AssertionError(f"terms do not sum to the PPR score for {c}: {terms}")
        out[c] = terms
    return out


def collect(config="vanilla_k5"):
    jobs = run_all.correction_jobs()
    records = {}
    for name, job in jobs.items():
        n = job[0]
        flags = json.loads((supersede.working_dir(name) / supersede.FLAGS_NAME).read_text())
        with contextlib.redirect_stdout(sys.stderr):
            index = run_all.CorrectionIndex(name, job, supersede.RUN_ROOT, flags)
        rag = index.rag
        for t in index.targets:
            row, top, _, trace = run_all.retrieve_one(rag, index.state, config, t["question"], flags)
            rec = {"target_id": t["target_id"], "condition": run_all.CONDITIONS[n], "fallback": trace["fallback_dense"]}
            if not trace["fallback_dense"]:
                old, new, _ = ids_for(t, index.samples[t["sample_index"]], index.variants)
                d = decompose(rag, trace["reset"], set(old) | set(new) | {top[4]})
                best_old = max(old, key=lambda c: d[c]["total"])
                rec.update(correction=d[new[0]], best_stale=d[best_old], rank5=d[top[4]],
                           correction_at5=int(new[0] in top), phrase_cut_tie=row["phrase_cut_tie"],
                           stale_in_top5=sum(c in old for c in top))
            records.setdefault(t["target_id"], {})[rec["condition"]] = rec
        rag.close()
    return records


def summarize(records, config="vanilla_k5"):
    both = [r for r in records.values() if not r["1copy"]["fallback"] and not r["3copy"]["fallback"]]
    lost = [r for r in both if r["1copy"]["correction_at5"] and not r["3copy"]["correction_at5"]]
    lines = [f"# Copy penalty, decomposed ({config}, k = 1 correction)", "",
             f"Questions with graph retrieval in both conditions: {len(both)} of {len(records)}. "
             f"Correction in the top 5 at 1 copy but not at 3: {len(lost)}.",
             "Terms in units of 1e-5 PPR probability. Change = 3 copies minus 1 copy, mean over questions, "
             "95 % bootstrap CI (10,000 resamples of questions, seed 0). "
             f"Largest relative error of own + passages + entities vs the PPR score: {MAX_REL_ERROR[0]:.1e}.", ""]

    def table(title, subset, quantity):
        lines.extend([f"## {title} (N = {len(subset)})", "",
                      "| term | 1 copy | 3 copies | change |", "|---|---|---|---|"])
        for term in TERMS + ("total",):
            a = np.array([quantity(r["1copy"], term) for r in subset]) * 1e5
            b = np.array([quantity(r["3copy"], term) for r in subset]) * 1e5
            ci = boot_ci(b - a) if len(subset) else None
            lines.append(f"| {term} | {a.mean():.3f} | {b.mean():.3f} | "
                         + (f"{ci['mean']:+.3f} [{ci['ci_lo']:+.3f}, {ci['ci_hi']:+.3f}] |" if ci else "- |"))
        lines.append("")

    for subset, label in ((both, "all"), (lost, "lost at 3 copies")):
        table(f"Correction's score, {label}", subset, lambda c, t: c["correction"][t])
        table(f"Best stale passage's score, {label}", subset, lambda c, t: c["best_stale"][t])
        table(f"Margin: correction minus rank-5 passage, {label}", subset,
              lambda c, t: c["correction"][t] - c["rank5"][t])
    lines += ["Reading: the copy penalty is carried by the term whose change in the margin table is most negative. "
              "Why the entity term moves is checked per entity in mechanism_<config>.md.", ""]
    return "\n".join(lines)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="vanilla_k5")
    config = parser.parse_args().config
    if os.environ.get("PYTHONHASHSEED") != "0":
        sys.exit("set PYTHONHASHSEED=0 (same tie-break as the paid run)")
    _block_network()
    records = collect(config)
    stem = "decomposition" if config == "vanilla_k5" else f"decomposition_{config}"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{stem}.json").write_text(json.dumps(records, indent=1), encoding="utf-8")
    (OUT / f"{stem}.md").write_text(summarize(records, config), encoding="utf-8")
    print(f"-> {OUT / f'{stem}.md'}")


if __name__ == "__main__":
    main()
