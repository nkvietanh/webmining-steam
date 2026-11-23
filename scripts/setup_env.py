#!/usr/bin/env python3
"""Cài đặt và kiểm thử môi trường dự án webmining-steam, in log có định dạng.

Cách dùng (từ thư mục gốc dự án):
  python3 scripts/setup_env.py              # cài đặt + kiểm thử đầy đủ
  python3 scripts/setup_env.py --online     # thêm kiểm tra kết nối tới Steam Web API
  python3 scripts/setup_env.py --skip-tests # bỏ qua ruff và pytest

Script chỉ dùng thư viện chuẩn của Python, nên chạy được cả khi chưa có môi trường.
Các bước quan trọng (uv, file dự án, khóa phụ thuộc, cài đặt) dừng script nếu lỗi.
Không in giá trị khóa API.
Mã thoát: 0 nếu không có lỗi, 1 nếu có lỗi.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_PYTHON = (3, 12)
DEFAULT_USER_AGENT = "WebMiningStudentProject/1.0"

# (tên gói trên PyPI, tên module khi import)
MODULE_CHECKS: list[tuple[str, str]] = [
    ("httpx", "httpx"),
    ("tenacity", "tenacity"),
    ("pandas", "pandas"),
    ("pyarrow", "pyarrow"),
    ("pyyaml", "yaml"),
    ("pydantic", "pydantic"),
    ("langdetect", "langdetect"),
    ("vadersentiment", "vaderSentiment"),
    ("scikit-learn", "sklearn"),
    ("mlxtend", "mlxtend"),
    ("statsmodels", "statsmodels"),
    ("scipy", "scipy"),
    ("scikit-posthocs", "scikit_posthocs"),
    ("matplotlib", "matplotlib"),
    ("networkx", "networkx"),
    ("streamlit", "streamlit"),
    ("pytest", "pytest"),
]

REQUIRED_FILES = [
    "pyproject.toml",
    "uv.lock",
    "configs/default.yaml",
    "scripts/collect.py",
    "src/webmining/config.py",
    "src/webmining/env.py",
]

IMPORT_SNIPPET = """
import importlib, importlib.metadata as md, json, sys
checks = json.loads(sys.argv[1])
out = {}
for dist, mod in checks:
    try:
        importlib.import_module(mod)
        try:
            version = md.version(dist)
        except md.PackageNotFoundError:
            version = "?"
        out[dist] = {"ok": True, "version": version}
    except Exception as exc:
        out[dist] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
print(json.dumps(out))
"""


# Kết quả một bước: trạng thái ("ok", "warn", "fail", "skip") và dòng tóm tắt.
@dataclass
class StepResult:
    status: str
    summary: str


@dataclass
class Step:
    title: str
    func: Callable[[], StepResult]
    critical: bool = False


class Log:
    """In log có màu (tắt màu khi không phải terminal hoặc có --no-color / NO_COLOR)."""

    def __init__(self, color: bool) -> None:
        self.color = color

    def paint(self, text: str, code: str) -> str:
        return f"\033[{code}m{text}\033[0m" if self.color else text

    def banner(self, title: str) -> None:
        line = "═" * 66
        print(self.paint(line, "1;34"))
        print(self.paint(f"  {title}", "1;34"))
        print(self.paint(line, "1;34"))

    def step(self, index: int, total: int, title: str) -> None:
        print()
        print(f"{self.paint(f'[{index}/{total}]', '1;36')} {self.paint(title, '1')}")
        print(self.paint("─" * 66, "2"))

    def info(self, msg: str) -> None:
        print(f"   {self.paint('·', '2')} {msg}")

    def ok(self, msg: str) -> None:
        print(f"   {self.paint('✔', '32')} {msg}")

    def warn(self, msg: str) -> None:
        print(f"   {self.paint('⚠', '33')} {msg}")

    def fail(self, msg: str) -> None:
        print(f"   {self.paint('✘', '31')} {msg}")

    def cmd(self, cmd: list[str]) -> None:
        print(self.paint(f"   $ {' '.join(cmd)}", "2"))

    def tail(self, text: str, lines: int = 12) -> None:
        for line in text.strip().splitlines()[-lines:]:
            print(self.paint(f"     │ {line}", "2"))


LOG: Log  # gán trong main()


def run(cmd: list[str], timeout: int = 900) -> tuple[int, str, float]:
    """Chạy lệnh trong thư mục dự án. Trả về (mã thoát, stdout+stderr, thời gian)."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    started = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return 124, f"Hết thời gian chờ sau {timeout} giây", time.monotonic() - started
    output = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, output, time.monotonic() - started


