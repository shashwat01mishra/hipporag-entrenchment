"""Update-on-write (supersession): a post-processing pass over an existing HippoRAG index.

No re-indexing, no OpenIE, no LLM calls here. It reads three files of an index and writes one new file next to them:
  reads   fact_embeddings/vdb_fact.parquet   the fact store (one row per distinct (subject, relation, object))
          openie_state.json                  which passage asserted which triples
          chunk_metadata.json                insert_seq per passage (base corpus has none and counts as 0)
  writes  supersession_flags.json            superseded fact IDs and passage IDs (the index itself is not modified)

Rule: group facts by (subject, relation) for relations labelled functional. If a group has more than one distinct
object, facts whose newest source passage is older than the newest in the group are superseded. If every fact in
the group is equally new (for example two base-corpus facts) there is no evidence of order, so nothing is superseded.

Two passage rules are computed; retrieval chooses one:
  all   a passage is superseded only if ALL of its facts are superseded
  any   a passage is superseded if AT LEAST ONE of its facts is superseded

The indexes used are APFS clones under runs/supersession/ (nothing under outputs/ is written).

    .venv/bin/python experiments/supersession/supersede.py --prepare       # clone the indexes (offline)
    .venv/bin/python experiments/supersession/supersede.py --upper_bound   # offline: pretend every relation is functional
    .venv/bin/python experiments/supersession/supersede.py                 # real pass; needs functional_relations.json
"""
import argparse
import ast
import collections
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.extension.cell_index import clone_base  # noqa: E402
from experiments.extension.common import REPO_ROOT, WORKING_DIR_NAME, text_processing  # noqa: E402

GRID = REPO_ROOT / "outputs" / "extension" / "grid_v5_20261109"       # read only
MUSIQUE_BASE = REPO_ROOT / "outputs" / "hipporag_n500_musique"        # read only
RUN_ROOT = REPO_ROOT / "runs" / "supersession"
LABELS_PATH = REPO_ROOT / "results" / "supersession" / "functional_relations.json"
FLAGS_NAME = "supersession_flags.json"
LLM_CACHE_FILE = "gpt-4o-mini_cache.sqlite"

# Correction-set indexes: (n = stale support, group). k is always 1 (one correction).
CORRECTION_INDEXES = {f"cell_n{n}_k1_g{g}": (n, g) for n in (1, 3) for g in (0, 1)}
MUSIQUE_INDEX = "musique_n500"
PASSAGE_RULES = ("all", "any")


def prefix_of(name, run_root=RUN_ROOT):
    """capture_config() appends _musique to this prefix, giving the save_dir."""
    return Path(run_root) / name


def working_dir(name, run_root=RUN_ROOT):
    return Path(f"{prefix_of(name, run_root)}_musique") / WORKING_DIR_NAME


# ---------------------------------------------------------------- clones --------------------------
def prepare_clones(run_root=RUN_ROOT):
    """APFS-clone the source indexes once. Each cache directory gets a private copy of the old LLM cache,
    so repeated filter prompts replay for free and new responses never touch outputs/."""
    sources = {name: (GRID / f"{name}_musique", Path(run_root) / "cache_corr", GRID / "llm_cache_shared")
               for name in CORRECTION_INDEXES}
    sources[MUSIQUE_INDEX] = (MUSIQUE_BASE, Path(run_root) / "cache_musique", MUSIQUE_BASE / "llm_cache")
    for name, (src, cache_dir, cache_src) in sources.items():
        cache_dir.mkdir(parents=True, exist_ok=True)
        if not (cache_dir / LLM_CACHE_FILE).exists():
            shutil.copy2(cache_src / LLM_CACHE_FILE, cache_dir / LLM_CACHE_FILE)
        dst = Path(f"{prefix_of(name, run_root)}_musique")
        if dst.exists():
            print(f"clone exists: {dst}")
            continue
        clone_base(src, dst, shared_cache_dir=cache_dir)
        print(f"cloned {os.path.relpath(src, REPO_ROOT)} -> {os.path.relpath(dst, REPO_ROOT)}")


# ---------------------------------------------------------------- reading an index -----------------
def read_index(wd):
    """(facts {hash_id: (s, r, o)}, passage_facts {chunk_id: set(fact string)}, chunk_seq {chunk_id: int}).

    Triples are normalized with the same text_processing() HippoRAG uses to build its fact store and
    proc_triples_to_docs, so the strings match exactly.
    """
    import pandas as pd
    wd = Path(wd)
    table = pd.read_parquet(wd / "fact_embeddings" / "vdb_fact.parquet", columns=["hash_id", "content"])
    facts = {h: tuple(ast.literal_eval(c)) for h, c in zip(table["hash_id"], table["content"])}
    docs = json.loads((wd / "openie_state.json").read_text(encoding="utf-8"))["docs"]
    passage_facts = {d["idx"]: {str(tuple(text_processing(list(t)))) for t in d["extracted_triples"] if len(t) == 3}
                     for d in docs}
    meta_path = wd / "chunk_metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    chunk_seq = {c: int(meta.get(c, {}).get("insert_seq", 0)) for c in passage_facts}
    return facts, passage_facts, chunk_seq


# ---------------------------------------------------------------- the rule -------------------------
def fact_recency(passage_facts, chunk_seq):
    """{fact string: newest insert_seq among the passages asserting it}."""
    recency = {}
    for chunk, strings in passage_facts.items():
        for s in strings:
            recency[s] = max(recency.get(s, 0), chunk_seq.get(chunk, 0))
    return recency


