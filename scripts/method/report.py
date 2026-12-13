"""Sinh report/method/ket_qua.md từ các file đầu ra hướng 5. Không chạy lại thực nghiệm.

Cách dùng (từ thư mục gốc dự án, sau khi đã chạy các bước 1–5):
  uv run python scripts/method/report.py
"""

# ruff: noqa: E501
from __future__ import annotations

import json
import sys

import pandas as pd

from webmining.ml.logbox import banner, kv, ok, warn
from webmining.paths import PROCESSED, REPORT

METHOD = PROCESSED / "method"
OUT = REPORT / "method" / "ket_qua.md"


def _vn(x: float, d: int = 3) -> str:
    if x != x:
        return "—"
    return f"{x:.{d}f}".replace(".", ",")


def _int(n: int) -> str:
    """Số nguyên với dấu chấm phân cách hàng nghìn, theo kiểu Việt Nam."""
    return f"{int(n):,}".replace(",", ".")


def _ci(lo: float, hi: float) -> str:
    return f"[{_vn(lo)}; {_vn(hi)}]"


def _read(name: str) -> pd.DataFrame | None:
    path = METHOD / name
    return pd.read_csv(path) if path.is_file() else None


def build() -> str | None:
    required = ["results.csv", "subgroups.csv", "sensitivity.csv", "importance.csv",
                "cv_stats.json", "history_stats.json", "publisher_stats.json",
                "sensitivity.json", "experiment.json"]
    missing = [f for f in required if not (METHOD / f).is_file()]
    if missing:
        warn(f"Missing: {', '.join(missing)}")
        return None

    results = _read("results.csv")
    subs = _read("subgroups.csv")
    sens = _read("sensitivity.csv")
    imp = _read("importance.csv")
    cv = json.loads((METHOD / "cv_stats.json").read_text(encoding="utf-8"))
    hist = json.loads((METHOD / "history_stats.json").read_text(encoding="utf-8"))
    pub = json.loads((METHOD / "publisher_stats.json").read_text(encoding="utf-8"))
    sj = json.loads((METHOD / "sensitivity.json").read_text(encoding="utf-8"))
    exp = json.loads((METHOD / "experiment.json").read_text(encoding="utf-8"))

    L: list[str] = [
        "# Kết quả: đề xuất lịch sử nhà phát hành (hướng 5)",
        "",
        "File này do `scripts/method/report.py` sinh ra từ `data/processed/method/`. Không sửa tay.",
        "",
        "## Bước 1: nhà phát hành và độ phủ",
        "",
        f"- Game có nhãn: {_int(pub['games'])}. Không có nhà phát hành: {_int(pub['games_without_publisher'])}.",
        f"- Tên nhà phát hành khác nhau: {_int(pub['raw_distinct_publishers'])} trước chuẩn hóa, "
        f"{_int(pub['normalized_distinct_publishers'])} sau chuẩn hóa.",
        f"- Tập test có nhà phát hành đã xuất hiện trong train: {_int(pub['test_games_publisher_seen_in_train'])} "
        f"trên {_int(pub['test_games_with_publisher'])} game.",
        "",
        "## Bước 2: đặc trưng lịch sử",
        "",
        f"k = {hist['k']:g}, L = {hist['lag']}, prior (train) = {_vn(hist['prior'], 4)}.",
        "",
        "| Tập | Số game | Có lịch sử | Tỷ lệ |",
        "|---|---|---|---|",
    ]
    for name, c in hist["coverage"].items():
        L.append(f"| {name} | {_int(c['games'])} | {_int(c['covered'])} | {_vn(c['share'])} |")
    L += [
        "",
        f"AUC của đặc trưng trên train (game có lịch sử, không fit): {_vn(hist['train_auc_covered'], 4)}.",
        "",
        "## Bước 3: CV trên train (KFold phân tầng)",
        "",
        f"- AUC trung bình không có lịch sử: {_vn(cv['mean_auc_without_history'])}.",
        f"- AUC trung bình có lịch sử: {_vn(cv['mean_auc_with_history'])}.",
        f"- Hiệu ghép cặp trung bình: {_vn(cv['mean_paired_diff'])}, độ lệch chuẩn giữa fold {_vn(cv['sd_paired_diff'])}.",
        f"- Tỷ lệ fold kiểm định có lịch sử với GroupKFold theo nhà phát hành: "
        f"{', '.join(_vn(x) for x in cv['group_coverage_per_fold'])}.",
        "",
        "## Bước 4: thực nghiệm chính trên tập test",
        "",
        "| Mô hình | AUC | F1 | Độ chính xác |",
        "|---|---|---|---|",
    ]
    for r in results.itertuples(index=False):
        L.append(f"| {r.model} | {_vn(r.auc)} | {_vn(r.f1)} | {_vn(r.accuracy)} |")
    d = exp["diff_vs_gbm"]
    y = exp["diff_vs_year"]
    pl = exp["placebo_diff_vs_gbm"]
    L += [
        "",
        "| Hiệu AUC ghép cặp | Hiệu | KTC 95% |",
        "|---|---|---|",
        f"| đề xuất − GBM hướng 4 (đặt trước) | {_vn(d['diff'])} | {_ci(d['lo'], d['hi'])} |",
        f"| đề xuất − chỉ năm | {_vn(y['diff'])} | {_ci(y['lo'], y['hi'])} |",
        f"| placebo − GBM hướng 4 | {_vn(pl['diff'])} | {_ci(pl['lo'], pl['hi'])} |",
        "",
        f"Quy tắc đặt trước: **{exp['verdict']}**.",
        "",
        "### Theo nhóm có và không có lịch sử",
        "",
        "| Nhóm | n | AUC đề xuất | AUC hướng 4 | Hiệu | KTC 95% |",
        "|---|---|---|---|---|---|",
    ]
    for r in subs.itertuples(index=False):
        L.append(f"| {r.group} | {_int(r.n)} | {_vn(r.auc_proposed)} | {_vn(r.auc_base)} | "
                 f"{_vn(r.diff)} | {_ci(r.diff_lo, r.diff_hi)} |")
    L += [
        "",
        "## Bước 5: độ nhạy, độ quan trọng và Brier",
        "",
        "| Biến thể | AUC | Hiệu | KTC 95% | Hiệu (có lịch sử) | Hiệu (không có lịch sử) | Brier |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in sens.itertuples(index=False):
        L.append(
            f"| {r.variant} | {_vn(r.auc)} | {_vn(r.diff)} | {_ci(r.diff_lo, r.diff_hi)} | "
            f"{_vn(r.covered_diff)} | {_vn(r.uncovered_diff)} {_ci(r.uncovered_lo, r.uncovered_hi)} | "
            f"{_vn(r.brier)} |"
        )
    L += [
        "",
        f"Brier của đề xuất (mặc định): {_vn(sj['brier_proposed_default'])}; của GBM hướng 4: "
        f"{_vn(sj['brier_gbm_huong4'])}.",
        "",
        "| Nhóm đặc trưng | Mức giảm AUC | Độ lệch chuẩn |",
        "|---|---|---|",
    ]
    for r in imp.itertuples(index=False):
        L.append(f"| {r.group} | {_vn(r.auc_drop_mean, 4)} | {_vn(r.auc_drop_std, 4)} |")
    o = sj["outcome_rates"]
    L += [
        "",
        "## Tỷ lệ success theo nhóm có lịch sử",
        "",
        "| Nhóm | Train | Test |",
        "|---|---|---|",
        f"| Có lịch sử | {_vn(o['train_success_covered'])} | {_vn(o['test_success_covered'])} |",
        f"| Không có lịch sử | {_vn(o['train_success_uncovered'])} | {_vn(o['test_success_uncovered'])} |",
        "",
        "Nguồn số liệu: `data/processed/method/`. Báo cáo viết tay và kết luận nằm trong "
        "`report/method/nhan_xet.md`.",
        "",
    ]
    return "\n".join(L)


def main() -> int:
    banner("METHOD · REPORT · ket_qua.md")
    text = build()
    if text is None:
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    kv([("report", OUT)])
    ok("Done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
