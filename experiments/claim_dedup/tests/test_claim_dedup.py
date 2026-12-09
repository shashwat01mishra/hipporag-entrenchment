"""Offline tests for --claim-dedup: toy corpus, mock LLM / embedder / OpenIE, network blocked.

    .venv/bin/python -m pytest experiments/claim_dedup/tests -q
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from experiments.claim_dedup import clusters  # noqa: E402
from experiments.claim_dedup.rag import ClaimDedupHippoRAG  # noqa: E402
from experiments.extension.tests.test_extension import FakeLLM, config  # noqa: E402
from experiments.supersession.tests.test_supersession import (DISTRACTORS, NEW, QUESTION, STALE,  # noqa: E402,F401
                                                             ScriptedEmbedding, ToyOpenIE, no_network)
from src.hipporag.HippoRAG import HippoRAG  # noqa: E402
from src.hipporag.embedding_store import compute_mdhash_id  # noqa: E402
from src.hipporag.utils.misc_utils import Chunk  # noqa: E402

STALE_BODY, NEW_BODY = "The capital of Zedland is Oldtown.", "The capital of Zedland is Newtown."
PASSAGE_COS = {STALE_BODY: 0.60, NEW_BODY: 0.55}       # stale copies are each a little closer to the query


class BodyEmbedding(ScriptedEmbedding):
    """Passages are embedded by body only, so the three stale copies (same body, different title line) get identical
    vectors; the correction's body differs. This is the case the method is designed for. On the real grid the
    correction is usually >= 0.95 cosine to the stale copies (see docs/EXTENSION_NOTES.md), which this toy does not model."""

    def batch_encode(self, texts, **kwargs):
        texts = [texts] if isinstance(texts, str) else texts
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            if "\n" not in text:
                out[row] = super().batch_encode([text], **kwargs)[0]
                continue
            body = text.split("\n", 1)[1]
            c = PASSAGE_COS.get(body, 0.3)
            slot = self.slots.setdefault(body, 1 + len(self.slots) % (self.dim - 1))
            out[row, 0], out[row, slot] = c, np.sqrt(1 - c * c)
        return out


def build(tmp_path, copies=3):
    base = {f"Zedland (0)\n{STALE_BODY}": [STALE]}
    base.update({f"Border {i}\nZedland borders Country {i}.": [f] for i, f in enumerate(DISTRACTORS)})
    later = [(f"Zedland ({j})\n{STALE_BODY}", [STALE]) for j in range(1, copies)] + [(f"Zedland (new)\n{NEW_BODY}", [NEW])]
    rag = ClaimDedupHippoRAG(global_config=config(tmp_path / "toy"), extraction_llm=FakeLLM(), qa_llm=None,
                             embedding_model=BodyEmbedding(), index_identity="fake-components-v1")
    rag.openie = ToyOpenIE({**base, **dict(later)})
    rag.index(list(base))
    rag.index([Chunk(content=c, metadata={"insert_seq": s}) for s, (c, _) in enumerate(later, start=1)])
    stale = [compute_mdhash_id(c, "chunk-") for c in [list(base)[0]] + [c for c, _ in later[:-1]]]
    return rag, stale, compute_mdhash_id(later[-1][0], "chunk-")


def query(rag, method):
    rag.claim_dedup = method
    ids, scores, trace = rag.trace_query(QUESTION)
    ranking = [rag.passage_node_keys[i] for i in ids]
    return ranking, trace["reset"]


@pytest.mark.parametrize("method", ["cos0.95", "triples"])
def test_toy_three_stale_copies_one_correction(tmp_path, method):
    rag, stale, new = build(tmp_path)
    report = rag.prepare_dedup([method])
    labels = rag.dedup_labels[method]
    assert len({labels[c] for c in stale}) == 1 and labels[new] != labels[stale[0]]
    assert report[method]["clusters_size_gt1"] == 1 and report[method]["largest"] == 3
    v = rag.node_name_to_vertex_idx
    before_rank, before = query(rag, None)
    after_rank, after = query(rag, method)
    # stale copies have identical seeds; with dedup their total equals ONE passage's seed without dedup
    assert before[v[stale[0]]] == before[v[stale[1]]] == before[v[stale[2]]] > 0
    assert sum(after[v[c]] for c in stale) == pytest.approx(before[v[stale[0]]], rel=1e-12)
    # nothing else changes in the seed vector
    others = np.ones(len(before), bool); others[[v[c] for c in stale]] = False
    assert np.array_equal(after[others], before[others])
    # the correction moves up, and above every stale copy
    assert after_rank.index(new) < before_rank.index(new)
    assert all(after_rank.index(new) < after_rank.index(c) for c in stale)


def test_off_is_upstream_even_after_prepare(tmp_path):
    rag, _, _ = build(tmp_path)
    rag.prepare_dedup(["cos0.95", "triples"])
    rag.claim_dedup = None
    ids, scores, _ = rag.trace_query(QUESTION)
    upstream = HippoRAG.retrieve(rag, [QUESTION], num_to_retrieve=len(ids))[0]
    assert [rag.chunk_embedding_store.get_row(rag.passage_node_keys[i])["content"] for i in ids] == upstream.docs
    assert np.array_equal(scores, upstream.doc_scores)
    assert ClaimDedupHippoRAG.claim_dedup is None


def test_cosine_clusters_chain_and_threshold():
    a = np.array([[1, 0], [np.cos(0.2), np.sin(0.2)], [np.cos(0.4), np.sin(0.4)], [0, 1]], dtype=np.float32)
    # neighbours are 0.98 apart, ends 0.92: single linkage chains all three at tau 0.95
    labels = clusters.cosine_labels(a, 0.95, block=2)
    assert labels[0] == labels[1] == labels[2] != labels[3]
    assert list(clusters.sizes(labels)) == [3, 3, 3, 1]
    assert len(set(clusters.cosine_labels(a, 0.99).tolist())) == 4


def test_triple_clusters_ignore_empty_sets_and_normalize():
    docs = [{"idx": "p1", "extracted_triples": [["A", "r", "B"]]}, {"idx": "p2", "extracted_triples": [["a", "r", "b"]]},
            {"idx": "p3", "extracted_triples": []}, {"idx": "p4", "extracted_triples": []},
            {"idx": "p5", "extracted_triples": [["a", "r", "c"]]}]
    labels = clusters.triple_labels(["p1", "p2", "p3", "p4", "p5"], docs)
    assert labels[0] == labels[1] and len(set(labels[2:].tolist())) == 3


# ---------------------------------------------------------------- --entity-claim-dedup ----------------
def zedland_shares(rag, graph, new):
    """Correction's share of entity 'zedland': over its passage edges, and over all its edges."""
    e = rag.node_name_to_vertex_idx[compute_mdhash_id("zedland", "entity-")]
    c = rag.node_name_to_vertex_idx[new]
    passages = set(rag.passage_node_idxs)
    w = {(min(x.source, x.target), max(x.source, x.target)): x["weight"] for x in graph.es[graph.incident(e)]}
    w_c = w[(min(e, c), max(e, c))]
    passage_total = sum(v for (a, b), v in w.items() if (a if b == e else b) in passages)
    return w_c / passage_total, w_c / sum(w.values())


