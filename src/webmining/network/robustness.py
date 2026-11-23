"""Đo độ bền của cụm khi đổi ngưỡng cắt.

Hai cách đo:
  - NMI giữa hai phân hoạch trên tập node chung (cả hai đồ thị đều có node đó).
  - Khớp cụm: với mỗi cụm của phân hoạch A, tìm cụm của B có tỷ lệ trùng (jaccard tập node)
    cao nhất. Trùng gần 1 nghĩa là cụm đó còn nguyên khi đổi ngưỡng.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import normalized_mutual_info_score

from webmining.network.communities import ordered_partition

Partition = list[set]


def _common_nodes(a: Partition, b: Partition) -> list:
    nodes_a = set().union(*a) if a else set()
    nodes_b = set().union(*b) if b else set()
    return sorted(nodes_a & nodes_b, key=str)


def _labels(partition: Partition, nodes: list) -> np.ndarray:
    lookup = {node: idx for idx, community in enumerate(partition) for node in community}
    return np.array([lookup[node] for node in nodes])


def cross_nmi(a: Partition, b: Partition) -> tuple[float, int]:
    """NMI giữa hai phân hoạch trên node chung. Trả về (nmi, số node chung)."""
    nodes = _common_nodes(a, b)
    if len(nodes) < 2:
        return (float("nan"), len(nodes))
    score = normalized_mutual_info_score(_labels(a, nodes), _labels(b, nodes))
    return (float(score), len(nodes))


def match_clusters(
    a: Partition, b: Partition, top_k: int = 5, support: dict | None = None
) -> pd.DataFrame:
    """Với mỗi cụm của A (theo kích thước giảm dần), tìm cụm của B khớp nhất theo jaccard.

    `support` (node -> số game) dùng để chọn mục đại diện; không có thì sắp theo tên.
    """
    rows = []
    for idx, cluster_a in enumerate(ordered_partition(a), start=1):
        best_j, best_idx, best_cluster = 0.0, None, set()
        for jdx, cluster_b in enumerate(b, start=1):
            inter = len(cluster_a & cluster_b)
            if inter == 0:
                continue
            jac = inter / len(cluster_a | cluster_b)
            if jac > best_j:
                best_j, best_idx, best_cluster = jac, jdx, cluster_b
        if support:
            ranked = sorted(cluster_a, key=lambda n: (-support.get(n, 0), str(n)))
        else:
            ranked = sorted(cluster_a, key=str)
        rows.append(
            {
                "cụm A": idx,
                "số mục": len(cluster_a),
                "cụm B khớp": best_idx if best_idx is not None else "",
                "jaccard khớp": best_j,
                "mục đại diện": ", ".join(str(n) for n in ranked[:top_k]),
                "mục khớp trong B": len(cluster_a & best_cluster),
            }
        )
    return pd.DataFrame(rows)
