"""Khung mẫu: app id game từ IStoreService/GetAppList (cần khóa API), chọn ngẫu nhiên có seed."""

from __future__ import annotations

import random

from webmining.collectors.http import ApiClient

URL = "https://api.steampowered.com/IStoreService/GetAppList/v1/"
PAGE_SIZE = 50000


def fetch_game_app_ids(client: ApiClient, api_key: str, on_page=None) -> list[int]:
    """Lấy toàn bộ app id loại game (include_games=true), phân trang theo last_appid."""
    app_ids: list[int] = []
    last_appid = 0
    while True:
        response = client.get(
            URL,
            params={
                "key": api_key,
                "include_games": "true",
                "max_results": PAGE_SIZE,
                "last_appid": last_appid,
            },
        )
        response.raise_for_status()
        payload = response.json().get("response", {})
        batch = payload.get("apps", [])
        app_ids.extend(app["appid"] for app in batch)
        if on_page is not None:
            on_page(len(app_ids))
        if not payload.get("have_more_results") or not batch:
            break
        last_appid = payload.get("last_appid", batch[-1]["appid"])
    return app_ids


def sample_app_ids(app_ids: list[int], n: int, seed: int) -> list[int]:
    """Chọn n app id ngẫu nhiên không lặp, có seed cố định để tái lập."""
    if n >= len(app_ids):
        return sorted(app_ids)
    rng = random.Random(seed)
    return sorted(rng.sample(app_ids, n))
