"""Kiểm thử nhãn thành công và gán cụm (hướng 1 và 4) trên dữ liệu nhỏ."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from webmining.network.communities import analyze_communities
from webmining.network.outcomes import (
    assign_dominant_community,
    community_outcomes,
    compute_labels,
    homogeneity_pvalue,
    membership_any,
    wilson_interval,
    wilson_lower,
)
from webmining.network.robustness import cross_nmi, match_clusters


def test_wilson_lower_known_value():
    # 80 positive / 100 review: cận dưới Wilson 95% khoảng 0,711.
    assert wilson_lower([80], [100])[0] == pytest.approx(0.7112, abs=1e-3)
    assert wilson_lower([0], [0])[0] == 0.0


def test_wilson_interval_contains_rate():
    low, high = wilson_interval(20, 100)
    assert low < 0.2 < high
    assert math.isnan(wilson_interval(0, 0)[0])


def _frame():
    # Năm 2020: bốn game có đủ review, tổng review tăng dần.
    rows = [
        # app, year, total, positive
        (1, "2020-05-01", 1000, 950),  # top, positive cao -> success
        (2, "2020-06-01", 500, 300),  # tỷ lệ 0,6, wilson < 0,8 -> middle
        (3, "2020-07-01", 100, 40),  # thấp, positive < 0.5 -> failure
        (4, "2020-08-01", 10, 10),  # dưới 30 review -> unlabelled
    ]
    return pd.DataFrame(rows, columns=["app_id", "release_date", "total_reviews", "total_positive"])


def test_compute_labels_rules():
    labels = compute_labels(_frame(), min_reviews=30).set_index("app_id")["label"]
    assert labels[1] == "success"
    assert labels[2] == "middle"
    assert labels[3] == "failure"
    assert labels[4] == "unlabelled"


def test_dominant_community_and_tie_break():
    game_tag = pd.DataFrame(
        {
            "app_id": [1, 1, 1, 2, 2, 3],
            "tag": ["A", "B", "C", "A", "C", "D"],
        }
    )
    tag_to_comm = {"A": 1, "B": 1, "C": 2, "D": 2}
    assigned = assign_dominant_community(game_tag, tag_to_comm).set_index("app_id")["community"]
    assert assigned[1] == 1  # hai tag ở cụm 1
    assert assigned[2] == 1  # hòa 1-1, chọn cụm có số nhỏ hơn
    assert assigned[3] == 2


def test_membership_any_keeps_all_clusters():
    game_tag = pd.DataFrame({"app_id": [1, 1], "tag": ["A", "C"]})
    any_df = membership_any(game_tag, {"A": 1, "C": 2})
    assert sorted(any_df["community"]) == [1, 2]


def test_community_outcomes_rates():
    labels = pd.DataFrame({"app_id": [1, 2, 3], "label": ["success", "failure", "success"]})
    assigned = pd.DataFrame({"app_id": [1, 2, 3], "community": [1, 1, 2]})
    out = community_outcomes(assigned, labels).set_index("community")
    assert out.loc[1, "success_rate"] == pytest.approx(0.5)
    assert out.loc[2, "success_rate"] == pytest.approx(1.0)


def test_homogeneity_pvalue_small_when_rates_differ():
    outcomes = pd.DataFrame(
        {
            "community": [1, 2],
            "games_labelled": [1000, 1000],
            "success": [100, 400],
        }
    )
    assert homogeneity_pvalue(outcomes, min_labelled=100) < 1e-10
    assert math.isnan(homogeneity_pvalue(outcomes, min_labelled=5000))


def _two_cliques():
    import networkx as nx

    graph = nx.Graph()
    for group in (["a1", "a2", "a3", "a4"], ["b1", "b2", "b3", "b4"]):
        for i, u in enumerate(group):
            for v in group[i + 1 :]:
                graph.add_edge(u, v, jaccard=0.9)
    graph.add_edge("a1", "b1", jaccard=0.05)
    return graph


def test_cross_nmi_and_match_clusters_identical():
    graph = _two_cliques()
    part = analyze_communities(graph, seeds=[0, 1]).best
    nmi, shared = cross_nmi(part, part)
    assert nmi == pytest.approx(1.0)
    assert shared == 8
    matches = match_clusters(part, part)
    assert all(matches["jaccard khớp"] == 1.0)


def test_conflict_resolved_as_failure():
    # Game 10: bottom 25% về số review nhưng 30/30 positive (Wilson 0,886 >= 0,8).
    rows = [
        (10, "2021-01-01", 30, 30),
        (11, "2021-01-01", 100, 100),
        (12, "2021-01-01", 200, 190),
        (13, "2021-01-01", 5000, 4900),
    ]
    frame = pd.DataFrame(
        rows, columns=["app_id", "release_date", "total_reviews", "total_positive"]
    )
    labels = compute_labels(frame, min_reviews=30).set_index("app_id")["label"]
    assert labels[10] == "failure"
    assert labels[13] == "success"
