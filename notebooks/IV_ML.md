# Hướng 4: học máy dự đoán thành công và trực quan hóa

**Câu hỏi nghiên cứu.** Có thể dự đoán nhãn thành công của một game (success hoặc failure) từ metadata, giá, thể loại và số liệu SteamSpy không?

Trạng thái: **Phần 1 đến Phần 8 đã xong.** Biến `n_tags` đã bỏ hoàn toàn khỏi mô hình (mục 5.3). Nhận xét tổng hợp viết tay nằm ở [report/ml/nhan_xet.md](../report/ml/nhan_xet.md).

---

## Các file liên quan

| Nhóm | File |
|---|---|
| Dữ liệu đầu vào | `data/processed/network/{games,game_labels,game_genre}.parquet` (hướng 1), `data/raw/steamspy/`, `data/raw/store/`, `data/processed/sensitivity/game_label_variants.parquet` |
| Mã đặc trưng và chia dữ liệu | `src/webmining/ml/{features,data,splits,raw_fields}.py`, `scripts/ml/{extract_raw_fields,extract_features,make_splits}.py` |
| Mô hình | `src/webmining/ml/{logreg,random_forest,gradient_boosting,baseline}/model.py`, khung chung `runner.py`, `evaluate.py` |
| Huấn luyện và so sánh | `scripts/ml/{baseline,logreg,random_forest,gradient_boosting}/train.py`, `scripts/ml/compare.py`, `src/webmining/ml/compare.py` |
| Phân tích | `scripts/ml/importance.py` (Phần 5), `scripts/ml/robustness.py` (Phần 6), `src/webmining/ml/{importance,robustness}.py` |
| Dashboard | `scripts/ml/dashboard.py`, `src/webmining/ml/dashboard_data.py` |
| Kiểm thử | `tests/ml/` (đặc trưng, rò rỉ, chia dữ liệu, huấn luyện, importance, độ bền, dashboard) |
| Đầu ra | `data/processed/ml/`, `report/ml/` (kết quả từng mô hình, so sánh, độ bền, hình importance) |

---

## 1. Danh sách biến và loại rò rỉ

Mô hình chỉ được dùng thông tin có sẵn **lúc ra mắt** hoặc không phụ thuộc vào kết quả sau ra mắt. Mọi biến cấu thành nhãn, và mọi biến tích lũy theo số người chơi, phải bị loại.

### 1.1 Biến được dùng làm đặc trưng

| Biến | Nguồn | Thời điểm có sẵn | Dùng? | Ghi chú |
|---|---|---|---|---|
| `price_cents` | `games.parquet` (SteamSpy `price`) | Giá hiện tại tại thời điểm thu thập, không phải giá lúc ra mắt | Có | Có thể khác giá lúc ra mắt. Ghi rõ trong báo cáo. |
| `release_year` | `game_labels.parquet` | Lúc ra mắt | Có | Năm này cũng dùng để tính phân vị phổ biến trong nhãn. Dùng được, nhưng phải nhắc trong báo cáo. |
| `n_genres` | `games.parquet` | Lúc ra mắt | Có | Số thể loại. |
| `discount_pct` | Raw SteamSpy `discount` | Snapshot lúc thu thập (2026-11-21) | Có, yếu | Không phải giảm giá lúc ra mắt. |
| `has_mac` | Raw store `platforms.mac` | Lúc ra mắt | Có | |
| `has_linux` | Raw store `platforms.steamos_linux` | Lúc ra mắt | Có | |
| Thể loại (one-hot) | `game_genre.parquet` | Lúc ra mắt | Có (Phần 2) | Lấy top 20 thể loại, phần còn lại gộp vào "khác". |

**Không dùng cờ Windows.** 12.944/12.945 game có Windows, gần như hằng số nên không mang thông tin.

### 1.2 Biến bị loại vì rò rỉ

