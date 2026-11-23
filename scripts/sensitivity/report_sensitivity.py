"""Viết báo cáo độ nhạy: kết luận nào giữ nguyên khi đổi định nghĩa nhãn.

Đầu vào: data/processed/sensitivity/variant_results.csv, variant_counts.csv.
Đầu ra: report/sensitivity/ket_qua.md

Cách dùng: uv run python scripts/sensitivity/report_sensitivity.py
"""

from __future__ import annotations

import sys

import pandas as pd

from webmining.paths import SENSITIVITY_DIR, SENSITIVITY_REPORT
from webmining.reporting import md_table
from webmining.sensitivity.variants import label_variants


def _get(res: pd.DataFrame, variant: str, metric: str) -> float:
    row = res[(res["variant"] == variant) & (res["metric"] == metric)]
    return float(row["value"].iloc[0]) if len(row) else float("nan")


def main() -> int:
    res_path = SENSITIVITY_DIR / "variant_results.csv"
    counts_path = SENSITIVITY_DIR / "variant_counts.csv"
    if not res_path.is_file():
        print("Thiếu variant_results.csv. Chạy run_sensitivity.py trước.", file=sys.stderr)
        return 1
    res = pd.read_csv(res_path)
    counts = pd.read_csv(counts_path).set_index("variant")
    variants = label_variants()
    default = next(v["id"] for v in variants if v["is_default"])

    # Bảng 1: các biến thể
    meta_rows = []
    for v in variants:
        meta_rows.append(
            {
                "biến thể": v["id"] + (" (mặc định)" if v["is_default"] else ""),
                "quần thể xếp hạng": "có nhãn"
                if v["rank_population"] == "labelled"
                else "mọi game đủ điều kiện",
                "ưu tiên khi xung đột": "failure" if v["conflict"] == "failure" else "success",
                "Wilson": f"{v['wilson_threshold']:.2f}",
                "success": f"{int(counts.loc[v['id'], 'n_success']):,}",
                "failure": f"{int(counts.loc[v['id'], 'n_failure']):,}",
            }
        )
    meta = pd.DataFrame(meta_rows)

    # Bảng 2: kết luận và đánh giá giữ nguyên hay đổi so với mặc định
    claims = []
    for v in variants:
        vid = v["id"]
        claims.append(
            (
                "H1: cụm tag có tỷ lệ success khác biệt (hoán vị p < 0,05)",
                vid,
                _get(res, vid, "p_perm_spread") < 0.05,
            )
        )
    for v in variants:
        vid = v["id"]
        claims.append(
            (
                "H2: chủ đề 1 nghiêng về failure (p Holm < 0,05, chênh lệch < 0)",
                vid,
                _get(res, vid, "topic_1_diff") < 0 and _get(res, vid, "topic_1_p_holm") < 0.05,
            )
        )
    for v in variants:
        vid = v["id"]
        gap = _get(res, vid, "vader_accuracy") - _get(res, vid, "vader_baseline")
        claims.append(
            (
                "H2: VADER không vượt baseline đoán lớp đa số (độ chính xác − baseline < 0,01)",
                vid,
                gap < 0.01,
            )
        )
    for v in variants:
        vid = v["id"]
        hi = _get(res, vid, "matched_log_words_ci_high")
        claims.append(("H3: review success ngắn hơn sau so khớp (KTC không chứa 0)", vid, hi < 0))
    for v in variants:
        vid = v["id"]
        hi = _get(res, vid, "matched_log_votes_up_ci_high")
        claims.append(("H3: ít vote hữu ích hơn sau so khớp (KTC không chứa 0)", vid, hi < 0))
    for v in variants:
        vid = v["id"]
        lo = _get(res, vid, "matched_log_hours_at_review_ci_low")
        hi = _get(res, vid, "matched_log_hours_at_review_ci_high")
        claims.append(
            (
                "H3: giờ chơi lúc viết review không khác biệt có ý nghĩa sau so khớp (KTC chứa 0)",
                vid,
                lo <= 0 <= hi,
            )
        )
    for v in variants:
        vid = v["id"]
        lo = _get(res, vid, "matched_log_author_reviews_ci_low")
        claims.append(
            (
                "H3: người viết success có nhiều review hơn sau so khớp (KTC không chứa 0)",
                vid,
                lo > 0,
            )
        )

    names = []
    for c, _, _ in claims:
        if c not in names:
            names.append(c)
    baseline_ok = {}
    for c, vid, ok in claims:
        baseline_ok[(c, vid)] = bool(ok)
    rows = []
    for c in names:
        row = {"kết luận": c}
        for v in variants:
            vid = v["id"]
            ok = baseline_ok[(c, vid)]
            row[v["id"]] = "có" if ok else "không"
        rows.append(row)
    claim_df = pd.DataFrame(rows)

    # Đếm số biến thể giữ nguyên kết luận mặc định
    stable_rows = []
    for c in names:
        base_val = baseline_ok[(c, default)]
        same = sum(baseline_ok[(c, v["id"])] == base_val for v in variants)
        stable_rows.append(
            {
                "kết luận": c,
                "kết quả mặc định": "có" if base_val else "không",
                "số biến thể (trên 12) giữ nguyên": same,
            }
        )
    stable = pd.DataFrame(stable_rows)

    # Bảng 3: chỉ số chính theo biến thể
    key_rows = []
    for v in variants:
        vid = v["id"]
        key_rows.append(
            {
                "biến thể": vid,
                "tỷ lệ success nền": f"{_get(res, vid, 'baseline_success'):.3f}",
                "độ chênh cụm": f"{_get(res, vid, 'spread_max_min'):.3f}",
                "p hoán vị": f"{_get(res, vid, 'p_perm_spread'):.3f}",
                "chênh chủ đề 1": f"{_get(res, vid, 'topic_1_diff'):.3f}",
                "VADER − baseline": f"{_get(res, vid, 'vader_accuracy') - _get(res, vid, 'vader_baseline'):.3f}",
                "so khớp: từ": f"{_get(res, vid, 'matched_log_words'):.3f}",
                "so khớp: vote": f"{_get(res, vid, 'matched_log_votes_up'):.3f}",
                "so khớp: giờ chơi": f"{_get(res, vid, 'matched_log_hours_at_review'):.3f}",
            }
        )
    keys = pd.DataFrame(key_rows)

    SENSITIVITY_REPORT.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Kiểm tra độ nhạy với định nghĩa nhãn",
        "",
        "Báo cáo này được sinh tự động bởi `scripts/sensitivity/report_sensitivity.py`.",
        "",
        "## 1. Mục đích",
        "",
        "Nhãn success và failure được suy ra từ một định nghĩa do nhóm chọn. Mục này kiểm tra xem các "
        "kết luận của ba hướng có còn đúng khi đổi định nghĩa hay không. Ba lựa chọn được đổi: quần thể "
        "xếp hạng (chỉ game có nhãn hay mọi game đủ điều kiện), thứ tự ưu tiên khi xung đột, và ngưỡng "
        "Wilson (0,75, 0,80, 0,85). Tổng cộng 12 biến thể, biến thể mặc định là quần thể có nhãn, "
        "failure ưu tiên, Wilson 0,80.",
        "",
        "## 2. Các biến thể",
        "",
        md_table(meta),
        "",
        "**Ghi chú về thứ tự ưu tiên:** hai thứ tự cho nhãn giống hệt nhau. Lý do: điều kiện failure "
        "(bottom 25% hoặc tỷ lệ positive < 0,50) và điều kiện success (top 25% và Wilson ≥ 0,80) không thể "
        "cùng đúng cho một game. Vì vậy quy tắc ưu tiên không ảnh hưởng nhãn; biến thể này được giữ để "
        "chứng minh điều đó trên dữ liệu.",
        "",
        "## 3. Kết luận có giữ nguyên không",
        "",
        'Mỗi dòng là một kết luận, mỗi cột là một biến thể. "có" nghĩa là kết luận đúng ở biến thể đó.',
        "",
        md_table(stable),
        "",
        md_table(claim_df),
        "",
        "## 4. Chỉ số chính theo biến thể",
        "",
        md_table(keys),
        "",
        "## 5. Đọc kết quả",
        "",
        "- Quần thể xếp hạng là yếu tố ảnh hưởng lớn nhất: tỷ lệ success nền đổi từ khoảng 0,17 lên khoảng "
        "0,38, và cụm tag thấp nhất thay đổi. Kết luận về cụm tag phụ thuộc vào quần thể.",
        "- Chủ đề 1 nghiêng về failure và VADER không vượt baseline ở mọi biến thể.",
        "- Độ dài và số vote hữu ích của review success thấp hơn sau so khớp ở mọi biến thể. Người viết "
        "success có nhiều review hơn. Giờ chơi không có khác biệt ổn định.",
        "",
        "## 6. Hạn chế",
        "",
        "- Các biến thể dùng chung một tập review (đã dựng từ mọi game có thể thuộc nhóm so sánh), nên không "
        "kiểm tra được ảnh hưởng của việc đưa thêm game mới vào ngoài tập này.",
        "- Chủ đề NMF và VADER được tính một lần trên tập chung; chỉ đổi nhóm, không dựng lại chủ đề.",
        "- Khoảng tin cậy hướng 3 là bootstrap theo game với 200 lần lặp; p hoán vị hướng 1 dùng 300 hoán vị.",
        "",
    ]
    (SENSITIVITY_REPORT / "ket_qua.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Ghi {SENSITIVITY_REPORT / 'ket_qua.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
