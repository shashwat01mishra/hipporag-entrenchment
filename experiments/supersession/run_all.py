"""One resumable background job: label relations -> supersession flags -> retrieval -> CSV + summary.

Configs (retrieval only; no reader / QA calls)
  vanilla_k5             flags off, top-5 facts          75 correction Qs x {1copy, 3copy}
  vanilla_k10            flags off, top-10 facts         same
  ours_both_k5           fact filter + passage filter    same, and the 500 MuSiQue Qs (dataset=musique)
  ours_facts_k5          fact filter only                same
  ours_both_anyrule_k5   as ours_both_k5 with the 'any' passage rule (only with --passage-rules all any)
  dedup_cos090_k5 ...    --claim-dedup: dense seed / claim-cluster size (experiments/claim_dedup); cosine >= 0.90,
  dedup_cos095_k5        0.95, 0.98, or identical triple sets (dedup_triples_k5). Select with --configs and,
  dedup_cos098_k5        for MuSiQue, --musique-configs. Their filter prompts equal vanilla_k5's (dedup acts
  dedup_triples_k5       after the filter), so they replay the cache.
  dedup_entity_k5        --entity-claim-dedup: passage-entity edge weights x 1/size of the passage's triple cluster.
  dedup_full_k5          --full-claim-dedup (FOLLOW-UP VARIANT): as dedup_entity_k5, plus fact-edge weights and the
                         entity seed divisor count triple clusters instead of passages.
  dedup_invariant_k5     FOLLOW-UP #2: dedup_full_k5 plus dense seeds / cluster size (cluster ~ one passage).
  dedup_invariant_outdedup_k5   same PPR; top 5 over claim clusters (sum of member scores, one slot each).

Gate: every vanilla_k5 row must equal the sealed grid record (top-5 chunk IDs and scores, candidate facts, kept
facts) or the run stops. Resume: a (config, dataset, question, condition) already in the CSV is skipped.

    .venv/bin/python experiments/supersession/run_all.py --dry-run          # offline estimate
    .venv/bin/python experiments/supersession/run_all.py --offline-check    # vanilla vs saved, 10 Qs, network blocked
    .venv/bin/python experiments/supersession/run_all.py --confirm-paid --scope decisive --passage-rules all any
    .venv/bin/python experiments/supersession/run_all.py --cache-check --configs ... --musique-configs ...
"""
import argparse
import contextlib
import csv
import hashlib
import json
import os
import random
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.extension import inject, vectors  # noqa: E402
from experiments.extension.common import (DATA_DIR, DATASET_DIR, PRICE_USD_PER_M, REPO_ROOT,  # noqa: E402
                                          capture_config, inr, text_processing)
from experiments.extension.phase_b import boot_ci  # noqa: E402
from experiments.extension.run_cells import FILTER_IN, FILTER_OUT, _block_network, ids_for, load_samples  # noqa: E402
from experiments.supersession import label_relations, supersede  # noqa: E402
from experiments.claim_dedup.rag import ClaimDedupHippoRAG  # noqa: E402
from src.hipporag.embedding_store import compute_mdhash_id  # noqa: E402

CSV_PATH = REPO_ROOT / "results" / "extension_results.csv"
SUMMARY_PATH = REPO_ROOT / "results" / "summary.md"
SAVED_GRID = REPO_ROOT / "results" / "extension" / "grid_v5_20261109"
SAVED_MUSIQUE = REPO_ROOT / "results" / "musique_n500" / "hipporag_per_query_n500.json"
FIELDS = ["config", "dataset", "question_id", "condition", "k_facts", "supersede_facts", "supersede_passages",
          "passage_rule", "old_fact_candidate", "new_fact_candidate", "n_facts_kept", "correction_at5",
          "old_passages_at5", "recall_at5", "other_gold_recall_at5", "n_superseded_touched", "dense_fallback",
          "top5", "matches_saved", "phrase_cut_tie", "claim_dedup", "correction_in_stale_cluster",
          "stale_cluster_size", "filter_cache_hit", "flags_sha", "commit"]
CONDITIONS = {1: "1copy", 3: "3copy"}
# name -> (linking_top_k, supersede_facts, supersede_passages, passage_rule, claim_dedup method or None)
CONFIGS = {
    "vanilla_k5": (5, False, False, "all", None),
    "vanilla_k10": (10, False, False, "all", None),
    "ours_both_k5": (5, True, True, "all", None),
    "ours_facts_k5": (5, True, False, "all", None),
    "ours_both_anyrule_k5": (5, True, True, "any", None),
    "dedup_cos090_k5": (5, False, False, "all", "cos0.9"),
    "dedup_cos095_k5": (5, False, False, "all", "cos0.95"),
    "dedup_cos098_k5": (5, False, False, "all", "cos0.98"),
    "dedup_triples_k5": (5, False, False, "all", "triples"),
    "dedup_entity_k5": (5, False, False, "all", "entity-triples"),     # passage-entity edges x 1/size
    "dedup_full_k5": (5, False, False, "all", "full-triples"),         # + fact edges and seed divisor by cluster
    "dedup_invariant_k5": (5, False, False, "all", "invariant-triples"),           # full + dense seeds / size
    "dedup_invariant_outdedup_k5": (5, False, False, "all", "invariant-triples+out"),  # same PPR; top 5 over clusters
}