| Biến | Nguồn | Lý do loại |
|---|---|---|
| `label` | `game_labels.parquet` | Chính là biến mục tiêu. |
| `total_reviews` | `game_labels.parquet` | Cấu thành nhãn qua phân vị phổ biến. |
| `total_positive` | `game_labels.parquet` | Cấu thành `pos_ratio`, nhãn phụ thuộc vào `pos_ratio`. |
| `pos_ratio` | `game_labels.parquet` | Cấu thành nhãn trực tiếp (điều kiện failure và success). |
| `wilson_lower` | `game_labels.parquet` | Cấu thành nhãn trực tiếp (điều kiện Wilson ≥ 0,80). |
| `popularity_pct` | `game_labels.parquet` | Cấu thành nhãn trực tiếp (phân vị phổ biến). |
| `positive` (SteamSpy) | `games.parquet` | Cấu thành `total_reviews` và `pos_ratio`. |
| `negative` (SteamSpy) | `games.parquet` | Cấu thành `total_reviews` và `pos_ratio`. |
| `n_tags` | `games.parquet` | Tích lũy sau ra mắt (tag do người dùng bình chọn tăng theo độ phổ biến) | Đã bỏ khỏi toàn bộ mô hình (mục 5.3) |
| `owners` (SteamSpy) | Raw SteamSpy | Số chủ sở hữu ước lượng sau ra mắt, tương quan mạnh với độ phổ biến. |
| `ccu` (SteamSpy) | Raw SteamSpy | Số người chơi đồng thời tại thời điểm thu thập. |
| `userscore`, `score_rank` (SteamSpy) | Raw SteamSpy | Điểm do người dùng và xếp hạng, phản ánh kết quả sau ra mắt. |
| `average_forever`, `average_2weeks`, `median_forever`, `median_2weeks` (SteamSpy) | Raw SteamSpy | Thời gian chơi sau ra mắt. |
| Mọi thống kê từ review (số từ, số vote, thời gian chơi lúc viết review, số review của người viết) | Raw reviews | Thu thập sau ra mắt và được dùng cho hướng 2–3. Dùng làm đặc trưng sẽ gây rò rỉ. |

### 1.3 Cột định danh (không làm đặc trưng)

| Biến | Dùng để |
|---|---|
| `app_id`, `name` | Tham chiếu |
| `developer`, `publisher` | Nhóm cho `GroupKFold` (Phần 3) |

---

## 2. Kiểm tra trong code

Danh sách trên được lưu trong `src/webmining/ml/features.py` (`FEATURE_COLUMNS`, `LEAKAGE_COLUMNS`, `ID_COLUMNS`). Test `tests/ml/test_leakage.py` kiểm tra:
- không cột nào vừa là đặc trưng vừa là cột rò rỉ;
- không cột định danh nào nằm trong đặc trưng;
- mọi biến cấu thành nhãn đều nằm trong danh sách loại;
- không có cột trùng lặp.

---

## 3. Trích xuất đặc trưng (Phần 2)

Script: `scripts/ml/extract_features.py`. Ghi `data/processed/ml/features.parquet`: 12.945 game có nhãn, 32 cột.

- Nguồn: `games.parquet`, `game_labels.parquet`, `game_genre.parquet`, `raw_fields.parquet`.
- Thể loại: lấy 20 khóa phổ biến nhất trong tập có nhãn, tính theo số game, không dùng nhãn. Mỗi khóa một cột 0/1. Game có thể loại ngoài top có `genre_khac = 1`. Hai tên khác chữ hoa/thường ("Free To Play", "Free to Play") được gộp thành một khóa.
- Giá trị thiếu: chỉ `price_cents` thiếu, 368 game. Cột `price_is_missing` đánh dấu các game này. Giá trị thiếu không được điền ở bước này, vì trung vị phải lấy từ tập train (Phần 3).

## 4. Chia dữ liệu (Phần 3)

