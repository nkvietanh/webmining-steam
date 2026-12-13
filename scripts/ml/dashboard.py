"""Dashboard hướng 4 (Phần 7): so sánh mô hình, độ quan trọng đặc trưng, tỷ lệ success.

Cách dùng (từ thư mục gốc dự án, sau khi đã chạy Phần 2–6):
  uv run streamlit run scripts/ml/dashboard.py

Chỉ đọc các file đầu ra trong data/processed/ml/. Không huấn luyện lại.
"""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from webmining.ml.dashboard_data import (
    filter_games,
    genre_options,
    load_best_params,
    load_importance,
    load_labelled_features,
    load_model_table,
    load_price_bands,
    load_robustness,
    success_by_year,
)
from webmining.paths import ML_DIR

BAR = "#2a78d6"  # ô màu phân loại 1 của bảng mẫu dataviz
INK = "#1f2328"
GRID = "#d9d9d9"
MODELS = ["baseline/prior", "baseline/year", "logreg", "random_forest", "gradient_boosting"]

st.set_page_config(page_title="Hướng 4 · Học máy", layout="wide")


@st.cache_data
def _models():
    return load_model_table(ML_DIR)


@st.cache_data
def _importance():
    return load_importance(ML_DIR)


@st.cache_data
def _prices():
    return load_price_bands(ML_DIR)


@st.cache_data
def _robustness():
    return load_robustness(ML_DIR)


@st.cache_data
def _params():
    return load_best_params(ML_DIR, MODELS)


@st.cache_data
def _labelled():
    return load_labelled_features(ML_DIR)


def _style(chart: alt.Chart) -> alt.Chart:
    return (
        chart.configure_axis(labelColor=INK, titleColor=INK, gridColor=GRID)
        .configure_view(strokeWidth=0)
        .configure_title(color=INK)
    )


def _hbar_with_ci(df: pd.DataFrame, label_col: str, value: str, lo: str, hi: str,
                  title: str, value_title: str):
    base = alt.Chart(df).encode(
        y=alt.Y(f"{label_col}:N", sort=None, title=None),
    )
    bars = base.mark_bar(color=BAR, height=16).encode(
        x=alt.X(f"{value}:Q", title=value_title),
        tooltip=[
            alt.Tooltip(f"{label_col}:N", title="Mục"),
            alt.Tooltip(f"{value}:Q", title=value_title, format=".3f"),
            alt.Tooltip(f"{lo}:Q", title="KTC dưới", format=".3f"),
            alt.Tooltip(f"{hi}:Q", title="KTC trên", format=".3f"),
        ],
    )
    rule = base.mark_rule(color=INK).encode(x=f"{lo}:Q", x2=f"{hi}:Q")
    return _style((bars + rule).properties(title=title, height=max(160, 40 * len(df))))


def page_models() -> None:
    st.header("1. So sánh mô hình trên tập test")
    table = _models()
    if table is None:
        st.warning("Chưa có model_comparison.csv. Chạy scripts/ml/compare.py trước.")
        return
    shown = table[table["đã chạy"]].copy()
    if shown.empty:
        st.warning("Chưa có mô hình nào chạy xong.")
        return
    st.caption(
        "Ngưỡng 0,5. Khoảng tin cậy 95% bằng bootstrap theo game trên tập test. "
        "Các mô hình cơ sở để so sánh: tỷ lệ train và chỉ năm phát hành."
    )
    st.dataframe(
        shown[["mô hình", "auc", "auc_lo", "auc_hi", "f1", "accuracy", "n_test"]]
        .rename(columns={"auc": "AUC", "auc_lo": "AUC KTC dưới", "auc_hi": "AUC KTC trên",
                         "f1": "F1", "accuracy": "Độ chính xác", "n_test": "Số game test"})
        .round(3),
        hide_index=True,
        width="stretch",
    )
    chart_df = shown.rename(columns={"mô hình": "model"})
    st.altair_chart(
        _hbar_with_ci(chart_df, "model", "auc", "auc_lo", "auc_hi",
                      "AUC trên tập test (có khoảng tin cậy)", "AUC"),
        width="stretch",
    )

    with st.expander("Kiểm tra độ bền (Phần 6)"):
        rob = _robustness()
        if rob is None:
            st.info("Chưa có robustness.csv. Chạy scripts/ml/robustness.py.")
        else:
            st.dataframe(
                rob[["check", "n_train", "n_test", "test_success_rate", "auc",
                     "auc_year_only", "auc_diff", "auc_diff_lo", "auc_diff_hi"]]
                .rename(columns={"check": "Kiểm tra", "test_success_rate": "Tỷ lệ success test",
                                 "auc": "AUC", "auc_year_only": "AUC chỉ năm",
                                 "auc_diff": "Hiệu AUC", "auc_diff_lo": "Hiệu KTC dưới",
                                 "auc_diff_hi": "Hiệu KTC trên"})
                .round(3),
                hide_index=True,
                width="stretch",
            )

    with st.expander("Tham số tốt nhất của từng mô hình"):
        params = _params()
        if not params:
            st.info("Chưa có best_params.json của mô hình nào.")
        for name, values in params.items():
            st.markdown(f"**{name}**")
            st.json(values)


