"""Offline tests: toy corpus, mock LLM / embedder / OpenIE, network blocked.

    .venv/bin/python -m pytest experiments/supersession/tests -q
"""
import json
import socket
import sys
from pathlib import Path

import httpx
import numpy as np
import openai
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from experiments.extension.common import text_processing as tp  # noqa: E402
from experiments.extension.tests.test_extension import WD, FakeLLM, config  # noqa: E402
from experiments.supersession import label_relations, run_all, supersede  # noqa: E402
from experiments.supersession.rag import SupersedingHippoRAG  # noqa: E402
from src.hipporag.HippoRAG import HippoRAG  # noqa: E402
from src.hipporag.embedding_store import compute_mdhash_id  # noqa: E402
from src.hipporag.utils.misc_utils import Chunk, NerRawOutput, TripleRawOutput  # noqa: E402


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*a, **k):
        raise RuntimeError("network blocked in tests")
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


# ---------------------------------------------------------------- toy corpus -----------------------
QUESTION = "What is the capital of Zedland?"
STALE = ["Zedland", "has capital", "Oldtown"]
NEW = ["Zedland", "has capital", "Newtown"]
ALSO_TRUE = ["Zedland", "exports", "copper"]
# Four unrelated facts that outscore both capital facts, so the unfiltered top 5 is these four plus the stale one.
DISTRACTORS = [["Zedland", "borders", f"Country {i}"] for i in range(4)]
COSINE = {str(tuple(tp(f))): c for f, c in
          [*zip(DISTRACTORS, (0.90, 0.89, 0.88, 0.87)), (STALE, 0.86), (NEW, 0.85), (ALSO_TRUE, 0.10)]}


class ScriptedEmbedding:
    """The query is e0. A fact string with a scripted cosine c gets [c, ..., sqrt(1-c^2), ...], so fact ranking
    is exactly what COSINE says. Every other text gets a fixed cosine of 0.2."""
    dim = 64

    def __init__(self):
        self.slots = {}

    def batch_encode(self, texts, **kwargs):
        texts = [texts] if isinstance(texts, str) else texts
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            if text == QUESTION:
                out[row, 0] = 1.0
                continue
            c = COSINE.get(text, 0.2)
            slot = self.slots.setdefault(text, 1 + len(self.slots) % (self.dim - 1))
            out[row, 0], out[row, slot] = c, np.sqrt(1 - c * c)
        return out


class ToyOpenIE:
    def __init__(self, triples_of):
        self.triples_of = triples_of

    def batch_openie(self, rows):
        ner, tri = {}, {}
        for cid, row in rows.items():
            triples = self.triples_of[row["content"]]
            ner[cid] = NerRawOutput(cid, "", sorted({x for t in triples for x in (t[0], t[2])}), {})
            tri[cid] = TripleRawOutput(cid, "", triples, {})
        return ner, tri


def build_toy(tmp_path, stale_triples, llm=None, copies=3):
    """Base: the stale passage (insert_seq 0) and the distractors. Then copies-1 extra stale copies (same body,
    different title line, as in the experiment) and ONE correction, inserted last."""
    body = "The capital of Zedland is {}."
    base = {f"Zedland (0)\n{body.format('Oldtown')}": stale_triples}
    base.update({f"Border {i}\nZedland borders Country {i}.": [f] for i, f in enumerate(DISTRACTORS)})
    later = [(f"Zedland ({j})\n{body.format('Oldtown')}", stale_triples) for j in range(1, copies)]
    later.append((f"Zedland (new)\n{body.format('Newtown')}", [NEW] + stale_triples[1:]))
    save = tmp_path / "toy"
    rag = SupersedingHippoRAG(global_config=config(save), extraction_llm=llm or FakeLLM(), qa_llm=None,
                              embedding_model=ScriptedEmbedding(), index_identity="fake-components-v1")
    rag.openie = ToyOpenIE({**base, **dict(later)})
    rag.index(list(base))
    rag.index([Chunk(content=c, metadata={"insert_seq": seq}) for seq, (c, _) in enumerate(later, start=1)])
    stale_ids = [compute_mdhash_id(c, "chunk-") for c in [list(base)[0]] + [c for c, _ in later[:-1]]]
    new_id = compute_mdhash_id(later[-1][0], "chunk-")
    flags = supersede.compute_flags(*supersede.read_index(save / WD), lambda rel: rel == "has capital")
    return rag, flags, stale_ids, new_id


def fid(fact):
    return compute_mdhash_id(str(tuple(tp(fact))), "fact-")


def run(rag, flags, facts=False, passages=False, rule="all"):
    rag.supersede_facts, rag.supersede_passages = facts, passages
    rag.load_flags(flags, rule)
    ids, scores, trace = rag.trace_query(QUESTION)
    return ids, scores, trace, [f["fact"] for f in trace["stage_a"]]


