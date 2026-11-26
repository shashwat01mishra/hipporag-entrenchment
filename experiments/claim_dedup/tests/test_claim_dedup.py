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
    correction is usually >= 0.95 cosine to the stale copies (see EXTENSION_NOTES.md), which this toy does not model."""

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
