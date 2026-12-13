"""Phân tích mạng thể loại và tag (hướng 1), kèm tỷ lệ thành công theo cụm và đo độ bền.

Chạy sau scripts/network/extract_network_data.py. Với mỗi loại mục (thể loại, tag),
dựng ba biến thể:
  - khong_cat : không cắt gì (mức nhiễu thật của dữ liệu);
  - nguong_20 : bỏ mục có ít hơn 20 game, bỏ cạnh có jaccard dưới ngưỡng;
  - nguong_50 : như trên với ngưỡng 50 game.
Tham số nằm trong mục `network` của configs/default.yaml.

Đầu ra:
  data/processed/network/metrics_<loại>_<biến thể>.csv
  data/processed/network/communities_<loại>_<biến thể>.csv
  data/processed/network/outcomes_<loại>_<biến thể>.csv   tỷ lệ thành công theo cụm
  data/processed/network/game_labels.parquet              nhãn thành công của từng game
  report/network/figures/*.png
  report/network/ket_qua.md

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/network/analyze_network.py
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd

from webmining.config import load_config
from webmining.network.communities import (
    CommunityResult,
    analyze_communities,
    community_table,
    ordered_partition,
)
from webmining.network.graphs import CutParams, build_cooccurrence_graph
from webmining.network.metrics import node_metrics
from webmining.network.outcomes import (
    assign_dominant_community,
    baseline_rate,
    community_outcomes,
    compute_labels,
    homogeneity_pvalue,
    load_review_frame,
    membership_any,
)
from webmining.network.robustness import cross_nmi, match_clusters
from webmining.paths import ROOT
from webmining.reporting import md_table

PROCESSED = ROOT / "data" / "processed" / "network"
STATE_DB = ROOT / "data" / "state.sqlite"
REPORT = ROOT / "report" / "network"
FIGURES = REPORT / "figures"

# Bảng categorical đã kiểm tra bằng validator của skill dataviz (chế độ sáng, slot 1–8).
CATEGORICAL = [
    "#2a78d6",
    "#eb6834",
    "#1baf7a",
    "#eda100",
    "#e87ba4",
    "#008300",
    "#6250d6",
    "#e34948",
]
OTHER_GRAY = "#9a9994"
SERIES_BLUE = "#2a78d6"


@dataclass
class Variant:
    item: str  # "genre" hoặc "tag"
    name: str  # "khong_cat", "nguong_20", "nguong_50"
    label: str  # nhãn hiển thị trong báo cáo
    graph: nx.Graph
    metrics: pd.DataFrame
    communities: CommunityResult
    community_df: pd.DataFrame
    outcomes: pd.DataFrame  # mỗi game vào đúng một cụm (cụm chứa nhiều tag nhất)
    outcomes_any: pd.DataFrame  # game vào mọi cụm có tag của nó
    baseline: float
    pvalue: float  # chi bình phương, chỉ đúng với cách gán một cụm mỗi game


def variant_specs(thresholds: list[int], edge: float) -> list[tuple[str, str, CutParams]]:
    specs = [("khong_cat", "không cắt", CutParams())]
    for t in thresholds:
        specs.append(
            (f"nguong_{t}", f"ngưỡng {t} game", CutParams(min_support=t, min_jaccard=edge))
        )
    return specs


def community_index(partition: list[set]) -> dict[Any, int]:
    """Số thứ tự cụm trùng với community_table (cụm lớn nhất là 1)."""
    index: dict[Any, int] = {}
    for idx, community in enumerate(ordered_partition(partition), start=1):
        for node in community:
            index[node] = idx
    return index


def run_variant(
    pairs: pd.DataFrame,
    item: str,
    name: str,
    label: str,
    population: int,
    cut: CutParams,
    seeds: list[int],
    resolution: float,
    labels: pd.DataFrame,
) -> Variant:
    graph = build_cooccurrence_graph(pairs, item, population, cut=cut)
    metrics = node_metrics(graph)
    communities = analyze_communities(graph, seeds, resolution=resolution)
    community_df = community_table(communities.best, graph)

    game_items = pairs.rename(columns={item: "tag"})[["app_id", "tag"]]
    tag_to_comm = community_index(communities.best)
    assigned = assign_dominant_community(game_items, tag_to_comm)
    outcomes = community_outcomes(assigned, labels)
    outcomes_any = community_outcomes(membership_any(game_items, tag_to_comm), labels)
    base = baseline_rate(labels[labels["app_id"].isin(assigned["app_id"])])
    return Variant(
        item=item,
        name=name,
        label=label,
        graph=graph,
        metrics=metrics,
        communities=communities,
        community_df=community_df,
        outcomes=outcomes,
        outcomes_any=outcomes_any,
        baseline=base,
        pvalue=homogeneity_pvalue(outcomes),
    )


def save_variant(v: Variant) -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    stem = f"{v.item}_{v.name}"
    v.metrics.to_csv(PROCESSED / f"metrics_{stem}.csv", index=False)
    v.community_df.to_csv(PROCESSED / f"communities_{stem}.csv", index=False)
    v.outcomes.to_csv(PROCESSED / f"outcomes_{stem}.csv", index=False)
    v.outcomes_any.to_csv(PROCESSED / f"outcomes_any_{stem}.csv", index=False)


def summary_row(v: Variant) -> dict[str, Any]:
    return {
        "loại": "thể loại" if v.item == "genre" else "tag",
        "biến thể": v.label,
        "số node": v.graph.number_of_nodes(),
        "số cạnh": v.graph.number_of_edges(),
        "số cụm": len(v.communities.best),
        "modularity": v.communities.modularity,
        "NMI (độ ổn định)": v.communities.stability_nmi,
    }


def draw_network(
    graph: nx.Graph,
    partition: list[set],
    title: str,
    path: Path,
    figsize: tuple[float, float],
    font_size: int,
) -> None:
    """Vẽ mạng: màu theo cụm (tối đa 8 cụm, còn lại xám), độ dày cạnh theo jaccard."""
    index = community_index(partition)
    colors = [
        CATEGORICAL[index[n] - 1]
        if index.get(n, 0) and index[n] <= len(CATEGORICAL)
        else OTHER_GRAY
        for n in graph.nodes
    ]
    pos = _component_layout(graph)
    widths = [0.5 + 6 * graph[u][w]["jaccard"] for u, w in graph.edges]
    supports = np.array([graph.nodes[n]["support"] for n in graph.nodes], dtype=float)
    sizes = 80 + 500 * supports / supports.max()
    label_pos = {n: (x, y + 0.12) for n, (x, y) in pos.items()}

    fig, ax = plt.subplots(figsize=figsize)
    nx.draw_networkx_edges(graph, pos, width=widths, edge_color=OTHER_GRAY, alpha=0.6, ax=ax)
    nx.draw_networkx_nodes(graph, pos, node_color=colors, node_size=sizes, ax=ax)
    nx.draw_networkx_labels(
        graph,
        label_pos,
        font_size=font_size,
        font_color="#0b0b0b",
        bbox={"facecolor": "white", "alpha": 0.75, "edgecolor": "none", "pad": 1.5},
        ax=ax,
    )
    ax.set_title(title)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def ordered_subgraph(graph: nx.Graph, nodes) -> nx.Graph:
    """Đồ thị con với node và cạnh đều theo thứ tự cố định.

    Thứ tự của subgraph view phụ thuộc set, nên thay đổi theo hash seed của Python
    và làm bố cục Kamada-Kawai khác nhau giữa các lần chạy.
    """
    nodes = sorted(set(nodes), key=str)
    sub = nx.Graph()
    sub.add_nodes_from((n, graph.nodes[n]) for n in nodes)
    edges = []
    for u, w, d in graph.subgraph(nodes).edges(data=True):
        # Chuẩn hóa chiều cạnh: cạnh vô hướng có thể được liệt kê theo hai chiều.
        a_node, b_node = sorted((u, w), key=str)
        edges.append((a_node, b_node, d))
    edges.sort(key=lambda e: (str(e[0]), str(e[1])))
    sub.add_edges_from(edges)
    return sub


def _component_layout(graph: nx.Graph) -> dict[Any, tuple[float, float]]:
    """Bố cục Kamada-Kawai cho từng thành phần liên thông, rồi xếp các thành phần thành lưới."""
    components = sorted(nx.connected_components(graph), key=lambda c: (-len(c), min(map(str, c))))
    cols = int(np.ceil(np.sqrt(len(components))))
    pos: dict[Any, tuple[float, float]] = {}
    for idx, comp in enumerate(components):
        sub = ordered_subgraph(graph, comp)
        if len(comp) == 1:
            local = {next(iter(comp)): np.zeros(2)}
        else:
            local = nx.kamada_kawai_layout(sub, weight=None, pos=nx.random_layout(sub, seed=42))
            scale = max(np.abs(np.array(list(local.values()))).max(), 1e-9)
            local = {n: p / scale for n, p in local.items()}
        row, col = divmod(idx, cols)
        cx, cy = col * 2.6, -row * 2.6
        for n, p in local.items():
            pos[n] = (cx + float(p[0]), cy + float(p[1]))
    return pos


def plot_heatmap(v: Variant, path: Path) -> None:
    """Ma trận jaccard giữa các thể loại. Một tông xanh, sắp theo support."""
    order = v.metrics.sort_values(["support", "item"], ascending=[False, True])["item"].tolist()
    matrix = nx.to_numpy_array(v.graph, nodelist=order, weight="jaccard", dtype=float)
    np.fill_diagonal(matrix, 1.0)

    fig, ax = plt.subplots(figsize=(10, 9))
    image = ax.imshow(matrix, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(order)), order, rotation=90)
    ax.set_yticks(range(len(order)), order)
    ax.set_title(f"Jaccard giữa các thể loại ({v.label}, sắp theo số game)")
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04, label="jaccard")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_top_tag_network(v: Variant, top_k: int, path: Path) -> None:
    """Mạng con gồm top_k tag theo strength, màu theo cụm của biến thể chính."""
    top_items = v.metrics.head(top_k)["item"].tolist()
    sub = ordered_subgraph(v.graph, top_items)
    sub.remove_nodes_from(list(nx.isolates(sub)))
    draw_network(
        sub,
        v.communities.best,
        title=f"Mạng {top_k} tag có strength cao nhất ({v.label}): màu theo cụm, cạnh theo jaccard",
        path=path,
        figsize=(14, 11),
        font_size=11,
    )


def plot_success_bars(v: Variant, baseline: float, title: str, path: Path) -> None:
    """Tỷ lệ success theo cụm, kèm khoảng tin cậy Wilson 95%. Một series, một màu."""
    df = v.outcomes.merge(v.community_df[["community", "top_items"]], on="community", how="left")
    df = df[df["games_labelled"] > 0].sort_values("success_rate", ascending=True)
    if df.empty:
        return
    names = []
    for c, items in zip(df["community"], df["top_items"], strict=True):
        head = ", ".join(str(items).split(", ")[:2])
        names.append(f"cụm {int(c)}: {head}")
    y = np.arange(len(df))
    rates = df["success_rate"].to_numpy()
    low = rates - df["success_ci_low"].to_numpy()
    high = df["success_ci_high"].to_numpy() - rates
    ci_top = df["success_ci_high"].to_numpy()

    fig, ax = plt.subplots(figsize=(10, max(4, 0.45 * len(df) + 1.8)))
    ax.barh(y, rates, color=SERIES_BLUE, height=0.6)
    ax.errorbar(rates, y, xerr=[low, high], fmt="none", ecolor="#0b0b0b", capsize=3, lw=1)
    ax.axvline(baseline, color=OTHER_GRAY, ls="--", lw=1)
    for yi, top, rate, n in zip(y, ci_top, rates, df["games_labelled"], strict=True):
        ax.text(top + 0.012, yi, f"{rate:.3f} (n={int(n)})", va="center", fontsize=8)
    ax.set_yticks(y, names, fontsize=8)
    ax.set_xlabel("tỷ lệ success trong số game có nhãn (khoảng tin cậy Wilson 95%)")
    ax.set_xlim(0, max(0.5, float(ci_top.max()) + 0.2))
    ax.set_title(f"{title}\nđường đứt: trung bình toàn bộ = {baseline:.3f}", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def robustness_tables(
    variants: list[Variant], main_name: str
) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """NMI giữa các cặp biến thể, và khớp cụm của biến thể chính với từng biến thể khác."""
    pairs = []
    for i, a in enumerate(variants):
        for b in variants[i + 1 :]:
            nmi, shared = cross_nmi(a.communities.best, b.communities.best)
            pairs.append(
                {
                    "biến thể A": a.label,
                    "biến thể B": b.label,
                    "số node chung": shared,
                    "NMI trên node chung": nmi,
                }
            )
    main = next(v for v in variants if v.name == main_name)
    matches = {}
    for other in variants:
        if other.name == main_name:
            continue
        support = dict(zip(main.metrics["item"], main.metrics["support"], strict=True))
        matches[other.label] = match_clusters(
            main.communities.best, other.communities.best, support=support
        )
    return pd.DataFrame(pairs), matches


def outcome_table(v: Variant, outcomes: pd.DataFrame) -> pd.DataFrame:
    df = outcomes.merge(v.community_df[["community", "top_items"]], on="community", how="left")
    out = pd.DataFrame(
        {
            "cụm": df["community"],
            "mục đại diện": df["top_items"].str.slice(0, 80),
            "game gán vào cụm": df["games_assigned"],
            "game có nhãn": df["games_labelled"],
            "success": df["success"],
            "tỷ lệ success [KTC 95%]": [
                "—" if np.isnan(r) else f"{r:.3f} [{lo:.3f}; {hi:.3f}]"
                for r, lo, hi in zip(
                    df["success_rate"], df["success_ci_low"], df["success_ci_high"], strict=True
                )
            ],
            "tỷ lệ failure": ["—" if np.isnan(r) else f"{r:.3f}" for r in df["failure_rate"]],
        }
    )
    return out


def build_report(
    results: dict[str, dict[str, Any]],
    cfg: dict[str, Any],
    population: int,
    label_counts: pd.Series,
    main_threshold: int,
    figures: list[str],
) -> str:
    net = cfg["network"]
    succ = cfg["analysis"]["success"]
    main_name = f"nguong_{main_threshold}"
    thresholds = ", ".join(str(t) for t in net["cut_thresholds"])

    lines = [
        "# Hướng 1: cấu trúc thể loại và tag",
        "",
        "Báo cáo này được sinh tự động bởi `scripts/network/analyze_network.py`. "
        "Nhận xét bằng văn bản nằm ở [nhan_xet.md](nhan_xet.md).",
        "",
        "## Cấu hình",
        "",
        f"- Số game của quần thể: {population:,}",
        "- Ba biến thể: **không cắt** (khong_cat), **ngưỡng 20 game** (nguong_20), "
        f"**ngưỡng 50 game** (nguong_50). Các ngưỡng số game đọc từ `network.cut_thresholds` "
        f"(hiện là {thresholds}).",
        f"- Biến thể chính cho biểu đồ và nhận xét: **ngưỡng {main_threshold} game**.",
        f"- Cạnh của các biến thể đã cắt: jaccard ≥ {net['edge_min_jaccard']}. "
        "Biến thể không cắt giữ mọi cạnh có ít nhất một game chung.",
        f"- Louvain: {net['louvain_seeds']} seed, độ phân giải {net['louvain_resolution']}. "
        "Trọng số cạnh là jaccard. Betweenness dùng khoảng cách 1/jaccard.",
        "",
        "## Nhãn thành công (hướng 4)",
        "",
        f"- Chỉ game có ít nhất {succ['min_reviews_label']} review được gán nhãn.",
        f"- **success**: thứ hạng tổng review trong năm phát hành ≥ top "
        f"{round((1 - succ['popularity_top_quantile']) * 100)}%, và cận dưới Wilson 95% "
        f"của tỷ lệ positive ≥ {succ['wilson_threshold']}.",
        f"- **failure**: thứ hạng ≤ bottom "
        f"{round(succ['failure_popularity_bottom_quantile'] * 100)}%, "
        f"hoặc tỷ lệ positive < {succ['failure_positive_ratio']}. "
        "Game thỏa cả hai thì tính là success.",
        "- **middle**: có nhãn nhưng không thuộc success hay failure.",
        "- Thứ hạng năm phát hành chỉ tính trên các game đã có nhãn.",
        "- Gán cụm: mỗi game vào cụm chứa nhiều tag nhất của nó. "
        "Hòa thì lấy cụm có số thứ tự nhỏ hơn. "
        "Game không có tag nào trong đồ thị không được gán.",
        "",
        "Phân bố nhãn trên toàn bộ game đủ điều kiện: "
        + ", ".join(f"{k} {v:,}" for k, v in label_counts.items())
        + ".",
        "",
    ]

    for item, title in (("genre", "Thể loại"), ("tag", "Tag")):
        block = results[item]
        variants: list[Variant] = block["variants"]
        lines += [f"## {title}", "", "### Tổng quan ba biến thể", ""]
        lines += [md_table(pd.DataFrame([summary_row(v) for v in variants])), ""]

        pairs_df, matches = robustness_tables(variants, main_name)
        lines += ["### Độ bền khi đổi ngưỡng", ""]
        lines += [
            "NMI trên node chung đo mức giống nhau giữa hai phân hoạch. Gần 1 là giống nhau.",
            "",
            md_table(pairs_df),
            "",
        ]
        for label, match_df in matches.items():
            lines += [
                f"Khớp cụm của biến thể chính (ngưỡng {main_threshold} game) với biến thể "
                f"**{label}**. Jaccard gần 1 nghĩa là cụm còn nguyên.",
                "",
                md_table(match_df),
                "",
            ]

        for v in variants:
            lines += [
                f"### {title}: {v.label}",
                "",
                f"#### Top {int(net['top_n'])} theo strength",
                "",
                md_table(
                    v.metrics.head(int(net["top_n"]))[
                        ["item", "support", "degree", "strength", "betweenness", "pagerank"]
                    ]
                ),
                "",
                "#### Cộng đồng (Louvain, bản tốt nhất theo modularity)",
                "",
                md_table(v.community_df),
                "",
                "#### Tỷ lệ thành công theo cụm (mỗi game vào một cụm)",
                "",
                f"Tỷ lệ success trung bình của các game có nhãn trong biến thể này: "
                f"{v.baseline:.3f}. P-value chi bình phương so sánh các cụm có ít nhất 100 game "
                f"có nhãn: {v.pvalue:.2e}.",
                "",
                md_table(outcome_table(v, v.outcomes)),
                "",
                "#### Tỷ lệ thành công theo cụm (game thuộc mọi cụm có tag của nó)",
                "",
                "Cách này cho cùng một game xuất hiện ở nhiều cụm, nên không kiểm định chi bình "
                "phương trên bảng này.",
                "",
                md_table(outcome_table(v, v.outcomes_any)),
                "",
            ]

    lines += ["## Biểu đồ", ""]
    lines += [f"![{name}](figures/{name})" for name in figures]
    lines += [
        "",
        "## Ghi chú đọc kết quả",
        "",
        "- Mục có support rất thấp (1 đến 4 game) có jaccard cao với các mục cùng game. "
        "Chúng dễ đứng đầu bảng strength mà không có ý nghĩa. Đó là lý do có biến thể đã cắt.",
        "- Cụm có ít game có nhãn cho tỷ lệ không chắc chắn. Xem cột khoảng tin cậy và n.",
        "- Đây là mô tả cấu trúc đồng xuất hiện và tương quan, không phải quan hệ nhân quả.",
        "- Dữ liệu chỉ gồm game còn trên Steam tại thời điểm thu thập (thiên lệch sống sót).",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    cfg = load_config()
    net = cfg["network"]
    succ = cfg["analysis"]["success"]
    seeds = list(range(int(net["louvain_seeds"])))
    resolution = float(net["louvain_resolution"])
    edge = float(net["edge_min_jaccard"])
    thresholds = [int(t) for t in net["cut_thresholds"]]
    main_threshold = int(net["main_threshold"])
    if main_threshold not in thresholds:
        print("main_threshold phải nằm trong cut_thresholds", file=sys.stderr)
        return 1

    games_path = PROCESSED / "games.parquet"
    if not games_path.is_file():
        print(
            "Thiếu bảng trung gian. Chạy scripts/network/extract_network_data.py trước.",
            file=sys.stderr,
        )
        return 1

    population = len(pd.read_parquet(games_path, columns=["app_id"]))
    pairs = {
        "genre": pd.read_parquet(PROCESSED / "game_genre.parquet"),
        "tag": pd.read_parquet(PROCESSED / "game_tag.parquet"),
    }

    print("Gắn nhãn thành công cho game...", flush=True)
    labels = compute_labels(
        load_review_frame(STATE_DB),
        min_reviews=int(succ["min_reviews_label"]),
        top_quantile=float(succ["popularity_top_quantile"]),
        bottom_quantile=float(succ["failure_popularity_bottom_quantile"]),
        wilson_threshold=float(succ["wilson_threshold"]),
        failure_positive_ratio=float(succ["failure_positive_ratio"]),
    )
    PROCESSED.mkdir(parents=True, exist_ok=True)
    labels.to_parquet(PROCESSED / "game_labels.parquet", index=False)
    label_counts = labels["label"].value_counts()
    print(f"  nhãn: {dict(label_counts)}", flush=True)

    print(f"Quần thể: {population:,} game")
    results: dict[str, dict[str, Any]] = {}
    for item in ("genre", "tag"):
        variants: list[Variant] = []
        for name, label, params in variant_specs(thresholds, edge):
            print(f"Dựng đồ thị {item} ({label})...", flush=True)
            v = run_variant(
                pairs[item], item, name, label, population, params, seeds, resolution, labels
            )
            print(
                f"  {v.graph.number_of_nodes()} node, {v.graph.number_of_edges()} cạnh, "
                f"{len(v.communities.best)} cụm, NMI {v.communities.stability_nmi:.3f}, "
                f"success trung bình {v.baseline:.3f}",
                flush=True,
            )
            save_variant(v)
            variants.append(v)
        results[item] = {"variants": variants}

    FIGURES.mkdir(parents=True, exist_ok=True)
    main_name = f"nguong_{main_threshold}"
    genre_main = next(v for v in results["genre"]["variants"] if v.name == main_name)
    genre_full = next(v for v in results["genre"]["variants"] if v.name == "khong_cat")
    tag_main = next(v for v in results["tag"]["variants"] if v.name == main_name)

    figures = [
        "heatmap_the_loai.png",
        f"mang_the_loai_{main_name}.png",
        "mang_tag_top50.png",
        "thanh_cong_theo_cum_tag.png",
        "thanh_cong_theo_cum_the_loai.png",
    ]
    plot_heatmap(genre_full, FIGURES / figures[0])
    draw_network(
        genre_main.graph,
        genre_main.communities.best,
        title=f"Mạng thể loại ({genre_main.label}): màu theo cụm, cạnh theo jaccard",
        path=FIGURES / figures[1],
        figsize=(12, 9),
        font_size=14,
    )
    plot_top_tag_network(tag_main, 50, FIGURES / figures[2])
    plot_success_bars(
        tag_main,
        tag_main.baseline,
        f"Tỷ lệ success theo cụm tag ({tag_main.label})",
        FIGURES / figures[3],
    )
    plot_success_bars(
        genre_main,
        genre_main.baseline,
        f"Tỷ lệ success theo cụm thể loại ({genre_main.label})",
        FIGURES / figures[4],
    )

    REPORT.mkdir(parents=True, exist_ok=True)
    text = build_report(results, cfg, population, label_counts, main_threshold, figures)
    (REPORT / "ket_qua.md").write_text(text, encoding="utf-8")
    print(f"Ghi báo cáo: {REPORT / 'ket_qua.md'}")
    print(f"Ghi biểu đồ: {FIGURES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