Script: `scripts/ml/make_splits.py`. Ghi `data/processed/ml/splits.parquet` và `split_summary.csv`.

**Chia theo thời gian (chính).** Train là game phát hành trước 2022, test là game từ 2022 trở đi. Năm cắt do `suggest_cut_year` chọn: năm có tỷ lệ test gần 50% nhất, với mỗi nhãn ở cả hai tập có ít nhất 500 game. Năm này được lưu trong `ml.test_cut_year`.

| Tập | Số game | Success | Failure | Tỷ lệ success |
|---|---|---|---|---|
| Tất cả | 12.945 | 4.889 | 8.056 | 0,378 |
| Train (< 2022) | 6.732 | 2.484 | 4.248 | 0,369 |
| Test (≥ 2022) | 6.213 | 2.405 | 3.808 | 0,387 |

**Chia theo nhóm (dự phòng).** GroupKFold với 5 fold theo nhà phát hành (`publisher`). Mỗi fold có 2.589 game. Game không có nhà phát hành (425 game) được coi là nhóm riêng cho từng game, để không gộp chúng thành một nhóm lớn.

## 5. Huấn luyện và so sánh mô hình (Phần 4)

### 5.1 Phương pháp

Mã nằm theo từng mô hình, cùng một khung chung:

| Mô hình | Mã nguồn | Script chạy | Đầu ra | Báo cáo |
|---|---|---|---|---|
| Cơ sở: tỷ lệ train, cơ sở: chỉ năm | `src/webmining/ml/baseline/` | `scripts/ml/baseline/train.py` | `data/processed/ml/baseline/{prior,year}/` | `report/ml/baseline/{prior,year}/ket_qua.md` |
| Hồi quy logistic | `src/webmining/ml/logreg/` | `scripts/ml/logreg/train.py` | `data/processed/ml/logreg/` | `report/ml/logreg/ket_qua.md` |
| Rừng ngẫu nhiên | `src/webmining/ml/random_forest/` | `scripts/ml/random_forest/train.py` | `data/processed/ml/random_forest/` | `report/ml/random_forest/ket_qua.md` |
| Tăng cường gradient | `src/webmining/ml/gradient_boosting/` | `scripts/ml/gradient_boosting/train.py` | `data/processed/ml/gradient_boosting/` | `report/ml/gradient_boosting/ket_qua.md` |
| So sánh | `src/webmining/ml/compare.py` | `scripts/ml/compare.py` | `data/processed/ml/model_comparison.csv` | `report/ml/ket_qua_so_sanh.md` |

Khung chung nằm trong `src/webmining/ml/runner.py`, gồm `ModelSpec` và `run_model`. Dữ liệu và đánh giá nằm trong `data.py` và `evaluate.py`.

**Quy trình của mỗi mô hình có siêu tham số:**
1. Chia tập train thành 5 fold bằng GroupKFold theo nhà phát hành, để cùng nhà phát hành không nằm ở cả fold huấn luyện và fold kiểm định.
2. Dò lưới siêu tham số, chỉ số là AUC trung bình trên các fold.
3. Refit mô hình tốt nhất trên toàn bộ train.
4. Đánh giá một lần trên test: AUC, F1, độ chính xác với ngưỡng 0,5, và khoảng tin cậy 95% bằng bootstrap 500 lần theo game.

Mô hình cơ sở không dò lưới, chỉ huấn luyện và đánh giá.

**Lưới siêu tham số:**
- Hồi quy logistic: C ∈ {0,01; 0,1; 1; 10}, có chuẩn hóa.
- Rừng ngẫu nhiên: max_depth ∈ {không giới hạn; 8; 16}, min_samples_leaf ∈ {1; 5; 20}, 300 cây.
- Tăng cường gradient: learning_rate ∈ {0,05; 0,1}, max_leaf_nodes ∈ {15; 31}, max_iter ∈ {200; 400}.

