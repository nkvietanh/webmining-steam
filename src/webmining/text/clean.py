"""Làm sạch văn bản review và nhận diện ngôn ngữ.

Steam trả review với BBCode (ví dụ [b], [url=...], [quote]) và đôi khi có URL.
Nhãn ngôn ngữ của API không đáng tin (GIOI_THIEU.md, mục 2.4), nên ngôn ngữ được
nhận diện lại từ nội dung bằng langdetect với seed cố định để kết quả tái lập được.
"""

from __future__ import annotations

import re

from langdetect import DetectorFactory, detect_langs
from langdetect.lang_detect_exception import LangDetectException

DetectorFactory.seed = 0  # langdetect ngẫu nhiên; cố định seed để tái lập

_BBCODE = re.compile(r"\[/?[A-Za-z\*][^\]]{0,60}\]")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_SPACES = re.compile(r"\s+")


def clean_text(text: str | None) -> str:
    """Bỏ BBCode, URL, khoảng trắng thừa. Giữ nguyên chữ hoa/thường (VADER cần)."""
    if not text:
        return ""
    out = _BBCODE.sub(" ", text)
    out = _URL.sub(" ", out)
    return _SPACES.sub(" ", out).strip()


def detect_language(text: str, min_chars: int = 20) -> tuple[str, float]:
    """Trả về (mã ngôn ngữ, xác suất). Văn bản quá ngắn hoặc lỗi trả về ("unknown", 0)."""
    if len(text) < min_chars:
        return ("unknown", 0.0)
    try:
        best = detect_langs(text)[0]
    except LangDetectException:
        return ("unknown", 0.0)
    return (best.lang, float(best.prob))
