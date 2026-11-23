# Giới thiệu dự án: Phân tích thị trường Steam qua metadata và đánh giá người chơi

Môn học: Web Mining.

## 1. Mục tiêu

Thu thập dữ liệu công khai của game trên Steam (metadata, review của người chơi, số liệu ước tính từ SteamSpy), sau đó phân tích để tìm các yếu tố liên quan đến mức độ thành công của game và hành vi viết review của người chơi.

Đây là phân tích tương quan, không phải phân tích nhân quả.

## 2. Dữ liệu raw đã thu thập

Ngày snapshot: **2026-11-21**. Tất cả dữ liệu là JSON gốc, nén gzip, nằm trong `data/raw/`.

| Thư mục | Nội dung | Số lượng | Dung lượng |
|---|---|---|---|
| `data/raw/store/` | Metadata của từng app (GetItems), một file mỗi app | khoảng 202.000 file | ~797 MB |
| `data/raw/reviews/<app_id>/` | Từng trang review (p001, p002, ...), tối đa 200 review gần nhất mỗi game | 139.489 thư mục, 193.120 file trang, khoảng 967.000 review | ~1,5 GB |
| `data/raw/steamspy/` | Dữ liệu SteamSpy, một file mỗi game đủ điều kiện | 139.489 file | ~550 MB |

Các file đi kèm quá trình tải (không phải dữ liệu phân tích):
- `data/collect.log`: nhật ký tiến trình của các lần chạy.
- `data/logs/requests.jsonl`: log từng request (endpoint, tham số không chứa khóa API, mã trả về, thời gian).
- `data/state.sqlite` và các bản `.bak`: trạng thái từng app ở mỗi giai đoạn, và bảng tóm tắt metadata.
- `data/manifest.json`: số file, số bản ghi, ngày snapshot, phiên bản và mã băm mã nguồn.

### 2.1. Khung mẫu

- Lấy từ `IStoreService/GetAppList` với `include_games=true`: **202.036 app** loại game. Toàn bộ khung được xử lý, không lấy mẫu ngẫu nhiên.
- Đủ điều kiện (là game, đã phát hành đến 2026-11-21, không sắp ra mắt): **139.486 game**.
- Với game đủ điều kiện, lấy metadata, review và SteamSpy.

### 2.2. Các trường dữ liệu

**Metadata (GetItems):**
- `appid`, `name`, `type` (0 là game), `success`.
- `release.steam_release_date` (unix time), `release.is_coming_soon`.
- `purchase_options`: giá gốc, giá cuối, phần trăm giảm giá (`discount_pct`).
- `platforms`, `basic_info.developers`, `basic_info.publishers`.

**Review (GetAppReviews), mỗi review:**
- `recommendationid`, `review` (nội dung), `voted_up` (khuyến nghị).
- `votes_up`, `votes_funny`, `weighted_vote_score`, `comment_count`.
- `timestamp_created`, `timestamp_updated`.
- `author`: `playtime_at_review`, `playtime_forever`, `playtime_last_two_weeks`, `num_reviews`, `last_played`. **SteamID đã bị loại khỏi file.**
- `language` (nhãn API, không đáng tin), `steam_purchase`, `received_for_free`, `written_during_early_access`, `primarily_steam_deck`, `refunded`.
- `query_summary` (chỉ ở trang đầu): `total_positive`, `total_negative`, `total_reviews`, `review_score`.

**SteamSpy (appdetails):**
- `owners` (dạng khoảng, ví dụ `"100,000 .. 200,000"`), `positive`, `negative`.
- `average_forever`, `median_2weeks` (phút), `price` (cent), `genre` (chuỗi ngăn cách bằng dấu phẩy).
- `tags` (dict tag → số vote).

**Không có trong dữ liệu:** giới hạn tuổi, hạn chế vùng, Metacritic, giá gốc đầy đủ cho game miễn phí.

### 2.3. Định nghĩa nhãn (dùng cho phân tích, chưa tính trong dữ liệu raw)

