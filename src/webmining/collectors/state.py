"""Trạng thái thu thập trong SQLite (blueprint mục 9.1): cho phép tiếp tục sau khi bị gián đoạn.

Mỗi app có một dòng trạng thái cho từng giai đoạn (store, reviews, steamspy).
Trạng thái được ghi sau mỗi app, nên dừng giữa chừng không mất tiến độ đã có.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DONE, FAILED, NO_DATA = "done", "failed", "no_data"

SCHEMA = """
CREATE TABLE IF NOT EXISTS frame (
    app_id INTEGER PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS task (
    app_id INTEGER NOT NULL,
    stage TEXT NOT NULL,
    status TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (app_id, stage)
);
CREATE TABLE IF NOT EXISTS app_store (
    app_id INTEGER PRIMARY KEY,
    success INTEGER NOT NULL,
    type INTEGER,
    release_date TEXT,
    coming_soon INTEGER NOT NULL,
    is_free INTEGER,
    price_final_cents INTEGER,
    eligible INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS review_progress (
    app_id INTEGER PRIMARY KEY,
    cursor TEXT NOT NULL,
    pages INTEGER NOT NULL,
    reviews_saved INTEGER NOT NULL,
    total_reviews INTEGER,
    total_positive INTEGER,
    total_negative INTEGER
);
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE INDEX IF NOT EXISTS idx_task_stage_status ON task (stage, status);
"""


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class CrawlState:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    # --- khung mẫu -------------------------------------------------------
    def add_frame(self, app_ids: list[int]) -> None:
        self.conn.executemany(
            "INSERT OR IGNORE INTO frame (app_id) VALUES (?)", [(a,) for a in app_ids]
        )
        self.conn.commit()

    def frame_count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM frame").fetchone()[0]

    # --- meta ------------------------------------------------------------
    def get_meta(self, key: str) -> str | None:
        row = self.conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    def set_meta(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO meta (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self.conn.commit()

    # --- trạng thái theo giai đoạn ----------------------------------------
    def _candidates_sql(self, stage: str) -> str:
        """Câu truy vấn các app cần xử lý ở giai đoạn `stage`.

        store: mọi app trong khung. reviews, steamspy: app đủ điều kiện (eligible = 1).
        Bao gồm app chưa có trạng thái, và app lỗi chưa vượt số lần thử.
        """
        base = "frame f" if stage == "store" else "app_store s"
        id_col = "f.app_id" if stage == "store" else "s.app_id"
        where_eligible = "" if stage == "store" else "AND s.eligible = 1"
        return (
            f"SELECT {id_col} AS app_id FROM {base} "
            f"LEFT JOIN task t ON t.app_id = {id_col} AND t.stage = ? "
            f"WHERE (t.status IS NULL OR (t.status = ? AND t.attempts < ?)) {where_eligible} "
            f"ORDER BY {id_col}"
        )

    def pending(self, stage: str, max_attempts: int, limit: int | None = None) -> list[int]:
        sql = self._candidates_sql(stage)
        params: list[Any] = [stage, FAILED, max_attempts]
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        return [row["app_id"] for row in self.conn.execute(sql, params).fetchall()]

    def mark(self, app_id: int, stage: str, status: str, error: str | None = None) -> None:
        attempts_bump = 1 if status == FAILED else 0
        self.conn.execute(
            "INSERT INTO task (app_id, stage, status, attempts, last_error, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(app_id, stage) DO UPDATE SET "
            "status = excluded.status, "
            "attempts = task.attempts + ?, "
            "last_error = excluded.last_error, "
            "updated_at = excluded.updated_at",
            (app_id, stage, status, attempts_bump, error, _now(), attempts_bump),
        )
        self.conn.commit()

    def stage_counts(self, stage: str) -> dict[str, int]:
        rows = self.conn.execute(
            "SELECT status, COUNT(*) AS n FROM task WHERE stage = ? GROUP BY status", (stage,)
        ).fetchall()
        return {row["status"]: row["n"] for row in rows}

    # --- thông tin cửa hàng -----------------------------------------------
    def save_store(self, row: dict[str, Any], eligible: bool) -> None:
        self.conn.execute(
            "INSERT INTO app_store (app_id, success, type, release_date, coming_soon, "
            "is_free, price_final_cents, eligible) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(app_id) DO UPDATE SET success = excluded.success, "
            "type = excluded.type, release_date = excluded.release_date, "
            "coming_soon = excluded.coming_soon, is_free = excluded.is_free, "
            "price_final_cents = excluded.price_final_cents, eligible = excluded.eligible",
            (
                row["appid"],
                int(bool(row.get("success"))),
                row.get("type"),
                row.get("release_date"),
                int(bool(row.get("coming_soon"))),
                None if row.get("is_free") is None else int(bool(row.get("is_free"))),
                row.get("price_final_cents"),
                int(eligible),
            ),
        )
        self.conn.commit()

    def eligible_count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM app_store WHERE eligible = 1").fetchone()[0]

    # --- tiến trình review theo trang ---------------------------------------
    def get_review_progress(self, app_id: int) -> sqlite3.Row | None:
        return self.conn.execute(
            "SELECT * FROM review_progress WHERE app_id = ?", (app_id,)
        ).fetchone()

    def set_review_progress(
        self,
        app_id: int,
        cursor: str,
        pages: int,
        reviews_saved: int,
        total_reviews: int | None,
        total_positive: int | None,
        total_negative: int | None,
    ) -> None:
        self.conn.execute(
            "INSERT INTO review_progress (app_id, cursor, pages, reviews_saved, total_reviews, "
            "total_positive, total_negative) VALUES (?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(app_id) DO UPDATE SET cursor = excluded.cursor, pages = excluded.pages, "
            "reviews_saved = excluded.reviews_saved, total_reviews = excluded.total_reviews, "
            "total_positive = excluded.total_positive, total_negative = excluded.total_negative",
            (
                app_id,
                cursor,
                pages,
                reviews_saved,
                total_reviews,
                total_positive,
                total_negative,
            ),
        )
        self.conn.commit()

    def review_totals(self) -> tuple[int, int]:
        """(số app đã có tiến trình review, tổng số review đã lưu)."""
        row = self.conn.execute(
            "SELECT COUNT(*) AS apps, COALESCE(SUM(reviews_saved), 0) AS saved FROM review_progress"
        ).fetchone()
        return row["apps"], row["saved"]

    def reset_failed(self, stage: str | None = None) -> int:
        """Đặt lại số lần thử của các app failed về 0 để chạy lại. Trả về số dòng đã đặt lại."""
        sql = "UPDATE task SET attempts = 0 WHERE status = ?"
        params: list[Any] = [FAILED]
        if stage:
            sql += " AND stage = ?"
            params.append(stage)
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur.rowcount

    def failed_by_error(self, max_attempts: int = 3) -> list[dict[str, Any]]:
        """Nhóm các app failed theo giai đoạn và thông báo lỗi.

        `exhausted` là số app đã hết lượt thử (attempts >= max_attempts).
        """
        rows = self.conn.execute(
            "SELECT stage, COALESCE(last_error, '') AS error, COUNT(*) AS n, "
            "SUM(CASE WHEN attempts >= ? THEN 1 ELSE 0 END) AS exhausted "
            "FROM task WHERE status = ? GROUP BY stage, error ORDER BY n DESC",
            (max_attempts, FAILED),
        ).fetchall()
        return [dict(row) for row in rows]

    def candidate_ids(self, stage: str) -> list[int]:
        """Mọi app của giai đoạn (store: khung; còn lại: app đủ điều kiện), theo thứ tự."""
        if stage == "store":
            rows = self.conn.execute("SELECT app_id FROM frame ORDER BY app_id").fetchall()
        else:
            rows = self.conn.execute(
                "SELECT app_id FROM app_store WHERE eligible = 1 ORDER BY app_id"
            ).fetchall()
        return [r[0] for r in rows]

    def done_ids(self, stage: str) -> set[int]:
        rows = self.conn.execute(
            "SELECT app_id FROM task WHERE stage = ? AND status = ?", (stage, DONE)
        ).fetchall()
        return {r[0] for r in rows}
