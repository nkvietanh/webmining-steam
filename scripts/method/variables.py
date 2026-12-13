"""Bước 1 hướng 5: thống kê nhà phát hành và độ phủ lịch sử, ghi ra data/processed/method/.

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/method/variables.py
"""

from __future__ import annotations

import json
import sys

from webmining.method.publisher import publisher_stats
from webmining.ml.data import load_modelling_frame
from webmining.ml.logbox import banner, kv, ok, section, table, warn
from webmining.paths import ML_DIR, PROCESSED

OUT = PROCESSED / "method" / "publisher_stats.json"


def main() -> int:
    banner("METHOD · STEP 1 · publisher coverage")
    try:
        frame = load_modelling_frame(ML_DIR / "features.parquet", ML_DIR / "splits.parquet")
    except FileNotFoundError as exc:
        warn(str(exc))
        return 1
    stats = publisher_stats(frame)

    section("Publisher names and test coverage")
    table(["measure", "value"], [[k, v] for k, v in stats.items()])
    share = stats["test_games_publisher_seen_in_train"] / stats["test_games_with_publisher"]
    kv([("share of test games with a publisher seen in train", f"{share:.3f}")])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    kv([("output", OUT)])
    ok("Done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
