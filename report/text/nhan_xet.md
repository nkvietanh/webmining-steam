# Hướng 2: nhận xét kết quả khai phá văn bản review

Đây là phần nhận xét dựa trên kết quả tự sinh. Số liệu đầy đủ nằm trong [ket_qua.md](ket_qua.md). Các bảng dữ liệu nằm trong [data/processed/text/](../../data/processed/text/).

**Phạm vi.** Review tiếng Anh của 12.945 game có nhãn success (4.889) hoặc failure (8.056). Game middle không đưa vào phân tích chính. Tổng cộng 287.213 review tiếng Anh: 170.612 của game success và 116.601 của game failure.

## 1. Tóm tắt

- **Từ khóa:** review của game success dùng nhiều từ khen ngợi (best, amazing, love, fun, great) và từ về nội dung (story, combat, dlc, mods). Review của game failure nhắc đến điều kiện kỹ thuật và trải nghiệm (players, controls, price, screen, menu, tutorial), cùng các từ như early access, abandoned, bad.
- **Chủ đề:** chủ đề NMF nổi bật nhất là chủ đề 1 ("just, time, story, gameplay"), xuất hiện nhiều hơn ở failure (0,340 so với 0,276). Các chủ đề khen ngợi (best/played, love/amazing, great story) xuất hiện nhiều hơn ở success.
- **VADER:** điểm compound có khả năng xếp hạng khá (AUC 0,772), nhưng độ chính xác khi phân loại theo ngưỡng 0,05 chỉ 0,786, gần bằng baseline đoán theo lớp đa số (0,784). Đây là kết quả quan trọng nhất: VADER không đủ tốt để thay thế voted_up.

## 2. Từ khóa phân biệt

![Từ khóa phân biệt](figures/keywords_log_odds.png)

Biểu đồ hiển thị z của log-odds có prior cho 10 từ mỗi nhóm. Từ dương dùng nhiều hơn ở success.

Nhận xét:
- **Phía success:** các từ khen ngợi chiếm đa số (best, amazing, love, fun, great, loved, favorite). Nhóm này còn có từ về nội dung đáng chú ý: story, combat, mods, dlc, và cụm từ như "love game", "great game". Điều này gợi ý (chưa kiểm chứng) rằng review của game thành công hay nhắc đến cốt truyện, chiến đấu và mở rộng (mods, dlc).
- **Phía failure:** các từ mô tả trải nghiệm kỹ thuật và tiến độ: controls, screen, menu, interface, tutorial, levels, minutes. Từ "players" đứng đầu, nhưng từ này xuất hiện cả trong mô tả game (ví dụ nói về chế độ nhiều người chơi), nên cần thận trọng khi diễn giải. Ngoài ra còn các từ về trạng thái phát triển: early access, abandoned, potential, developer.
- **Diễn giải thận trọng:** đây là tương quan giữa từ và nhãn game, không phải nguyên nhân. Ví dụ "early access" xuất hiện nhiều ở failure có thể vì nhiều game Early Access bị bỏ dở, không phải vì từ này làm game thất bại.

## 3. Chủ đề NMF

![Tỷ lệ chủ đề](figures/topic_prevalence.png)

Bảng chi tiết (tỷ lệ trung bình, chênh lệch, p và p đã hiệu chỉnh Holm) nằm trong [ket_qua.md](ket_qua.md). Tóm tắt:

| Chủ đề | Từ đại diện | Success | Failure | Chênh lệch |
|---|---|---|---|---|
| 1 | just, time, story, gameplay | 0,276 | 0,340 | −0,064 |
| 5 | best, played | 0,084 | 0,047 | +0,037 |
| 6 | love, amazing | 0,073 | 0,042 | +0,031 |
| 4 | great, great story | 0,076 | 0,057 | +0,020 |
| 2 | fun, fun game | 0,094 | 0,076 | +0,017 |
| 8 | it's, worth | 0,072 | 0,102 | −0,030 |

