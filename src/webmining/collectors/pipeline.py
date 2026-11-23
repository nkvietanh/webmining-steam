"""Pipeline thu thập đầy đủ (blueprint mục 10.3), có tiếp tục khi bị gián đoạn.

Các giai đoạn chạy theo thứ tự:
  frame    : lấy danh sách app id loại game (IStoreService/GetAppList)
  store    : metadata theo lô 50 app (IStoreBrowseService/GetItems), chọn app đủ điều kiện
  reviews  : review theo trang cho app đủ điều kiện, dừng khi đủ M review hoặc hết trang
  steamspy : owners, tag, thể loại từ SteamSpy cho app đủ điều kiện

Mỗi giai đoạn chạy hết toàn bộ app trước. Sau đó các app lỗi được thử lại theo lượt, sau khi
nghỉ retry_wait_seconds. Một app vượt quá max_attempts sẽ giữ trạng thái failed để xem sau.
Trạng thái lưu trong SQLite (xem state.py).
"""

from __future__ import annotations

import gzip
import json
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from webmining.collectors import sampling, steam_reviews, steam_store, steamspy
from webmining.collectors.http import ApiClient
from webmining.collectors.state import DONE, FAILED, NO_DATA, CrawlState

BATCH_SIZE = steam_store.BATCH_SIZE


@dataclass
class Settings:
    api_key: str
    cc: str
    language: str
    snapshot_date: str
    reviews_cfg: dict[str, Any]
    target_reviews: int
    max_attempts: int = 3
    retry_wait_seconds: float = 60.0


def is_eligible(row: dict[str, Any], snapshot_date: str) -> bool:
    """App đủ điều kiện: là game (type 0), đã phát hành đến ngày snapshot, không sắp ra mắt."""
    return (
        bool(row.get("success"))
        and row.get("type") == 0
        and bool(row.get("release_date"))
        and not row.get("coming_soon")
        and row["release_date"] <= snapshot_date
    )


def save_raw(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)


class Progress:
    """Tiến trình một giai đoạn: đã xong, ok, lỗi, tốc độ, còn bao lâu, đã chạy bao lâu.

    `offset`/`ok_offset`/`fail_offset`: số đã có từ các lần chạy trước (đã in lại bằng add_replay).
    Tốc độ và thời gian còn lại chỉ dựa trên việc xử lý thật trong lần chạy này.
    """

    def __init__(
        self,
        label,
        total,
        stream=None,
        offset=0,
        ok_offset=None,
        fail_offset=0,
        prior_elapsed=0.0,
        persist=None,
    ):
        self.label = label
        self.total = total
        self.offset = offset
        self.ok_offset = offset if ok_offset is None else ok_offset
        self.fail_offset = fail_offset
        self.prior_elapsed = prior_elapsed
        self.persist = persist
        self.session_ok = 0
        self.session_fail = 0
        self.stream = stream or sys.stdout
        self.tty = self.stream.isatty()
        self.started = time.monotonic()
        self._last_print = 0.0
        self.done = offset
        self.ok = self.ok_offset
        self.fail = fail_offset

    def add_replay(self, ok: int = 0, fail: int = 0) -> None:
        """Ghi nhận một app đã xong từ lần trước: chỉ in dòng, không tính vào tốc độ."""
        self.offset += ok + fail
        self.ok_offset += ok
        self.fail_offset += fail
        self.done += ok + fail
        self.ok += ok
        self.fail += fail
        self._emit()

    def tick(self, ok: int = 0, fail: int = 0) -> None:
        self.session_ok += ok
        self.session_fail += fail
        self.done = self.offset + self.session_ok + self.session_fail
        self.ok = self.ok_offset + self.session_ok
        self.fail = self.fail_offset + self.session_fail
        self._emit()

    def _emit(self) -> None:
        session_elapsed = time.monotonic() - self.started
        total_elapsed = self.prior_elapsed + session_elapsed
        pct = 100.0 * self.done / self.total if self.total else 100.0
        line = f"[{self.label}] {self.done}/{self.total} ({pct:.1f}%) ok={self.ok} lỗi={self.fail}"
        if self.persist is not None:
            self.persist(total_elapsed)
        if self.tty:
            print("\r" + line, end="", file=self.stream, flush=True)
        else:
            now = time.monotonic()
            if self.done >= self.total or now - self._last_print >= 10 or self.done % 25 == 0:
                print(line, file=self.stream, flush=True)
                self._last_print = now

    def close(self) -> None:
        if self.tty:
            print(file=self.stream)
        print(
            f"[{self.label}] xong bước: {self.done}/{self.total}, ok={self.ok}, lỗi={self.fail}",
            file=self.stream,
            flush=True,
        )