**Xử lý giá trị thiếu:** imputer trung vị nằm trong pipeline, nên chỉ học trung vị từ fold huấn luyện. Điều này thay cho việc điền trung vị một lần trên train.


### 5.2 Kết quả trên tập test

Tập test: 6.213 game, tỷ lệ success 0,387. Ngưỡng 0,5. Khoảng tin cậy 95% bằng bootstrap 500 lần theo game. Nguồn: `data/processed/ml/model_comparison.csv`.

| Mô hình | AUC | KTC AUC | F1 | KTC F1 | Độ chính xác | KTC độ chính xác |
|---|---|---|---|---|---|---|
| Cơ sở: tỷ lệ train | 0,500 | [0,500; 0,500] | 0,000 | [0,000; 0,000] | 0,613 | [0,601; 0,624] |
| Cơ sở: chỉ năm | 0,498 | [0,484; 0,513] | 0,000 | [0,000; 0,000] | 0,613 | [0,601; 0,624] |
| Hồi quy logistic | 0,718 | [0,704; 0,730] | 0,516 | [0,495; 0,536] | 0,695 | [0,683; 0,706] |
| Rừng ngẫu nhiên | 0,716 | [0,702; 0,727] | 0,553 | [0,532; 0,570] | 0,697 | [0,685; 0,709] |
| Tăng cường gradient | 0,722 | [0,709; 0,735] | 0,583 | [0,565; 0,601] | 0,704 | [0,692; 0,715] |

Đọc kết quả:
- Năm phát hành không có sức dự đoán (AUC 0,498). Cả ba mô hình đều hơn hẳn cơ sở này: khoảng tin cậy AUC thấp nhất của chúng (0,702) cao hơn cận trên của cơ sở chỉ năm (0,513).
- Về AUC, ba mô hình gần như ngang nhau: chênh lệch dưới 0,01 và khoảng tin cậy chồng lên nhau. Chưa thể kết luận mô hình nào tốt hơn về thứ hạng.
- Về F1 ở ngưỡng 0,5, tăng cường gradient cao nhất (0,583), rồi rừng ngẫu nhiên (0,553) và hồi quy logistic (0,516). Khoảng tin cậy hơi chồng nhau. F1 phụ thuộc vào ngưỡng, nên đây là so sánh tại một điểm cắt, không phải năng lực phân biệt.
- Mô hình tốt hơn cơ sở về thứ hạng (AUC khoảng 0,72), nhưng ở ngưỡng cố định vẫn yếu: độ chính xác khoảng 0,70 so với 0,613 của đoán đa số.

Dò tham số trên train (GroupKFold 5 fold, chỉ số AUC CV):

| Mô hình | Tham số tốt nhất | AUC CV | Khoảng AUC CV các tổ hợp |
|---|---|---|---|
| Hồi quy logistic | C = 10 | 0,781 | 0,780–0,781 |
| Rừng ngẫu nhiên | max_depth = 16, min_samples_leaf = 5 | 0,790 | 0,747–0,790 |
| Tăng cường gradient | learning_rate = 0,05, max_iter = 200, max_leaf_nodes = 15 | 0,791 | 0,762–0,791 |

Hồi quy logistic gần như không nhạy với C. Rừng ngẫu nhiên và tăng cường gradient nhạy hơn với tham số, nhưng các tổ hợp tốt nhất đều đạt khoảng 0,79.

### 5.3 Bỏ n_tags khỏi mô hình

Ban đầu mô hình có biến `n_tags` (số tag). Biến này là số tag do người dùng bình chọn, tăng theo độ phổ biến và theo thời gian, nên vi phạm nguyên tắc ở mục 1: chỉ dùng đặc trưng có sẵn lúc ra mắt. Khi còn biến này, AUC dò trên train cao rõ rệt so với AUC test, vì mô hình học được quan hệ không còn đúng cho các game phát hành gần đây. Chúng tôi quyết định loại hẳn biến này, không giữ như một biến "có điều kiện".

