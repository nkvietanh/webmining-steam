"""Xuất mẫu dữ liệu raw ra file markdown trong report/.

Mỗi nguồn dữ liệu (store, reviews, steamspy) là một bảng, mỗi bảng ghi thành một file
gồm N mẫu ngẫu nhiên. Mỗi mẫu là một bản ghi, hiển thị dạng hai cột: trường | giá trị.
Các trường lồng nhau được làm phẳng bằng dấu chấm (ví dụ author.playtime_forever).

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/export_samples.py            # số mẫu lấy từ configs/default.yaml
  uv run python scripts/export_samples.py --rows 20  # ghi đè số mẫu

Số mẫu mặc định: report.sample_rows trong configs/default.yaml. Seed lấy từ project.random_seed,
nên lần chạy lại cho cùng một bộ mẫu. File trong report/ được ghi đè mỗi lần chạy.
"""

from __future__ import annotations

import argparse
import gzip
import json
import random
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from field_docs import describe

from webmining.config import load_config
from webmining.paths import ROOT

RAW_DIR = ROOT / "data" / "raw"
REPORT_DIR = ROOT / "report" / "data"
MAX_CELL_CHARS = 200


def read_json(path: Path) -> dict[str, Any]:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def flatten(obj: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    """Làm phẳng dict lồng nhau bằng dấu chấm. Danh sách được giữ nguyên dạng JSON."""
    flat: dict[str, Any] = {}
    for key, value in obj.items():
        name = f"{prefix}{key}"
        if isinstance(value, dict) and value:
            flat.update(flatten(value, prefix=f"{name}."))
        else:
            flat[name] = value
    return flat


def format_value(value: Any) -> str:
    if value is None:
        text = "null"
    elif isinstance(value, bool):
        text = "true" if value else "false"
    elif isinstance(value, (list, dict)):
        text = json.dumps(value, ensure_ascii=False)
    else:
        text = str(value)
    text = text.replace("\r", " ").replace("\n", " ⏎ ").replace("|", "\\|")
    if len(text) > MAX_CELL_CHARS:
        text = text[:MAX_CELL_CHARS] + "…"
    return text


def render_table(
    title: str,
    source: str,
    description: str,
    source_total: int,
    records: list[tuple[str, dict[str, Any]]],
    seed: int,
) -> str:
    flat_records = [(name, flatten(record)) for name, record in records]

    # Các trường xuất hiện trong mẫu, theo thứ tự gặp đầu tiên.
    fields: list[str] = []
    for _, flat in flat_records:
        for key in flat:
            if key not in fields:
                fields.append(key)

    lines = [
        f"# {title}",
        "",
        description,
        "",
        f"- Tổng số mục trong nguồn: {source_total:,}",
        f"- Số mẫu trong file này: {len(records)}",
        f"- Seed lấy mẫu: {seed}",
        f"- Giá trị dài hơn {MAX_CELL_CHARS} ký tự được cắt ngắn.",
        "",
        "## Giải thích các trường",
        "",
        "Chỉ liệt kê các trường có trong các mẫu bên dưới. Trường lồng nhau dùng dấu chấm.",
        "",
        "| Trường | Ý nghĩa |",
        "|---|---|",
    ]
    for key in fields:
        lines.append(f"| {key} | {describe(source, key).replace('|', '\\|')} |")
    lines.append("")

    for index, (name, flat) in enumerate(flat_records, start=1):
        lines += [
            f"## Mẫu {index}",
            "",
            f"Nguồn: `{name}`",
            "",
            "| Trường | Giá trị |",
            "|---|---|",
        ]
        for key, value in flat.items():
            lines.append(f"| {key} | {format_value(value)} |")
        lines.append("")
    return "\n".join(lines)


def sample_from_files(
    files: list[Path], rng: random.Random, n: int, label: Any
) -> list[tuple[str, dict[str, Any]]]:
    """Chọn ngẫu nhiên n file, mỗi file lấy một bản ghi qua `label` (None nếu không dùng được)."""
    picked: list[tuple[str, dict[str, Any]]] = []
    for path in rng.sample(files, min(n, len(files))):
        record = label(path)
        if record is not None:
            picked.append(record)
    return picked


def build_store(rng: random.Random, n: int, seed: int) -> str:
    files = sorted((RAW_DIR / "store").glob("*.json.gz"))
    rows = sample_from_files(files, rng, n, lambda p: (p.name, read_json(p)))
    return render_table(
        title="Mẫu bảng store (metadata từ GetItems)",
        source="store",
        description="Mỗi file là metadata một app từ `IStoreBrowseService/GetItems`, nguyên gốc.",
        source_total=len(files),
        records=rows,
        seed=seed,
    )


def build_reviews(rng: random.Random, n: int, seed: int) -> str:
    files = sorted((RAW_DIR / "reviews").glob("*/p*.json.gz"))

    def one_review(path: Path) -> tuple[str, dict[str, Any]] | None:
        # Mỗi trang có nhiều review. Lấy ngẫu nhiên một review từ trang đó.
        page = read_json(path)
        reviews = page.get("reviews") or []
        if not reviews:
            return None
        review = rng.choice(reviews)
        app_id = path.parent.name
        return (f"{app_id}/{path.name}", {"app_id": int(app_id), **review})

    # Bỏ qua các trang rỗng, nên lặp đến khi đủ n mẫu hoặc hết file.
    rows: list[tuple[str, dict[str, Any]]] = []
    shuffled = files[:]
    rng.shuffle(shuffled)
    for path in shuffled:
        if len(rows) >= n:
            break
        record = one_review(path)
        if record is not None:
            rows.append(record)
    return render_table(
        title="Mẫu bảng reviews (GetAppReviews)",
        source="reviews",
        description=(
            "Mỗi mẫu là một review, lấy ngẫu nhiên từ một trang review khác nhau. "
            "Trường `app_id` được thêm vào để biết review thuộc game nào."
        ),
        source_total=len(files),
        records=rows,
        seed=seed,
    )


def build_steamspy(rng: random.Random, n: int, seed: int) -> str:
    files = sorted((RAW_DIR / "steamspy").glob("*.json.gz"))
    rows = sample_from_files(files, rng, n, lambda p: (p.name, read_json(p)))
    return render_table(
        title="Mẫu bảng steamspy (appdetails)",
        source="steamspy",
        description="Mỗi file là dữ liệu SteamSpy của một game đủ điều kiện, nguyên gốc.",
        source_total=len(files),
        records=rows,
        seed=seed,
    )


def write_report(name: str, content: str) -> Path:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = REPORT_DIR / name
    path.write_text(content, encoding="utf-8")  # ghi đè nếu đã có
    return path


def parse_args(argv: Iterable[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Xuất mẫu dữ liệu raw ra report/.")
    parser.add_argument("--rows", type=int, help="số mẫu mỗi bảng (mặc định: report.sample_rows)")
    return parser.parse_args(list(argv) if argv is not None else None)


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv)
    config = load_config()
    rows = args.rows if args.rows is not None else int(config["report"]["sample_rows"])
    seed = int(config["project"]["random_seed"])
    if rows < 1:
        print("Số mẫu phải lớn hơn 0", file=sys.stderr)
        return 1

    builders = [
        ("mau_store.md", build_store),
        ("mau_reviews.md", build_reviews),
        ("mau_steamspy.md", build_steamspy),
    ]
    for file_name, builder in builders:
        # Mỗi bảng dùng RNG riêng với cùng seed, nên kết quả không phụ thuộc thứ tự bảng.
        rng = random.Random(seed)
        print(f"Đang xuất {file_name} ({rows} mẫu)...", flush=True)
        content = builder(rng, rows, seed)
        path = write_report(file_name, content)
        print(f"  ghi xong: {path}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
