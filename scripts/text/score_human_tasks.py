"""Chấm độ đồng thuận cho hai việc người đọc đã điền (hướng 2).

- Mã hóa lỗi VADER: Cohen's kappa giữa nhom_loi_A và nhom_loi_B.
- Đặt tên chủ đề: xuất cặp tên của hai thành viên ra CSV để thảo luận (không chấm tự động).

Đầu ra (data/processed/text/human/): codebook_agreement.json, topic_names_compare.csv
Cách dùng: uv run python scripts/text/score_human_tasks.py
"""

from __future__ import annotations

import json
import sys

import pandas as pd
from sklearn.metrics import cohen_kappa_score

from webmining.paths import TEXT_DIR

HUMAN = TEXT_DIR / "human"


def main() -> int:
    codebook_path = HUMAN / "vader_error_codebook.csv"
    naming_path = HUMAN / "topic_naming_sample.csv"
    if not codebook_path.is_file() or not naming_path.is_file():
        print("Chưa có file đã điền. Chạy scripts/text/make_human_tasks.py trước.", file=sys.stderr)
        return 1

    cb = pd.read_csv(codebook_path).fillna("")
    filled = cb[(cb["nhom_loi_A"] != "") & (cb["nhom_loi_B"] != "")]
    result = {"coded": int(len(filled)), "total": int(len(cb))}
    if len(filled) >= 2:
        result["kappa"] = float(cohen_kappa_score(filled["nhom_loi_A"], filled["nhom_loi_B"]))
        result["agreement"] = float((filled["nhom_loi_A"] == filled["nhom_loi_B"]).mean())
    (HUMAN / "codebook_agreement.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

    names = pd.read_csv(naming_path).fillna("")
    per_topic = (
        names[(names["ten_thanh_vien_A"] != "") | (names["ten_thanh_vien_B"] != "")]
        .groupby("chu_de")
        .agg(
            ten_A=("ten_thanh_vien_A", lambda s: " | ".join(x for x in s if x)),
            ten_B=("ten_thanh_vien_B", lambda s: " | ".join(x for x in s if x)),
        )
        .reset_index()
    )
    per_topic.to_csv(HUMAN / "topic_names_compare.csv", index=False)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