- Chỉ gán nhãn cho game có ít nhất **30 review** (tổng trên Steam).
- Thành công: xếp hạng tổng review trong từng năm phát hành đạt top 25%, và cận dưới Wilson 95% của tỷ lệ positive ≥ 0,80.
- Không thành công: bottom 25% theo tổng review, hoặc tỷ lệ positive < 0,50.
- Nhóm còn lại là nhóm giữa. Game dưới 30 review là chưa có nhãn.

### 2.4. Hạn chế đã biết

- **Review bị thiếu:** với bộ lọc `recent`, API ngừng trả review ở nhiều game lớn dù tổng review còn nhiều. Khoảng 41.000 game có ít review hơn mục tiêu `min(tổng, 200)`.
- **Review chưa khử trùng lặp:** có thể có `recommendationid` trùng ở ranh giới trang. Cần khử trùng trước khi phân tích.
- **Nhãn ngôn ngữ không đáng tin:** API gắn nhãn `english` cho cả review tiếng Trung và tiếng Nga. Cần nhận diện ngôn ngữ từ nội dung.
- **Owners là ước lượng dạng khoảng.** Phần lớn game nằm trong bucket thấp nhất `0 .. 20.000`.
- **Tag thiếu** với khoảng 40% game.
- **Thiên lệch sống sót:** chỉ có game còn trên Steam tại thời điểm thu thập.
- **38 app metadata lỗi** với thông báo "không có trong phản hồi", đã thử đủ 3 lần.

## 3. Chuẩn đầu ra của dự án

1. Nắm vững các bài toán và kỹ thuật trong khai phá dữ liệu cấu trúc web.
   *Understanding the problems and techniques in mining web structure data.*
2. Nắm vững các bài toán và kỹ thuật trong khai phá dữ liệu văn bản web.
   *Understanding the problems and techniques in mining web text data.*
3. Nắm vững các bài toán và kỹ thuật trong khai phá dữ liệu hành vi người dùng trên web.
   *Understanding the problems and techniques in mining user behaviour data.*
4. Nắm vững cách áp dụng các kỹ thuật học máy, trực quan hóa dữ liệu để giải quyết các bài toán trong khai phá web.
   *Understanding the application of machine learning and data visualization in web data mining.*
5. Đề xuất các phương pháp và kỹ thuật cụ thể để giải quyết một bài toán cụ thể trong khai phá web trong bối cảnh làm việc nhóm.
   *Proposing methods and techniques to resolve a specific problem in web mining in the context of teamwork.*

## 4. Đề xuất hướng phân tích

Mỗi hướng ánh xạ tới một chuẩn đầu ra. Có thể làm một hoặc nhiều hướng.

### Hướng 1: cấu trúc web (chuẩn 1)

- **Câu hỏi:** thể loại và tag liên kết với nhau thế nào? Nhóm nào thường đi cùng?
- **Logic:** xây đồ thị hai phía game–thể loại hoặc đồ thị đồng xuất hiện của tag. Tính bậc, độ trung tâm, và phát hiện cộng đồng bằng thuật toán Louvain hoặc label propagation.
- **Công cụ:** `networkx`, `python-louvain` hoặc `networkx.community`.
- **Đầu ra:** biểu đồ mạng, bảng thể loại trung tâm nhất, các cộng đồng thể loại.

### Hướng 2: văn bản web (chuẩn 2)

- **Câu hỏi:** nội dung review của game thành công và không thành công khác nhau ở các từ và chủ đề nào?
- **Logic:**
  1. Nhận diện ngôn ngữ, lấy review tiếng Anh.
  2. TF-IDF so sánh hai nhóm nhãn, lấy từ khóa phân biệt.
  3. Topic model (NMF hoặc LDA) trên review, so sánh phân bố chủ đề giữa hai nhóm.
  4. Phân tích cảm xúc bằng VADER, đối chiếu với `voted_up` để đánh giá độ chính xác.
- **Công cụ:** `langdetect`, `scikit-learn`, `vaderSentiment`, `gensim` hoặc `scikit-learn` cho NMF.
- **Đầu ra:** bảng từ khóa phân biệt, chủ đề nổi bật, độ chính xác VADER.

### Hướng 3: hành vi người dùng (chuẩn 3)

