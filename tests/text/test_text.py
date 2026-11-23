"""Kiểm thử hướng 2 (khai phá văn bản review) trên dữ liệu nhỏ."""

from __future__ import annotations

import gzip
import json

import numpy as np
import pandas as pd
import pytest

from webmining.text.clean import clean_text, detect_language
from webmining.text.extract import drop_duplicate_reviews, iter_review_rows, to_frame
from webmining.text.stats import holm_adjust, logodds_z, vader_metrics


def test_clean_text_removes_bbcode_and_urls():
    raw = "[b]Great[/b] game!  See [url=https://x.y/z]this[/url]  www.a.com [h1]wow[/h1]"
    assert clean_text(raw) == "Great game! See this wow"


def test_clean_text_keeps_case_and_handles_empty():
    assert clean_text("Very GOOD") == "Very GOOD"
    assert clean_text(None) == ""
    assert clean_text("") == ""


def test_detect_language_short_is_unknown():
    assert detect_language("ok", min_chars=20) == ("unknown", 0.0)


def test_detect_language_english():
    text = "This game is really fun and the story keeps me playing every night."
    lang, prob = detect_language(text, min_chars=20)
    assert lang == "en"
    assert prob > 0.5


def test_drop_duplicate_reviews():
    df = pd.DataFrame({"recommendationid": ["1", "1", "2"], "review": ["a", "a", "b"]})
    out, dropped = drop_duplicate_reviews(df)
    assert dropped == 1
    assert list(out["recommendationid"]) == ["1", "2"]


def test_iter_review_rows_reads_only_wanted_games(tmp_path):
    raw = tmp_path / "reviews"
    for app, reviews in {
        10: [
            {
                "recommendationid": "7",
                "review": "fun",
                "voted_up": True,
                "votes_up": 2,
                "timestamp_created": 5,
                "language": "english",
            }
        ],
        20: [{"recommendationid": "8", "review": "bad", "voted_up": False}],
    }.items():
        d = raw / str(app)
        d.mkdir(parents=True)
        with gzip.open(d / "p001.json.gz", "wt", encoding="utf-8") as fh:
            json.dump({"reviews": reviews}, fh)

    rows = list(iter_review_rows(raw, [10]))
    frame = to_frame(rows)
    assert list(frame["app_id"]) == [10]
    assert bool(frame.loc[0, "voted_up"]) is True
    assert frame.loc[0, "language_api"] == "english"


def test_logodds_sign_and_zero():
    # Từ "a" xuất hiện nhiều ở nhóm A, từ "b" nhiều ở nhóm B, từ "c" đều nhau.
    a = np.array([50.0, 5.0, 10.0])
    b = np.array([5.0, 50.0, 10.0])
    prior = np.array([55.0, 55.0, 20.0])
    delta, z = logodds_z(a, b, prior)
    assert delta[0] > 0 and delta[1] < 0
    assert abs(delta[2]) < 1e-9
    assert z[0] > 0 and z[1] < 0


def test_holm_adjust_matches_hand_calculation():
    assert holm_adjust([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    # 0,8 x 2 = 1,6 bị chặn ở 1; 0,9 được nâng lên 1 để giữ tính đơn điệu.
    assert holm_adjust([0.9, 0.8]) == pytest.approx([1.0, 1.0])


def test_vader_metrics_perfect_separation():
    compound = np.array([0.6, 0.4, -0.3, -0.5])
    voted = np.array([1, 1, 0, 0])
    m = vader_metrics(compound, voted, threshold=0.05)
    assert m["accuracy"] == pytest.approx(1.0)
    assert m["auc"] == pytest.approx(1.0)
    assert m["tp"] == 2 and m["tn"] == 2 and m["fp"] == 0 and m["fn"] == 0
