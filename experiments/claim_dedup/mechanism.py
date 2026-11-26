"""Mechanism check (offline, no API calls): why does the correction's entity term halve with stale copies?

A passage vertex is connected only to entity vertices (passage edges, weight 1). So at the PPR fixed point, the part of
the correction's score that comes from entity seeds is EXACTLY
    entity_term(c) = d * sum over neighbour entities e of  pi_E(e) * share(e, c),    share(e, c) = w(e, c) / strength(e)
where pi_E is the PPR vector of the entity-seed part of the reset (weighted by its mass, as in decompose.py) and
strength(e) is the summed weight of all of e's edges (passages, fact edges with weight = number of source passages,
synonym edges). The script checks this identity against decompose.py's entity term, then reports per entity:
passage degree, strength, the correction's share, pi_E(e), the entity's seed, and its contribution, at 1 vs 3 copies.

Shared entity = an entity of the correction that the stale passage also contains (the swapped object o' is not shared).

    PYTHONHASHSEED=0 .venv/bin/python experiments/claim_dedup/mechanism.py [--config vanilla_k5]
"""
import argparse
import contextlib
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.claim_dedup.decompose import OUT, decompose, effective_graph, unit_ppr  # noqa: E402
from experiments.extension.phase_b import boot_ci  # noqa: E402
from experiments.extension.run_cells import _block_network, ids_for  # noqa: E402
from experiments.supersession import run_all, supersede  # noqa: E402


def entity_accounting(rag, reset, chunk, shared_names):
    """Per neighbour entity of `chunk`: contribution to its entity term, and the pieces of that contribution."""
    graph = effective_graph(rag)
    r = np.where(np.isnan(reset) | (reset < 0), 0, reset).astype(np.float64)
    e_part = r.copy(); e_part[np.asarray(rag.passage_node_idxs)] = 0.0
    pi_e = unit_ppr(rag, e_part) * (e_part.sum() / r.sum())
    d = rag.global_config.damping
    v = rag.node_name_to_vertex_idx[chunk]
    weights = np.asarray(graph.es["weight"], dtype=np.float64)
    passage_set = set(rag.passage_node_idxs)
    rows, total = {}, 0.0
    for edge in graph.es[graph.incident(v)]:
        e = edge.target if edge.source == v else edge.source
        incident = graph.incident(e)
        strength = float(weights[incident].sum())
        to_passage = [i for i in incident if (graph.es[i].source if graph.es[i].target == e else graph.es[i].target) in passage_set]
        passage_strength = float(weights[to_passage].sum())
        share = float(weights[edge.index]) / strength
        contribution = d * pi_e[e] * share
        total += contribution
        name = rag.graph.vs[e]["name"]
        if name in shared_names:
            rows[shared_names[name]] = {
                "passage_degree": int(sum(1 for u in graph.neighbors(e) if u in passage_set)),
                "strength": strength, "passage_strength": passage_strength,
                "passage_share": float(weights[edge.index]) / passage_strength, "share": share, "pi_E": float(pi_e[e]), "seed": float(r[e]),
                "contribution": float(contribution)}
    return rows, float(total)


def collect(config):
    out = {}
    for name, job in run_all.correction_jobs().items():
        flags = json.loads((supersede.working_dir(name) / supersede.FLAGS_NAME).read_text())
        with contextlib.redirect_stdout(sys.stderr):
            index = run_all.CorrectionIndex(name, job, supersede.RUN_ROOT, flags)
        rag = index.rag
        openie = {d["idx"]: d for d in rag.load_existing_openie([])[0]}
        from experiments.extension.common import text_processing
        from src.hipporag.embedding_store import compute_mdhash_id

        def entities(chunk):
            return {compute_mdhash_id(text_processing(x), "entity-"): text_processing(x)
                    for t in openie[chunk]["extracted_triples"] if len(t) == 3 for x in (t[0], t[2])}
        for t in index.targets:
            row, top, _, trace = run_all.retrieve_one(rag, index.state, config, t["question"], flags)
            if trace["fallback_dense"]:
                continue
            old, new, _ = ids_for(t, index.samples[t["sample_index"]], index.variants)
            shared = {k: v for k, v in entities(new[0]).items() if k in entities(old[0])}
            per_entity, total = entity_accounting(rag, trace["reset"], new[0], shared)
            check = decompose(rag, trace["reset"], [new[0]])[new[0]]["entities"]
            if not np.isclose(total, check, rtol=1e-3, atol=1e-12):
                raise AssertionError(f"{t['target_id']}: per-entity sum {total} != entity term {check}")
            out.setdefault(t["target_id"], {})[run_all.CONDITIONS[job[0]]] = {
                "entity_term": total, "per_entity": per_entity, "correction_at5": int(new[0] in top),
                "shared_total": sum(x["contribution"] for x in per_entity.values())}
        rag.close()
    return out