Biến `n_tags` đã được bỏ khỏi `FEATURE_COLUMNS`, khỏi bảng đặc trưng và khỏi các script huấn luyện, và được đưa vào danh sách rò rỉ `LEAKAGE_COLUMNS` để test kiểm tra. Các file kết quả cũ và script chẩn đoán liên quan đã bị xóa, và các số liệu trong mục 5.2 là kết quả chạy lại không có `n_tags`.

Biến `n_tags` vẫn được dùng ở hướng 1 và trong báo cáo tổng hợp dữ liệu (`games.parquet`); việc bỏ biến chỉ áp dụng cho mô hình học máy.

## 6. Độ quan trọng đặc trưng (Phần 5)

### 6.1 Phương pháp

Đo độ quan trọng bằng permutation importance theo nhóm, trên tập test, cho mô hình tăng cường gradient (mô hình có F1 cao nhất ở mục 5.2; AUC của ba mô hình gần như ngang nhau).

Với mỗi nhóm đặc trưng g, xáo trộn các giá trị của g trên tập test R = 30 lần, rồi đo mức giảm AUC so với AUC gốc:

$$\Delta_g = \text{AUC}_{\text{gốc}} - \frac{1}{R}\sum_{r=1}^{R} \text{AUC}_{\text{xáo}, g}^{(r)}$$

Nhóm gồm:
- mỗi đặc trưng cơ sở là một nhóm riêng (7 nhóm);
- mọi cột thể loại (21 cột genre_*) là một nhóm duy nhất. Các cột này được xáo cùng một hoán vị hàng, nên tương quan giữa chúng được giữ nguyên. Nếu xáo từng cột riêng, mức giảm sẽ bị đánh giá thấp vì phần tín hiệu còn lại nằm ở cột khác.

Seed 42. Nguồn: `data/processed/ml/importance_gradient_boosting.csv`.

### 6.2 Kết quả

AUC gốc trên tập test: 0,722.

| Nhóm | Số cột | Mức giảm AUC TB | Độ lệch chuẩn |
|---|---|---|---|
| price_cents | 1 | 0,1793 | 0,0068 |
| discount_pct | 1 | 0,0348 | 0,0020 |
| genre_* (tất cả thể loại) | 21 | 0,0163 | 0,0035 |
| has_mac | 1 | 0,0155 | 0,0022 |
| n_genres | 1 | 0,0019 | 0,0011 |
| has_linux | 1 | 0,0005 | 0,0007 |
| release_year | 1 | 0,0000 | 0,0000 |
| price_is_missing | 1 | 0,0000 | 0,0000 |

![Độ quan trọng đặc trưng](../report/ml/figures/permutation_importance_gradient_boosting.png)

Đọc kết quả:
- **Giá chiếm ưu thế rõ rệt.** Xáo giá làm AUC giảm 0,179, lớn hơn tổng các nhóm còn lại. Tỷ lệ success tăng đều theo giá trên 12.577 game có giá: miễn phí 0,148; dưới 5 USD 0,203; 5–10 USD 0,320; 10–20 USD 0,514; từ 20 USD trở lên 0,715.
- **Giảm giá và nền tảng** có tín hiệu nhỏ hơn đáng kể: giảm giá 0,035, thể loại 0,016 (gộp 21 cột), Mac 0,015.
- **Năm phát hành và cờ thiếu giá** không đóng góp (mức giảm 0). Điều này khớp với kết quả cơ sở "chỉ năm" (AUC 0,498).
- Mức giảm bằng 0 hoặc âm nhỏ là nhiễu của phép xáo, không có nghĩa là nhóm có hại.

Lưu ý về giá: `price_cents` là giá hiện tại tại thời điểm thu thập, không phải giá lúc ra mắt (mục 1.1). Mối liên hệ trên phản ánh giá của game đã ra mắt, không phải quyết định giá ban đầu.