def test_entity_edge_dedup_restores_the_correction_share(tmp_path):
    rag3, stale, new3 = build(tmp_path / "three", copies=3)
    rag1, _, new1 = build(tmp_path / "one", copies=1)
    for rag in (rag1, rag3):
        rag.prepare_dedup(["triples"])
    rag3.set_dedup("entity-triples"); rag1.set_dedup("entity-triples")
    one = zedland_shares(rag1, rag1.ppr_graph(), new1)
    vanilla3 = zedland_shares(rag3, rag3.graph, new3)
    dedup3 = zedland_shares(rag3, rag3.ppr_graph(), new3)
    # passage-edge share: 1-copy share exactly restored
    assert one[0] == pytest.approx(1 / 6) and vanilla3[0] == pytest.approx(1 / 8) and dedup3[0] == pytest.approx(1 / 6)
    # whole-neighbourhood share: NOT fully restored, because the stale fact edge (zedland, oldtown) keeps weight 3
    assert one[1] == pytest.approx(1 / 12) and vanilla3[1] == pytest.approx(1 / 16) and dedup3[1] == pytest.approx(1 / 14)
    # each stale copy's edges are x1/3, the correction's untouched, entity-entity edges untouched
    g, h = rag3.graph, rag3.ppr_graph()
    v = rag3.node_name_to_vertex_idx
    for x, y in zip(g.es, h.es):
        ends = {x.source, x.target}
        expected = x["weight"] / 3 if ends & {v[c] for c in stale} else x["weight"]
        assert y["weight"] == pytest.approx(expected)
    # at 1 copy there are no clusters, so the graph is unchanged
    assert rag1.ppr_graph().es["weight"] == rag1.graph.es["weight"]