def dedup_method(spec):
    """Cluster method of a dedup spec: 'entity-triples' / 'full-triples' / 'invariant-triples+out' -> 'triples';
    'cos0.95' -> itself."""
    spec = spec[:-len("+out")] if spec.endswith("+out") else spec
    return spec.split("-", 1)[1] if spec.startswith(("entity-", "full-", "invariant-")) else spec


DEDUP_METHODS = sorted({dedup_method(spec[4]) for spec in CONFIGS.values() if spec[4]})
CLUSTER_REPORTS = {}                              # index name -> {method: clusters.describe(...)}, for the summary


def configs_for(passage_rules):
    names = ["vanilla_k5", "vanilla_k10"]
    names += ["ours_both_k5"] if "all" in passage_rules else []
    names += ["ours_facts_k5"]
    names += ["ours_both_anyrule_k5"] if "any" in passage_rules else []
    return names                                  # vanilla_k5 first: it is the reproduction gate


# ---------------------------------------------------------------- inputs ---------------------------
def correction_jobs():
    """{index name: (n, group, [final targets], all injected targets, saved no-fix records)}."""
    final = vectors.load_targets(DATA_DIR / "targets_final.jsonl")
    out = {}
    for name, (n, g) in supersede.CORRECTION_INDEXES.items():
        saved = {}
        for line in (SAVED_GRID / f"cell_n{n}_k1_g{g}.jsonl").read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            if not record["fix"]:
                saved[record["target_id"]] = record
        out[name] = (n, g, [t for t in final if t["group"] == g], supersede.injected_targets(name), saved)
    return out


def git_commit():
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True).stdout.strip()
    # tracked files only: the result files this run writes are untracked and must not mark the code as dirty
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=REPO_ROOT,
                           capture_output=True, text=True).stdout.strip()
    return head + ("+dirty" if dirty else "")


def code_sha():
    files = [Path(__file__), Path(__file__).with_name("rag.py"), Path(__file__).with_name("supersede.py")]
    return hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()[:16]


# ---------------------------------------------------------------- CSV ------------------------------
def read_rows(path):
    """Complete rows only. A row cut off by a crash has missing fields; the file is rewritten without it."""
    path = Path(path)
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        raw = list(csv.DictReader(f))
    rows = [r for r in raw if None not in r.values() and r.get("commit")]
    if len(rows) != len(raw) or not path.read_bytes().endswith(b"\n"):
        write_all(path, rows)
    return rows


def write_all(path, rows):
    tmp = str(path) + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp, path)


def key_of(row):
    return row["config"], row["dataset"], row["question_id"], row["condition"]


def append_row(path, row):
    with open(path, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, FIELDS).writerow(row)


# ---------------------------------------------------------------- one index ------------------------
def load_rag(name, run_root):
    """Load a cloned index. Returns (rag, state); state records LLM errors and cache hits of the filter."""
    rag = ClaimDedupHippoRAG(global_config=capture_config(str(supersede.prefix_of(name, run_root))))
    rag.prepare_retrieval_objects()
    CLUSTER_REPORTS[name] = rag.prepare_dedup(DEDUP_METHODS)        # offline; only used when a dedup config runs
    print(f"[{name}] clusters of size > 1: " + ", ".join(f"{m} {r['clusters_size_gt1']}"
                                                        for m, r in CLUSTER_REPORTS[name].items()), flush=True)
    state = {"error": None, "hit": None}
    infer = rag.rerank_filter.llm_infer_fn

    def guarded(*args, **kwargs):
        # DSPyFilter.rerank swallows every exception and returns no facts, which would look like a legitimate
        # dense fallback. Retry here, and remember a final failure so the row is never written.
        try:
            result = label_relations.with_backoff(lambda: infer(*args, **kwargs))
        except Exception as error:
            state["error"] = error
            raise
        state["hit"] = bool(result[2])
        return result

    rag.rerank_filter.llm_infer_fn = guarded
    return rag, state


