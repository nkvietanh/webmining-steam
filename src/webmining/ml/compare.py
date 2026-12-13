"""Gộp kết quả test của các mô hình thành một bảng so sánh (hướng 4, Phần 4)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from webmining.ml.evaluate import METRICS

# Thứ tự hiển thị: cơ sở trước, rồi ba mô hình.
MODEL_NAMES: tuple[str, ...] = (
    "baseline/prior",
    "baseline/year",
    "logreg",
    "random_forest",
    "gradient_boosting",
)

LABELS = {
    "baseline/prior": "Cơ sở: tỷ lệ train",
    "baseline/year": "Cơ sở: chỉ năm",
    "logreg": "Hồi quy logistic",
    "random_forest": "Rừng ngẫu nhiên",
    "gradient_boosting": "Tăng cường gradient",
}


def load_comparison(ml_dir: Path) -> pd.DataFrame:
    """Đọc test_metrics.json của từng mô hình. Mô hình chưa chạy được ghi là thiếu."""
    rows = []
    for name in MODEL_NAMES:
        path = ml_dir / name / "test_metrics.json"
        if not path.is_file():
            rows.append({"mô hình": LABELS[name], "tên": name, "đã chạy": False})
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        row = {"mô hình": LABELS[name], "tên": name, "đã chạy": True}
        for m in METRICS:
            row[m] = payload["metrics"][m]
            row[f"{m}_lo"], row[f"{m}_hi"] = payload["bootstrap_ci"][m]
        row["n_test"] = payload["metrics"]["n"]
        rows.append(row)
    return pd.DataFrame(rows)


def _vn(value: float, digits: int = 3) -> str:
    if value != value:
        return "—"
    return f"{value:.{digits}f}".replace(".", ",")


def write_comparison(df: pd.DataFrame, csv_path: Path, report_path: Path) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(csv_path, index=False)

    lines = [
        "# So sánh các mô hình trên tập test",
        "",
        "File này do `src/webmining/ml/compare.py` sinh ra. Không sửa tay.",
        "",
        "Ngưỡng 0,5. Khoảng tin cậy 95% bằng bootstrap theo game trên tập test.",
        "",
        "| Mô hình | AUC | KTC AUC | F1 | KTC F1 | Độ chính xác | KTC độ chính xác |",
        "|---|---|---|---|---|---|---|",
    ]
    for _, r in df.iterrows():
        if not r["đã chạy"]:
            lines.append(f"| {r['mô hình']} | chưa chạy | | | | | |")
            continue
        lines.append(
            f"| {r['mô hình']} | {_vn(r['auc'])} | [{_vn(r['auc_lo'])}; {_vn(r['auc_hi'])}] | "
            f"{_vn(r['f1'])} | [{_vn(r['f1_lo'])}; {_vn(r['f1_hi'])}] | "
            f"{_vn(r['accuracy'])} | [{_vn(r['accuracy_lo'])}; {_vn(r['accuracy_hi'])}] |"
        )
    lines += [
        "",
        "Đọc bảng: một mô hình chỉ đáng kể nếu AUC hơn hẳn cơ sở \"chỉ năm\", và khoảng tin cậy "
        "không chồng lên cơ sở. Phần 6 kiểm tra điều này bằng so sánh ghép cặp.",
        "",
    ]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")