def uv_run(args: list[str], timeout: int = 900) -> tuple[int, str, float]:
    """Chạy lệnh trong môi trường của dự án (không tự đồng bộ lại vì đã sync ở bước trước)."""
    return run(["uv", "run", "--no-sync", *args], timeout=timeout)


# --- các bước kiểm tra -------------------------------------------------------


def check_system() -> StepResult:
    version = ".".join(str(v) for v in sys.version_info[:3])
    LOG.info(f"Hệ điều hành: {sys.platform}")
    LOG.info(f"Python hệ thống: {version} ({sys.executable})")
    LOG.info(f"Thư mục dự án: {ROOT}")
    if sys.version_info[:2] < MIN_PYTHON:
        LOG.fail(f"Cần Python >= {MIN_PYTHON[0]}.{MIN_PYTHON[1]}")
        return StepResult("fail", f"Python {version} quá cũ")
    LOG.ok(f"Python {version} đạt yêu cầu")
    return StepResult("ok", f"Python {version}")


def check_uv() -> StepResult:
    path = shutil.which("uv")
    if not path:
        LOG.fail("Không tìm thấy lệnh uv trong PATH")
        LOG.info("Cài uv: curl -LsSf https://astral.sh/uv/install.sh | sh")
        return StepResult("fail", "thiếu uv")
    code, out, _ = run(["uv", "--version"], timeout=60)
    version = out.strip() or "?"
    if code != 0:
        LOG.fail(f"uv lỗi khi chạy: {version}")
        return StepResult("fail", "uv lỗi")
    LOG.ok(f"{version} ({path})")
    return StepResult("ok", version)


def check_files() -> StepResult:
    missing = [f for f in REQUIRED_FILES if not (ROOT / f).is_file()]
    for name in REQUIRED_FILES:
        if name not in missing:
            LOG.ok(name)
    for name in missing:
        LOG.fail(f"Thiếu file: {name}")
    if not (ROOT / "src/webmining").is_dir():
        LOG.fail("Thiếu thư mục src/webmining")
        missing.append("src/webmining/")

    warnings = []
    if not (ROOT / "README.md").is_file():
        # pyproject.toml khai báo readme = "README.md"; uv sync sẽ lỗi nếu file này không có.
        warnings.append("README.md")
        LOG.warn('README.md không có, nhưng pyproject.toml khai báo readme = "README.md"')

    if missing:
        return StepResult("fail", f"thiếu {len(missing)} mục")
    if warnings:
        return StepResult("warn", "thiếu README.md")
    return StepResult("ok", f"{len(REQUIRED_FILES)} file đủ")


def check_lock() -> StepResult:
    LOG.cmd(["uv", "lock", "--check"])
    code, out, elapsed = run(["uv", "lock", "--check"], timeout=300)
    if code != 0:
        LOG.fail("uv.lock không khớp pyproject.toml")
        LOG.tail(out)
        LOG.info("Xem lại thay đổi phụ thuộc rồi chạy `uv lock` (bước này không tự chạy)")
        return StepResult("fail", "uv.lock lệch pyproject.toml")
    LOG.ok(f"uv.lock khớp pyproject.toml ({elapsed:.1f}s)")
    return StepResult("ok", "uv.lock khớp")