### 6.3 So sánh với hướng 1–3

- **Hướng 1 (thể loại và tag):** các cụm tag (ngưỡng 20, 7 cụm có ít nhất 100 game có nhãn) có tỷ lệ success từ 0,153 đến 0,201, so với nền 0,176. Nhóm thể loại trong mô hình có mức giảm AUC 0,016. Cả hai cho thấy cấu trúc thể loại có tín hiệu, nhưng khiêm tốn so với giá.
- **Hướng 3 (hành vi người chơi):** số từ (−0,304) và số vote hữu ích (−0,503) của review khác nhau giữa nhóm success và failure, khi so khớp theo năm và độ phổ biến (`data/processed/behaviour/matched.csv`). Tuy nhiên, các biến này lấy từ review sau ra mắt, và nhãn được tính từ chính số review, nên không được đưa vào mô hình (mục 1.2). Vì vậy chúng không có độ quan trọng trong bảng trên. Mối liên hệ này là lý do loại chúng, không phải đặc trưng dự đoán.

### 6.4 Hạn chế

- Permutation importance đo đóng góp của một nhóm trong mô hình đã huấn luyện, trên một tập test. Nó không đo nhân quả, và có thể đánh giá thấp các nhóm tương quan với nhóm khác nếu không xáo cùng nhau.
- Chỉ phân tích một mô hình (tăng cường gradient). Kết quả của hồi quy logistic và rừng ngẫu nhiên chưa được tính.
- Giá là giá tại thời điểm thu thập (xem trên).

## 7. Độ bền (Phần 6)

### 7.1 Phương pháp

Mô hình: tăng cường gradient với siêu tham số đã chọn ở Phần 4, **không dò lại** cho từng kiểm tra. Lý do: để các kiểm tra chỉ khác nhau ở nhãn hoặc tập con, không khác ở tham số. Để kiểm tra điều này, biến thể mặc định phải tái tạo đúng AUC 0,7225 của mô hình chính. Kết quả: khớp.

Các kiểm tra:
- **12 biến thể nhãn** trong `sensitivity` (2 quần thể xếp hạng × 2 thứ tự ưu tiên × 3 ngưỡng Wilson). Mỗi biến thể dựng lại nhãn cho mọi game có nhãn ở ít nhất một biến thể (20.296 game). Đặc trưng được dựng lại theo cùng cách với Phần 2 và được kiểm tra khớp với `features.parquet`.
- **Chỉ game có ít nhất 50 review** (nhãn mặc định, `ml.min_reviews_robust`).

Tập train và test vẫn chia theo năm phát hành (cắt 2022). Với mỗi kiểm tra, so sánh mô hình với cơ sở "chỉ năm" trên cùng tập test. Hiệu AUC là AUC mô hình trừ AUC cơ sở, với khoảng tin cậy bootstrap ghép cặp 500 lần theo game. Đây là câu trả lời cho câu hỏi "AUC có chỉ hơn cơ sở nhờ năm phát hành không".

Nguồn: `data/processed/ml/robustness.csv`, báo cáo `report/ml/ket_qua_do_ben.md`.

### 7.2 Kết quả

