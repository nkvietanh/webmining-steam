"""Chỉ số trung tâm và cộng đồng cho đồ thị đồng xuất hiện.

Chỉ số:
  degree        : số mục khác mà mục này có cạnh nối tới.
  strength      : tổng jaccard trên các cạnh nối tới mục này.
  betweenness   : mục nằm trên nhiều đường ngắn nhất giữa các cặp mục khác.
                  Khoảng cách của cạnh là 1 / jaccard (jaccard càng cao thì càng gần).
  pagerank      : độ quan trọng theo trọng số jaccard, kiểu PageRank.
  support       : số game có mục đó (lấy từ thuộc tính `support`).
"""

from __future__ import annotations

import networkx as nx
import pandas as pd


def node_metrics(graph: nx.Graph) -> pd.DataFrame:
    """Bảng chỉ số cho từng node, sắp xếp theo strength giảm dần."""
    if graph.number_of_nodes() == 0:
        return pd.DataFrame(
            columns=["item", "support", "degree", "strength", "betweenness", "pagerank"]
        )

    distance_graph = graph.copy()
    for _, _, data in distance_graph.edges(data=True):
        data["distance"] = 1.0 / data["jaccard"]

    betweenness = nx.betweenness_centrality(distance_graph, weight="distance", normalized=True)
    pagerank = nx.pagerank(graph, weight="jaccard")

    rows = []
    for node, data in graph.nodes(data=True):
        rows.append(
            {
                "item": node,
                "support": data.get("support", 0),
                "degree": graph.degree(node),
                "strength": sum(d["jaccard"] for _, _, d in graph.edges(node, data=True)),
                "betweenness": betweenness[node],
                "pagerank": pagerank[node],
            }
        )
    df = pd.DataFrame(rows)
    return df.sort_values(["strength", "item"], ascending=[False, True]).reset_index(drop=True)
