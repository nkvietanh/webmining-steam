"""Kiểm thử phân tích mạng (hướng 1) trên dữ liệu nhỏ có kết quả tính tay được."""

from __future__ import annotations

import gzip
import json
import sqlite3

import pandas as pd
import pytest

from webmining.network.build import extract, split_genres
from webmining.network.communities import analyze_communities, stability
from webmining.network.graphs import CutParams, build_cooccurrence_graph
from webmining.network.metrics import node_metrics

# Ba game: g1 {A,B}, g2 {A,B,C}, g3 {C}. Support: A=2, B=2, C=2.
# co(A,B)=2 -> jaccard = 2/(2+2-2) = 1.0; lift = 2*3/(2*2) = 1.5
# co(A,C)=1 -> jaccard = 1/(2+2-1) = 1/3
# co(B,C)=1 -> jaccard = 1/3
PAIRS = pd.DataFrame(
    {
        "app_id": [1, 1, 2, 2, 2, 3],
        "item": ["A", "B", "A", "B", "C", "C"],
    }
)


def test_cooccurrence_values():
    graph = build_cooccurrence_graph(PAIRS, "item", n_population=3)
    assert set(graph.nodes) == {"A", "B", "C"}
    assert graph.nodes["A"]["support"] == 2
    ab = graph["A"]["B"]
    assert ab["co_games"] == 2
    assert ab["jaccard"] == pytest.approx(1.0)
    assert ab["lift"] == pytest.approx(1.5)
    assert graph["A"]["C"]["jaccard"] == pytest.approx(1 / 3)


def test_min_jaccard_drops_weak_edges():
    graph = build_cooccurrence_graph(PAIRS, "item", n_population=3, cut=CutParams(min_jaccard=0.5))
    assert graph.has_edge("A", "B")
    assert not graph.has_edge("A", "C")
    assert not graph.has_edge("B", "C")
    assert "C" not in graph.nodes  # nút cô lập sau khi cắt cạnh bị bỏ


def test_min_support_drops_rare_items():
    graph = build_cooccurrence_graph(PAIRS, "item", n_population=3, cut=CutParams(min_support=3))
    assert graph.number_of_nodes() == 0


def test_duplicate_pairs_are_ignored():
    dup = pd.concat([PAIRS, PAIRS.iloc[[0]]], ignore_index=True)
    graph = build_cooccurrence_graph(dup, "item", n_population=3)
    assert graph.nodes["A"]["support"] == 2


def test_node_metrics_sorted_by_strength():
    graph = build_cooccurrence_graph(PAIRS, "item", n_population=3)
    df = node_metrics(graph)
    assert list(df.columns) == [
        "item",
        "support",
        "degree",
        "strength",
        "betweenness",
        "pagerank",
    ]
    assert df["strength"].is_monotonic_decreasing
    row_a = df[df["item"] == "A"].iloc[0]
    assert row_a["degree"] == 2
    assert row_a["strength"] == pytest.approx(1.0 + 1 / 3)


def _two_cliques():
    """Hai nhóm đầy đủ 4 nút, nối nhau bằng một cạnh yếu."""
    import networkx as nx

    graph = nx.Graph()
    left = ["a1", "a2", "a3", "a4"]
    right = ["b1", "b2", "b3", "b4"]
    for group in (left, right):
        for i, u in enumerate(group):
            for v in group[i + 1 :]:
                graph.add_edge(u, v, jaccard=0.9)
    graph.add_edge("a1", "b1", jaccard=0.05)
    return graph


def test_louvain_finds_two_communities_and_is_stable():
    graph = _two_cliques()
    result = analyze_communities(graph, seeds=[0, 1, 2, 3, 4])
    assert len(result.best) == 2
    assert {frozenset(c) for c in result.best} == {
        frozenset({"a1", "a2", "a3", "a4"}),
        frozenset({"b1", "b2", "b3", "b4"}),
    }
    assert result.stability_nmi == pytest.approx(1.0)


def test_stability_single_run_is_one():
    graph = _two_cliques()
    assert stability([list(graph.nodes)], sorted(graph.nodes)) == 1.0


def test_split_genres_strips_and_dedupes():
    assert split_genres("Action, Indie, Action,  ") == ["Action", "Indie"]
    assert split_genres("") == []
    assert split_genres(None) == []


def test_extract_writes_three_tables(tmp_path):
    raw = tmp_path / "steamspy"
    raw.mkdir()
    payloads = {
        10: {"name": "G1", "genre": "Action, Indie", "tags": {"Action ": 5, "FPS": 3}},
        20: {"name": "G2", "genre": "", "tags": {}},
    }
    for app_id, data in payloads.items():
        data = {"developer": "d", "publisher": "p", "price": "999", **data}
        with gzip.open(raw / f"{app_id}.json.gz", "wt", encoding="utf-8") as f:
            json.dump(data, f)

    state = tmp_path / "state.sqlite"
    conn = sqlite3.connect(state)
    conn.execute("CREATE TABLE app_store (app_id INTEGER PRIMARY KEY, eligible INTEGER)")
    conn.executemany("INSERT INTO app_store VALUES (?, ?)", [(10, 1), (20, 1), (30, 0)])
    conn.commit()
    conn.close()

    out = tmp_path / "out"
    summary = extract(raw, state, out)

    assert summary.eligible == 2
    assert summary.missing_file == 0
    assert summary.games == 2
    assert summary.genre_rows == 2
    assert summary.tag_rows == 2
    assert summary.games_without_genre == 1
    assert summary.games_without_tag == 1

    tags = pd.read_parquet(out / "game_tag.parquet")
    assert set(tags["tag"]) == {"Action", "FPS"}  # khoảng trắng thừa đã bị bỏ