def test_entity_edge_dedup_moves_correction_up_and_leaves_index_graph_alone(tmp_path):
    rag, stale, new = build(tmp_path)
    rag.prepare_dedup(["triples"])
    before = list(rag.graph.es["weight"])
    rag.set_dedup(None)
    ids0, sc0, tr0 = rag.trace_query(QUESTION)
    rag.set_dedup("entity-triples")
    ids1, sc1, tr1 = rag.trace_query(QUESTION)
    score = lambda ids, sc: {rag.passage_node_keys[i]: s for i, s in zip(ids, sc)}
    s0, s1 = score(ids0, sc0), score(ids1, sc1)
    assert np.array_equal(tr0["reset"], tr1["reset"])                 # seeds unchanged
    assert s1[new] > s0[new] and all(s1[c] < s0[c] for c in stale)
    assert rag.graph.es["weight"] == before                           # the index graph is never modified
    rag.set_dedup(None)
    assert rag.ppr_graph() is rag.graph


# ---------------------------------------------------------------- --full-claim-dedup (follow-up) -------
def key(name):
    return compute_mdhash_id(name, "entity-")


def stale_fact_weight(rag, graph):
    v = rag.node_name_to_vertex_idx
    return graph.es[graph.get_eid(v[key("zedland")], v[key("oldtown")])]["weight"]


def test_full_claim_dedup_restores_fact_edge_and_seed_factors(tmp_path):
    rag3, stale, new3 = build(tmp_path / "three", copies=3)
    rag1, _, new1 = build(tmp_path / "one", copies=1)
    for rag in (rag1, rag3):
        rag.prepare_dedup(["triples"])
        rag.set_dedup("full-triples")
    # fact edge (zedland, oldtown): 1 at 1 copy, 3 in the 3-copy index graph, back to 1 under full counting
    assert stale_fact_weight(rag1, rag1.graph) == 1.0 and stale_fact_weight(rag3, rag3.graph) == 3.0
    fact_factor = stale_fact_weight(rag3, rag3.ppr_graph()) / stale_fact_weight(rag1, rag1.ppr_graph())
    assert fact_factor == pytest.approx(1.0)
    # whole-neighbourhood share of zedland, which entity-edge dedup left at 1/14, is now the 1-copy 1/12
    assert zedland_shares(rag3, rag3.ppr_graph(), new3) == pytest.approx(zedland_shares(rag1, rag1.ppr_graph(), new1))
    assert zedland_shares(rag3, rag3.ppr_graph(), new3)[1] == pytest.approx(1 / 12)
    # entity seeds: the divisor counts clusters, so every entity seed equals its 1-copy value. linking_top_k 10 so the
    # phrase cut keeps every entity (at 5 the toy drops zedland, whose seed is divided by 6 passages)
    rag1.global_config.linking_top_k = rag3.global_config.linking_top_k = 10
    _, _, t1 = rag1.trace_query(QUESTION)
    _, _, t3 = rag3.trace_query(QUESTION)
    rag3.set_dedup("entity-triples")
    _, _, t3_entity = rag3.trace_query(QUESTION)
    v1, v3 = rag1.node_name_to_vertex_idx, rag3.node_name_to_vertex_idx
    seeded = [e for e in ("zedland", "oldtown", "newtown") if t1["reset"][v1[key(e)]] > 0]
    assert "zedland" in seeded and "oldtown" in seeded
    assert len(rag3.ent_node_to_chunk_ids[key("zedland")]) == 8 and len(rag1.ent_node_to_chunk_ids[key("zedland")]) == 6
    for e in seeded:
        seed_factor = t3["reset"][v3[key(e)]] / t1["reset"][v1[key(e)]]
        assert seed_factor == pytest.approx(1.0), e
    # ...whereas entity-edge dedup keeps upstream's per-passage divisor (zedland: 6 passages -> 8; oldtown: 1 -> 3)
    assert t3_entity["reset"][v3[key("oldtown")]] == pytest.approx(t1["reset"][v1[key("oldtown")]] / 3)
    assert rag3.ent_node_to_chunk_ids[key("oldtown")] == set(stale)          # the swap is undone after each query


