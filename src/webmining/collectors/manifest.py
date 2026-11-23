"""Manifest của raw store (tiêu chí G3, blueprint mục 17.3).

Ghi: số file, số bản ghi, ngày snapshot, thời điểm tạo, phiên bản dự án, và mã băm của mã nguồn
và cấu hình. Repo không dùng git nên mã băm thay cho commit hash.
Manifest được tính lại từ dữ liệu trên đĩa và trạng thái SQLite, không tin số đếm cũ.
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from webmining.collectors.state import CrawlState
from webmining.paths import ROOT


def project_version(root: Path = ROOT) -> str:
    with (root / "pyproject.toml").open("rb") as f:
        return tomllib.load(f)["project"]["version"]


def _hash_files(files: list[Path], root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def code_sha256(root: Path = ROOT) -> str:
    """Băm toàn bộ mã Python trong src/ (không tính __pycache__)."""
    files = [p for p in (root / "src").rglob("*.py") if "__pycache__" not in p.parts]
    return _hash_files(files, root)


def config_sha256(root: Path = ROOT) -> str:
    """Băm toàn bộ file cấu hình YAML trong configs/."""
    return _hash_files(list((root / "configs").glob("*.yaml")), root)


def _count(directory: Path, pattern: str) -> int:
    if not directory.exists():
        return 0
    return sum(1 for p in directory.rglob(pattern) if p.is_file())


def build_manifest(
    state: CrawlState, data_dir: Path, cfg: dict[str, Any], root: Path = ROOT
) -> dict[str, Any]:
    raw = data_dir / "raw"
    store_files = _count(raw / "store", "*.json.gz")
    review_pages = _count(raw / "reviews", "p*.json.gz")
    spy_files = _count(raw / "steamspy", "*.json.gz")
    review_apps, reviews_saved = state.review_totals()
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "project_version": project_version(root),
        "code_sha256": code_sha256(root),
        "config_sha256": config_sha256(root),
        "snapshot_date": cfg["sampling"]["snapshot_date"],
        "frame": {
            "app_ids": state.frame_count(),
            "sample_n": int(state.get_meta("frame_sample_n") or 0),
        },
        "store": {
            "files": store_files,
            "records": store_files,
            "task_status": state.stage_counts("store"),
            "eligible_games": state.eligible_count(),
        },
        "reviews": {
            "apps_with_progress": review_apps,
            "page_files": review_pages,
            "records": reviews_saved,
            "task_status": state.stage_counts("reviews"),
        },
        "steamspy": {
            "files": spy_files,
            "records": spy_files,
            "task_status": state.stage_counts("steamspy"),
        },
    }


def write_manifest(data_dir: Path, manifest: dict[str, Any]) -> Path:
    path = data_dir / "manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
