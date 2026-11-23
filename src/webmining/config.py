"""Đọc và kiểm tra file cấu hình YAML của dự án."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "configs" / "default.yaml"

REQUIRED_SECTIONS = ("project", "steam", "reviews", "sampling", "analysis")


def load_config(path: Path | str = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """Đọc file YAML và kiểm tra các mục bắt buộc có mặt.

    Raises:
        FileNotFoundError: không tìm thấy file cấu hình.
        ValueError: thiếu mục bắt buộc hoặc file rỗng.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file cấu hình: {path}")

    with path.open(encoding="utf-8") as f:
        config = yaml.safe_load(f)

    if not isinstance(config, dict):
        raise ValueError(f"File cấu hình rỗng hoặc sai định dạng: {path}")

    missing = [key for key in REQUIRED_SECTIONS if key not in config]
    if missing:
        raise ValueError(f"Thiếu mục cấu hình bắt buộc: {', '.join(missing)}")

    return config