# ---------------------------------------------------------------- the toy test ----------------------
def test_toy_three_stale_copies_one_correction(tmp_path):
    rag, flags, stale_ids, new_id = build_toy(tmp_path, [STALE])
    assert len(stale_ids) == len(set(stale_ids)) == 3
    # 1. the stale fact is flagged, the correction is not; all three stale passages are flagged
    assert set(flags["superseded_facts"]) == {fid(STALE)}
    assert set(flags["superseded_passages"]["all"]) == set(stale_ids) == set(flags["superseded_passages"]["any"])
    # 2. flags off: stale fact holds a slot and the correction (rank 6) is not a candidate
    _, _, _, before = run(rag, flags)
    assert tp(STALE) in before and tp(NEW) not in before
    # 3. fact filter: the correction moves into the top 5; budget unchanged; the other four are unchanged
    _, _, _, after = run(rag, flags, facts=True)
    assert len(after) == len(before) == 5
    assert tp(NEW) in after and tp(STALE) not in after
    assert [f for f in before if f != tp(STALE)] == after[:4]
    assert rag.superseded_in_unfiltered_topk() == 1
    # 4. passage filter: stale passages get exactly zero seed, the correction keeps its dense seed
    vertex = rag.node_name_to_vertex_idx
    _, _, off, _ = run(rag, flags, facts=True)
    assert all(off["reset"][vertex[c]] > 0 for c in stale_ids)
    ids, scores, on, _ = run(rag, flags, facts=True, passages=True)
    assert [on["reset"][vertex[c]] for c in stale_ids] == [0.0, 0.0, 0.0]
    assert on["reset"][vertex[new_id]] == off["reset"][vertex[new_id]] > 0
    untouched = np.ones(len(on["reset"]), bool)
    untouched[[vertex[c] for c in stale_ids]] = False
    assert np.array_equal(on["reset"][untouched], off["reset"][untouched])
    # 5. zero seed is not zero score: mass still reaches stale passages through graph edges
    by_chunk = {rag.passage_node_keys[i]: s for i, s in zip(ids, scores)}
    assert all(by_chunk[c] > 0 for c in stale_ids)


def test_all_rule_misses_a_stale_passage_with_one_valid_fact(tmp_path):
    rag, flags, stale_ids, new_id = build_toy(tmp_path, [STALE, ALSO_TRUE])
    assert set(flags["superseded_facts"]) == {fid(STALE)}        # the shared true fact survives
    assert flags["superseded_passages"]["all"] == []
    assert set(flags["superseded_passages"]["any"]) == set(stale_ids)
    _, _, trace, _ = run(rag, flags, passages=True, rule="all")
    assert all(trace["reset"][rag.node_name_to_vertex_idx[c]] > 0 for c in stale_ids)


def test_flags_off_equals_upstream_retrieve_even_with_flags_loaded(tmp_path):
    rag, flags, _, _ = build_toy(tmp_path, [STALE])
    ids, scores, _, _ = run(rag, flags)
    upstream = HippoRAG.retrieve(rag, [QUESTION], num_to_retrieve=len(ids))[0]
    assert [rag.chunk_embedding_store.get_row(rag.passage_node_keys[i])["content"] for i in ids] == upstream.docs
    assert np.array_equal(scores, upstream.doc_scores)
    fresh = SupersedingHippoRAG.__new__(SupersedingHippoRAG)
    assert (fresh.supersede_facts, fresh.supersede_passages) == (False, False)


def test_flags_must_belong_to_the_index(tmp_path):
    rag, flags, _, _ = build_toy(tmp_path, [STALE])
    flags["superseded_facts"]["fact-not-here"] = ["a", "b", "c"]
    with pytest.raises(ValueError):
        rag.load_flags(flags, "all")


# ---------------------------------------------------------------- the rule --------------------------
def flags_for(passages, seqs, functional=lambda r: True):
    facts = {str(f): f for fs in passages.values() for f in fs}
    return supersede.compute_flags(facts, {c: {str(f) for f in fs} for c, fs in passages.items()}, seqs, functional)


def test_tie_supersedes_nothing():
    out = flags_for({"a": [("x", "r", "1")], "b": [("x", "r", "2")]}, {"a": 0, "b": 0})
    assert out["superseded_facts"] == {} and out["counts"]["groups_tied_left_alone"] == 1


def test_non_functional_relation_is_untouched():
    out = flags_for({"a": [("x", "likes", "1")], "b": [("x", "likes", "2")]}, {"a": 0, "b": 1}, lambda r: False)
    assert out["superseded_facts"] == {} and out["counts"]["functional_conflict_groups"] == 0


def test_newest_wins_and_reassertion_refreshes_recency():
    # value 1 is asserted again (seq 3) after value 2 (seq 2): value 2 is now the stale one
    out = flags_for({"a": [("x", "r", "1")], "b": [("x", "r", "2")], "c": [("x", "r", "1")]}, {"a": 0, "b": 2, "c": 3})
    assert list(out["superseded_facts"].values()) == [["x", "r", "2"]]