def retrieve_one(rag, state, config, question, flags):
    k, facts_on, passages_on, rule, dedup = CONFIGS[config]
    rag.global_config.linking_top_k = k
    rag.supersede_facts, rag.supersede_passages = facts_on, passages_on
    if hasattr(rag, "set_dedup"):
        rag.set_dedup(dedup)
    elif dedup:
        raise TypeError(f"{config} needs a ClaimDedupHippoRAG")
    rag.load_flags(flags, rule)
    state.update(error=None, hit=None)
    ids, scores, trace = rag.trace_query(question)
    if getattr(rag, "output_dedup", None):
        ids, scores = rag.collapse_clusters(ids, scores)          # read-out only: PPR above is unchanged
    if state["error"] is not None or trace["stage_b"]["error"]:
        raise SystemExit(f"STOP: filter call failed ({state['error'] or trace['stage_b']['error']!r}). "
                         "Nothing written for this question; rerun to resume.")
    top = [rag.passage_node_keys[i] for i in ids[:5]]
    row = {"config": config, "k_facts": k, "supersede_facts": int(facts_on), "supersede_passages": int(passages_on),
           "passage_rule": rule if passages_on else "", "n_facts_kept": len(trace["stage_b"]["kept"]),
           "n_superseded_touched": rag.superseded_in_unfiltered_topk(), "dense_fallback": int(trace["fallback_dense"]),
           "top5": " ".join(top), "filter_cache_hit": "" if state["hit"] is None else int(state["hit"]),
           "phrase_cut_tie": "" if trace["fallback_dense"] else int(phrase_cut_tie(rag, trace["stage_b"]["kept"], k)),
           "claim_dedup": dedup or "", "correction_in_stale_cluster": "", "stale_cluster_size": ""}
    return row, top, scores[:5], trace


def phrase_scores(rag, kept_facts):
    """Upstream graph_search_with_fact_entities' phrase weights, recomputed: fact score divided by the number of
    passages the entity occurs in, averaged over the kept facts that mention it."""
    if not hasattr(rag, "_fact_row"):
        rag._fact_row = {key: i for i, key in enumerate(rag.fact_node_keys)}
    total, count = {}, {}
    for fact in kept_facts:
        score = rag.last_unfiltered_scores[rag._fact_row[compute_mdhash_id(str(tuple(fact)), "fact-")]]
        for phrase in (fact[0].lower(), fact[2].lower()):
            key = compute_mdhash_id(phrase, "entity-")
            if key not in rag.node_name_to_vertex_idx:
                continue
            n_chunks = len(rag.ent_node_to_chunk_ids.get(key, ()))
            total[phrase] = total.get(phrase, 0.0) + (score / n_chunks if n_chunks else score)
            count[phrase] = count.get(phrase, 0) + 1
    return {phrase: total[phrase] / count[phrase] for phrase in total}


def phrase_cut_tie(rag, kept_facts, k):
    """True when two phrases tie exactly at upstream's top-k phrase cut. Upstream breaks that tie by Python set
    order, which depends on PYTHONHASHSEED, so a different process can seed a different entity. The launcher pins
    PYTHONHASHSEED=0, so every config in one run breaks ties the same way; the sealed grid did not."""
    values = sorted(phrase_scores(rag, kept_facts).values(), reverse=True)
    return bool(len(values) > k and values[k - 1] == values[k])


def compare_with_saved(record, top, scores, trace):
    """Exact equality with the sealed grid record. Returns a list of differences (empty = identical)."""
    saved_top = record["hipporag"]["top5"]
    diffs = []
    if [t["chunk"] for t in saved_top] != top:
        diffs.append("top-5 chunk IDs")
    if [t["score"] for t in saved_top] != [float(s) for s in scores]:
        gap = max(abs(t["score"] - float(s)) for t, s in zip(saved_top, scores))
        diffs.append(f"top-5 scores (max abs diff {gap:.2e})")
    if [f["fact"] for f in record["stage_a"]] != [f["fact"] for f in trace["stage_a"]]:
        diffs.append("candidate facts")
    if record["stage_b"]["kept"] != trace["stage_b"]["kept"]:
        diffs.append("kept facts")
    return diffs


