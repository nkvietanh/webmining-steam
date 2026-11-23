"""Kiểm thử hàm kiểm chứng của hướng 2 (giới hạn review mỗi game, ghép chủ đề)."""

from __future__ import annotations

import sys

import pandas as pd

from webmining.paths import ROOT

sys.path.insert(0, str(ROOT / "scripts" / "text"))

import robustness_text as rb


def test_cap_per_game_limits_each_game():
    en = pd.DataFrame(
        {
            "app_id": [1] * 10 + [2] * 3,
            "review_text": [f"r{i}" for i in range(13)],
        }
    )
    capped = rb.cap_per_game(en, cap=4, seed=0)
    counts = capped.groupby("app_id").size().to_dict()
    assert counts == {1: 4, 2: 3}


def test_cap_per_game_is_reproducible():
    en = pd.DataFrame({"app_id": [1] * 20, "review_text": [f"r{i}" for i in range(20)]})
    a = rb.cap_per_game(en, cap=5, seed=3)["review_text"].tolist()
    b = rb.cap_per_game(en, cap=5, seed=3)["review_text"].tolist()
    assert a == b


def test_match_topics_finds_best_jaccard():
    ref = [["good", "fun", "story"], ["bug", "price", "tutorial"]]
    other = [["bug", "price", "menu"], ["good", "fun", "story", "music"]]
    matches = rb.match_topics(ref, other)
    assert matches[0][0] == 1 and matches[0][1] == 3 / 4
    assert matches[1][0] == 0