def test_labels_outside_the_decisive_set_cannot_change_flags():
    passages = {"a": [("x", "r", "1"), ("y", "tied", "1")], "b": [("x", "r", "2"), ("y", "tied", "2")]}
    facts = {str(f): f for fs in passages.values() for f in fs}
    passage_facts = {c: {str(f) for f in fs} for c, fs in passages.items()}
    seqs = {"a": 0, "b": 0}
    passage_facts["c"], seqs["c"] = {str(("x", "r", "3"))}, 1
    facts[str(("x", "r", "3"))] = ("x", "r", "3")
    decisive = supersede.decisive_relations(facts, supersede.fact_recency(passage_facts, seqs))
    assert decisive == {"r"}
    everything = supersede.compute_flags(facts, passage_facts, seqs, lambda r: True)
    only = supersede.compute_flags(facts, passage_facts, seqs, lambda r: r in decisive)
    assert everything["superseded_facts"] == only["superseded_facts"]
    assert everything["superseded_passages"] == only["superseded_passages"]


# ---------------------------------------------------------------- labelling and robustness ----------
def rate_limit_error():
    request = httpx.Request("POST", "https://example.invalid")
    return openai.RateLimitError("slow down", response=httpx.Response(429, request=request), body=None)


def test_backoff_retries_rate_limits_with_growing_waits():
    waits, calls = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 4:
            raise rate_limit_error()
        return "ok"
    assert label_relations.with_backoff(flaky, sleep=waits.append) == "ok"
    assert len(calls) == 4 and len(waits) == 3 and waits[0] < waits[1] < waits[2]


def test_backoff_gives_up_and_does_not_retry_other_errors():
    waits = []
    with pytest.raises(openai.RateLimitError):
        label_relations.with_backoff(lambda: (_ for _ in ()).throw(rate_limit_error()), attempts=3, sleep=waits.append)
    assert len(waits) == 2
    with pytest.raises(KeyError):
        label_relations.with_backoff(lambda: {}["x"], sleep=waits.append)
    assert len(waits) == 2


@pytest.mark.parametrize("text,expected", [("yes", True), ("Yes.", True), ("**No**", False), ("no, many", False),
                                           ("It depends", None), ("", None)])
def test_parse_answer(text, expected):
    assert label_relations.parse_answer(text) is expected


def test_labelling_is_cached_and_resumes(tmp_path):
    path, asked = tmp_path / "functional_relations.json", []

    def llm(messages):
        asked.append(messages[0]["content"])
        return ("yes" if "born" in messages[0]["content"] else "no"), {}, False
    label_relations.label_all(["was born on", "likes"], llm, path, "all", workers=2)
    labels = label_relations.label_all(["was born on", "likes", "wrote"], llm, path, "all", workers=2)
    assert len(asked) == 3
    assert [labels[r]["functional"] for r in ("was born on", "likes", "wrote")] == [True, False, False]


def test_failed_filter_call_stops_instead_of_falling_back_to_dense(tmp_path):
    """DSPyFilter swallows exceptions and returns no facts. The runner must not record that as a result."""
    rag, flags, _, _ = build_toy(tmp_path, [STALE])
    state = {"error": None, "hit": None}

    def broken(*args, **kwargs):
        state["error"] = RuntimeError("quota")
        raise state["error"]
    rag.rerank_filter.llm_infer_fn = broken
    # retrieve_one resets state before the query, then must see the new error
    with pytest.raises(SystemExit, match="filter call failed"):
        run_all.retrieve_one(rag, state, "vanilla_k5", QUESTION, flags)


def test_csv_drops_a_cut_off_row(tmp_path):
    path = tmp_path / "r.csv"
    run_all.write_all(path, [])
    run_all.append_row(path, {**{f: "1" for f in run_all.FIELDS}, "config": "vanilla_k5"})
    with open(path, "a") as f:
        f.write("vanilla_k5,correction,half")
    rows = run_all.read_rows(path)
    assert len(rows) == 1 and path.read_bytes().endswith(b"\n")
    run_all.append_row(path, {f: "2" for f in run_all.FIELDS})
    assert len(run_all.read_rows(path)) == 2


def test_phrase_cut_tie_detects_exact_tie_at_the_cut():
    """Upstream's phrase weight = fact score / passages containing the entity. Two entities of one fact that each
    occur in one passage get identical weights; if they straddle the top-k cut, the tie-break is set order."""
    from types import SimpleNamespace
    facts = [["a", "r", "b"], ["c", "r", "d"]]
    keys = [compute_mdhash_id(str(tuple(f)), "fact-") for f in facts]
    ents = {compute_mdhash_id(p, "entity-"): {f"chunk-{p}"} for p in "abcd"}
    rag = SimpleNamespace(fact_node_keys=keys, last_unfiltered_scores=np.array([0.9, 0.5]),
                          node_name_to_vertex_idx={k: i for i, k in enumerate(ents)}, ent_node_to_chunk_ids=ents)
    assert run_all.phrase_cut_tie(rag, facts, 3) is True       # a = b = 0.9, c = d = 0.5: cut between c and d
    assert run_all.phrase_cut_tie(rag, facts, 2) is False      # cut between b (0.9) and c (0.5)
    assert run_all.phrase_cut_tie(rag, facts, 5) is False      # fewer phrases than k: nothing is cut