class CorrectionIndex:
    def __init__(self, name, job, run_root, flags):
        self.n, self.group, self.targets, injected, self.saved = job
        self.flags = flags
        self.rag, self.state = load_rag(name, run_root)
        table = vectors.VectorTable.load(supersede.GRID / "vectors.npz")

        def forbidden(*a, **k):
            raise RuntimeError("correction runs use frozen vectors only")

        self.rag.embedding_model.batch_encode = forbidden
        self.rag.preload_query_vectors(table, [t["question"] for t in self.targets])
        self.variants = inject.cell_variants(injected, self.n, 1)
        self.samples = load_samples()

    def row(self, config, target):
        row, top, scores, trace = retrieve_one(self.rag, self.state, config, target["question"], self.flags)
        old, new, gold_other = ids_for(target, self.samples[target["sample_index"]], self.variants)
        candidates = [f["fact"] for f in trace["stage_a"]]
        fact = lambda o: [text_processing(target["s"]), text_processing(target["r"]), text_processing(o)]
        row.update(dataset="correction", question_id=target["target_id"], condition=CONDITIONS[self.n],
                   old_fact_candidate=int(fact(target["o"]) in candidates),
                   new_fact_candidate=int(fact(target["o_prime"]) in candidates),
                   correction_at5=int(any(c in new for c in top)), old_passages_at5=sum(c in old for c in top),
                   recall_at5="", matches_saved="",
                   other_gold_recall_at5=(len(gold_other & set(top)) / len(gold_other)) if gold_other else "")
        method = CONFIGS[config][4]
        if method:
            # did the correction land in a stale passage's cluster (then its seed is divided too)?
            method = dedup_method(method)
            labels, size = self.rag.dedup_labels[method], self.rag.dedup_size[method]
            row.update(correction_in_stale_cluster=int(any(labels[o] == labels[new[0]] for o in old)),
                       stale_cluster_size=max(size[o] for o in old))
        if config == "vanilla_k5":
            diffs = compare_with_saved(self.saved[target["target_id"]], top, scores, trace)
            row["matches_saved"] = int(not diffs)
            # a mismatch is accepted only when upstream's hash-order tie-break explains it; anything else stops
            return row, (diffs if row["phrase_cut_tie"] != 1 else [])
        return row, []


# ---------------------------------------------------------------- phases ---------------------------
def run_corrections(args, flags, commit, done):
    jobs = correction_jobs()
    names = args.configs or configs_for(args.passage_rules)
    if "vanilla_k5" in names:                                  # the reproduction gate runs first
        names = ["vanilla_k5"] + [c for c in names if c != "vanilla_k5"]
    for index_name, job in jobs.items():
        n, _, targets, _, _ = job
        if args.limit:                                       # subset test: first `limit` targets of group 0 only
            targets = targets[:args.limit] if job[1] == 0 else []
            job = (job[0], job[1], targets, job[3], job[4])
        todo = [(c, t) for c in names for t in targets
                if (c, "correction", t["target_id"], CONDITIONS[n]) not in done]
        print(f"[{index_name}] rows to do: {len(todo)} of {len(names) * len(targets)}", flush=True)
        if not todo:
            continue
        index = CorrectionIndex(index_name, job, args.run_root, flags[index_name])
        for i, (config, target) in enumerate(todo, 1):
            row, diffs = index.row(config, target)
            if diffs:
                raise SystemExit(f"STOP: vanilla does not reproduce the saved record for {target['target_id']} "
                                 f"({index_name}): {', '.join(diffs)}")
            row.update(flags_sha=flags[index_name]["sha256"][:16], commit=commit)
            append_row(args.out, row)
            if i % 25 == 0:
                print(f"[{index_name}] {i}/{len(todo)}", flush=True)
        index.rag.close()


def musique_query_vectors(rag, questions, path):
    """Embed each MuSiQue question once (paid, tiny) and keep it, so a resumed run ranks with the same vectors."""
    table = vectors.VectorTable.load(path) if Path(path).exists() else vectors.VectorTable()
    missing = [q for q in dict.fromkeys(questions) if q not in table]
    for i in range(0, len(missing), 128):
        batch = missing[i:i + 128]
        embedded = label_relations.with_backoff(lambda: rag.embedding_model.batch_encode(batch, norm=True))
        table.add("query", batch, embedded)
        table.save(path)
    return table


def run_musique(args, flags, commit, done):
    saved = json.loads(SAVED_MUSIQUE.read_text(encoding="utf-8"))[:args.limit or None]
    todo = [(c, r) for c in args.musique_configs for r in saved if (c, "musique", str(r["index"]), "na") not in done]
    print(f"[musique] rows to do: {len(todo)} of {len(saved) * len(args.musique_configs)}", flush=True)
    if not todo:
        return
    name = supersede.MUSIQUE_INDEX
    rag, state = load_rag(name, args.run_root)
    questions = [r["question"] for _, r in todo]
    table = musique_query_vectors(rag, questions, Path(args.run_root) / "musique_query_vectors.npz")
    rag.preload_query_vectors(table, questions)
    for i, (config, record) in enumerate(todo, 1):
        row, top, _, _ = retrieve_one(rag, state, config, record["question"], flags[name])
        docs = [rag.chunk_embedding_store.get_row(c)["content"] for c in top]
        gold = set(record["gold_docs"])
        row.update(dataset="musique", question_id=str(record["index"]), condition="na", old_fact_candidate="",
                   new_fact_candidate="", correction_at5="", old_passages_at5="", other_gold_recall_at5="",
                   recall_at5=len(gold & set(docs)) / len(gold), matches_saved=int(docs == record["docs"][:5]),
                   flags_sha=flags[name]["sha256"][:16], commit=commit)
        append_row(args.out, row)
        if i % 50 == 0:
            print(f"[musique] {i}/{len(todo)}", flush=True)
    rag.close()