| Kiểm tra | Train | Test | Tỷ lệ success (test) | AUC | AUC chỉ năm | Hiệu AUC | KTC hiệu |
|---|---|---|---|---|---|---|---|
| eligible · failure · w0.75 | 7.167 | 8.573 | 0,96 | 0,645 | 0,540 | 0,105 | [0,068; 0,146] |
| eligible · failure · w0.80 | 5.860 | 6.846 | 0,94 | 0,654 | 0,545 | 0,109 | [0,068; 0,150] |
| eligible · failure · w0.85 | 4.423 | 4.886 | 0,92 | 0,674 | 0,546 | 0,128 | [0,091; 0,169] |
| eligible · success · w0.75 | 7.167 | 8.573 | 0,96 | 0,645 | 0,540 | 0,105 | [0,068; 0,146] |
| eligible · success · w0.80 | 5.860 | 6.846 | 0,94 | 0,654 | 0,545 | 0,109 | [0,068; 0,150] |
| eligible · success · w0.85 | 4.423 | 4.886 | 0,92 | 0,674 | 0,546 | 0,128 | [0,091; 0,169] |
| labelled · failure · w0.75 | 7.164 | 6.596 | 0,42 | 0,728 | 0,502 | 0,226 | [0,208; 0,243] |
| labelled · failure · w0.80 | 6.732 | 6.213 | 0,39 | 0,722 | 0,498 | 0,224 | [0,205; 0,241] |
| labelled · failure · w0.85 | 6.195 | 5.692 | 0,33 | 0,716 | 0,500 | 0,216 | [0,195; 0,236] |
| labelled · success · w0.75 | 7.164 | 6.596 | 0,42 | 0,728 | 0,502 | 0,226 | [0,208; 0,243] |
| labelled · success · w0.80 | 6.732 | 6.213 | 0,39 | 0,722 | 0,498 | 0,224 | [0,205; 0,241] |
| labelled · success · w0.85 | 6.195 | 5.692 | 0,33 | 0,716 | 0,500 | 0,216 | [0,195; 0,236] |
| default, ≥ 50 reviews | 3.832 | 2.838 | 0,85 | 0,640 | 0,489 | 0,151 | [0,116; 0,188] |

### 7.3 Đọc kết quả

- **Biến thể "failure" và "success" cho kết quả giống hệt nhau.** Đây là kiểm chứng lại mục 2: hai điều kiện xung đột không bao giờ cùng đúng, nên thứ tự ưu tiên không đổi nhãn nào.
- **Quần thể "labelled", ngưỡng Wilson 0,75–0,85:** AUC từ 0,716 đến 0,728, hiệu với cơ sở chỉ năm từ 0,216 đến 0,226, khoảng tin cậy luôn dương. Kết luận ổn định qua ngưỡng.
- **Quần thể "eligible" (xếp hạng trên mọi game đủ điều kiện cùng năm):** AUC thấp hơn (0,645–0,674), nhưng **tập nhãn này khác bản chất**. Trong 12.706 game có nhãn theo biến thể này, có 11.147 success và 1.559 failure, nên tỷ lệ success trên test là 0,92–0,96. Bài toán gần như một lớp, AUC và cơ sở không so sánh trực tiếp được với nhãn chính. Hiệu vẫn dương, nhưng đây là một câu hỏi khác.
- **Chỉ game có ít nhất 50 review:** AUC 0,640, cơ sở chỉ năm 0,489, hiệu 0,151. Mô hình vẫn hơn cơ sở, nhưng yếu hơn. Tập này cũng lệch về success (0,847 trên test), và tập test nhỏ hơn (2.838 game).

Kết luận có điều kiện: mô hình hơn cơ sở "chỉ năm" trong mọi kiểm tra, không chỉ nhờ năm phát hành. Tuy nhiên, mức AUC phụ thuộc vào định nghĩa nhãn và tập con: khoảng 0,64–0,73 trên các kiểm tra có tỷ lệ success cân bằng hơn. Báo cáo nên nêu khoảng này, không chỉ một số.

### 7.4 Hạn chế

- Chỉ kiểm tra một mô hình (tăng cường gradient) với siêu tham số cố định.
- Danh sách 20 thể loại one-hot được giữ nguyên từ tập có nhãn mặc định, không chọn lại cho từng biến thể. Lựa chọn này không dùng nhãn, nên không gây rò rỉ, nhưng có thể ảnh hưởng nhẹ đến kết quả của biến thể.
- Các chỉ số F1 và độ chính xác không được báo cáo trong mục này, vì trên các tập lệch (đặc biệt "eligible") chúng không có ý nghĩa.

## 8. Dashboard (Phần 7)

