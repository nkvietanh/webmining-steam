# Hướng 3: hành vi người dùng, tiến độ và ghi chép

Hướng 3 trả lời: thời gian chơi, độ dài review và số vote hữu ích khác nhau thế nào giữa game thành công và không thành công. Mục tiêu chi tiết nằm ở [GIOI_THIEU.md](GIOI_THIEU.md), mục 4, hướng 3. Hướng 2 và hướng 3 dùng cùng quần thể game (success và failure) và cùng nhãn từ hướng 1.

## 1. Dữ liệu đầu vào

- Review: `data/raw/reviews/`, lấy các trường hành vi (giờ chơi, số review và vote của người viết, cờ mua hàng, số từ).
- Nhóm so sánh: 4.889 game success và 8.056 game failure, từ `data/processed/network/game_labels.parquet`.
- Review sau khử trùng: 341.479 (535 trùng bị bỏ).
- Năm phát hành và tổng review của game: từ `data/state.sqlite`.

## 2. Các bước đã làm

| Bước | Mô tả | Trạng thái |
|---|---|---|
| Trích xuất | Đọc trường hành vi của review nhóm so sánh, khử trùng | xong |
| Thống kê mô tả | Trung vị và trung bình theo nhóm | xong |
| Mann-Whitney | Hai phía, hiệu chỉnh Holm, hiệu ứng rank-biserial | xong |
| So khớp theo tầng | Năm phát hành × decile tổng review, CI bootstrap theo game (kết quả chính) | xong |
| Cấp game | Mỗi game một quan sát (trung vị), OLS HC3 | xong |
| Đa mức | Intercept ngẫu nhiên theo game (REML, powell) | xong |
| OLS | biến log ~ success + năm + log(tổng review), HC3 (kiểm tra phụ) | xong |
| Độ bền | SE cụm, ngưỡng review 30/50/100, nhãn Wilson 0,85, bỏ/giữ kiểm soát | xong |
| Độ nhạy nhãn | 12 biến thể nhãn, so khớp và OLS (xem mục 5) | xong |
| Báo cáo | `report/behaviour/ket_qua.md` tự sinh, `nhan_xet.md` viết tay | xong |
| Kiểm thử | Test trong `tests/behaviour/` và `tests/sensitivity/` | xong, đạt |

## 3. File đã tạo hoặc sửa

**Mã nguồn:**
- `src/webmining/behaviour/`: `extract.py` (đọc trường hành vi), `stats.py` (rank-biserial, Mann-Whitney, OLS), `matching.py` (so khớp theo tầng, bootstrap theo game), `game_level.py` (cấp game, đa mức).
- `scripts/behaviour/extract_behaviour.py`, `analyze_behaviour.py`.
- `src/webmining/sensitivity/` và `scripts/sensitivity/`: kiểm tra độ nhạy (xem mục 5).
- `tests/behaviour/test_behaviour.py`, `tests/sensitivity/test_sensitivity.py`.

**Cấu hình:** mục `behaviour` trong `configs/default.yaml`.

**Dữ liệu** trong `data/processed/behaviour/`: `reviews_behaviour.parquet`, `extract_summary.json`, `descriptives.csv`, `mann_whitney.csv`, `matched.csv`, `ols_main.csv`, `game_level.csv`, `mixed.csv`, `robustness.csv`, `summary.json`.

**Báo cáo** trong `report/behaviour/`: `ket_qua.md` (tự sinh), `nhan_xet.md` (viết tay), `figures/forest_ols.png`.

## 4. Phương pháp

- **Biến hành vi:** log(1 + giờ chơi lúc viết review), log(1 + tổng giờ chơi), log(1 + số từ), log(1 + số vote hữu ích), điểm hữu ích có trọng số, log(1 + số review của người viết).
- **Đối tượng ước lượng chính:** chênh lệch giữa review success và failure trong cùng tầng năm phát hành × decile log tổng review. Đây là so sánh "trong cùng mức phổ biến", không phải hiệu ứng tổng thể.
- **Khoảng tin cậy:** bootstrap theo game (200 lần cho độ nhạy, 500 lần cho báo cáo chính), vì review của cùng game không độc lập.
- **Kiểm tra phụ:** OLS (sai số HC3), phân tích cấp game, mô hình đa mức với intercept theo game.
- **Vì sao không dùng OLS làm kết quả chính:** nhãn phụ thuộc trực tiếp vào tổng review, nên OLS có kiểm soát log tổng review chỉ là kiểm soát một phần cơ chế tạo nhãn. Khi bỏ kiểm soát, hệ số giờ chơi và số review người viết đổi dấu.

## 5. Kết quả chính

Báo cáo chính (biến thể mặc định):

| Biến | So khớp theo tầng | KTC 95% (bootstrap theo game) | Cấp game (OLS) | Đa mức |
|---|---|---|---|---|
| Số từ (log) | −0,304 | [−0,565; −0,032] | −0,314 | −0,427 |
| Số vote hữu ích (log) | −0,503 | [−0,730; −0,288] | −0,253 | −0,349 |
| Giờ chơi lúc viết review (log) | −0,053 | [−0,252; 0,188] | 0,021 | 0,025 |
| Số review của người viết (log) | +0,279 | [+0,137; +0,421] | −0,021 | +0,016 |

- **Độ dài và số vote:** âm và có ý nghĩa ở so khớp, cấp game và đa mức. Đây là kết quả ổn định nhất.
- **Giờ chơi:** không có khác biệt có ý nghĩa ở mọi phương pháp (KTC chứa 0 ở so khớp, cấp game và đa mức).
- **Số review của người viết:** dương ở so khớp, nhưng không có ý nghĩa ở cấp game và đa mức. Kết luận này chưa đủ chắc chắn.

Độ nhạy với 12 biến thể nhãn ([sensitivity/ket_qua.md](../report/sensitivity/ket_qua.md)):
- Số từ và số vote âm ở **12/12** biến thể.
- Giờ chơi có KTC chứa 0 ở **12/12** biến thể.
- Số review của người viết dương ở **12/12** biến thể (theo so khớp).

## 6. Quyết định phương pháp

Đối tượng ước lượng chính là so khớp theo tầng, không phải OLS. Lý do nằm ở phần 4. OLS và các phương pháp khác được giữ để kiểm tra độ bền, và kết quả được báo cáo song song.

## 7. Hạn chế

- **Tương quan, không phải nhân quả.**
- **Nhãn phụ thuộc chính các biến được đo.** So khớp theo độ phổ biến là so sánh có điều kiện, không phải hiệu ứng tổng thể.
- **Số vote hữu ích phụ thuộc tuổi review.** Mô hình chưa kiểm soát tuổi review.
- **Số review của người viết:** kết luận dương chỉ ở so khớp, không ổn định ở cấp game và đa mức.
- **Chỉ 200 review gần nhất mỗi game** (bộ lọc `recent`).
- **Thiên lệch sống sót:** chỉ game còn trên Steam.
- **Giờ chơi:** chỉ tính thời gian ghi nhận trên Steam.

## 8. Việc còn lại

- Kiểm soát tuổi review (ngày viết so với ngày phát hành) để xử lý thiên lệch thời gian của số vote.
- Cân nhắc phương pháp ước lượng khác cho số review người viết, vì kết quả đang phụ thuộc phương pháp.