# ---------------------------------------------------------------- summary --------------------------
def ci_text(values, scale=100.0):
    if not values:
        return "-"
    b = boot_ci(values)
    return f"{b['mean'] * scale:.1f} [{b['ci_lo'] * scale:.1f}, {b['ci_hi'] * scale:.1f}]"


def per_question(rows, config, field):
    """{question_id: mean over its conditions}: the unit that gets resampled is the question, not the row."""
    values = {}
    for r in rows:
        if r["config"] == config and r["dataset"] == "correction":
            values.setdefault(r["question_id"], []).append(float(r[field]))
    return {q: float(np.mean(v)) for q, v in values.items()}


def summarize(rows, flags=None, out=SUMMARY_PATH):
    lines = ["# Retrieval extensions: results", "",
             f"Source: `{Path(out).name.replace('summary', 'results').replace('.md', '.csv')}` (same folder). Retrieval only. 95 % percentile bootstrap CIs, 10,000 resamples "
             "of questions, seed 0. Pooled = each question's mean over its two conditions.",
             f"Commit(s): {', '.join(sorted({r['commit'] for r in rows}))}", "",
             "## Correction questions (correction@5 = a corrected passage is in the top 5; %)", "",
             "| config | condition | N | correction@5 | corrected fact in top-k candidates | stale passages in top 5 (mean) | other-gold recall@5 | superseded facts in unfiltered top-k (total) |",
             "|---|---|---|---|---|---|---|---|"]
    present = [c for c in CONFIGS if any(r["config"] == c and r["dataset"] == "correction" for r in rows)]
    for config in present:
        for condition in ("1copy", "3copy"):
            sel = [r for r in rows if (r["config"], r["dataset"], r["condition"]) == (config, "correction", condition)]
            if not sel:
                continue
            col = lambda f: [float(r[f]) for r in sel if r[f] != ""]
            lines.append(f"| {config} | {condition} | {len(sel)} | {ci_text(col('correction_at5'))} | "
                         f"{int(sum(col('new_fact_candidate')))}/{len(sel)} | {np.mean(col('old_passages_at5')):.2f} | "
                         f"{ci_text(col('other_gold_recall_at5'))} | {int(sum(col('n_superseded_touched')))} |")
        pooled = per_question(rows, config, "correction_at5")
        cand = per_question(rows, config, "new_fact_candidate")
        lines.append(f"| {config} | pooled | {len(pooled)} | {ci_text(list(pooled.values()))} | "
                     f"{ci_text(list(cand.values()))} % | {np.mean(list(per_question(rows, config, 'old_passages_at5').values())):.2f} | - | - |")
    lines += ["", "## Paired difference from vanilla_k5 (points; same questions, pooled over conditions)", "",
              "| config | correction@5 | candidate rate | other-gold recall@5 |", "|---|---|---|---|"]
    for config in present:
        if config == "vanilla_k5":
            continue
        cells = []
        for field in ("correction_at5", "new_fact_candidate", "other_gold_recall_at5"):
            scoped = [r for r in rows if r[field] != ""]
            a, b = per_question(scoped, config, field), per_question(scoped, "vanilla_k5", field)
            cells.append(ci_text([a[q] - b[q] for q in sorted(set(a) & set(b))]))
        lines.append(f"| {config} | " + " | ".join(cells) + " |")
    lines += copy_penalty_section(rows, present)
    musique_all = [r for r in rows if r["dataset"] == "musique"]
    for config in [c for c in CONFIGS if any(r["config"] == c for r in musique_all)]:
        musique = [r for r in musique_all if r["config"] == config]
        saved = {str(r["index"]): r for r in json.loads(SAVED_MUSIQUE.read_text(encoding="utf-8"))}
        before = [len(set(saved[r["question_id"]]["gold_docs"]) & set(saved[r["question_id"]]["docs"][:5]))
                  / len(set(saved[r["question_id"]]["gold_docs"])) for r in musique]
        after = [float(r["recall_at5"]) for r in musique]
        lines += ["", f"## MuSiQue no-harm check: {config} (passage Recall@5, %)", "", "| config | N | Recall@5 |", "|---|---|---|",
                  f"| saved vanilla reproduction | {len(musique)} | {ci_text(before)} |",
                  f"| {config} | {len(musique)} | {ci_text(after)} |",
                  f"| paired difference | {len(musique)} | {ci_text([a - b for a, b in zip(after, before)])} |", "",
                  f"Top 5 identical to the saved run: {sum(r['matches_saved'] == '1' for r in musique)}/{len(musique)}. "
                  f"Questions whose unfiltered top-5 facts held a superseded fact: "
                  f"{sum(int(r['n_superseded_touched']) > 0 for r in musique)}.",
                  ("All base-corpus passages have the same age, so the tie rule supersedes nothing there. This checks that "
                   "the filters are inert on an index with no dated updates; it does not measure how often the rule would "
                   "be wrong on real dated data (see the collateral counts below)." if not CONFIGS[config][4] else
                   musique_dedup_note(config))]
    if CLUSTER_REPORTS:
        lines += ["", "## Claim clusters per index (size > 1)", "", "| index | method | clusters > 1 | passages in them | largest |",
                  "|---|---|---|---|---|"]
        for name, report in CLUSTER_REPORTS.items():
            for method, d in report.items():
                lines.append(f"| {name} | {method} | {d['clusters_size_gt1']} | {d['passages_in_size_gt1']} | {d['largest']} |")
    if flags:
        lines += ["", "## What the supersession pass flagged", ""]
        for name, f in flags.items():
            lines.append(f"- `{name}`: " + ", ".join(f"{k}={v}" for k, v in f["counts"].items()))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"summary -> {out}", flush=True)


