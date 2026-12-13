from __future__ import annotations

import gzip
import json
from pathlib import Path

import pandas as pd

from webmining.ml.raw_fields import extract_raw_fields, parse_discount, parse_platforms


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(data, fh)


def test_parse_discount_handles_string_and_missing() -> None:
    assert parse_discount({"discount": "25"}) == 25
    assert parse_discount({"discount": "0"}) == 0
    assert parse_discount({"discount": ""}) == 0
    assert parse_discount({}) == 0
    assert parse_discount({"discount": "abc"}) == 0


def test_parse_platforms_maps_store_keys() -> None:
    item = {"platforms": {"windows": True, "mac": False, "steamos_linux": True}}
    assert parse_platforms(item) == {"has_mac": False, "has_linux": True}
    assert parse_platforms({}) == {"has_mac": False, "has_linux": False}


def test_extract_raw_fields_counts_missing(tmp_path: Path) -> None:
    spy = tmp_path / "steamspy"
    store = tmp_path / "store"
    _write(spy / "1.json.gz", {"discount": "10"})
    _write(store / "1.json.gz", {"success": 1, "platforms": {"mac": True}})
    _write(spy / "2.json.gz", {"discount": "0"})
    _write(store / "2.json.gz", {"success": 0, "platforms": {"steamos_linux": True}})

    frame, summary = extract_raw_fields([1, 2, 3], spy, store)

    assert len(frame) == 3
    row1 = frame.set_index("app_id").loc[1]
    assert row1["discount_pct"] == 10
    assert row1["has_mac"] and not row1["has_linux"]
    row2 = frame.set_index("app_id").loc[2]
    assert row2["discount_pct"] == 0
    assert pd.isna(row2["has_mac"]) and pd.isna(row2["has_linux"])
    row3 = frame.set_index("app_id").loc[3]
    assert pd.isna(row3["discount_pct"])
    assert pd.isna(row3["has_mac"])
    assert summary == {
        "games": 3,
        "missing_steamspy": 1,
        "missing_store": 1,
        "store_not_success": 1,
    }
