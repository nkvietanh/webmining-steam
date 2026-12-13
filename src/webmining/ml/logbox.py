"""In log có khung cho terminal: không màu, không phụ thuộc thư viện ngoài."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

WIDTH = 76


def _fmt(value: Any) -> str:
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, float):
        return "nan" if value != value else f"{value:.4f}"
    if isinstance(value, int):
        return f"{value:,}"
    return str(value)


def banner(title: str) -> None:
    inner = WIDTH - 2
    print()
    print("╔" + "═" * inner + "╗")
    print("║" + title.center(inner) + "║")
    print("╚" + "═" * inner + "╝")


def section(title: str) -> None:
    line = f"── {title} "
    print()
    print(line + "─" * max(0, WIDTH - len(line)))


def kv(pairs: Sequence[tuple[str, Any]]) -> None:
    if not pairs:
        return
    width = max(len(key) for key, _ in pairs)
    for key, value in pairs:
        print(f"  {key:<{width}}  {_fmt(value)}")


def table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> None:
    cells = [[_fmt(v) for v in row] for row in rows]
    widths = [len(h) for h in headers]
    for row in cells:
        for i, value in enumerate(row):
            widths[i] = max(widths[i], len(value))

    def line(values: Sequence[str]) -> str:
        parts = []
        for i, value in enumerate(values):
            parts.append(value.ljust(widths[i]) if i == 0 else value.rjust(widths[i]))
        return "  " + "  │  ".join(parts)

    print(line(list(headers)))
    print("  " + "──┼──".join("─" * w for w in widths))
    for row in cells:
        print(line(row))


def ok(message: str) -> None:
    print(f"  ✔ {message}")


def warn(message: str) -> None:
    print(f"  ⚠ {message}")
