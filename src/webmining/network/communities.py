"""Phát hiện cộng đồng bằng Louvain, kiểm tra độ ổn định qua nhiều seed.

Louvain có tính ngẫu nhiên, nên chạy nhiều seed và so sánh các kết quả:
  - Chọn phân hoạch có modularity cao nhất làm kết quả chính.
  - Độ ổn định = trung bình NMI (Normalized Mutual Information) giữa mọi cặp lần chạy.
    NMI gần 1 nghĩa là các lần chạy cho cùng một nhóm; thấp nghĩa là nhóm không rõ ràng.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import networkx as nx
import numpy as np
import pandas as pd
from networkx.algorithms.community import modularity
from sklearn.metrics import normalized_mutual_info_score

Partition = list[set]


@dataclass(frozen=True)
class CommunityResult:
    best: Partition
    modularity: float
    stability_nmi: float
    n_communities_per_seed: list[int]


def louvain_runs(
    graph: nx.Graph, seeds: list[int], resolution: float = 1.0, weight: str = "jaccard"
) -> list[Partition]:
    return [
        nx.community.louvain_communities(graph, weight=weight, resolution=resolution, seed=seed)
        for seed in seeds
    ]


def _labels(partition: Partition, nodes: list) -> np.ndarray:
    lookup = {node: idx for idx, community in enumerate(partition) for node in community}
    return np.array([lookup[node] for node in nodes])


def stability(runs: list[Partition], nodes: list) -> float:
    """Trung bình NMI giữa mọi cặp lần chạy. Trả về 1.0 nếu chỉ có một lần chạy."""
    if len(runs) < 2:
        return 1.0
    labels = [_labels(run, nodes) for run in runs]
    scores = [normalized_mutual_info_score(a, b) for a, b in combinations(labels, 2)]
    return float(np.mean(scores))


def analyze_communities(
    graph: nx.Graph, seeds: list[int], resolution: float = 1.0, weight: str = "jaccard"
) -> CommunityResult:
    runs = louvain_runs(graph, seeds, resolution=resolution, weight=weight)
    best = max(runs, key=lambda p: modularity(graph, p, weight=weight))
    nodes = sorted(graph.nodes())
    return CommunityResult(
        best=best,
        modularity=float(modularity(graph, best, weight=weight)),
        stability_nmi=stability(runs, nodes),
        n_communities_per_seed=[len(p) for p in runs],
    )


def ordered_partition(partition: Partition) -> Partition:
    """Thứ tự cố định: cụm lớn trước, hòa thì so tên node nhỏ nhất.

    Không dựa vào thứ tự của set, vì thứ tự đó thay đổi theo hash seed của Python.
    """
    return sorted(partition, key=lambda c: (-len(c), min(map(str, c))))


def community_table(partition: Partition, graph: nx.Graph, top_k: int = 5) -> pd.DataFrame:
    """Bảng cộng đồng: kích thước và các mục có support cao nhất trong mỗi cộng đồng."""
    rows = []
    for idx, community in enumerate(ordered_partition(partition), start=1):
        ranked = sorted(community, key=lambda n: (-graph.nodes[n].get("support", 0), str(n)))
        rows.append(
            {
                "community": idx,
                "size": len(community),
                "top_items": ", ".join(str(n) for n in ranked[:top_k]),
            }
        )
    return pd.DataFrame(rows)
