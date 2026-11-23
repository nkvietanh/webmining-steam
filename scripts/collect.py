"""Chạy thu thập dữ liệu đầy đủ (G3). Có thể dừng và chạy lại: tiến độ được lưu trong SQLite.

Ví dụ:
  uv run python scripts/collect.py                 # chạy tất cả giai đoạn còn lại
  uv run python scripts/collect.py --status        # xem tiến độ, không gọi API
  uv run python scripts/collect.py --stage reviews # chỉ một giai đoạn
  uv run python scripts/collect.py --limit 100     # tối đa 100 app mỗi giai đoạn trong lần chạy này
  uv run python scripts/collect.py --retry-failed  # đặt lại số lần thử của app lỗi rồi chạy lại

Không in khóa API.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from webmining.collectors import pipeline
from webmining.collectors.http import ApiClient
from webmining.collectors.manifest import build_manifest, write_manifest
from webmining.collectors.state import CrawlState
from webmining.config import load_config
from webmining.env import read_env
from webmining.paths import ROOT

STAGE_ORDER = ("frame", "store", "reviews", "steamspy")
STAGE_TITLES = {
    "frame": "Giai đoạn 1/4: lấy danh sách app game (GetAppList)",
    "store": "Giai đoạn 2/4: tải METADATA của game (GetItems, lô 50 app)",
    "reviews": "Giai đoạn 3/4: tải REVIEW của game đủ điều kiện (GetAppReviews)",
    "steamspy": "Giai đoạn 4/4: tải dữ liệu SteamSpy (owners, tag, thể loại)",
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Thu thập dữ liệu Steam (có tiếp tục).")
    parser.add_argument("--stage", choices=("all", *STAGE_ORDER), default="all")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument(
        "--limit", type=int, default=None, help="Số app tối đa mỗi giai đoạn trong lần chạy này"
    )
    parser.add_argument(
        "--frame-sample",
        type=int,
        default=None,
        help="Chỉ dùng cho thử nghiệm: lấy ngẫu nhiên N app từ khung thay vì toàn bộ",
    )
    parser.add_argument("--status", action="store_true", help="Chỉ in tiến độ, không gọi API")
    parser.add_argument(
        "--retry-failed",
        action="store_true",
        help="Đặt lại số lần thử của các app lỗi về 0 để thử lại trong lần chạy này",
    )
    return parser.parse_args(argv)


def stage_has_work(state: CrawlState, stage: str, max_attempts: int) -> bool:
    """Giai đoạn còn việc cần làm hay không (frame: chưa có khung; còn lại: còn app chưa xong)."""
    if stage == "frame":
        return not state.get_meta("frame_done")
    return bool(state.pending(stage, max_attempts, 1))


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    cfg = load_config()
    env = read_env(ROOT / ".env")
    api_key = env.get("STEAM_API_KEY") or ""
    user_agent = env.get("HTTP_USER_AGENT") or "WebMiningStudentProject/1.0"
    data_dir: Path = args.data_dir

    state = CrawlState(data_dir / "state.sqlite")
    try:
        collect_cfg = cfg["collect"]
        if args.status:
            report = pipeline.status_report(state, collect_cfg["max_attempts"])
            print(json.dumps(report, ensure_ascii=False, indent=2))
            manifest = build_manifest(state, data_dir, cfg)
            path = write_manifest(data_dir, manifest)
            print(f"\nManifest: {path}")
            return 0

        if args.retry_failed:
            reset = state.reset_failed()
            print(f"Đặt lại số lần thử cho {reset} app lỗi.", flush=True)

        needs_key = args.stage in ("all", "frame", "store", "reviews")
        if needs_key and not api_key:
            print("Thiếu STEAM_API_KEY trong .env.", file=sys.stderr)
            return 1

        settings = pipeline.Settings(
            api_key=api_key,
            cc=cfg["steam"]["cc"],
            language=cfg["steam"]["language"],
            snapshot_date=cfg["sampling"]["snapshot_date"],
            reviews_cfg=cfg["reviews"],
            target_reviews=cfg["reviews"]["target_per_game"],
            max_attempts=collect_cfg["max_attempts"],
            retry_wait_seconds=float(collect_cfg["retry_wait_seconds"]),
        )
        log_path = data_dir / "logs" / "requests.jsonl"
        steam = ApiClient(user_agent, cfg["steam"]["request_delay_seconds"], log_path)
        spy = ApiClient(user_agent, cfg["steamspy"]["request_delay_seconds"], log_path)
        today = datetime.now(UTC).date().isoformat()
        resuming = bool(state.get_meta("frame_done"))  # đã có khung từ lần chạy trước
        if not resuming and settings.snapshot_date != today:
            print(
                f"CẢNH BÁO: ngày snapshot trong config là {settings.snapshot_date}, "
                f"hôm nay là {today}. Game phát hành sau {settings.snapshot_date} sẽ bị loại. "
                "Đổi sampling.snapshot_date trong configs/default.yaml nếu cần.",
                file=sys.stderr,
                flush=True,
            )
        if not resuming:
            print(
                f"Ngày snapshot: {settings.snapshot_date} | cc={settings.cc} | "
                f"ngôn ngữ review={cfg['reviews']['language']} | M={settings.target_reviews}",
                flush=True,
            )
        try:
            stages = STAGE_ORDER if args.stage == "all" else (args.stage,)
            for stage in stages:
                if stage == "frame" and not stage_has_work(
                    state, stage, collect_cfg["max_attempts"]
                ):
                    print(f"\n=== {STAGE_TITLES[stage]} ===", flush=True)
                    n = state.frame_count()
                    print(f"[frame] {n}/{n} (100.0%) ok={n} lỗi=0", flush=True)
                    continue
                # mỗi lần chạy in đủ tiêu đề và tiến trình; app đã xong chỉ phát lại, không gọi API
                print(f"\n=== {STAGE_TITLES[stage]} ===", flush=True)
                if stage == "frame":
                    pipeline.run_frame(
                        state, steam, settings, args.frame_sample, cfg["project"]["random_seed"]
                    )
                elif stage == "store":
                    pipeline.run_store(state, steam, settings, data_dir, args.limit)
                elif stage == "reviews":
                    pipeline.run_reviews(state, steam, settings, data_dir, args.limit)
                elif stage == "steamspy":
                    pipeline.run_steamspy(state, spy, settings, data_dir, args.limit)
        finally:
            steam.close()
            spy.close()
        print(
            json.dumps(
                pipeline.status_report(state, collect_cfg["max_attempts"]),
                ensure_ascii=False,
                indent=2,
            ),
            flush=True,
        )
        manifest = build_manifest(state, data_dir, cfg)
        path = write_manifest(data_dir, manifest)
        print(f"\nManifest đã ghi: {path}")
        return 0
    except KeyboardInterrupt:
        print("\nĐã dừng. Tiến độ đã lưu, chạy lại lệnh để tiếp tục.", file=sys.stderr)
        return 130
    finally:
        state.close()


if __name__ == "__main__":
    raise SystemExit(main())