def page_importance() -> None:
    st.header("2. Độ quan trọng đặc trưng (tăng cường gradient, tập test)")
    imp = _importance()
    if imp is None:
        st.warning("Chưa có importance_gradient_boosting.csv. Chạy scripts/ml/importance.py.")
    else:
        st.caption(
            "Mức giảm AUC trên tập test khi xáo trộn nhóm đặc trưng, 30 lần, seed 42. "
            "Thanh là trung bình, đường kẻ là ±1 độ lệch chuẩn."
        )
        chart_df = imp.assign(
            lo=imp["auc_drop_mean"] - imp["auc_drop_std"],
            hi=imp["auc_drop_mean"] + imp["auc_drop_std"],
        ).rename(columns={"group": "nhóm"})
        st.altair_chart(
            _hbar_with_ci(chart_df, "nhóm", "auc_drop_mean", "lo", "hi",
                          "Mức giảm AUC khi xáo trộn nhóm", "Mức giảm AUC"),
            width="stretch",
        )
        st.dataframe(imp.round(4), hide_index=True, width="stretch")

    st.subheader("Tỷ lệ success theo khoảng giá")
    st.caption(
        "Giá là giá hiện tại tại thời điểm thu thập, không phải giá lúc ra mắt. "
        "Mối liên hệ này là quan hệ thống kê, không phải nhân quả."
    )
    bands = _prices()
    if bands is None:
        st.warning("Chưa có success_by_price_band.csv. Chạy scripts/ml/importance.py.")
        return
    per_band = bands[bands["price_band"] != "all priced"]
    order = list(per_band["price_band"])
    chart = alt.Chart(per_band).mark_bar(color=BAR).encode(
        x=alt.X("price_band:N", sort=order, title="Khoảng giá (USD)"),
        y=alt.Y("success_rate:Q", title="Tỷ lệ success", scale=alt.Scale(domain=[0, 1])),
        tooltip=[
            alt.Tooltip("price_band:N", title="Khoảng giá"),
            alt.Tooltip("success_rate:Q", title="Tỷ lệ success", format=".3f"),
            alt.Tooltip("games:Q", title="Số game", format=","),
        ],
    )
    st.altair_chart(_style(chart.properties(height=300)), width="stretch")


def page_success() -> None:
    st.header("3. Tỷ lệ success theo năm và thể loại")
    frame = _labelled()
    if frame is None:
        st.warning("Chưa có features.parquet. Chạy scripts/ml/extract_features.py.")
        return
    st.caption(
        "Chỉ game có nhãn mặc định (12.945 game). Nhãn dùng phân vị phổ biến trong cùng năm, "
        "nên tỷ lệ success theo năm do cách gán nhãn quyết định một phần."
    )
    options = genre_options(frame)
    labels = ["Tất cả game"] + [name for _, name in options]
    lo, hi = int(frame["release_year"].min()), int(frame["release_year"].max())

    c1, c2 = st.columns([2, 3])
    with c1:
        year_range = st.slider("Khoảng năm phát hành", lo, hi, (lo, hi))
    with c2:
        choice = st.selectbox("Thể loại", labels)
    genre_col = None if choice == "Tất cả game" else dict(
        (name, col) for col, name in options)[choice]

    filtered = filter_games(frame, year_range, genre_col)
    rate = (filtered["label"] == "success").mean() if len(filtered) else float("nan")
    m1, m2, m3 = st.columns(3)
    m1.metric("Số game", f"{len(filtered):,}".replace(",", "."))
    m2.metric("Success", f"{int((filtered['label'] == 'success').sum()):,}".replace(",", "."))
    m3.metric("Tỷ lệ success", "—" if rate != rate else f"{rate:.3f}".replace(".", ","))

    by_year = success_by_year(filtered)
    if by_year.empty:
        st.info("Không có game nào với bộ lọc này.")
        return
    line = alt.Chart(by_year).mark_line(color=BAR, point=alt.OverlayMarkDef(color=BAR, size=40))
    chart = line.encode(
        x=alt.X("release_year:O", title="Năm phát hành"),
        y=alt.Y("success_rate:Q", title="Tỷ lệ success", scale=alt.Scale(domain=[0, 1])),
        tooltip=[
            alt.Tooltip("release_year:O", title="Năm"),
            alt.Tooltip("success_rate:Q", title="Tỷ lệ success", format=".3f"),
            alt.Tooltip("games:Q", title="Số game", format=","),
        ],
    )
    st.altair_chart(_style(chart.properties(height=320)), width="stretch")
    with st.expander("Bảng theo năm"):
        st.dataframe(by_year.round(3), hide_index=True, width="stretch")


PAGES = {
    "1. So sánh mô hình": page_models,
    "2. Độ quan trọng đặc trưng": page_importance,
    "3. Tỷ lệ success theo năm và thể loại": page_success,
}

choice = st.sidebar.radio("Trang", list(PAGES))
PAGES[choice]()
