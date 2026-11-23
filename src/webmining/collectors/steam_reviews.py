"""Thu thập review qua IUserReviewsService/GetAppReviews (thay appreviews đã deprecated)."""

from __future__ import annotations

from typing import Any

from webmining.collectors.http import ApiClient

URL = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"


def build_params(
    reviews_cfg: dict[str, Any], appid: int, cursor: str, api_key: str | None
) -> dict[str, Any]:
    """Tham số theo mục 8.2 và quyết định D4, D5. Không dùng day_range vì filter là recent."""
    params: dict[str, Any] = {
        "appid": appid,
        "filter": reviews_cfg["filter"],
        "language": reviews_cfg["language"],
        "review_type": reviews_cfg["review_type"],
        "purchase_type": reviews_cfg["purchase_type"],
        "num_per_page": reviews_cfg["num_per_page"],
        "cursor": cursor,
        "json": 1,
    }
    if api_key:
        params["key"] = api_key
    return params


def fetch_page(
    client: ApiClient,
    reviews_cfg: dict[str, Any],
    appid: int,
    cursor: str = "*",
    api_key: str | None = None,
) -> dict[str, Any]:
    """Lấy một trang review. Trả về phần `response` của JSON gốc."""
    response = client.get(URL, params=build_params(reviews_cfg, appid, cursor, api_key))
    response.raise_for_status()
    return response.json().get("response", {})


def summarize_page(page: dict[str, Any]) -> dict[str, Any]:
    """Rút query_summary và số review của trang. Chỉ trang đầu (cursor=*) có query_summary."""
    summary = page.get("query_summary") or {}
    reviews = page.get("reviews") or []
    return {
        "total_positive": summary.get("total_positive"),
        "total_negative": summary.get("total_negative"),
        "total_reviews": summary.get("total_reviews"),
        "review_score": summary.get("review_score"),
        "total_matching": page.get("total_matching"),
        "day_range_used": page.get("day_range_used"),
        "reviews_in_page": len(reviews),
        "next_cursor": page.get("cursor"),
    }


def strip_personal_fields(page: dict[str, Any]) -> dict[str, Any]:
    """Trả về bản sao của trang review không có SteamID của người viết (blueprint mục 16.2).

    Giữ nguyên các trường khác, gồm `recommendationid` để khử trùng lặp.
    """
    cleaned = dict(page)
    reviews = []
    for review in page.get("reviews") or []:
        item = dict(review)
        author = item.get("author")
        if isinstance(author, dict):
            item["author"] = {k: v for k, v in author.items() if k != "steamid"}
        reviews.append(item)
    if "reviews" in page:
        cleaned["reviews"] = reviews
    return cleaned