def conflict_groups(facts, recency):
    """{(subject, relation): [(fact_id, fact, recency)]} for groups with more than one distinct object."""
    groups = collections.defaultdict(list)
    for fact_id, fact in facts.items():
        if str(fact) not in recency:
            raise ValueError(f"fact {fact} has no source passage; fact store and OpenIE state disagree")
        groups[(fact[0], fact[1])].append((fact_id, fact, recency[str(fact)]))
    return {key: rows for key, rows in groups.items() if len({f[2] for _, f, _ in rows}) > 1}


def decisive_relations(facts, recency):
    """Relations whose label can change a flag: they have a conflict group whose facts differ in recency."""
    return {rel for (_, rel), rows in conflict_groups(facts, recency).items() if len({r for _, _, r in rows}) > 1}


def compute_flags(facts, passage_facts, chunk_seq, is_functional):
    """The supersession pass. is_functional(relation) -> bool."""
    recency = fact_recency(passage_facts, chunk_seq)
    superseded = {}                                   # fact_id -> fact
    n_conflict = n_resolved = n_tied = 0
    for (_, rel), rows in conflict_groups(facts, recency).items():
        if not is_functional(rel):
            continue
        n_conflict += 1
        newest = max(r for _, _, r in rows)
        older = {fact_id: fact for fact_id, fact, r in rows if r < newest}
        if older:
            n_resolved += 1
            superseded.update(older)
        else:
            n_tied += 1                               # no order evidence: keep everything
    stale = {str(f) for f in superseded.values()}
    passages_all = sorted(c for c, strings in passage_facts.items() if strings and strings <= stale)
    passages_any = sorted(c for c, strings in passage_facts.items() if strings & stale)
    return {
        "superseded_facts": {fact_id: list(fact) for fact_id, fact in sorted(superseded.items())},
        "superseded_passages": {"all": passages_all, "any": passages_any},
        "counts": {"functional_conflict_groups": n_conflict, "groups_resolved_by_recency": n_resolved,
                   "groups_tied_left_alone": n_tied, "facts_superseded": len(superseded),
                   "passages_superseded_all_rule": len(passages_all),
                   "passages_superseded_any_rule": len(passages_any)},
    }


def audit(flags, targets):
    """How much of what got flagged is the injected stale fact, and how much is collateral. Needs the targets,
    so it is a report only: compute_flags never sees them."""
    old_facts = {str(tuple(text_processing([t["s"], t["r"], t["o"]]))) for t in targets}
    flagged = {str(tuple(f)) for f in flags["superseded_facts"].values()}
    return {"targets_in_index": len(targets), "target_stale_facts_flagged": len(flagged & old_facts),
            "collateral_facts_flagged": len(flagged - old_facts)}


# ---------------------------------------------------------------- CLI ------------------------------
def load_labels(path=LABELS_PATH):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return {rel: bool(row["functional"]) for rel, row in payload["labels"].items()}, payload


def injected_targets(name):
    """All targets injected into a correction index (all of targets_v5 in that collision group)."""
    from experiments.extension.vectors import load_targets
    _, group = CORRECTION_INDEXES[name]
    return [t for t in load_targets(REPO_ROOT / "experiments/extension/data/targets_v5.jsonl") if t["group"] == group]


def run_pass(run_root=RUN_ROOT, labels=None, upper_bound=False):
    """Compute (and unless upper_bound, save) flags for every cloned index. Returns {index: flags}."""
    out = {}
    for name in list(CORRECTION_INDEXES) + [MUSIQUE_INDEX]:
        wd = working_dir(name, run_root)
        facts, passage_facts, chunk_seq = read_index(wd)
        if upper_bound:
            check = lambda rel: True
        else:
            missing = decisive_relations(facts, fact_recency(passage_facts, chunk_seq)) - set(labels)
            if missing:
                raise SystemExit(f"{name}: {len(missing)} relation(s) that matter are unlabelled, e.g. {sorted(missing)[:3]}")
            # An unlabelled relation can only be one that cannot change a flag (checked above); treat it as not functional.
            check = lambda rel: labels.get(rel, False)
        flags = compute_flags(facts, passage_facts, chunk_seq, check)
        counts = dict(flags["counts"])
        if name in CORRECTION_INDEXES:
            counts.update(audit(flags, injected_targets(name)))
        flags["counts"] = counts
        print(f"{name:16s} " + "  ".join(f"{k}={v}" for k, v in counts.items()))
        if not upper_bound:
            blob = json.dumps(flags, ensure_ascii=False, indent=1, sort_keys=True)
            tmp = wd / (FLAGS_NAME + ".tmp")
            tmp.write_text(blob, encoding="utf-8")
            os.replace(tmp, wd / FLAGS_NAME)
            flags["sha256"] = hashlib.sha256(blob.encode()).hexdigest()
        out[name] = flags
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--prepare", action="store_true", help="only clone the indexes")
    parser.add_argument("--upper_bound", action="store_true", help="every relation functional; writes nothing")
    parser.add_argument("--labels", default=str(LABELS_PATH))
    args = parser.parse_args()
    prepare_clones()
    if args.prepare:
        return
    labels = None if args.upper_bound else load_labels(args.labels)[0]
    run_pass(labels=labels, upper_bound=args.upper_bound)


if __name__ == "__main__":
    main()
