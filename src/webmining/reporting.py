"""Hàm dùng chung cho báo cáo tự sinh: bảng markdown và định dạng số."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


def fmt_number(value: object, digits: int = 3) -> str:
    """Định dạng số dùng dấu chấm thập phân. Số rất nhỏ (p-value) dùng ký hiệu khoa học."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    if isinstance(value, (bool, np.bool_)):
        return "có" if value else "không"
    if isinstance(value, (float, np.floating)):
        v = float(value)
        if v != 0 and abs(v) < 0.001:
            return f"{v:.2e}"
        return f"{v:.{digits}f}"
    return str(value).replace("|", "\\|")


def md_table(df: pd.DataFrame, digits: int = 3) -> str:
    """Bảng markdown từ DataFrame. Trả về thông báo nếu bảng rỗng."""
    if df.empty:
        return "_(không có dữ liệu)_"
    header = "| " + " | ".join(str(c) for c in df.columns) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    lines = [header, sep]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join(fmt_number(v, digits) for v in row) + " |")
    return "\n".join(lines)
