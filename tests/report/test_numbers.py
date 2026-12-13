"""Kiểm tra mọi con số trong báo cáo viết tay khớp với đầu ra tự sinh.

Các file viết tay (nhận xét và tài liệu tiến độ) chứa số liệu. Test này lấy mọi số có phần thập
phân hoặc dấu phân cách hàng nghìn, rồi kiểm tra có giá trị tự sinh nào làm tròn về đúng số đó
với cùng số chữ số thập phân. Số nguyên nhỏ (năm, cấu hình) và các ngưỡng đã ghi trong cấu hình
được bỏ qua.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from webmining.paths import PROCESSED, REPORT, ROOT

HAND_WRITTEN = [
    REPORT / "network" / "nhan_xet.md",
    REPORT / "network" / "do_ben_va_thanh_cong.md",
    REPORT / "text" / "nhan_xet.md",
    REPORT / "behaviour" / "nhan_xet.md",
    REPORT / "ml" / "nhan_xet.md",
    REPORT / "method" / "nhan_xet.md",
    *sorted(p for p in (ROOT / "notebooks").glob("*.md") if p.name != "GIOI_THIEU.md"),
]
# Các ngưỡng và tham số được ghi trong mô tả, không phải kết quả đo.
ALLOWED = {0.05, 0.80, 0.50, 0.75, 0.85, 0.25, 0.95, 0.01, 0.0001}

DECIMAL = re.compile(r"(?<![\w.])[+−-]?\d+[.,]\d+(?![\w])")
GROUPED = re.compile(r"(?<![\w.])\d{1,3}(?:[.,]\d{3})+(?![\w.,])")


def _registry() -> tuple[set[float], set[int]]:
    """Mọi giá trị số tự sinh (CSV và JSON trong data/processed và report/sensitivity)."""
    floats: set[float] = set()
    ints: set[int] = set()
    for csv in list(PROCESSED.rglob("*.csv")) + list((REPORT).rglob("*.csv")):
        try:
            df = pd.read_csv(csv)
        except Exception:  # noqa: BLE001 - file không phải bảng số
            continue
        for col in df.columns:
            vals = pd.to_numeric(df[col], errors="coerce").dropna()
            for v in vals.tolist():
                if float(v).is_integer():
                    ints.add(int(v))
                else:
                    floats.add(float(v))
                    floats.add(float(v) * 100)
    for js in PROCESSED.rglob("*.json"):  # gồm headline.json và các file tóm tắt
        data = json.loads(js.read_text(encoding="utf-8"))
        for v in _flatten(data):
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                if float(v).is_integer():
                    ints.add(int(v))
                else:
                    floats.add(float(v))
    return floats, ints


def _flatten(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _flatten(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _flatten(v)
    else:
        yield obj


def _matches_float(token: str, floats: np.ndarray) -> bool:
    value = float(token.replace(",", ".").replace("−", "-").replace("+", ""))
    digits = len(token.replace("−", "-").split(",")[-1].split(".")[-1].lstrip("+-"))
    tol = 0.5 * 10 ** (-digits) + 1e-9
    if np.any(np.abs(floats - value) <= tol):
        return True
    # Giá trị trong báo cáo có thể là phần trăm đã làm tròn (ví dụ −9,7% từ hệ số log).
    return bool(np.any(np.abs(np.exp(floats) * 100 - 100 - value) <= tol))


def _matches_int(token: str, ints: set[int]) -> bool:
    value = int(re.sub(r"[.,]", "", token))
    return value in ints


def _tokens(text: str) -> list[str]:
    """Mọi chuỗi số trong văn bản, mỗi chuỗi một lần. Bỏ mã (`...`), URL và đường dẫn."""
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\]\([^)]*\)", " ", text)
    seen: list[str] = []
    for m in DECIMAL.finditer(text):
        seen.append(m.group(0))
    for m in GROUPED.finditer(text):
        if m.group(0) not in seen:
            seen.append(m.group(0))
    return seen


def _accepted(token: str, farr: np.ndarray, ints: set[int]) -> bool:
    """Chấp nhận nếu một trong hai cách đọc khớp: số thập phân, hoặc số có dấu phân cách nghìn."""
    if DECIMAL.fullmatch(token) and _is_allowed(token):
        return True
    if DECIMAL.fullmatch(token) and farr.size and _matches_float(token, farr):
        return True
    if GROUPED.fullmatch(token) and _matches_int(token, ints):
        return True
    return False


def _is_allowed(token: str) -> bool:
    value = abs(float(token.replace(",", ".").replace("−", "-").replace("+", "")))
    return any(abs(value - a) < 1e-9 for a in ALLOWED)


@pytest.mark.parametrize("path", HAND_WRITTEN, ids=lambda p: str(p.relative_to(ROOT)))
def test_handwritten_numbers_match_outputs(path: Path):
    if not path.is_file():
        pytest.skip(f"chưa có {path.name}")
    floats, ints = _registry()
    farr = np.array(sorted(floats)) if floats else np.array([])
    text = path.read_text(encoding="utf-8")
    bad = [t for t in _tokens(text) if not _accepted(t, farr, ints)]
    assert not bad, f"{path.name}: số không khớp đầu ra tự sinh: {sorted(set(bad))[:20]}"