def musique_dedup_note(config):
    """The no-harm sentence for a dedup config, from the actual cluster count of its method on MuSiQue."""
    method = dedup_method(CONFIGS[config][4])
    n = CLUSTER_REPORTS.get(supersede.MUSIQUE_INDEX, {}).get(method, {}).get("clusters_size_gt1")
    if n is None:
        return "Cluster count for this method on MuSiQue not loaded in this process."
    if n == 0:
        return (f"Method '{method}' finds 0 clusters of size > 1 on MuSiQue, so this config is identical to vanilla "
                "there by construction: the check is vacuous, not evidence of safety on real near-duplicates.")
    return (f"Method '{method}' finds {n} clusters of size > 1 on MuSiQue, so the config does act there. The saved "
            "vanilla run used different query vectors; compare with vanilla_k5 in this file.")


def dense_reference():
    """Dense correction@5 at k = 1 correction, from the sealed grid records (same 75 questions): {condition: {q: 0/1}}."""
    final = {t["target_id"] for t in vectors.load_targets(DATA_DIR / "targets_final.jsonl")}
    out = {}
    for n, condition in CONDITIONS.items():
        for g in (0, 1):
            for line in (SAVED_GRID / f"cell_n{n}_k1_g{g}.jsonl").read_text(encoding="utf-8").splitlines():
                rec = json.loads(line)
                if not rec["fix"] and rec["target_id"] in final:
                    out.setdefault(condition, {})[rec["target_id"]] = float(rec["dense"]["correction_at5"])
    return out


def copy_penalty_section(rows, present):
    """Headline for claim dedup: correction@5 at 3 copies minus at 1 copy, paired per question. A penalty can shrink
    because 3 copies improves OR because 1 copy gets worse, so both levels are shown next to it."""
    lines = ["", "## Copy penalty: correction@5 at 3 copies minus 1 copy (points; paired by question)", "",
             "| config | 1 copy | 3 copies | penalty | penalty minus vanilla_k5's | penalty minus vanilla_k10's | "
             "correction in a stale cluster (1 copy / 3 copies) |", "|---|---|---|---|---|---|---|"]
    series = {c: {cond: {r["question_id"]: float(r["correction_at5"]) for r in rows
                         if (r["config"], r["dataset"], r["condition"]) == (c, "correction", cond)}
                  for cond in CONDITIONS.values()} for c in present}
    series["dense (sealed grid)"] = dense_reference()
    for config, by in series.items():
        one, three = by.get("1copy", {}), by.get("3copy", {})
        qs = sorted(set(one) & set(three))
        if not qs:
            continue
        joined = ""
        if config in CONFIGS and CONFIGS[config][4]:
            joined = " / ".join(f"{sum(r['correction_in_stale_cluster'] == '1' for r in rows if (r['config'], r['condition']) == (config, cond))}"
                                f"/{len(qs)}" for cond in CONDITIONS.values())
        def versus(ref):
            # paired by question: (3 - 1 copy) of this config minus (3 - 1 copy) of the reference
            r1, r3 = series.get(ref, {}).get("1copy", {}), series.get(ref, {}).get("3copy", {})
            common = [q for q in qs if q in r1 and q in r3]
            if config == ref or not common:
                return "-"
            return ci_text([(three[q] - one[q]) - (r3[q] - r1[q]) for q in common])
        lines.append(f"| {config} | {ci_text([one[q] for q in qs])} | {ci_text([three[q] for q in qs])} | "
                     f"{ci_text([three[q] - one[q] for q in qs])} | {versus('vanilla_k5')} | {versus('vanilla_k10')} | "
                     f"{joined or '-'} |")
    return lines


