"""Metadata game qua IStoreBrowseService/GetItems (API chính thức của Steam, cần khóa API).

Dùng thay cho Store `appdetails` vì store.steampowered.com bị chặn trên mạng thu thập
(xem docs/api_notes.md). API này nhận nhiều app id trong một request.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from webmining.collectors.http import ApiClient

URL = "https://api.steampowered.com/IStoreBrowseService/GetItems/v1/"
BATCH_SIZE = 50
PLATFORM_KEYS = ("windows", "mac", "steamos_linux")


def build_input(appids: list[int], cc: str, language: str) -> str:
    """Chuỗi input_json theo D3: cc và ngôn ngữ cố định cho toàn bộ dữ liệu."""
    payload = {
        "ids": [{"appid": appid} for appid in appids],
        "context": {"language": language, "country_code": cc.upper()},
        "data_request": {
            "include_basic_info": True,
            "include_release": True,
            "include_platforms": True,
            "include_all_purchase_options": True,
        },
    }
    return json.dumps(payload, ensure_ascii=False)


def fetch_items(
    client: ApiClient, api_key: str, appids: list[int], cc: str, language: str
) -> list[dict[str, Any]]:
    """Lấy các store item cho một lô app id (tối đa BATCH_SIZE). Trả về danh sách item gốc."""
    if len(appids) > BATCH_SIZE:
        raise ValueError(f"Một lô tối đa {BATCH_SIZE} app id, nhận {len(appids)}")
    response = client.get(
        URL,
        params={"key": api_key, "input_json": build_input(appids, cc, language)},
    )
    response.raise_for_status()
    return response.json().get("response", {}).get("store_items", [])


def _release_date(unix_ts: Any) -> str | None:
    """Chuyển unix time sang ngày ISO (UTC). Giá trị 0 hoặc thiếu nghĩa là chưa có ngày."""
    if not isinstance(unix_ts, int) or unix_ts <= 0:
        return None
    return datetime.fromtimestamp(unix_ts, UTC).date().isoformat()


def _min_price_cents(options: list[dict[str, Any]] | None) -> int | None:
    prices = []
    for option in options or []:
        raw = option.get("final_price_in_cents")
        if raw is not None and str(raw).isdigit():
            prices.append(int(raw))
    return min(prices) if prices else None


def summarize(item: dict[str, Any]) -> dict[str, Any]:
    """Rút các trường metadata cần cho dự án từ một store item.

    Giá giữ đơn vị cent, chia 100 ở bước làm sạch (mục 7.2).
    `price_final_cents` là giá thấp nhất trong các purchase option (không phải giá gốc).
    Giá gốc và phần trăm giảm giá không có trong phản hồi này nên để trống.
    """
    basic = item.get("basic_info") or {}
    platforms = item.get("platforms") or {}
    options = item.get("purchase_options")
    return {
        "appid": item.get("appid"),
        "success": item.get("success") == 1,
        "type": item.get("type"),
        "name": item.get("name"),
        "release_date": _release_date((item.get("release") or {}).get("steam_release_date")),
        "coming_soon": bool((item.get("release") or {}).get("is_coming_soon")),
        "is_free": item.get("is_free"),
        "platforms": [k for k in PLATFORM_KEYS if platforms.get(k)],
        "developers": basic.get("developers", []),
        "publishers": basic.get("publishers", []),
        "price_final_cents": _min_price_cents(options),
        "purchase_option_count": len(options) if options else 0,
    }