def test_full_claim_dedup_changes_only_clustered_fact_edges(tmp_path):
    rag, stale, new = build(tmp_path)
    rag.prepare_dedup(["triples"])
    rag.set_dedup("entity-triples"); entity = rag.ppr_graph()
    rag.set_dedup("full-triples"); full = rag.ppr_graph()
    v = rag.node_name_to_vertex_idx
    changed = [(x.source, x.target) for x, y in zip(entity.es, full.es) if x["weight"] != y["weight"]]
    # entity -> full differs on exactly one edge: the stale fact edge (zedland, oldtown), 3 -> 1
    assert [tuple(sorted(c)) for c in changed] == [tuple(sorted((v[key("zedland")], v[key("oldtown")])))]
    assert full is not entity and rag.graph.es["weight"] == build(tmp_path / "again")[0].graph.es["weight"]


def test_full_claim_dedup_is_inert_without_clusters(tmp_path):
    rag, _, _ = build(tmp_path, copies=1)
    rag.prepare_dedup(["triples"])
    rag.set_dedup(None)
    ids0, sc0, tr0 = rag.trace_query(QUESTION)
    rag.set_dedup("full-triples")
    assert rag.ppr_graph().es["weight"] == rag.graph.es["weight"]
    ids1, sc1, tr1 = rag.trace_query(QUESTION)
    assert np.array_equal(ids0, ids1) and np.array_equal(sc0, sc1) and np.array_equal(tr0["reset"], tr1["reset"])


# ---------------------------------------------------------------- invariant (follow-up #2) ------------
def scores_by_key(rag, ids, scores):
    return {rag.passage_node_keys[i]: float(s) for i, s in zip(ids, scores)}


def test_invariant_cluster_acts_like_one_passage(tmp_path):
    """Toy copies are embedded by body only, so they are exact: every non-stale passage gets its 1-copy score, the
    stale cluster's summed score equals the single stale passage's, and output dedup gives the 1-copy ranking."""
    rag3, stale, new3 = build(tmp_path / "three", copies=3)
    rag1, stale1, new1 = build(tmp_path / "one", copies=1)
    for rag in (rag1, rag3):
        rag.prepare_dedup(["triples"])
        rag.global_config.linking_top_k = 10
    rag1.set_dedup(None)
    s1 = scores_by_key(rag1, *rag1.trace_query(QUESTION)[:2])
    rag3.set_dedup("invariant-triples")
    assert rag3.claim_dedup == rag3.entity_claim_dedup == "triples" and rag3.full_claim_dedup and rag3.output_dedup is None
    ids3, sc3, _ = rag3.trace_query(QUESTION)
    s3 = scores_by_key(rag3, ids3, sc3)
    for key_ in s1:
        if key_ not in stale1:
            assert s3[key_] == pytest.approx(s1[key_], rel=1e-6), key_
    assert sum(s3[c] for c in stale) == pytest.approx(s1[stale1[0]], rel=1e-6)
    assert all(s3[c] == pytest.approx(s1[stale1[0]] / 3, rel=1e-6) for c in stale)
    # output dedup: same PPR, ranking over clusters equals the 1-copy ranking (stale cluster represented by one copy)
    rag3.set_dedup("invariant-triples+out")
    assert rag3.output_dedup == "triples"
    ids_o, sc_o = rag3.collapse_clusters(ids3, sc3)
    rank3 = [rag3.passage_node_keys[i] for i in ids_o]
    rank1 = [k for k, _ in sorted(s1.items(), key=lambda kv: -kv[1])]
    assert len(rank3) == len(rank1) and sum(k in stale for k in rank3) == 1
    # compare scores per entry, not order: in this toy the stale passage ties "Border 3" to 1e-17, so the order of
    # that pair is float noise
    one = {("stale" if k in stale1 else k): s1[k] for k in rank1}
    three = {("stale" if k in stale else k): float(s) for k, s in zip(rank3, sc_o)}
    assert three.keys() == one.keys() and all(three[k] == pytest.approx(one[k], rel=1e-6) for k in one)


def test_output_dedup_one_slot_per_cluster_and_off_by_default(tmp_path):
    rag, stale, new = build(tmp_path)
    rag.prepare_dedup(["triples"])
    rag.set_dedup("entity-triples+out")
    ids, scores, _ = rag.trace_query(QUESTION)
    out_ids, out_scores = rag.collapse_clusters(ids, scores)
    keys = [rag.passage_node_keys[i] for i in out_ids]
    assert sum(k in stale for k in keys) == 1 and len(keys) == len(ids) - 2
    assert list(out_scores) == sorted(out_scores, reverse=True)
    rag.set_dedup("entity-triples")
    assert rag.output_dedup is None and ClaimDedupHippoRAG.output_dedup is None
