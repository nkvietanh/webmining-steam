"""Đọc lại từ raw SteamSpy và Steam Store hai trường cho mô hình (hướng 4).

- discount_pct: phần trăm giảm giá trong trường `discount` của SteamSpy (snapshot lúc thu thập).
- has_mac, has_linux: cờ nền tảng lấy từ `platforms` của store raw.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

import pandas as pd

STORE_PLATFORM_FLAGS = {"has_mac": "mac", "has_linux": "steamos_linux"}


def _load(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def parse_discount(steamspy: dict[str, Any]) -> int:
    """Trả về phần trăm giảm giá (0–100). Giá trị rỗng hoặc không đọc được được coi là 0."""
    raw = steamspy.get("discount")
    try:
        return int(raw or 0)
    except (TypeError, ValueError):
        return 0


def parse_platforms(store_item: dict[str, Any]) -> dict[str, bool]:
    """Cờ nền tảng từ phản hồi store. Store không có `platforms` thì mọi cờ là False."""
    platforms = store_item.get("platforms") or {}
    return {name: bool(platforms.get(key)) for name, key in STORE_PLATFORM_FLAGS.items()}


def extract_raw_fields(
    app_ids: list[int],
    steamspy_dir: Path,
    store_dir: Path,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Đọc raw cho từng app_id, trả về bảng và số liệu tóm tắt (thiếu file, không thành công)."""
    rows = []
    missing_steamspy = 0
    missing_store = 0
    store_not_success = 0
    for app_id in app_ids:
        spy = _load(steamspy_dir / f"{app_id}.json.gz")
        if spy is None:
            missing_steamspy += 1
            discount = None
        else:
            discount = parse_discount(spy)

        store = _load(store_dir / f"{app_id}.json.gz")
        if store is None:
            missing_store += 1
            flags = {name: None for name in STORE_PLATFORM_FLAGS}
        elif store.get("success") not in (True, 1):
            store_not_success += 1
            flags = {name: None for name in STORE_PLATFORM_FLAGS}
        else:
            flags = parse_platforms(store)

        rows.append({"app_id": app_id, "discount_pct": discount, **flags})

    frame = pd.DataFrame(rows)
    frame = frame.astype(
        {"discount_pct": "Int64", "has_mac": "boolean", "has_linux": "boolean"}
    )
    summary = {
        "games": len(app_ids),
        "missing_steamspy": missing_steamspy,
        "missing_store": missing_store,
        "store_not_success": store_not_success,
    }
    return frame, summary