def report(records, config):
    both = {q: r for q, r in records.items() if "1copy" in r and "3copy" in r}
    lost = sorted(q for q, r in both.items() if r["1copy"]["correction_at5"] and not r["3copy"]["correction_at5"])
    lines = [f"# Entity-dilution mechanism ({config})", "",
             "Exact identity used: entity_term(correction) = d · Σ_e π_E(e) · share(e), share = w(e, correction) / "
             "strength(e). Checked against the decomposition for every record (rtol 1e-3). Units: ×1e-5 for π_E, "
             "seeds are raw reset values.", "",
             f"Examples: the first 3 (by target ID) of the {len(lost)} questions whose correction leaves the top 5 at 3 "
             "copies. Shared entities only (in both the correction and the stale passage).", ""]
    for q in lost[:3]:
        a, b = both[q]["1copy"], both[q]["3copy"]
        lines += [f"## {q}", "", "| entity | passage degree 1→3 | passage-edge strength 1→3 | entity-entity strength 1→3 | "
                  "correction's share 1→3 | seed 1→3 | π_E(e) ×1e-5 1→3 | contribution ×1e-5 1→3 |", "|---|---|---|---|---|---|---|---|"]
        for ent in sorted(a["per_entity"]):
            x, y = a["per_entity"][ent], b["per_entity"].get(ent)
            if y is None:
                continue
            lines.append(f"| {ent} | {x['passage_degree']} → {y['passage_degree']} | {x['passage_strength']:.1f} → "
                         f"{y['passage_strength']:.1f} | {x['strength'] - x['passage_strength']:.1f} → {y['strength'] - y['passage_strength']:.1f} | "
                         f"{x['share']:.3f} → {y['share']:.3f} | {x['seed']:.3f} → {y['seed']:.3f} | "
                         f"{x['pi_E'] * 1e5:.2f} → {y['pi_E'] * 1e5:.2f} | {x['contribution'] * 1e5:.3f} → {y['contribution'] * 1e5:.3f} |")
        lines += [f"Entity term: {a['entity_term'] * 1e5:.3f} → {b['entity_term'] * 1e5:.3f} "
                  f"(shared entities {a['shared_total'] * 1e5:.3f} → {b['shared_total'] * 1e5:.3f}).", ""]
    # aggregate: split each shared entity's contribution change into share and pi_E factors (log ratios)
    share_ratio, pi_ratio, contrib_ratio = [], [], []
    for r in both.values():
        for ent, x in r["1copy"]["per_entity"].items():
            y = r["3copy"]["per_entity"].get(ent)
            if y and x["contribution"] > 0 and y["contribution"] > 0:
                share_ratio.append(y["share"] / x["share"]); pi_ratio.append(y["pi_E"] / x["pi_E"])
                contrib_ratio.append(y["contribution"] / x["contribution"])
    term_change = [r["3copy"]["entity_term"] - r["1copy"]["entity_term"] for r in both.values()]
    shared_change = [r["3copy"]["shared_total"] - r["1copy"]["shared_total"] for r in both.values()]
    ci = lambda v, s=1e5: (lambda b: f"{b['mean'] * s:+.3f} [{b['ci_lo'] * s:+.3f}, {b['ci_hi'] * s:+.3f}]")(boot_ci(v))
    gm = lambda v: float(np.exp(np.mean(np.log(v))))
    lines += [f"## All questions (N = {len(both)}; {len(share_ratio)} shared-entity pairs)", "",
              f"- Correction's entity term, change 1 → 3 copies (×1e-5): {ci(term_change)}; "
              f"through shared entities: {ci(shared_change)}.",
              f"- Per shared entity, 3-copy / 1-copy ratio (geometric mean; median): share {gm(share_ratio):.3f} "
              f"({np.median(share_ratio):.3f}); π_E {gm(pi_ratio):.3f} ({np.median(pi_ratio):.3f}); "
              f"contribution {gm(contrib_ratio):.3f} ({np.median(contrib_ratio):.3f}). Unweighted: most shared entities "
              "carry almost no mass.", ""]
    lines += weighted_split(both)
    return "\n".join(lines)