- **Câu hỏi:** thời gian chơi, độ dài review, vote hữu ích khác nhau thế nào giữa game thành công và không thành công?
- **Logic:** so sánh bằng Mann–Whitney. Kiểm soát năm phát hành và số review bằng hồi quy OLS trên biến đã log-transform, sai số HC3. Kiểm tra độ bền với các ngưỡng số review tối thiểu và ngưỡng nhãn.
- **Công cụ:** `scipy.stats`, `statsmodels`.
- **Đầu ra:** bảng hệ số có khoảng tin cậy, biểu đồ so sánh.

### Hướng 4: học máy và trực quan hóa (chuẩn 4)

- **Câu hỏi:** có thể dự đoán nhãn thành công từ metadata, giá, thể loại và số liệu SteamSpy không?
- **Logic:**
  1. Tạo đặc trưng: giá, giảm giá, năm phát hành, số thể loại, có tag, các cờ nền tảng, thời gian chơi trung vị.
  2. Chỉ dùng game có nhãn. Chia tập huấn luyện và kiểm tra theo thời gian hoặc có kiểm soát nhóm.
  3. So sánh hồi quy logistic, random forest và gradient boosting. Đánh giá bằng AUC và F1 trên tập kiểm tra.
  4. Phân tích tầm quan trọng của đặc trưng, tránh rò rỉ thông tin từ các biến dùng để gán nhãn.
- **Công cụ:** `scikit-learn`, `matplotlib`, `streamlit` hoặc `plotly` cho dashboard.
- **Đầu ra:** bảng so sánh mô hình, biểu đồ tầm quan trọng đặc trưng, dashboard tương tác.

### Hướng 5: đề xuất phương pháp (chuẩn 5)

Phần này viết trong báo cáo. Chọn một bài toán cụ thể, ví dụ "dự đoán thành công của game mới từ metadata lúc ra mắt", và mô tả:
- Bài toán và lý do chọn.
- Phương pháp đề xuất, so sánh với một phương pháp cơ sở.
- Cách đánh giá và hạn chế.

Lưu ý: nếu làm nhóm, cần ghi rõ phân công từng thành viên.

## 5. Các bước thực hiện đề xuất

1. Làm sạch: khử trùng lặp review, loại BBCode và URL, nhận diện ngôn ngữ, đổi giá từ cent sang USD, xử lý owners dạng khoảng.
2. Tạo bảng phân tích cấp game và cấp review từ `data/raw/`.
3. Thực hiện các hướng phân tích đã chọn.
4. Viết báo cáo, có phần hạn chế như mục 2.4.

## 6. Ghi chú về việc tái lập

- Dữ liệu raw là căn cứ duy nhất. Có thể tạo lại mọi bảng phân tích từ đây.
- Ngày snapshot là 2026-11-21. Ghi rõ trong báo cáo.
- Nếu cần thu thập lại, cần khóa Steam Web API trong `.env` (đã giữ lại trong dự án này), và cấu hình trong `configs/default.yaml`.

## 9. Trạng thái triển khai

Phần này ghi trạng thái, không thay đổi kế hoạch ở các mục trên.

- Hướng 1 (cấu trúc web, chuẩn 1): hoàn thành. Tiến độ và quyết định: [I_NETWORK.md](I_NETWORK.md). Báo cáo: [report/network/ket_qua.md](../report/network/ket_qua.md) và hai nhận xét viết tay.
- Hướng 2 (văn bản web, chuẩn 2): hoàn thành, gồm kiểm chứng độ bền. Tiến độ và hạn chế: [II_TEXT.md](II_TEXT.md). Báo cáo: [report/text/ket_qua.md](../report/text/ket_qua.md), [nhận xét](../report/text/nhan_xet.md) và [kiểm chứng](../report/text/do_ben.md).
- Hướng 3 (hành vi người dùng, chuẩn 3): hoàn thành. Tiến độ và hạn chế: [III_BEHAVIOUR.md](III_BEHAVIOUR.md). Báo cáo: [report/behaviour/ket_qua.md](../report/behaviour/ket_qua.md) và [nhận xét](../report/behaviour/nhan_xet.md).
- Hướng 4 (học máy và trực quan), hướng 5 (đề xuất phương pháp): chưa bắt đầu. Nhãn thành công cho hướng 4 đã có sẵn từ hướng 1 (`data/processed/network/game_labels.parquet`).

