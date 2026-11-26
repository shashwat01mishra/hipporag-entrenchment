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