def run_stage(state, stage, settings, process_ids, label, limit=None, sleep=time.sleep):
    """Chạy hết một giai đoạn, rồi mới thử lại các app lỗi.

    Lượt 1: phát lại (in dòng, không gọi API) các app đã xong từ lần trước, rồi xử lý thật các app
    còn lại. Lượt sau: chỉ thử lại app lỗi, sau khi nghỉ retry_wait_seconds.
    """
    processed = 0
    round_no = 0
    while True:
        want = None if limit is None else limit - processed
        if want is not None and want <= 0:
            break
        pending = state.pending(stage, settings.max_attempts, want)
        if round_no == 0:
            all_ids = state.candidate_ids(stage)
            done = state.done_ids(stage)
            pend_set = set(state.pending(stage, settings.max_attempts))
            prior = float(state.get_meta(f"elapsed_{stage}") or 0)

            def persist(seconds: float, stage: str = stage) -> None:
                state.set_meta(f"elapsed_{stage}", f"{seconds:.1f}")

            progress = Progress(
                label, len(all_ids), prior_elapsed=prior, persist=persist, fail_offset=0
            )
            for app_id in all_ids:
                if app_id in done:
                    progress.add_replay(ok=1)
                elif app_id not in pend_set:
                    progress.add_replay(fail=1)  # hết lượt thử, giữ failed
        if not pending:
            if round_no == 0:
                progress.close()
            break
        round_no += 1
        if round_no > 1:
            print(
                f"[{label}] còn {len(pending)} app lỗi, nghỉ {int(settings.retry_wait_seconds)}s "
                f"rồi thử lại lượt {round_no - 1}",
                flush=True,
            )
            sleep(settings.retry_wait_seconds)
            progress = Progress(f"{label} thử lại lượt {round_no - 1}", len(pending))
        process_ids(pending, progress)
        progress.close()
        processed += len(pending)
    return {"rounds": round_no, "processed": processed}


def run_frame(
    state: CrawlState, steam: ApiClient, settings: Settings, sample_n: int | None, seed: int
) -> None:
    if state.get_meta("frame_done"):
        return  # đã có khung: không in gì để log liền mạch
    print("[frame] đang lấy danh sách app loại game...", flush=True)

    def on_page(n: int) -> None:
        print(f"[frame] đã lấy {n} app...", flush=True)

    ids = sampling.fetch_game_app_ids(steam, settings.api_key, on_page=on_page)
    if sample_n:
        ids = sampling.sample_app_ids(ids, sample_n, seed)
    state.add_frame(ids)
    state.set_meta("frame_done", "1")
    state.set_meta("frame_sample_n", str(sample_n or 0))
    print(f"[frame] xong: {len(ids)} app")


def _store_chunk(
    state: CrawlState,
    steam: ApiClient,
    settings: Settings,
    data_dir: Path,
    ids: list[int],
    progress: Progress,
) -> None:
    for i in range(0, len(ids), BATCH_SIZE):
        batch = ids[i : i + BATCH_SIZE]
        try:
            items = steam_store.fetch_items(
                steam, settings.api_key, batch, settings.cc, settings.language
            )
        except Exception as exc:  # noqa: BLE001 - ghi lỗi để thử lại
            for app_id in batch:
                state.mark(app_id, "store", FAILED, type(exc).__name__)
            progress.tick(fail=len(batch))
            continue
        by_id = {item["appid"]: item for item in items}
        for app_id in batch:
            item = by_id.get(app_id)
            if item is None:
                # Không có trong phản hồi: có thể là lỗi tạm thời, nên thử lại như lỗi
                state.mark(app_id, "store", FAILED, "không có trong phản hồi")
                progress.tick(fail=1)
                continue
            save_raw(data_dir / "raw" / "store" / f"{app_id}.json.gz", item)
            row = steam_store.summarize(item)
            state.save_store(row, is_eligible(row, settings.snapshot_date))
            state.mark(app_id, "store", DONE)
            progress.tick(ok=1)


