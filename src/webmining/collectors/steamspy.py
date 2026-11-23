"""Thu thập dữ liệu ước tính từ SteamSpy: owners (dạng khoảng), playtime, tag có số vote."""

from __future__ import annotations

import math
import re
from typing import Any

from webmining.collectors.http import ApiClient

URL = "https://steamspy.com/api.php"

_OWNERS_RE = re.compile(r"^\s*([\d,]+)\s*\.\.\s*([\d,]+)\s*$")


def parse_owners(raw: str | None) -> tuple[int | None, int | None, float | None]:
    """Tách chuỗi owners "min .. max" (có dấu phẩy ngăn nghìn) thành (low, high, mid).

    mid là trung bình hình học của hai đầu (mục 7.2). Với bucket thấp nhất "0 .. 20,000"
    (SteamSpy dùng cho game ít người chơi), trung bình hình học bằng 0 nên mid là None.
    Trả về (None, None, None) nếu không parse được.
    """
    if not raw:
        return None, None, None
    match = _OWNERS_RE.match(raw)
    if not match:
        return None, None, None
    low = int(match.group(1).replace(",", ""))
    high = int(match.group(2).replace(",", ""))
    if high <= 0 or high < low:
        return None, None, None
    if low == 0:
        return 0, high, None
    return low, high, math.sqrt(low * high)


def parse_genres(raw: str | None) -> list[str]:
    """Tách chuỗi thể loại SteamSpy "A, B, C" thành danh sách. Chuỗi rỗng trả về []."""
    if not raw:
        return []
    return [g.strip() for g in raw.split(",") if g.strip()]


def fetch_appdetails(client: ApiClient, appid: int) -> dict[str, Any]:
    """Gọi `request=appdetails` và trả về JSON gốc. Không chỉnh sửa dữ liệu."""
    response = client.get(URL, params={"request": "appdetails", "appid": appid})
    response.raise_for_status()
    return response.json()


def summarize(payload: dict[str, Any]) -> dict[str, Any]:
    """Rút các trường dùng cho phân tích từ payload SteamSpy."""
    low, high, mid = parse_owners(payload.get("owners"))
    tags = payload.get("tags")
    return {
        "appid": payload.get("appid"),
        "owners_low": low,
        "owners_high": high,
        "owners_mid": mid,
        "owners_lowest_bucket": low == 0,
        "average_forever": payload.get("average_forever"),
        "median_2weeks": payload.get("median_2weeks"),
        "positive": payload.get("positive"),
        "negative": payload.get("negative"),
        "tag_count": len(tags) if isinstance(tags, dict) else 0,
        "genres": parse_genres(payload.get("genre")),
    }
