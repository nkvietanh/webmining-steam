from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from webmining.paths import ML_DIR, ROOT

APP = ROOT / "scripts" / "ml" / "dashboard.py"
REQUIRED = [
    ML_DIR / "model_comparison.csv",
    ML_DIR / "importance_gradient_boosting.csv",
    ML_DIR / "success_by_price_band.csv",
    ML_DIR / "features.parquet",
]


def _outputs_ready() -> bool:
    return all(Path(p).is_file() for p in REQUIRED)


def test_dashboard_file_exists() -> None:
    assert APP.is_file()


@pytest.mark.skipif(not _outputs_ready(), reason="Chưa có đầu ra Phần 4–5")
def test_dashboard_renders_without_exception() -> None:
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.dataframe) >= 1


@pytest.mark.skipif(not _outputs_ready(), reason="Chưa có đầu ra Phần 4–5")
def test_dashboard_pages_switch_without_exception() -> None:
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    for option in at.sidebar.radio[0].options:
        at.sidebar.radio[0].set_value(option).run()
        assert not at.exception, (option, [e.value for e in at.exception])
