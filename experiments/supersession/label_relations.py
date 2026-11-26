"""Label relation strings as functional (one value per subject at a time) with one LLM call each. PAID.

Uses the project's own client (CacheOpenAI) and config (capture_config: gpt-4o-mini, temperature 0, same gateway).
Results go to results/supersession/functional_relations.json, saved as it goes, so a rerun only asks for what is
missing. The prompt sees the relation string only: no subject, object, question or target.

Scopes
  all       every distinct relation string in the correction-set indexes' fact stores
  decisive  only relations that have a (subject, relation) group with >1 object AND different recency. The pass
            reads the label of no other relation, so both scopes produce identical flags.

    .venv/bin/python experiments/supersession/label_relations.py --dry-run
    .venv/bin/python experiments/supersession/label_relations.py --scope decisive --confirm-paid
"""
import argparse
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import openai

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.extension.common import PRICE_USD_PER_M, capture_config, inr  # noqa: E402
from experiments.supersession import supersede  # noqa: E402

PROMPT = ('Relation: "{relation}"\n'
          "Can a single subject have only one value of this relation at a time? Answer yes or no.")
RETRYABLE = (openai.RateLimitError, openai.APIConnectionError, openai.APITimeoutError, openai.InternalServerError)


def with_backoff(call, attempts=7, base=2.0, cap=90.0, sleep=time.sleep, retryable=RETRYABLE):
    """Run call(); on a rate-limit or transient error wait base*2^i seconds (capped, plus jitter) and retry.
    This sits on top of the OpenAI SDK's own short retries. Any other error is raised at once."""
    for i in range(attempts):
        try:
            return call()
        except retryable as error:
            if i == attempts - 1:
                raise
            wait = min(cap, base * 2 ** i) * (1 + random.random() * 0.25)
            print(f"  retry {i + 1}/{attempts - 1} in {wait:.0f}s: {type(error).__name__}", flush=True)
            sleep(wait)


def messages_for(relation):
    return [{"role": "user", "content": PROMPT.format(relation=relation)}]


def parse_answer(response):
    """True for yes, False for no, None for anything else (treated as not functional, so nothing is superseded)."""
    word = response.strip().lower().lstrip("*\"' ")
    if word.startswith("yes"):
        return True
    if word.startswith("no"):
        return False
    return None


def relations_for(scope, run_root=supersede.RUN_ROOT):
    out = set()
    for name in supersede.CORRECTION_INDEXES:
        facts, passage_facts, chunk_seq = supersede.read_index(supersede.working_dir(name, run_root))
        if scope == "all":
            out |= {f[1] for f in facts.values()}
        else:
            out |= supersede.decisive_relations(facts, supersede.fact_recency(passage_facts, chunk_seq))
    return sorted(out)


def load_existing(path):
    if Path(path).exists():
        return json.loads(Path(path).read_text(encoding="utf-8"))["labels"]
    return {}


def save(path, labels, scope):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    payload = {"model": "gpt-4o-mini", "temperature": 0, "prompt": PROMPT, "last_scope": scope,
               "labels": dict(sorted(labels.items()))}
    tmp = str(path) + ".tmp"
    Path(tmp).write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def label_all(relations, llm_infer, path, scope, workers=8, save_every=200):
    """Label the relations not yet in the file. A failed call stops the run; finished labels stay saved."""
    labels = load_existing(path)
    todo = [r for r in relations if r not in labels]
    print(f"relations in scope={len(relations)}  already labelled={len(relations) - len(todo)}  to call={len(todo)}", flush=True)
    lock = threading.Lock()
    done = 0

    def one(relation):
        response = with_backoff(lambda: llm_infer(messages_for(relation)))[0]
        answer = parse_answer(response)
        return relation, {"functional": answer is True, "response": response, "parsed": answer is not None}

    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        for future in as_completed([pool.submit(one, r) for r in todo]):
            relation, row = future.result()
            with lock:
                labels[relation] = row
                done += 1
                if done % save_every == 0:
                    save(path, labels, scope)
                    print(f"  labelled {done}/{len(todo)}", flush=True)
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
        save(path, labels, scope)
    yes = sum(labels[r]["functional"] for r in relations)
    bad = sum(not labels[r]["parsed"] for r in relations)
    print(f"functional=yes {yes}  no {len(relations) - yes}  (unparsable, counted as no: {bad})  -> {path}", flush=True)
    return labels


def estimate(relations, path):
    import tiktoken
    enc = tiktoken.get_encoding("o200k_base")
    labels = load_existing(path)
    todo = [r for r in relations if r not in labels]
    tokens_in = sum(len(enc.encode(PROMPT.format(relation=r))) + 7 for r in todo)
    tokens_out = 2 * len(todo)
    usd = (tokens_in * PRICE_USD_PER_M["gpt-4o-mini_in"] + tokens_out * PRICE_USD_PER_M["gpt-4o-mini_out"]) / 1e6
    return {"calls": len(todo), "tokens_in": tokens_in, "tokens_out": tokens_out, "rs": inr(usd)}


def paid_infer(run_root=supersede.RUN_ROOT):
    from src.hipporag.llm.openai_gpt import CacheOpenAI
    config = capture_config(str(Path(run_root) / "labels"))
    return CacheOpenAI(cache_dir=str(Path(run_root) / "cache_labels"), global_config=config,
                       max_retries=config.max_retry_attempts).infer


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scope", choices=["all", "decisive"], default="all")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--out", default=str(supersede.LABELS_PATH))
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--confirm-paid", action="store_true")
    args = parser.parse_args()
    supersede.prepare_clones()
    if args.dry_run:
        for scope in ("all", "decisive"):
            e = estimate(relations_for(scope), args.out)
            print(f"scope={scope:8s} calls={e['calls']}  tokens in={e['tokens_in']} out~{e['tokens_out']}  est Rs {e['rs']:.2f}")
        return
    label_all(relations_for(args.scope), paid_infer(), args.out, args.scope, workers=args.workers)


if __name__ == "__main__":
    main()
