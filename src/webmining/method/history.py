"""Đặc trưng lịch sử nhà phát hành theo thời gian (hướng 5, Bước 2).

Với game i phát hành năm y và nhà phát hành p, tập tham chiếu là các game j có:
  - cùng nhà phát hành đã chuẩn hóa (khác rỗng),
  - có nhãn success/failure,
  - release_year_j <= y - lag, và j != i,
  - j nằm trong `reference_mask` (nếu có).

hist_rate = (k * prior + S) / (k + N), với S là số success và N là số game trong tập tham chiếu.
Không có tập tham chiếu (N = 0) thì hist_rate = prior, hist_n = 0, hist_missing = 1.

Quy tắc không dùng tương lai: nhãn của game có năm > y - lag không bao giờ đi vào đặc trưng của
game y. Với lag >= 1, nhãn game cùng năm cũng không đi vào.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from webmining.method.publisher import normalize_publisher

HISTORY_COLUMNS = ("hist_rate", "hist_n", "hist_missing")


def history_features(
    frame: pd.DataFrame,
    k: float = 5.0,
    lag: int = 1,
    prior: float | None = None,
    reference_mask: pd.Series | None = None,
    normalize: bool = True,
) -> pd.DataFrame:
    """Đặc trưng lịch sử cho mọi dòng của `frame`.

    frame cần có: publisher, release_year, y (1 = success, 0 = failure).
    reference_mask: dòng nào được phép dùng làm tham chiếu (mặc định: mọi dòng có nhãn).
    prior: tỷ lệ success làm trơn. Mặc định là trung bình y trên tập tham chiếu.
    normalize: True thì so khớp nhà phát hành sau chuẩn hóa; False thì so khớp tên nguyên bản
    (chỉ dùng cho kiểm tra độ nhạy).
    Trả về DataFrame cùng index với frame, các cột trong HISTORY_COLUMNS.
    """
    if k < 0:
        raise ValueError("k phải >= 0")
    if lag < 0:
        raise ValueError("lag phải >= 0")

    years = frame["release_year"].to_numpy(dtype=int)
    labels = frame["y"].to_numpy(dtype=float)
    if normalize:
        pubs = frame["publisher"].map(normalize_publisher).to_numpy()
    else:
        pubs = frame["publisher"].map(lambda x: "" if x is None or x != x else str(x)).to_numpy()
    if reference_mask is None:
        ref = np.ones(len(frame), dtype=bool)
    else:
        ref = reference_mask.to_numpy(dtype=bool)
    if prior is None:
        if not ref.any():
            raise ValueError("Tập tham chiếu rỗng, không tính được prior")
        prior = float(labels[ref].mean())

    n_out = len(frame)
    rate = np.full(n_out, prior, dtype=float)
    count = np.zeros(n_out, dtype=int)
    missing = np.ones(n_out, dtype=int)

    positions = pd.Series(np.arange(n_out)).groupby(pubs).indices
    for pub, rows in positions.items():
        if pub == "":
            continue
        ref_rows = rows[ref[rows]]
        if ref_rows.size == 0:
            continue
        order = ref_rows[np.argsort(years[ref_rows], kind="stable")]
        sorted_years = years[order]
        cum_s = np.concatenate([[0.0], np.cumsum(labels[order])])
        for q in rows:
            cutoff = years[q] - lag
            hi = int(np.searchsorted(sorted_years, cutoff, side="right"))
            n = hi
            s = cum_s[hi]
            # loại chính game q khi nó nằm trong tập tham chiếu và đã qua cửa sổ lùi
            if ref[q] and years[q] <= cutoff:
                n -= 1
                s -= labels[q]
            if n > 0:
                rate[q] = (k * prior + s) / (k + n)
                count[q] = n
                missing[q] = 0
            else:
                rate[q] = prior
                count[q] = 0
                missing[q] = 1

    return pd.DataFrame(
        {"hist_rate": rate, "hist_n": count, "hist_missing": missing},
        index=frame.index,
    )
