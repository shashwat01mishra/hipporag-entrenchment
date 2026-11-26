"""Two claim-dedup modes, both default OFF.
--claim-dedup         divide each passage's dense seed by the size of its claim cluster before PPR (seed-only).
--entity-claim-dedup  multiply each passage's passage-entity edge weights by 1/size of its claim cluster (PPR runs
                      on a reweighted in-memory copy of the graph). Seeds, entity-entity edges and budgets unchanged.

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
    entity_claim_dedup = None       # None = off; else a cluster method, e.g. "triples"
    _dedup_scale = None

    def set_dedup(self, spec):
        """spec: None, a cluster method ("cos0.95", "triples": seed-only), or "entity-<method>" (edge mode)."""
        self.claim_dedup, self.entity_claim_dedup = None, None
        if spec and spec.startswith("entity-"):
            self.entity_claim_dedup = spec[len("entity-"):]
        elif spec:
            self.claim_dedup = spec

    def ppr_graph(self):
        """The graph PPR runs on. Edge mode: a copy whose passage-entity edges are scaled by 1/cluster size, built once
        per method. Only edges with exactly one passage endpoint change; vertex numbering is identical."""
        method = self.entity_claim_dedup
        if method is None:
            return self.graph
        cache = self.__dict__.setdefault("_entity_graphs", {})
        if method not in cache:
            vertex_scale = self._dedup_scale[method]                   # 1/size on passage vertices, 1 elsewhere
            is_passage = np.zeros(self.graph.vcount(), bool)
            is_passage[np.asarray(self.passage_node_idxs)] = True
            ends = np.asarray(self.graph.get_edgelist())
            src, dst = ends[:, 0], ends[:, 1]
            factor = np.ones(len(ends))
            one_passage = is_passage[src] != is_passage[dst]
            passage_end = np.where(is_passage[src], src, dst)
            factor[one_passage] = vertex_scale[passage_end[one_passage]]
            graph = self.graph.copy()
            graph.es["weight"] = (np.asarray(self.graph.es["weight"], dtype=np.float64) * factor).tolist()
            cache[method] = graph
        return cache[method]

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
        if self.entity_claim_dedup is None:
            return super().run_ppr(reset_prob, damping)
        index_graph, self.graph = self.graph, self.ppr_graph()          # upstream run_ppr reads self.graph
        try:
            return super().run_ppr(reset_prob, damping)
        finally:
            self.graph = index_graph