def cache_check(args):
    """Offline, network blocked: for every (index, question, k) the selected configs need, run fact scoring and the
    filter only, and count filter prompts that are NOT in the cache. That count is the exact number of new filter
    calls the paid run would make. No passage ranking is computed, so no result of a new config is seen."""
    _block_network()
    supersede.prepare_clones(args.run_root)

    class CacheMiss(Exception):
        pass

    def refuse(**kwargs):
        raise CacheMiss()

    ks = sorted({CONFIGS[c][0] for c in (args.configs or configs_for(args.passage_rules))})
    misses, total = 0, 0
    for name, job in correction_jobs().items():
        with contextlib.redirect_stdout(sys.stderr):
            index = CorrectionIndex(name, job, args.run_root, json.loads((supersede.working_dir(name, args.run_root)
                                                                         / supersede.FLAGS_NAME).read_text()))
        index.rag.extraction_llm.openai_client.chat.completions.create = refuse
        for k in ks:
            index.rag.global_config.linking_top_k = k
            for t in job[2]:
                index.state.update(error=None)
                index.rag.rerank_facts(t["question"], index.rag.get_fact_scores(t["question"]))
                total += 1
                misses += isinstance(index.state["error"], CacheMiss)
        index.rag.close()
    print(f"correction prompts: {total} checked (k = {ks}), {misses} not cached")
    if args.musique_configs:
        name = supersede.MUSIQUE_INDEX
        vec_path = Path(args.run_root) / "musique_query_vectors.npz"
        saved = json.loads(SAVED_MUSIQUE.read_text(encoding="utf-8"))
        with contextlib.redirect_stdout(sys.stderr):
            rag, state = load_rag(name, args.run_root)
        table = vectors.VectorTable.load(vec_path) if vec_path.exists() else vectors.VectorTable()
        have = [r["question"] for r in saved if r["question"] in table]
        rag.preload_query_vectors(table, have)
        rag.extraction_llm.openai_client.chat.completions.create = refuse
        m_k = sorted({CONFIGS[c][0] for c in args.musique_configs})
        m_miss = 0
        for k in m_k:
            rag.global_config.linking_top_k = k
            for q in have:
                state.update(error=None)
                rag.rerank_facts(q, rag.get_fact_scores(q))
                m_miss += isinstance(state["error"], CacheMiss)
        print(f"MuSiQue prompts: {len(have) * len(m_k)} checked, {m_miss} not cached; "
              f"query vectors missing (would be embedded): {len(saved) - len(have)}")
        misses += m_miss
    per_call = (FILTER_IN * PRICE_USD_PER_M["gpt-4o-mini_in"] + FILTER_OUT * PRICE_USD_PER_M["gpt-4o-mini_out"]) / 1e6
    print(f"new filter calls the paid run would make: {misses}  (est Rs {misses * inr(per_call):.2f}); reader calls 0")


# ---------------------------------------------------------------- modes ----------------------------
def dry_run(args):
    supersede.prepare_clones(args.run_root)
    for scope in ("all", "decisive"):
        e = label_relations.estimate(label_relations.relations_for(scope, args.run_root), supersede.LABELS_PATH)
        print(f"labelling scope={scope:8s} calls={e['calls']:6d}  est Rs {e['rs']:.2f}")
    per_call = (FILTER_IN * PRICE_USD_PER_M["gpt-4o-mini_in"] + FILTER_OUT * PRICE_USD_PER_M["gpt-4o-mini_out"]) / 1e6
    n = 75
    print(f"\nfilter calls (1 per uncached prompt; Rs {inr(per_call):.4f} each, from the n=500 token averages)")
    print(f"{'config':22s} {'rows':>5s} {'expected new':>12s} {'worst case new':>14s}")
    plan = [("vanilla_k5", 2 * n, 0, 0), ("vanilla_k10", 2 * n, n, 2 * n),
            ("ours (all k=5 configs)", 2 * n * (len(configs_for(args.passage_rules)) - 2), 30, 2 * n),
            ("musique ours_both_k5", 500, 0, 500)]
    for name, rows, expected, worst in plan:
        print(f"{name:22s} {rows:5d} {expected:12d} {worst:14d}")
    expected, worst = sum(p[2] for p in plan), sum(p[3] for p in plan)
    print(f"total rows {sum(p[1] for p in plan)};  filter calls expected ~{expected} (Rs {expected * inr(per_call):.2f}), "
          f"worst case {worst} (Rs {worst * inr(per_call):.2f})")
    print("embeddings: 500 MuSiQue query vectors, under Rs 0.05. Correction queries use the frozen vectors (0 calls).")
    print("reader/QA calls: 0")