Nhận xét:
- **Chủ đề 1 là chủ đề khác biệt nhất.** Nó chiếm khoảng 28 đến 34% review và nghiêng về failure. Các review mẫu là nhận xét dài về cốt truyện, lối chơi và lỗi kỹ thuật, nhiều câu có chê bai (ví dụ "very little content", "the worst"). Tên gợi ý là "nhận xét dài về cốt truyện và lối chơi" (xem mục 7).
- **Các chủ đề khen ngợi (5, 6, 4, 2)** xuất hiện nhiều hơn ở success, với chênh lệch 0,017 đến 0,037.
- **Chủ đề 8 ("it's worth")** nghiêng về failure. Cụm "not worth" xuất hiện trong 2.199 review failure, ví dụ "it is not worth $13 USD".
- **Độ ổn định:** với ba seed, các chủ đề gần như giống hệt nhau (cosine khớp tối ưu gần 1,0). NMF hội tụ về cùng một nghiệm nên đo độ ổn định theo seed không đủ. Độ nhạy với số chủ đề được kiểm chứng riêng ở mục 6: chiều hướng của các chủ đề chính giữ nguyên khi đổi k.
- **p-value rất nhỏ:** với gần 290.000 review, mọi chênh lệch đều có p nhỏ. Vì vậy nên đọc độ lớn chênh lệch song song với p. Chênh lệch dưới 0,01 (chủ đề 3, 7, 9, 10) là nhỏ, dù có ý nghĩa thống kê.

## 4. VADER so với khuyến nghị

![ROC của VADER](figures/vader_roc.png)

| Nhóm | n | AUC | Độ chính xác | Baseline (lớp đa số) |
|---|---|---|---|---|
| Tất cả | 287.213 | 0,772 | 0,786 | 0,784 |
| Success | 170.612 | 0,762 | 0,803 | 0,867 |
| Failure | 116.601 | 0,787 | 0,762 | 0,662 |

Nhận xét:
- **Khả năng xếp hạng (AUC) khá:** VADER phân biệt được review khuyến nghị và không khuyến nghị tương đối tốt (0,77 đến 0,79 ở cả hai nhóm).
- **Độ chính xác gần baseline ở tổng thể:** đoán "khuyến nghị" cho mọi review cũng đạt 0,784, gần bằng VADER (0,786). VADER chỉ thắng baseline rõ rệt ở nhóm failure (0,762 so với 0,662), vì ở đó đa số review không khuyến nghị.
- **Ở nhóm success, VADER kém hơn baseline:** độ chính xác 0,803 so với baseline 0,867. Chưa phân tích nguyên nhân; có thể do review khuyến nghị dùng giọng chê nhẹ hoặc hài hước. Cần đọc mẫu review bị phân loại sai để xác nhận.
- **Hệ quả thực tế:** VADER phù hợp để xếp hạng hoặc để tóm tắt xu hướng chung, nhưng không đáng tin để phân loại từng review. Dùng voted_up là nhãn tốt hơn.

## 5. Hạn chế

- **Phụ thuộc giữa các review:** nhiều review đến từ cùng một game, nên không độc lập. Game có nhiều review chi phối các từ và chủ đề. Chưa có bước giới hạn số review mỗi game.
- **Nhãn ở cấp game:** so sánh success và failure là tương quan ở mức review, không phải nhân quả.
- **Lọc ngôn ngữ:** 43.141 review (khoảng 12,6% trên 341.479 review đã khử trùng) không nhận diện được vì ngắn hơn 20 ký tự. Nhóm này bị loại khỏi mọi phân tích văn bản, nên kết quả chỉ đại diện cho review đủ dài.
- **Chỉ có 200 review gần nhất mỗi game:** bộ lọc `recent` của API. Kết quả phản ánh review gần đây, không phải toàn bộ lịch sử.
- **Stop word và đặc trưng:** TF-IDF bỏ stop word tiếng Anh và giới hạn 20.000 đặc trưng, nên một số từ có ý nghĩa có thể bị bỏ.
- **Thiên lệch sống sót:** chỉ có game còn trên Steam tại thời điểm thu thập.

