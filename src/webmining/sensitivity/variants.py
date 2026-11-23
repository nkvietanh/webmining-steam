"""Các biến thể định nghĩa nhãn dùng cho kiểm tra độ nhạy."""

from __future__ import annotations

from itertools import product

RANK_POPULATIONS = ("labelled", "eligible")
CONFLICTS = ("failure", "success")
WILSON_THRESHOLDS = (0.75, 0.80, 0.85)

DEFAULT = ("labelled", "failure", 0.80)


def label_variants() -> list[dict]:
    """12 biến thể = 2 quần thể xếp hạng × 2 thứ tự ưu tiên × 3 ngưỡng Wilson."""
    out = []
    for rank, conflict, wilson in product(RANK_POPULATIONS, CONFLICTS, WILSON_THRESHOLDS):
        out.append(
            {
                "id": f"{rank}|{conflict}|w{wilson:.2f}",
                "rank_population": rank,
                "conflict": conflict,
                "wilson_threshold": wilson,
                "is_default": (rank, conflict, wilson) == DEFAULT,
            }
        )
    return out
