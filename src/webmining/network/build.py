"""Trích xuất bảng trung gian cho phân tích mạng từ dữ liệu raw SteamSpy.

Chỉ lấy game đủ điều kiện (app_store.eligible = 1 trong state.sqlite), nên bộ phân tích
khớp với 139.486 game ở bước thu thập. Bước này không cắt bỏ tag hiếm: việc giảm nhiễu
được làm sau, trên bảng đã trích xuất.

Đầu ra (parquet, trong thư mục chỉ định):
  games.parquet       một dòng mỗi game: app_id, name, developer, publisher, price_cents,
                      positive, negative, n_genres, n_tags
  game_genre.parquet  một dòng mỗi cặp (game, thể loại): app_id, genre
  game_tag.parquet    một dòng mỗi cặp (game, tag): app_id, tag, votes
"""

from __future__ import annotations

import gzip
import json
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd


@dataclass
class ExtractSummary:
    eligible: int
    missing_file: int
    games: int
    genre_rows: int
    tag_rows: int
    games_without_genre: int
    games_without_tag: int


def load_eligible_ids(state_path: Path) -> list[int]:
    """Đọc danh sách app đủ điều kiện từ state.sqlite (chỉ đọc)."""
    conn = sqlite3.connect(f"file:{state_path}?mode=ro", uri=True)
    try:
        rows = conn.execute("SELECT app_id FROM app_store WHERE eligible = 1 ORDER BY app_id")
        return [int(r[0]) for r in rows.fetchall()]
    finally:
        conn.close()


def read_steamspy(path: Path) -> dict[str, Any]:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def split_genres(text: str | None) -> list[str]:
    """Tách chuỗi thể loại 'Action, Indie' thành danh sách; bỏ rỗng và trùng, giữ thứ tự."""
    if not text:
        return []
    seen: list[str] = []
    for part in text.split(","):
        genre = part.strip()
        if genre and genre not in seen:
            seen.append(genre)
    return seen


def normalize_tag(name: str) -> str:
    """Bỏ khoảng trắng thừa đầu cuối. Không đổi chữ hoa/thường để giữ tên gốc của Steam."""
    return name.strip()


def extract(
    raw_steamspy_dir: Path,
    state_path: Path,
    out_dir: Path,
    progress: Callable[[int, int], None] | None = None,
) -> ExtractSummary:
    eligible = load_eligible_ids(state_path)
    game_rows: list[dict[str, Any]] = []
    genre_rows: list[dict[str, Any]] = []
    tag_rows: list[dict[str, Any]] = []
    missing = 0

    total = len(eligible)
    for index, app_id in enumerate(eligible, start=1):
        path = raw_steamspy_dir / f"{app_id}.json.gz"
        if not path.is_file():
            missing += 1
            continue
        data = read_steamspy(path)

        genres = split_genres(data.get("genre"))
        tags_raw = data.get("tags") or {}
        tags: dict[str, int] = {}
        for name, votes in tags_raw.items():
            key = normalize_tag(name)
            if key:
                tags[key] = max(tags.get(key, 0), int(votes))

        game_rows.append(
            {
                "app_id": app_id,
                "name": data.get("name"),
                "developer": data.get("developer"),
                "publisher": data.get("publisher"),
                "price_cents": _to_int(data.get("price")),
                "positive": _to_int(data.get("positive")),
                "negative": _to_int(data.get("negative")),
                "n_genres": len(genres),
                "n_tags": len(tags),
            }
        )
        genre_rows.extend({"app_id": app_id, "genre": g} for g in genres)
        tag_rows.extend({"app_id": app_id, "tag": t, "votes": v} for t, v in tags.items())

        if progress and index % 10_000 == 0:
            progress(index, total)

    out_dir.mkdir(parents=True, exist_ok=True)
    games = pd.DataFrame(game_rows)
    genre = pd.DataFrame(genre_rows, columns=["app_id", "genre"])
    tag = pd.DataFrame(tag_rows, columns=["app_id", "tag", "votes"])
    games.to_parquet(out_dir / "games.parquet", index=False)
    genre.to_parquet(out_dir / "game_genre.parquet", index=False)
    tag.to_parquet(out_dir / "game_tag.parquet", index=False)

    return ExtractSummary(
        eligible=total,
        missing_file=missing,
        games=len(games),
        genre_rows=len(genre),
        tag_rows=len(tag),
        games_without_genre=int((games["n_genres"] == 0).sum()) if len(games) else 0,
        games_without_tag=int((games["n_tags"] == 0).sum()) if len(games) else 0,
    )


def _to_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