def sync_deps() -> StepResult:
    LOG.cmd(["uv", "sync", "--locked"])
    code, out, elapsed = run(["uv", "sync", "--locked"], timeout=1800)
    if code != 0:
        LOG.fail(f"uv sync thất bại sau {elapsed:.1f}s")
        LOG.tail(out)
        if "readme" in out.lower() or "README" in out:
            LOG.info("Nguyên nhân có thể: README.md bị thiếu (xem bước kiểm tra file)")
        return StepResult("fail", "uv sync lỗi")
    lines = [ln for ln in out.splitlines() if ln.strip()]
    for line in lines[-6:]:
        LOG.info(line.strip())
    LOG.ok(f"Cài đặt phụ thuộc xong ({elapsed:.1f}s)")
    return StepResult("ok", f"{elapsed:.1f}s")


def check_modules() -> StepResult:
    payload = json.dumps(MODULE_CHECKS)
    code, out, _ = uv_run(["python", "-I", "-c", IMPORT_SNIPPET, payload], timeout=300)
    if code != 0:
        LOG.fail("Không chạy được kiểm tra import")
        LOG.tail(out)
        return StepResult("fail", "không chạy được")
    try:
        result = json.loads(out.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        LOG.fail("Đầu ra kiểm tra import không đọc được")
        LOG.tail(out)
        return StepResult("fail", "đầu ra lỗi")

    failed = []
    for dist, _ in MODULE_CHECKS:
        item = result.get(dist, {"ok": False, "error": "không có kết quả"})
        if item["ok"]:
            LOG.ok(f"{dist:<17} {item['version']}")
        else:
            LOG.fail(f"{dist:<17} {item['error']}")
            failed.append(dist)
    if failed:
        return StepResult("fail", f"{len(failed)} gói lỗi")
    return StepResult("ok", f"{len(MODULE_CHECKS)} gói import được")


def check_config() -> StepResult:
    snippet = (
        "import json\n"
        "from webmining.config import load_config\n"
        "cfg = load_config()\n"
        "print(json.dumps({'sections': sorted(cfg), "
        "'snapshot': str(cfg['sampling'].get('snapshot_date')), "
        "'seed': cfg['project'].get('random_seed')}))\n"
    )
    code, out, _ = uv_run(["python", "-I", "-c", snippet], timeout=120)
    if code != 0:
        LOG.fail("Không đọc được configs/default.yaml hoặc import webmining")
        LOG.tail(out)
        return StepResult("fail", "cấu hình lỗi")
    info = json.loads(out.strip().splitlines()[-1])
    LOG.ok(f"configs/default.yaml hợp lệ, mục: {', '.join(info['sections'])}")
    LOG.info(f"Ngày snapshot: {info['snapshot']} | random_seed: {info['seed']}")
    return StepResult("ok", "cấu hình hợp lệ")


def read_env_file(path: Path) -> dict[str, str]:
    """Đọc .env theo cùng cách với src/webmining/env.py, không in giá trị."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip()
    return values


def check_env() -> StepResult:
    env_path = ROOT / ".env"
    if not env_path.is_file():
        LOG.warn("Không có file .env (sao chép từ .env.example nếu cần khóa API)")
        return StepResult("warn", "thiếu .env")
    values = read_env_file(env_path)
    if values.get("STEAM_API_KEY"):
        LOG.ok("STEAM_API_KEY đã đặt (giá trị được ẩn)")
    else:
        LOG.warn("STEAM_API_KEY trống: lấy khung mẫu GetAppList cần khóa")
    LOG.info(f"HTTP_USER_AGENT: {values.get('HTTP_USER_AGENT') or DEFAULT_USER_AGENT}")
    if values.get("STEAM_API_KEY"):
        return StepResult("ok", "có khóa API")
    return StepResult("warn", "khóa API trống")


def check_data() -> StepResult:
    raw = ROOT / "data" / "raw"
    if not raw.is_dir():
        LOG.info("Chưa có data/raw (bình thường khi cài mới)")
        return StepResult("warn", "chưa có dữ liệu")

    parts = []
    for sub in ("store", "reviews", "steamspy"):
        folder = raw / sub
        count = len(os.listdir(folder)) if folder.is_dir() else 0
        LOG.info(f"data/raw/{sub}: {count:,} mục")
        parts.append(f"{sub} {count:,}")

    db = ROOT / "data" / "state.sqlite"
    if not db.is_file():
        LOG.warn("Chưa có data/state.sqlite")
        return StepResult("warn", "thiếu state.sqlite")
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            rows = conn.execute(
                "SELECT stage, status, COUNT(*) FROM task GROUP BY stage, status ORDER BY stage"
            ).fetchall()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        LOG.fail(f"Không đọc được state.sqlite: {exc}")
        return StepResult("fail", "state.sqlite lỗi")
    for stage, status, n in rows:
        LOG.info(f"state · {stage:<9} {status:<8} {n:,}")
    LOG.ok("Đọc state.sqlite ở chế độ chỉ đọc")
    return StepResult("ok", ", ".join(parts))


def run_ruff() -> StepResult:
    code, out, elapsed = uv_run(["ruff", "check", "src", "scripts"], timeout=300)
    if code == 0:
        LOG.ok(f"ruff không có lỗi ({elapsed:.1f}s)")
        return StepResult("ok", "sạch")
    findings = [ln for ln in out.splitlines() if ":" in ln and ln[:1] not in (" ", "\t")]
    LOG.warn(f"ruff báo lỗi lint (khoảng {len(findings)} dòng)")
    LOG.tail(out, lines=8)
    return StepResult("warn", "có lỗi lint")


def run_pytest() -> StepResult:
    if not (ROOT / "tests").is_dir():
        LOG.info("Không có thư mục tests/, bỏ qua pytest")
        return StepResult("skip", "không có tests/")
    code, out, elapsed = uv_run(["pytest", "-q"], timeout=900)
    if code == 0:
        LOG.ok(f"pytest đạt ({elapsed:.1f}s)")
        LOG.tail(out, lines=2)
        return StepResult("ok", "pytest đạt")
    LOG.fail("pytest có test lỗi")
    LOG.tail(out, lines=20)
    return StepResult("fail", "pytest lỗi")


def smoke_cli() -> StepResult:
    code, out, _ = uv_run(["python", "scripts/collect.py", "--help"], timeout=120)
    if code != 0:
        LOG.fail("scripts/collect.py --help lỗi")
        LOG.tail(out)
        return StepResult("fail", "collect.py lỗi")
    LOG.ok("scripts/collect.py --help chạy được")

    code, out, _ = uv_run(["python", "scripts/collect.py", "--status"], timeout=300)
    if code != 0:
        LOG.fail("scripts/collect.py --status lỗi")
        LOG.tail(out)
        return StepResult("fail", "--status lỗi")
    LOG.ok("scripts/collect.py --status chạy được (không gọi API)")
    return StepResult("ok", "CLI chạy được")


def check_steam_online() -> StepResult:
    url = "https://api.steampowered.com/ISteamWebAPIUtil/GetServerInfo/v1/"
    agent = read_env_file(ROOT / ".env").get("HTTP_USER_AGENT") or DEFAULT_USER_AGENT
    request = urllib.request.Request(url, headers={"User-Agent": agent})
    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=15) as resp:
            elapsed = time.monotonic() - started
            LOG.ok(f"Steam Web API phản hồi HTTP {resp.status} ({elapsed:.1f}s)")
            return StepResult("ok", f"HTTP {resp.status}")
    except Exception as exc:  # noqa: BLE001 - chỉ để báo cáo, không dừng script
        LOG.warn(f"Không kết nối được Steam Web API: {type(exc).__name__}: {exc}")
        return StepResult("warn", "không kết nối được")


# --- điều phối ---------------------------------------------------------------

STATUS_LABEL = {
    "ok": ("✔ ĐẠT", "32"),
    "warn": ("⚠ CẢNH BÁO", "33"),
    "fail": ("✘ LỖI", "31"),
    "skip": ("– BỎ QUA", "2"),
    "pending": ("· CHƯA CHẠY", "2"),
}


def build_steps(online: bool, skip_tests: bool) -> list[Step]:
    steps = [
        Step("Kiểm tra hệ thống", check_system, critical=True),
        Step("Kiểm tra công cụ uv", check_uv, critical=True),
        Step("Kiểm tra file dự án", check_files, critical=True),
        Step("Kiểm tra khóa phụ thuộc (uv.lock)", check_lock, critical=True),
        Step("Cài đặt môi trường và phụ thuộc (uv sync)", sync_deps, critical=True),
        Step("Kiểm tra import các thư viện", check_modules),
        Step("Kiểm tra cấu hình (configs/default.yaml)", check_config),
        Step("Kiểm tra file .env", check_env),
        Step("Kiểm tra dữ liệu đã thu thập", check_data),
    ]
    if not skip_tests:
        steps += [
            Step("Kiểm tra lint (ruff)", run_ruff),
            Step("Chạy kiểm thử (pytest)", run_pytest),
        ]
    steps.append(Step("Kiểm tra chạy được script thu thập", smoke_cli))
    if online:
        steps.append(Step("Kiểm tra kết nối Steam (--online)", check_steam_online))
    return steps


def print_summary(rows: list[tuple[str, StepResult, float]], total_time: float) -> None:
    LOG.banner("TÓM TẮT")
    width = max(len(title) for title, _, _ in rows) if rows else 20
    for title, res, elapsed in rows:
        label, code = STATUS_LABEL.get(res.status, (res.status, "0"))
        print(
            f"  {LOG.paint(f'{label:<13}', code)} {title:<{width}}  "
            f"{LOG.paint(res.summary, '2')}  {LOG.paint(f'({elapsed:.1f}s)', '2')}"
        )
    print()
    print(f"  Tổng thời gian: {total_time:.1f}s")


def main(argv: list[str] | None = None) -> int:
    global LOG
    parser = argparse.ArgumentParser(description="Cài đặt và kiểm thử môi trường dự án.")
    parser.add_argument("--online", action="store_true", help="kiểm tra kết nối tới Steam")
    parser.add_argument("--skip-tests", action="store_true", help="bỏ qua ruff và pytest")
    parser.add_argument("--no-color", action="store_true", help="tắt màu terminal")
    args = parser.parse_args(argv)

    color = sys.stdout.isatty() and not args.no_color and "NO_COLOR" not in os.environ
    LOG = Log(color)

    LOG.banner("CÀI ĐẶT VÀ KIỂM THỬ MÔI TRƯỜNG: webmining-steam")
    started = time.monotonic()
    steps = build_steps(online=args.online, skip_tests=args.skip_tests)
    total = len(steps)
    rows: list[tuple[str, StepResult, float]] = []
    stopped = False

    for index, step in enumerate(steps, start=1):
        LOG.step(index, total, step.title)
        t0 = time.monotonic()
        try:
            result = step.func()
        except Exception as exc:  # noqa: BLE001 - ghi nhận lỗi bất ngờ của bước
            LOG.fail(f"Lỗi không mong đợi: {type(exc).__name__}: {exc}")
            result = StepResult("fail", "lỗi không mong đợi")
        rows.append((step.title, result, time.monotonic() - t0))

        if result.status == "fail" and step.critical:
            LOG.fail("Bước quan trọng thất bại, dừng các bước sau.")
            stopped = True
            break

    if stopped:
        for step in steps[len(rows) :]:
            rows.append((step.title, StepResult("skip", "dừng do lỗi trước đó"), 0.0))

    print_summary(rows, time.monotonic() - started)

    failed = [t for t, r, _ in rows if r.status == "fail"]
    warned = [t for t, r, _ in rows if r.status == "warn"]
    print()
    if failed:
        LOG.fail(f"Có {len(failed)} bước lỗi. Xem chi tiết ở trên.")
        return 1
    if warned:
        LOG.warn(f"Môi trường dùng được, nhưng có {len(warned)} cảnh báo.")
    else:
        LOG.ok("Môi trường sẵn sàng.")
    LOG.info("Lệnh tiếp theo: uv run python scripts/collect.py --status")
    return 0


if __name__ == "__main__":
    sys.exit(main())