## 6. Kiểm chứng độ bền

Kết quả của mục 1 đến 5 được kiểm chứng lại theo ba hướng ([do_ben.md](do_ben.md)).

**Giới hạn 20 review mỗi game.** 10% game có nhiều review nhất chiếm 52% review tiếng Anh, và game success có trung bình 35 review so với 15,5 của failure. Khi giới hạn 20 review mỗi game:
- Z của từ khóa vẫn tương quan Spearman 0,855 với bản đầy đủ. 18/20 từ success và 15/20 từ failure đầu bảng trùng nhau.
- Chiều hướng của mọi chủ đề giữ nguyên. Chủ đề 1 vẫn nghiêng về failure (−0,055 so với −0,064).
- VADER gần như không đổi (AUC 0,770 so với 0,772; độ chính xác 0,782 so với 0,786).

Kết luận: kết quả không do vài game lớn chi phối.

**Số chủ đề k = 8, 12.** Các chủ đề khen ngợi (fun, good, great, best, love, it's worth) giữ nguyên chiều hướng ở cả k = 8 và k = 12, với độ khớp chủ đề từ 0,54 đến 1,0. Chủ đề 1 giữ chiều hướng âm (−0,072 ở k = 8, −0,065 ở k = 12). Chủ đề "like" và "really" chỉ khớp rõ ở k = 12 (Jaccard 1,0 và 0,82); ở k = 8 không có chủ đề khớp rõ (Jaccard dưới 0,2), nên không kết luận được về chúng ở k = 8. Từ đại diện của chủ đề 1 thay đổi theo k (ví dụ "just, time, story" ở k = 10, "like, just, really, time, story" ở k = 8), nên tên chủ đề này phụ thuộc vào k. Đây là điểm cần nói rõ khi báo cáo.

## 7. Tên chủ đề

Đặt tên dựa trên ba review mẫu cao nhất của mỗi chủ đề. Tên chỉ là gợi ý từ đọc mẫu, không phải nhãn có kiểm định.

| Chủ đề | Từ đại diện | Tên gợi ý | Ghi chú |
|---|---|---|---|
| 1 | just, time, story, gameplay | Nhận xét dài về cốt truyện và lối chơi | Có cả khen và chê; thiên về chê ở failure |
| 2 | fun, fun game, game fun | Vui, thú vị | Khen đơn giản |
| 3 | good, good game, pretty good | Tốt, tích cực nhẹ | Có ví dụ kèm chê lỗi ("many bugs, but still a good game") |
| 4 | great, great story | Tuyệt vời | Khen mức độ cao |
| 5 | best, played | Tốt nhất, đã chơi | Thường gắn với trải nghiệm cá nhân |
| 6 | love, amazing | Yêu thích | Khen mạnh về cảm xúc |
| 7 | play, friends | Hành động chơi, chơi cùng bạn | Từ "play" dùng nhiều nghĩa (ví dụ "A toddler without arms could play this") |
| 8 | it's, worth, price | Đánh giá giá trị và trải nghiệm chung | Hỗn hợp; "not worth" nghiêng về failure |
| 9 | like, games, feels | Thích | Khen nhẹ |
| 10 | really, really fun, enjoyed | Thích, ấn tượng | Khen nhẹ, mức độ cảm xúc thấp hơn chủ đề 6 |

Nhận xét: các chủ đề 2 đến 6, 9 và 10 đều là khen ngợi với mức độ khác nhau. Sự khác biệt giữa success và failure ở các chủ đề này thể hiện mức độ khen mạnh hay nhẹ, không phải khác biệt về nội dung. Chủ đề 1 và 8 mới là chủ đề có nội dung khác nhau rõ.

## 8. Lỗi VADER

Độ chính xác theo độ dài review ([vader_by_length.csv](../../data/processed/text/robustness/vader_by_length.csv)):

| Nhóm | Độ dài | Độ chính xác VADER | Baseline (lớp đa số) |
|---|---|---|---|
| success | dưới 50 ký tự | 0,716 | 0,931 |
| success | 50 đến 199 | 0,816 | 0,898 |
| success | 200 đến 499 | 0,837 | 0,847 |
| success | từ 500 | 0,796 | 0,778 |
| failure | dưới 50 ký tự | 0,741 | 0,692 |
| failure | 50 đến 199 | 0,785 | 0,683 |
| failure | 200 đến 499 | 0,774 | 0,661 |
| failure | từ 500 | 0,728 | 0,627 |

Nhận xét:
- **Review ngắn ở success là điểm yếu lớn nhất.** Với review dưới 50 ký tự, VADER chỉ đạt 0,716 trong khi đoán "khuyến nghị" đạt 0,931. Ví dụ: "Music is peak. News tickers are peak." có điểm 0, nên bị coi là không khuyến nghị. Từ lóng như "peak", "goat" không có trong từ điển của VADER.
- **Review dài và hỗn hợp là điểm yếu thứ hai.** Với review trên 500 ký tự ở failure, độ chính xác 0,728 thấp hơn các độ dài khác. Ví dụ điển hình: review khen rồi chê ("Loved the concept... but the developer seems to have lost interest"). VADER lấy điểm dương từ các từ khen và bỏ qua phần chê.
- **Khi VADER đúng hơn baseline:** ở failure với review từ 50 ký tự trở lên, VADER tốt hơn đoán theo lớp đa số. Đây là nhóm review chê rõ ràng, nơi từ điển cảm xúc phát hiện được.

Kết luận: VADER không phải công cụ thay thế voted_up, đặc biệt với review ngắn và từ lóng. Có thể dùng VADER như một chỉ báo xu hướng chung cho review dài.

## 9. So với baseline học có giám sát

Để đánh giá VADER, một mô hình TF-IDF và hồi quy logistic được huấn luyện trên chính `voted_up` của cùng tập review tiếng Anh, với kiểm định chéo 5 lần ([supervised_summary.json](../../data/processed/text/supervised_summary.json)).

| Phương pháp | AUC | Độ chính xác |
|---|---|---|
| VADER (từ điển cố định) | 0,772 | 0,786 |
| TF-IDF + hồi quy logistic (học có giám sát) | 0,947 | 0,902 |
| Đoán lớp đa số | — | 0,784 |

Kết luận: văn bản chứa tín hiệu khuyến nghị mạnh, và mô hình học từ dữ liệu khai thác được tín hiệu đó tốt hơn VADER rất nhiều. VADER là từ điển chung chưa thích nghi với ngôn ngữ game (từ lóng, mỉa mai), nên không phải công cụ phù hợp để thay voted_up trong nghiên cứu này. Baseline này cũng là mốc để đánh giá các phương pháp cho hướng 4.

## 10. Độ nhạy với định nghĩa nhãn

Kết luận của hướng 2 được kiểm tra với 12 biến thể nhãn ([sensitivity/ket_qua.md](../sensitivity/ket_qua.md)):

- Chủ đề 1 nghiêng về failure với p đã hiệu chỉnh Holm dưới 0,05 ở **12/12** biến thể.
- VADER không vượt baseline lớp đa số (chênh lệch dưới 0,01) ở **12/12** biến thể.
- Thứ tự ưu tiên khi xung đột không thay đổi nhãn nào.

## 11. Trạng thái các việc cần người đọc

Hai việc sau cần hai thành viên thực hiện độc lập, nên chưa có kết quả:

- **Đặt tên chủ đề:** 30 review mỗi chủ đề trong [topic_naming_sample.csv](../../data/processed/text/human/topic_naming_sample.csv). Tên ở mục 7 vẫn là gợi ý của người viết báo cáo.
- **Mã hóa lỗi VADER:** 100 ca sai trong [vader_error_codebook.csv](../../data/processed/text/human/vader_error_codebook.csv), theo bảng mã trong [codebook.md](../../data/processed/text/human/codebook.md). Các giả thuyết ở mục 8 sẽ được kiểm chứng khi có kết quả mã hóa và độ đồng thuận (Cohen's kappa).
