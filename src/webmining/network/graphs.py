"""Dựng đồ thị đồng xuất hiện (co-occurrence) từ các cặp (game, mục) của hướng 1.

Một "mục" là một thể loại hoặc một tag. Hai mục được nối bằng cạnh nếu có game chung.
Cạnh mang ba số đo:
  co_games: số game có cả hai mục.
  jaccard : co_games / (n_a + n_b - co_games). Nằm trong [0, 1], dùng làm trọng số chính.
  lift    : co_games * N / (n_a * n_b). Trên 1 nghĩa là hai mục đi cùng nhau nhiều hơn ngẫu nhiên.
với n_a, n_b là số game có mục a, b và N là số game của quần thể.

Hàm ở đây không đổi dữ liệu gốc. Việc cắt nhiễu (tag hiếm, cạnh yếu) được tham số hóa.
"""

from __future__ import annotations

from dataclasses import dataclass

import networkx as nx
import numpy as np
import pandas as pd
from scipy import sparse


@dataclass(frozen=True)
class CutParams:
    min_support: int = 1  # số game tối thiểu để một mục được đưa vào đồ thị
    min_jaccard: float = 0.0  # cạnh có jaccard thấp hơn ngưỡng này bị bỏ


def build_cooccurrence_graph(
    pairs: pd.DataFrame,
    item_col: str,
    n_population: int,
    cut: CutParams | None = None,
) -> nx.Graph:
    """Dựng đồ thị đồng xuất hiện từ bảng (app_id, item_col).

    Args:
        pairs: mỗi dòng là một cặp (game, mục). Cặp trùng được bỏ trước khi tính.
        item_col: tên cột mục (ví dụ "genre" hoặc "tag").
        n_population: số game của quần thể, dùng để tính lift.
        cut: tham số cắt. Mặc định không cắt gì.

    Returns:
        nx.Graph với node là tên mục, thuộc tính `support` (số game có mục đó),
        cạnh có thuộc tính co_games, jaccard, lift.
    """
    cut = cut or CutParams()
    unique = pairs[["app_id", item_col]].drop_duplicates()
    support = unique.groupby(item_col)["app_id"].nunique()
    kept = support[support >= cut.min_support].index

    unique = unique[unique[item_col].isin(kept)]
    games = pd.Index(unique["app_id"].unique())
    items = pd.Index(sorted(unique[item_col].unique()))

    rows = games.get_indexer(unique["app_id"])
    cols = items.get_indexer(unique[item_col])
    data = np.ones(len(unique), dtype=np.int64)
    x = sparse.csr_matrix((data, (rows, cols)), shape=(len(games), len(items)))

    co = sparse.triu((x.T @ x).tocsr(), k=1).tocoo()
    n_item = np.asarray(x.sum(axis=0)).ravel()

    graph = nx.Graph()
    for name, n in zip(items, n_item, strict=True):
        graph.add_node(name, support=int(n))

    for i, j, c in zip(co.row, co.col, co.data, strict=True):
        a, b = int(n_item[i]), int(n_item[j])
        jac = c / (a + b - c)
        if jac < cut.min_jaccard:
            continue
        lift = c * n_population / (a * b)
        graph.add_edge(
            items[i],
            items[j],
            co_games=int(c),
            jaccard=float(jac),
            lift=float(lift),
        )

    graph.remove_nodes_from(list(nx.isolates(graph)))
    return graph
