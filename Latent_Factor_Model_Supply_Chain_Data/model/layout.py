from __future__ import annotations

import numpy as np
import scipy.sparse as sp
import networkx as nx


def knn_graph_from_S(S: sp.csr_matrix, k: int = 50) -> sp.csr_matrix:
    from .matrices import keep_topk_per_row

    G = keep_topk_per_row(S, k)
    G = G.maximum(G.T)
    return G


def compute_layout_from_S(S: sp.csr_matrix, k: int = 50, seed: int = 42) -> np.ndarray:
    # Build undirected graph with weights = S
    Gs = knn_graph_from_S(S, k)
    n = Gs.shape[0]
    G = nx.Graph()
    G.add_nodes_from(range(n))
    coo = Gs.tocoo()
    for i, j, w in zip(coo.row, coo.col, coo.data):
        if i != j and w > 0:
            G.add_edge(int(i), int(j), weight=float(w))
    # Spring layout on distance ~ 1 - similarity
    # NetworkX spring_layout uses weights as spring constant; we can transform weight to distance
    pos = nx.spring_layout(G, weight="weight", seed=seed, dim=2)
    arr = np.zeros((n, 2), dtype=float)
    for i in range(n):
        arr[i, :] = pos.get(i, np.zeros(2))
    return arr

