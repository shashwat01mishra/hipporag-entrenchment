"""Passage clusters for "one claim, one vote". No API calls: uses the vectors and OpenIE triples already in an index.

Two ways to say "same claim":
  cosine τ   single-linkage: passages are joined when their embedding cosine is >= τ, and clusters are the connected
             components. Chaining is possible (A~B, B~C puts A and C together even if A, C are below τ).
  triples    passages with the IDENTICAL non-empty set of extracted triples. Added by me, not in the original spec:
             cosine cannot tell a stale passage from its correction (they differ in one value), triples can.
Every passage belongs to exactly one cluster; a passage alone has size 1.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.extension.common import text_processing  # noqa: E402


class UnionFind:
    def __init__(self, n):
        self.parent = np.arange(n)

    def find(self, i):
        root = i
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[i] != root:                 # path compression
            self.parent[i], i = root, self.parent[i]
        return root

    def union(self, i, j):
        a, b = self.find(i), self.find(j)
        if a != b:
            self.parent[max(a, b)] = min(a, b)       # smallest index is the root: deterministic labels

    def labels(self):
        return np.array([self.find(i) for i in range(len(self.parent))])


def cosine_labels(embeddings, tau, block=2048):
    """Cluster label per row (rows in passage order). Blocks of the upper triangle of X X^T, so memory stays small."""
    # float64: float32 matmul through Apple Accelerate raises spurious overflow warnings on NumPy 2.x; the
    # labels were checked identical either way on the n = 3 index at all three τ.
    x = np.asarray(embeddings, dtype=np.float64)
    x = x / np.linalg.norm(x, axis=1, keepdims=True)
    uf = UnionFind(len(x))
    for start in range(0, len(x), block):
        sims = x[start:start + block] @ x[start:].T
        rows, cols = np.nonzero(sims >= tau)
        for r, c in zip(rows + start, cols + start):
            if c > r:
                uf.union(r, c)
    return uf.labels()


def triple_labels(passage_keys, openie_docs):
    """Same label for passages whose normalized triple sets are equal and non-empty."""
    triples = {d["idx"]: frozenset(str(tuple(text_processing(list(t)))) for t in d["extracted_triples"] if len(t) == 3)
               for d in openie_docs}
    first, labels = {}, np.arange(len(passage_keys))
    for row, key in enumerate(passage_keys):
        claim = triples[key]
        if claim:
            labels[row] = first.setdefault(claim, row)
    return labels


def sizes(labels):
    """Size of each row's own cluster."""
    _, inverse, counts = np.unique(labels, return_inverse=True, return_counts=True)
    return counts[inverse]


def describe(labels):
    counts = np.unique(labels, return_counts=True)[1]
    multi = counts[counts > 1]
    return {"passages": int(len(labels)), "clusters": int(len(counts)), "clusters_size_gt1": int(len(multi)),
            "passages_in_size_gt1": int(multi.sum()), "largest": int(counts.max()),
            "size_histogram": {int(s): int((counts == s).sum()) for s in sorted(set(multi.tolist()))[:12]}}
