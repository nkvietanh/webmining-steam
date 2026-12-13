"""Đường dẫn chuẩn của dự án. Mọi script dùng module này thay vì tự tính ROOT."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW_REVIEWS = DATA / "raw" / "reviews"
RAW_STEAMSPY = DATA / "raw" / "steamspy"
STATE_DB = DATA / "state.sqlite"
PROCESSED = DATA / "processed"
NETWORK_DIR = PROCESSED / "network"
TEXT_DIR = PROCESSED / "text"
BEHAVIOUR_DIR = PROCESSED / "behaviour"
SENSITIVITY_DIR = PROCESSED / "sensitivity"
ML_DIR = PROCESSED / "ml"
RAW_STORE = DATA / "raw" / "store"
LABELS_PARQUET = NETWORK_DIR / "game_labels.parquet"
REPORT = ROOT / "report"
SENSITIVITY_REPORT = REPORT / "sensitivity"
