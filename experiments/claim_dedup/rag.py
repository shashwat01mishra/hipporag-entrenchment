"""Two claim-dedup modes, both default OFF.
--claim-dedup         divide each passage's dense seed by the size of its claim cluster before PPR (seed-only).
--entity-claim-dedup  multiply each passage's passage-entity edge weights by 1/size of its claim cluster (PPR runs
                      on a reweighted in-memory copy of the graph). Seeds, entity-entity edges and budgets unchanged.
--full-claim-dedup    FOLLOW-UP VARIANT on top of --entity-claim-dedup: also (a) a fact edge's weight counts claim
                      clusters instead of source passages (each source chunk's count x 1/size of its cluster), and
                      (b) an entity's seed is divided by the number of distinct claim clusters containing it instead
                      of the number of passages. Same identical-triple-set clusters. Budgets unchanged.
invariant             FOLLOW-UP #2: --full-claim-dedup plus --claim-dedup (dense seeds / cluster size), so a cluster of
                      n identical-triple passages acts like one passage in the walk. Spec "invariant-<method>".
+out (spec suffix)    output dedup: the final ranking is over clusters (score = sum of member scores, one slot each,
                      represented by its best member). A read-out, not a change to PPR.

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
    full_claim_dedup = False        # True only with entity_claim_dedup: also fact-edge weights and entity seed divisor
    output_dedup = None             # None = off; else a cluster method: rank clusters, not passages (read-out only)
    _dedup_scale = None

    def set_dedup(self, spec):
        """spec: None, a cluster method ("cos0.95", "triples": seed-only), "entity-<method>" (edge mode) or
        "full-<method>" (edge mode plus fact-edge and seed counting by cluster)."""
        self.claim_dedup, self.entity_claim_dedup, self.full_claim_dedup, self.output_dedup = None, None, False, None
        out = bool(spec) and spec.endswith("+out")
        spec = spec[:-len("+out")] if out else spec
        if spec and spec.startswith("invariant-"):
            method = spec[len("invariant-"):]
            self.entity_claim_dedup, self.full_claim_dedup, self.claim_dedup = method, True, method
        elif spec and spec.startswith("full-"):
            self.entity_claim_dedup, self.full_claim_dedup = spec[len("full-"):], True
        elif spec and spec.startswith("entity-"):
            self.entity_claim_dedup = spec[len("entity-"):]
        elif spec:
            self.claim_dedup = spec
        if out:
            self.output_dedup = self.entity_claim_dedup or self.claim_dedup

    def collapse_clusters(self, ids, scores):
        """Output dedup: one entry per claim cluster, scored by the sum of its members' scores, represented by its
        highest-scoring member, sorted by that sum (stable, so ties keep upstream order). Returns (ids, scores)."""
        labels = self.dedup_labels[self.output_dedup]
        keys = [labels[self.passage_node_keys[i]] for i in ids]
        total, first = {}, {}
        for pos, (lab, sc) in enumerate(zip(keys, scores)):
            total[lab] = total.get(lab, 0.0) + float(sc)
            first.setdefault(lab, pos)                     # ids arrive sorted by score: first = best member
        order = sorted(first, key=lambda lab: (-total[lab], first[lab]))
        return np.asarray([ids[first[lab]] for lab in order]), np.asarray([total[lab] for lab in order])

    def ppr_graph(self):
        """The graph PPR runs on. Edge mode: a copy whose passage-entity edges are scaled by 1/cluster size, built once
        per method. Only edges with exactly one passage endpoint change; vertex numbering is identical."""
        method = self.entity_claim_dedup
        if method is None:
            return self.graph
        cache = self.__dict__.setdefault("_entity_graphs", {})
        key = (method, self.full_claim_dedup)
        if key not in cache:
            vertex_scale = self._dedup_scale[method]                   # 1/size on passage vertices, 1 elsewhere
            is_passage = np.zeros(self.graph.vcount(), bool)
            is_passage[np.asarray(self.passage_node_idxs)] = True
            ends = np.asarray(self.graph.get_edgelist())
            src, dst = ends[:, 0], ends[:, 1]
            factor = np.ones(len(ends))
            one_passage = is_passage[src] != is_passage[dst]
            passage_end = np.where(is_passage[src], src, dst)
            factor[one_passage] = vertex_scale[passage_end[one_passage]]
            weights = np.asarray(self.graph.es["weight"], dtype=np.float64) * factor
            if self.full_claim_dedup:
                for i, w in self._fact_weights_by_cluster(method).items():
                    weights[i] = w
            graph = self.graph.copy()
            graph.es["weight"] = weights.tolist()
            cache[key] = graph
        return cache[key]

    def _fact_weights_by_cluster(self, method):
        """{edge index: new weight} for fact edges with at least one source chunk in a cluster of size > 1.
        Upstream weight = max(sum of per-chunk triple counts, synonym score). Here each chunk's count is multiplied
        by 1/size of its cluster, so n identical copies of a claim cast one vote (exactly the number of distinct
        clusters when each source asserts the pair once). Edges whose sources are all singletons keep their exact
        upstream weight, so with no clusters the graph is bit-identical."""
        size = self.dedup_size[method]
        out = {}
        for edge in self.graph.es:
            counts = edge["fact_source_counts"]
            if not counts or all(size.get(c, 1) == 1 for c in counts):
                continue
            fact = float(sum(n / size.get(c, 1) for c, n in counts.items()))
            out[edge.index] = max(fact, float(edge["synonym_score"] or 0.0))
        return out

    def _entity_clusters(self, method):
        """ent_node_to_chunk_ids with each chunk replaced by its cluster label: len() is then the number of distinct
        claim clusters containing the entity, which is all upstream's seed code reads from it."""
        cache = self.__dict__.setdefault("_entity_cluster_sets", {})
        if method not in cache:
            labels = self.dedup_labels[method]
            cache[method] = {e: {("cluster", labels[c]) if c in labels else c for c in chunks}
                             for e, chunks in self.ent_node_to_chunk_ids.items()}
        return cache[method]

    def graph_search_with_fact_entities(self, *args, **kwargs):
        """Full mode: upstream divides an entity's seed by len(ent_node_to_chunk_ids[entity]); swap in the
        cluster-labelled sets for the duration of the call. Otherwise straight through to upstream."""
        if not self.full_claim_dedup:
            return super().graph_search_with_fact_entities(*args, **kwargs)
        by_chunk, self.ent_node_to_chunk_ids = self.ent_node_to_chunk_ids, self._entity_clusters(self.entity_claim_dedup)
        try:
            return super().graph_search_with_fact_entities(*args, **kwargs)
        finally:
            self.ent_node_to_chunk_ids = by_chunk

    def prepare_dedup(self, methods):
        """methods: e.g. ["cos0.9", "cos0.95", "triples"]. Computes, per method, the vertex-indexed factor 1/size
        for passage vertices (1 elsewhere). Returns {method: clusters.describe(...)} for reporting."""
        if not self.ready_to_retrieve:
            self.prepare_retrieval_objects()
        self._dedup_scale, self.dedup_labels, self.dedup_size, report = {}, {}, {}, {}
        self.__dict__.pop("_entity_graphs", None); self.__dict__.pop("_entity_cluster_sets", None)   # stale caches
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