def offline_check(args):
    """Network blocked: vanilla_k5 on 10 correction (question, condition) pairs must equal the sealed records.
    The filter responses come from the cloned cache; a cache miss would try the network and stop the run."""
    _block_network()
    supersede.prepare_clones(args.run_root)
    jobs = correction_jobs()
    pairs = [(name, t) for name, job in jobs.items() for t in job[2]]
    sample = random.Random(0).sample(pairs, 10)
    failures = 0
    for name in sorted({name for name, _ in sample}):
        # Load NON-EMPTY flags (every relation treated as functional) with both switches off: flags that are
        # merely present must not change anything.
        flags = supersede.compute_flags(*supersede.read_index(supersede.working_dir(name, args.run_root)),
                                        lambda relation: True)
        print(f"{name}: loaded {len(flags['superseded_facts'])} superseded facts and "
              f"{len(flags['superseded_passages']['any'])} passages (any rule), switches off")
        with contextlib.redirect_stdout(sys.stderr):
            index = CorrectionIndex(name, jobs[name], args.run_root, flags)
        for _, target in [p for p in sample if p[0] == name]:
            row, diffs = index.row("vanilla_k5", target)
            failures += bool(diffs)
            print(f"{name}  {target['target_id']:28s} {'IDENTICAL' if row['matches_saved'] else 'TIE-EXCUSED' if not diffs else 'DIFF: ' + ', '.join(diffs)}"
                  f"  filter_cache_hit={row['filter_cache_hit']} correction@5={row['correction_at5']}")
        index.rag.close()
    print(f"{10 - failures}/10 identical to the saved records (exact top-5 IDs and scores, candidate and kept facts)")
    if failures:
        sys.exit(1)


def run(args):
    commit, meta_path = git_commit(), Path(args.run_root) / (Path(args.out).stem + "_meta.json")
    print(f"commit {commit}  code {code_sha()}  out {args.out}  passage rules {args.passage_rules}", flush=True)
    supersede.prepare_clones(args.run_root)
    print("--- 1. relation labels", flush=True)
    label_relations.label_all(label_relations.relations_for(args.scope, args.run_root),
                              label_relations.paid_infer(args.run_root), supersede.LABELS_PATH, args.scope,
                              workers=args.workers)
    print("--- 2. supersession flags", flush=True)
    flags = supersede.run_pass(args.run_root, labels=supersede.load_labels()[0])
    meta = {"code": code_sha(), "flags": {name: f["sha256"] for name, f in flags.items()}}
    rows = read_rows(args.out)
    if rows:
        if not meta_path.exists() or json.loads(meta_path.read_text()) != meta:
            raise SystemExit(f"STOP: {args.out} was written with different code or flags. Move it aside to start over.")
    else:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        write_all(args.out, [])
        meta_path.write_text(json.dumps(meta, indent=1))
    done = {key_of(r) for r in rows}
    print(f"--- 3. correction questions ({len(done)} rows already done)", flush=True)
    run_corrections(args, flags, commit, done)
    print("--- 4. MuSiQue no-harm", flush=True)
    run_musique(args, flags, commit, done)
    print("--- 5. summary", flush=True)
    summarize(read_rows(args.out), flags, args.summary)
    print("DONE", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--offline-check", action="store_true")
    mode.add_argument("--confirm-paid", action="store_true")
    mode.add_argument("--cache-check", action="store_true", help="offline: count filter prompts missing from the cache")
    parser.add_argument("--offline", action="store_true",
                        help="block the network for the whole run: everything must come from the caches (Rs 0 guaranteed)")
    parser.add_argument("--configs", nargs="+", choices=list(CONFIGS), help="correction configs (default: supersession set)")
    parser.add_argument("--musique-configs", nargs="*", choices=list(CONFIGS), default=["ours_both_k5"])
    parser.add_argument("--scope", choices=["all", "decisive"], default="all", help="which relations to label")
    parser.add_argument("--passage-rules", nargs="+", choices=supersede.PASSAGE_RULES, default=["all"])
    parser.add_argument("--workers", type=int, default=8, help="parallel labelling calls")
    parser.add_argument("--limit", type=int, help="subset test: first N targets per condition and N MuSiQue questions")
    parser.add_argument("--run_root", default=str(supersede.RUN_ROOT))
    parser.add_argument("--out", help="CSV path")
    parser.add_argument("--summary", help="summary path")
    args = parser.parse_args()
    # a subset test never writes into the real results files
    suffix = Path(args.run_root) if args.limit else None
    args.out = args.out or str(suffix / "subset_results.csv" if suffix else CSV_PATH)
    args.summary = args.summary or str(suffix / "subset_summary.md" if suffix else SUMMARY_PATH)
    if args.offline:
        _block_network()
    if args.dry_run:
        dry_run(args)
    elif args.offline_check:
        offline_check(args)
    elif args.cache_check:
        cache_check(args)
    else:
        run(args)


if __name__ == "__main__":
    main()