def run_store(
    state: CrawlState,
    steam: ApiClient,
    settings: Settings,
    data_dir: Path,
    limit: int | None,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, int]:
    def chunk(ids: list[int], progress: Progress) -> None:
        _store_chunk(state, steam, settings, data_dir, ids, progress)

    return run_stage(state, "store", settings, chunk, "metadata", limit, sleep)


def collect_reviews_for_app(
    state: CrawlState, steam: ApiClient, settings: Settings, data_dir: Path, app_id: int
) -> None:
    """Lấy review theo trang cho một app. Lưu con trỏ sau mỗi trang để tiếp tục khi bị ngắt."""
    prog = state.get_review_progress(app_id)
    if prog is not None:
        cursor = prog["cursor"]
        pages = prog["pages"]
        saved = prog["reviews_saved"]
        totals = (prog["total_reviews"], prog["total_positive"], prog["total_negative"])
    else:
        cursor, pages, saved = "*", 0, 0
        totals = (None, None, None)

    while True:
        page = steam_reviews.fetch_page(
            steam, settings.reviews_cfg, app_id, cursor, settings.api_key
        )
        pages += 1
        save_raw(
            data_dir / "raw" / "reviews" / str(app_id) / f"p{pages:03d}.json.gz",
            steam_reviews.strip_personal_fields(page),
        )
        if cursor == "*":
            summary = steam_reviews.summarize_page(page)
            totals = (
                summary["total_reviews"],
                summary["total_positive"],
                summary["total_negative"],
            )
        reviews = page.get("reviews") or []
        saved += len(reviews)
        next_cursor = page.get("cursor")
        # Không dựa vào độ dài trang: trang ngắn (ví dụ 99 review) vẫn có thể còn trang sau.
        # Chỉ dừng khi trang trống, không còn cursor, cursor không đổi, hoặc đã đủ M review.
        finished = (
            not reviews
            or not next_cursor
            or next_cursor == cursor
            or saved >= settings.target_reviews
        )
        state.set_review_progress(
            app_id,
            next_cursor or cursor,
            pages,
            saved,
            *totals,
        )
        if finished:
            return
        cursor = next_cursor


def run_reviews(
    state: CrawlState,
    steam: ApiClient,
    settings: Settings,
    data_dir: Path,
    limit: int | None,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, int]:
    def chunk(ids: list[int], progress: Progress) -> None:
        for app_id in ids:
            try:
                collect_reviews_for_app(state, steam, settings, data_dir, app_id)
                state.mark(app_id, "reviews", DONE)
                progress.tick(ok=1)
            except Exception as exc:  # noqa: BLE001 - tiến trình trang đã lưu, lần sau tiếp tục
                state.mark(app_id, "reviews", FAILED, type(exc).__name__)
                progress.tick(fail=1)

    return run_stage(state, "reviews", settings, chunk, "reviews", limit, sleep)


def run_steamspy(
    state: CrawlState,
    spy: ApiClient,
    settings: Settings,
    data_dir: Path,
    limit: int | None,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, int]:
    def chunk(ids: list[int], progress: Progress) -> None:
        for app_id in ids:
            try:
                payload = steamspy.fetch_appdetails(spy, app_id)
            except Exception as exc:  # noqa: BLE001
                state.mark(app_id, "steamspy", FAILED, type(exc).__name__)
                progress.tick(fail=1)
                continue
            if not payload or not payload.get("appid"):
                state.mark(app_id, "steamspy", NO_DATA, "payload rỗng")
                progress.tick(fail=1)
                continue
            save_raw(data_dir / "raw" / "steamspy" / f"{app_id}.json.gz", payload)
            state.mark(app_id, "steamspy", DONE)
            progress.tick(ok=1)

    return run_stage(state, "steamspy", settings, chunk, "SteamSpy", limit, sleep)


def status_report(state: CrawlState, max_attempts: int = 3) -> dict[str, Any]:
    return {
        "frame_done": state.get_meta("frame_done") == "1",
        "frame_app_ids": state.frame_count(),
        "store": state.stage_counts("store"),
        "eligible_games": state.eligible_count(),
        "reviews": state.stage_counts("reviews"),
        "steamspy": state.stage_counts("steamspy"),
        "lỗi_theo_loại": state.failed_by_error(max_attempts),
    }
