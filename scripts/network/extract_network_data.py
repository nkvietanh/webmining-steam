"""Trích xuất bảng trung gian cho phân tích mạng (hướng 1) vào data/processed/network/.

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/network/extract_network_data.py

Chỉ đọc data/raw/steamspy/ và data/state.sqlite. Ghi đè các file parquet cũ khi chạy lại.
Không cắt bỏ tag ở bước này.
"""

from __future__ import annotations

import sys
import time

from webmining.network.build import extract
from webmining.paths import ROOT

RAW_STEAMSPY = ROOT / "data" / "raw" / "steamspy"
STATE_DB = ROOT / "data" / "state.sqlite"
OUT_DIR = ROOT / "data" / "processed" / "network"


def main() -> int:
    if not RAW_STEAMSPY.is_dir() or not STATE_DB.is_file():
        print("Thiếu data/raw/steamspy hoặc data/state.sqlite", file=sys.stderr)
        return 1

    print(f"Đọc raw SteamSpy: {RAW_STEAMSPY}")
    print(f"Ghi bảng trung gian vào: {OUT_DIR}")
    started = time.monotonic()

    def progress(done: int, total: int) -> None:
        print(f"  đã đọc {done:,}/{total:,} game ({time.monotonic() - started:.0f}s)", flush=True)

    summary = extract(RAW_STEAMSPY, STATE_DB, OUT_DIR, progress=progress)

    print()
    print("Tóm tắt:")
    print(f"  game đủ điều kiện          {summary.eligible:,}")
    print(f"  thiếu file raw             {summary.missing_file:,}")
    print(f"  game trong games.parquet   {summary.games:,}")
    print(f"  dòng game_genre            {summary.genre_rows:,}")
    print(f"  dòng game_tag              {summary.tag_rows:,}")
    print(f"  game không có thể loại     {summary.games_without_genre:,}")
    print(f"  game không có tag          {summary.games_without_tag:,}")
    print(f"  thời gian                  {time.monotonic() - started:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
