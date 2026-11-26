"""The two retrieval-time filters, as a subclass. src/ is not edited. Both flags default to OFF, and with both off
every override calls straight through to the parent without touching any array.

Inherits AttributionHippoRAG (whose trace_query is tested to return the same ranking as upstream retrieve()).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.extension.attrib_rag import AttributionHippoRAG  # noqa: E402


class SupersedingHippoRAG(AttributionHippoRAG):
    supersede_facts = False          # --supersede-facts
    supersede_passages = False       # --supersede-passages
    _flags = None

    def load_flags(self, flags, passage_rule):
        """flags: the dict supersede.compute_flags wrote. passage_rule: 'all' or 'any'.
        Resolves IDs to row / vertex positions. Call after prepare_retrieval_objects()."""
        if not self.ready_to_retrieve:
            self.prepare_retrieval_objects()
        fact_ids = set(flags["superseded_facts"])
        unknown = fact_ids - set(self.fact_node_keys)
        passages = flags["superseded_passages"][passage_rule]
        unknown |= set(passages) - set(self.node_name_to_vertex_idx)
        if unknown:
            raise ValueError(f"flags do not belong to this index: {len(unknown)} unknown ID(s)")
        self._flags = flags
        self._fact_mask = np.array([key in fact_ids for key in self.fact_node_keys], dtype=bool)
        self._stale_vertices = np.array([self.node_name_to_vertex_idx[c] for c in passages], dtype=np.int64)
        self.stale_passages = set(passages)

    # ---- filter 1: BEFORE top-k fact selection ------------------------------------------------------
    def get_fact_scores(self, query):
        """Upstream scores every fact, then rerank_facts takes the top linking_top_k. Setting superseded facts
        to -inf here removes them from that selection, so the next-best fact moves up and the budget stays k.
        Other scores are unchanged (min-max normalization has already happened inside super())."""
        scores = super().get_fact_scores(query)
        self.last_unfiltered_scores = scores
        if not self.supersede_facts or self._flags is None or not self._fact_mask.any():
            return scores
        if int((~self._fact_mask).sum()) < self.global_config.linking_top_k:
            raise ValueError("fewer live facts than linking_top_k")
        scores = np.array(scores, dtype=np.float64, copy=True)
        scores[self._fact_mask] = -np.inf
        return scores

    # ---- filter 2: at the PPR seed step -------------------------------------------------------------
    def run_ppr(self, reset_prob, damping=0.5):
        """reset_prob is the finished seed vector (phrase seeds + dense passage seeds). A passage vertex only ever
        receives the dense passage seed, so zeroing it here removes exactly that contribution. Edges are kept:
        PageRank mass can still flow INTO a stale passage through the entities it shares."""
        if self.supersede_passages and self._flags is not None and len(self._stale_vertices):
            reset_prob = np.array(reset_prob, copy=True)
            reset_prob[self._stale_vertices] = 0.0
        return super().run_ppr(reset_prob, damping)

    # ---- bookkeeping --------------------------------------------------------------------------------
    def superseded_in_unfiltered_topk(self):
        """How many superseded facts sit in the top-k of the UNFILTERED ranking for the last scored query,
        i.e. how many the fact filter removes (or, with it off, how many are competing for the k slots)."""
        k = self.global_config.linking_top_k
        top = np.argsort(self.last_unfiltered_scores)[-k:]
        return int(self._fact_mask[top].sum())