def weighted_split(both):
    """contribution = d · π_E · share, so log(C3 / C1) = log(share3 / share1) + log(π_E3 / π_E1) exactly per entity.
    Weighting each entity by its 1-copy contribution shows which factor the LOST MASS goes through. Seeded entities
    also get their seed ratio (upstream divides an entity's seed by the number of passages containing it)."""
    out = ["## Where the lost mass goes (contribution-weighted, shared entities)", "",
           "| entities | pairs | Σ contribution ×1e-5, 1 → 3 copies | share factor | π_E factor | seed factor | "
           "share of passage edges factor | passage-edge strength factor | entity-entity strength factor |",
           "|---|---|---|---|---|---|---|---|---|"]
    for label, seeded in (("seeded at 1 copy", True), ("not seeded", False)):
        w, ls, lp, lseed, ldeg, lps, lfs, c1, c3 = [], [], [], [], [], [], [], 0.0, 0.0
        for r in both.values():
            for ent, x in r["1copy"]["per_entity"].items():
                y = r["3copy"]["per_entity"].get(ent)
                if not y or (x["seed"] > 0) != seeded or x["contribution"] <= 0 or y["contribution"] <= 0:
                    continue
                w.append(x["contribution"]); c1 += x["contribution"]; c3 += y["contribution"]
                ls.append(np.log(y["share"] / x["share"])); lp.append(np.log(y["pi_E"] / x["pi_E"]))
                ldeg.append(np.log(y["passage_share"] / x["passage_share"]))
                lps.append(np.log(y["passage_strength"] / x["passage_strength"]))
                lfs.append(np.log((y["strength"] - y["passage_strength"]) / (x["strength"] - x["passage_strength"]))
                           if x["strength"] > x["passage_strength"] and y["strength"] > y["passage_strength"] else 0.0)
                if seeded and y["seed"] > 0:
                    lseed.append(np.log(y["seed"] / x["seed"]))
        f = lambda v, ww=w: f"{np.exp(np.average(v, weights=ww[:len(v)])):.3f}" if v else "-"
        out.append(f"| {label} | {len(w)} | {c1 * 1e5:.2f} → {c3 * 1e5:.2f} | {f(ls)} | {f(lp)} | "
                   f"{f(lseed) if seeded else '-'} | {f(ldeg)} | {f(lps)} | {f(lfs)} |")
    out += ["", "Factors are contribution-weighted geometric means of the 3-copy / 1-copy ratio; share × π_E = "
            "contribution factor exactly. Strength(e) = passage-edge strength + entity-entity strength (fact and "
            "synonym edges; a fact edge's weight is the number of passages asserting the triple).", ""]
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="vanilla_k5")
    args = parser.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        sys.exit("set PYTHONHASHSEED=0")
    _block_network()
    records = collect(args.config)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"mechanism_{args.config}.json").write_text(json.dumps(records, indent=1), encoding="utf-8")
    (OUT / f"mechanism_{args.config}.md").write_text(report(records, args.config), encoding="utf-8")
    print(f"-> {OUT / f'mechanism_{args.config}.md'}")


if __name__ == "__main__":
    main()