File: `scripts/ml/dashboard.py`, dùng Streamlit. Dashboard chỉ đọc các file đầu ra trong `data/processed/ml/` và không huấn luyện lại. Logic đọc và lọc dữ liệu nằm ở `src/webmining/ml/dashboard_data.py`, có test riêng.

Ba trang:
1. **So sánh mô hình:** bảng AUC, F1, độ chính xác với khoảng tin cậy; biểu đồ AUC có khoảng tin cậy; kiểm tra độ bền (Phần 6); tham số tốt nhất của từng mô hình.
2. **Độ quan trọng đặc trưng:** biểu đồ và bảng mức giảm AUC theo nhóm (Phần 5); tỷ lệ success theo khoảng giá, kèm ghi chú về giá hiện tại.
3. **Tỷ lệ success theo năm và thể loại:** bộ lọc khoảng năm và một thể loại; hiển thị số game, số success, tỷ lệ success và biểu đồ theo năm. Ghi chú: nhãn dùng phân vị trong cùng năm nên tỷ lệ theo năm chịu ảnh hưởng của cách gán nhãn.

Test: `tests/ml/test_dashboard_data.py` (hàm lọc) và `tests/ml/test_dashboard_app.py` (chạy ứng dụng qua `AppTest`, kiểm tra không có lỗi trên cả ba trang). Chưa kiểm tra bằng mắt trên trình duyệt.

## 9. Cách chạy (từ thư mục gốc dự án)

```bash
uv run python scripts/ml/baseline/train.py
uv run python scripts/ml/logreg/train.py
uv run python scripts/ml/random_forest/train.py
uv run python scripts/ml/gradient_boosting/train.py
uv run python scripts/ml/compare.py
uv run python scripts/ml/importance.py
uv run python scripts/ml/robustness.py
uv run streamlit run scripts/ml/dashboard.py   # mở dashboard trên trình duyệt
uv run pytest tests/ml -q
```

Các script huấn luyện in log theo từng bước: dữ liệu, dò tham số, đánh giá, ghi đầu ra.

## 10. Hạn chế

- **Giá là giá hiện tại tại thời điểm thu thập**, không phải giá lúc ra mắt (mục 1.1). Ảnh hưởng của giá là quan hệ thống kê, không phải nhân quả.
- **Kết quả phụ thuộc định nghĩa nhãn:** AUC dao động khoảng 0,64–0,73 khi đổi quần thể xếp hạng hoặc tập con (mục 7). Không nên báo cáo một con số duy nhất.
- **Quần thể "eligible" lệch mạnh** về success (mục 7.3), nên AUC ở đó không so sánh trực tiếp với nhãn chính.
- **Một lần đánh giá trên tập test** với siêu tham số chọn bằng GroupKFold trên train. Không có tập validation thứ hai để kiểm tra lại.
- **Chỉ một mô hình** cho phân tích độ quan trọng (tăng cường gradient) và độ bền.
- **Dashboard** chưa kiểm tra bằng mắt trên trình duyệt; chỉ kiểm tra bằng `AppTest`.

## 11. Kết luận

Metadata có sẵn lúc ra mắt dự đoán được nhãn thành công ở mức vừa phải, với AUC khoảng 0,72 trên tập test theo thời gian. Ba mô hình ngang nhau về AUC, và cả ba đều hơn hẳn cơ sở chỉ dùng năm phát hành (mục 5.2). Kết luận này giữ qua các kiểm tra độ bền (mục 7).

Phần lớn tín hiệu đến từ giá (mục 6). Thể loại có đóng góp nhỏ, khớp với kết quả hướng 1. Các biến hành vi review của hướng 3 có liên hệ với nhãn, nhưng không dùng được để dự đoán vì chúng xuất hiện sau khi nhãn đã được xác định. Chi tiết và cách đọc kết quả nằm ở [report/ml/nhan_xet.md](../report/ml/nhan_xet.md).
