"""--claim-dedup: divide each passage's dense seed by the size of its claim cluster before PPR. Default OFF.

Inherits SupersedingHippoRAG so one runner can switch either extension; with every flag off it calls straight
through to upstream. Retrieval budget is unchanged (top-5 passages, linking_top_k facts).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.claim_dedup import clusters  # noqa: E402
from experiments.supersession.rag import SupersedingHippoRAG  # noqa: E402


class ClaimDedupHippoRAG(SupersedingHippoRAG):
    claim_dedup = None              # None = off; else a key into self._dedup_scale, e.g. "cos0.95" or "triples"
    _dedup_scale = None

    def prepare_dedup(self, methods):
        """methods: e.g. ["cos0.9", "cos0.95", "triples"]. Computes, per method, the vertex-indexed factor 1/size
        for passage vertices (1 elsewhere). Returns {method: clusters.describe(...)} for reporting."""
        if not self.ready_to_retrieve:
            self.prepare_retrieval_objects()
        self._dedup_scale, self.dedup_labels, self.dedup_size, report = {}, {}, {}, {}
        for method in methods:
            if method == "triples":
                labels = clusters.triple_labels(self.passage_node_keys, self.load_existing_openie([])[0])
            elif method.startswith("cos"):
                labels = clusters.cosine_labels(self.passage_embeddings, float(method[3:]))
            else:
                raise ValueError(method)
            scale = np.ones(self.graph.vcount())
            scale[np.asarray(self.passage_node_idxs)] = 1.0 / clusters.sizes(labels)
            self._dedup_scale[method] = scale
            self.dedup_labels[method] = dict(zip(self.passage_node_keys, labels.tolist()))
            self.dedup_size[method] = dict(zip(self.passage_node_keys, clusters.sizes(labels).tolist()))
            report[method] = clusters.describe(labels)
        return report

    def run_ppr(self, reset_prob, damping=0.5):
        """A passage vertex's only seed is its dense score x passage_node_weight, so scaling passage entries of the
        finished seed vector divides exactly that term. Entity seeds are untouched. Applied before the supersession
        passage filter (a zero stays zero)."""
        if self.claim_dedup is not None:
            reset_prob = np.asarray(reset_prob, dtype=np.float64) * self._dedup_scale[self.claim_dedup]
        return super().run_ppr(reset_prob, damping)
