# Hướng 2: khai phá văn bản review, tiến độ và ghi chép

Hướng 2 trả lời: review của game thành công và không thành công khác nhau ở từ khóa và chủ đề nào, và VADER có đoán đúng khuyến nghị của người chơi không. Mục tiêu chi tiết nằm ở [GIOI_THIEU.md](GIOI_THIEU.md), mục 4, hướng 2.

## 1. Dữ liệu đầu vào

- Review: `data/raw/reviews/` (193.120 trang, 967.026 review đã lưu).
- Nhóm so sánh: 4.889 game success và 8.056 game failure, từ `data/processed/network/game_labels.parquet` (xem [I_NETWORK.md](I_NETWORK.md), mục 8).
- Review của nhóm so sánh đọc được: 342.014. Sau khử trùng `recommendationid`: 341.479 (535 trùng bị bỏ). Tiếng Anh theo langdetect: 287.213.

## 2. Các bước đã làm

| Bước | Mô tả | Trạng thái |
|---|---|---|
| Trích xuất | Đọc review của game success và failure, khử trùng | xong |
| Làm sạch | Bỏ BBCode, URL, khoảng trắng thừa; giữ chữ hoa/thường | xong |
| Ngôn ngữ | langdetect, seed cố định, đa tiến trình | xong |
| Từ khóa | Log-odds có prior (Monroe và cộng sự) và TF-IDF theo nhóm | xong |
| Chủ đề | NMF 10 chủ đề, đo độ ổn định qua 3 seed | xong |
| So sánh chủ đề | Mann-Whitney, hiệu chỉnh Holm cho 10 chủ đề | xong |
| VADER | Điểm compound đối chiếu với `voted_up`: AUC, độ chính xác, baseline | xong |
| Baseline học có giám sát | TF-IDF + hồi quy logistic, kiểm định chéo 5 lần | xong |
| Kiểm chứng | Giới hạn 20 review/game, k = 8 và 12, lỗi VADER theo độ dài | xong |
| Độ nhạy nhãn | Chạy lại kết luận với 12 định nghĩa nhãn (xem mục 6) | xong |
| Đặt tên chủ đề | Hai thành viên đặt tên độc lập trên 30 review mỗi chủ đề | **chờ người điền** |
| Mã hóa lỗi VADER | Hai thành viên mã hóa 100 ca sai độc lập | **chờ người điền** |

## 3. File đã tạo hoặc sửa

**Mã nguồn:**
- `src/webmining/text/`: `clean.py` (làm sạch, nhận diện ngôn ngữ), `extract.py` (đọc trang review, khử trùng), `stats.py` (log-odds, Holm, số liệu VADER).
- `scripts/text/extract_reviews.py`: trích xuất và nhận diện ngôn ngữ.
- `scripts/text/analyze_text.py`: từ khóa, NMF, VADER, biểu đồ, báo cáo.
- `scripts/text/robustness_text.py`: kiểm chứng độ bền (giới hạn review, số chủ đề, lỗi VADER).
- `scripts/text/supervised_baseline.py`: baseline học có giám sát.
- `scripts/text/make_human_tasks.py` và `score_human_tasks.py`: tài liệu và chấm độ đồng thuận cho hai việc người đọc.
- `tests/text/`: test cho làm sạch, khử trùng, log-odds, Holm, VADER và kiểm chứng.

**Dữ liệu** trong `data/processed/text/`:
- `reviews.parquet`, `extract_summary.json`, `keywords.csv`, `nmf_stability.csv`, `topics_terms.csv`, `topics_summary.csv`, `vader_metrics.csv`, `vader_scores.parquet`.
- `supervised_baseline.csv`, `supervised_summary.json`.
- `robustness/`: so sánh giới hạn review, chủ đề k = 8 và 12, VADER theo độ dài, ví dụ lỗi, ví dụ chủ đề.
- `human/`: `topic_naming_sample.csv`, `vader_error_codebook.csv`, `codebook.md`.

**Báo cáo** trong `report/text/`:
- `ket_qua.md` (tự sinh), `do_ben.md` (tự sinh), `nhan_xet.md` (viết tay).
- `figures/`: từ khóa, chủ đề, ROC của VADER.

## 4. Phương pháp

- **Làm sạch:** bỏ thẻ BBCode, URL, khoảng trắng thừa. Giữ chữ hoa/thường vì VADER dùng dấu hiệu này.
- **Ngôn ngữ:** langdetect với seed 0. Review dưới 20 ký tự là `unknown` và bị loại khỏi phân tích văn bản. Nhãn `language` của API không dùng.
- **Từ khóa:** log-odds có prior Dirichlet, tổng trọng số prior 500 phân bổ theo tần suất toàn corpus.
- **Chủ đề:** TF-IDF (uni-gram và bi-gram) rồi NMF 10 chủ đề, khởi tạo `nndsvdar` có ngẫu nhiên theo seed. Tỷ lệ chủ đề của mỗi review = W chuẩn hóa tổng bằng 1.
- **So sánh chủ đề:** Mann-Whitney hai phía, hiệu chỉnh Holm.
- **VADER:** compound ≥ 0,05 là dương. AUC đo khả năng xếp hạng; độ chính xác và baseline lớp đa số đo khả năng phân loại.
- **Baseline học có giám sát:** TF-IDF và hồi quy logistic trên `voted_up`, kiểm định chéo 5 lần theo tầng (seed 0). Đây là mốc để đánh giá VADER, không phải mô hình triển khai.

## 5. Kết quả chính

- **Từ khóa:** success dùng từ khen ngợi (best, amazing, love, fun, great) và từ về nội dung (story, combat, dlc). Failure dùng từ kỹ thuật và trạng thái (controls, price, tutorial, early access, abandoned).
- **Chủ đề:** chủ đề 1 (nhận xét chung về cốt truyện, lối chơi và lỗi) nghiêng về failure (0,340 so với 0,276). Các chủ đề khen ngợi nghiêng về success.
- **VADER:** AUC 0,772, độ chính xác 0,786, baseline lớp đa số 0,784. VADER không vượt baseline một cách có ý nghĩa.
- **Baseline học có giám sát:** AUC 0,947 ± 0,002, độ chính xác 0,902 ± 0,001. Mô hình học từ chính văn bản hiệu quả hơn VADER rất nhiều, nên văn bản có tín hiệu khuyến nghị mạnh; VADER chỉ là từ điển cố định chưa thích nghi với ngôn ngữ game.
- **Độ bền:** giới hạn 20 review mỗi game giữ được thứ tự từ khóa (Spearman 0,855). Chiều hướng chủ đề giữ nguyên ở k = 8 và 12. Chủ đề 1 luôn nghiêng về failure.
- **Lỗi VADER:** ở review success dưới 50 ký tự, độ chính xác 0,716 so với baseline 0,931, vì từ lóng như "peak" không có điểm trong từ điển. Đây là giả thuyết; việc mã hóa 100 ca sai (mục 2) sẽ kiểm chứng.

## 6. Độ nhạy với định nghĩa nhãn

Chạy lại kết luận hướng 2 với 12 biến thể nhãn (quần thể xếp hạng × thứ tự ưu tiên × ngưỡng Wilson). Chi tiết trong [sensitivity/ket_qua.md](../report/sensitivity/ket_qua.md).

- Chủ đề 1 nghiêng về failure với p Holm < 0,05 ở **12/12** biến thể.
- VADER không vượt baseline lớp đa số (chênh lệch < 0,01) ở **12/12** biến thể.
- Thứ tự ưu tiên khi xung đột không đổi nhãn nào (điều kiện success và failure không thể cùng đúng).

## 7. Quyết định đã chốt

Xác nhận ngày 23/11/2026:
- Đơn vị phân tích: mỗi review là một mẫu.
- Lọc tiếng Anh: langdetect trên nội dung, không dùng nhãn API.
- Số chủ đề NMF: 10.

## 8. Hạn chế

- **Phụ thuộc giữa các review:** kiểm chứng bằng giới hạn 20 review mỗi game cho thấy kết quả không do game lớn chi phối. Chưa kiểm chứng với mức giới hạn khác.
- **p-value với mẫu lớn:** gần 287 nghìn review khiến hầu hết chênh lệch có p nhỏ. Đọc độ lớn chênh lệch song song với p.
- **Tên chủ đề:** hiện chỉ là gợi ý từ các từ đại diện. Phải chờ hai thành viên đặt tên độc lập (mục 2) rồi đối chiếu.
- **VADER:** nguyên nhân sai lệch ở nhóm success là giả thuyết, chưa mã hóa.
- **Loại bỏ review ngắn:** 43.141 review dưới 20 ký tự không được phân tích văn bản.
- **Chỉ review gần nhất:** tối đa 200 review gần nhất mỗi game (bộ lọc `recent`).

