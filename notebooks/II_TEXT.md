# Hướng 2: Khai phá văn bản review

**Câu hỏi nghiên cứu.** Review của game thành công và không thành công khác nhau ở từ khóa và chủ đề nào? VADER, một bộ từ điển cảm xúc có sẵn, có đoán đúng khuyến nghị của người chơi (`voted_up`) không, và so với một mô hình học có giám sát thì thế nào?

Mục tiêu chi tiết và chuẩn đầu ra nằm ở [GIOI_THIEU.md](GIOI_THIEU.md), mục 4, hướng 2. Hướng 1 (cấu trúc thể loại và tag) xem [I_NETWORK.md](I_NETWORK.md), hướng 3 (hành vi người chơi) xem [III_BEHAVIOUR.md](III_BEHAVIOUR.md).

---

## 1. Dữ liệu đầu vào

| Thông tin | Giá trị |
|---|---|
| Nguồn | Steam `IUserReviewsService/GetAppReviews`, file raw `data/raw/reviews/<app_id>/pNNN.json.gz` |
| Trường dùng | `recommendationid`, nội dung `review`, `voted_up`, `votes_up`, `language` (nhãn API, chỉ tham khảo) |
| Quần thể | 12.945 game có nhãn success hoặc failure (4.889 success, 8.056 failure) |
| Nhãn | `data/processed/network/game_labels.parquet`, cùng định nghĩa với hướng 1 |
| Số review | 342.014 đọc được, 535 trùng bỏ, còn 341.479 |
| Tiếng Anh | 287.213 review (langdetect), gồm 170.612 của success và 116.601 của failure |

**Ghi chú về giới hạn dữ liệu.** Mỗi game chỉ có tối đa 200 review gần nhất (bộ lọc `recent`). 43.141 review quá ngắn (dưới 20 ký tự) nên không nhận diện được ngôn ngữ và bị loại khỏi phân tích văn bản.

---

## 2. Các file liên quan

**Mã nguồn**

| File | Vai trò |
|---|---|
| `src/webmining/text/clean.py` | Làm sạch văn bản (bỏ BBCode, URL, khoảng trắng); nhận diện ngôn ngữ bằng langdetect |
| `src/webmining/text/extract.py` | Đọc trang review, khử trùng `recommendationid` |
| `src/webmining/text/stats.py` | Log-odds có prior, hiệu chỉnh Holm, số liệu VADER (AUC, độ chính xác) |
| `scripts/text/extract_reviews.py` | Trích xuất review nhóm so sánh, làm sạch, nhận diện ngôn ngữ |
| `scripts/text/analyze_text.py` | Từ khóa, chủ đề NMF, so sánh chủ đề, VADER, biểu đồ, báo cáo |
| `scripts/text/supervised_baseline.py` | Baseline học có giám sát (TF-IDF + hồi quy logistic) |
| `scripts/text/robustness_text.py` | Kiểm chứng: giới hạn review mỗi game, số chủ đề k, lỗi VADER theo độ dài |
| `scripts/text/make_human_tasks.py` | Tạo tài liệu để người đọc đặt tên chủ đề và mã hóa lỗi VADER |
| `scripts/text/score_human_tasks.py` | Tính độ đồng thuận (Cohen's kappa) sau khi người đọc điền |
| `scripts/sensitivity/` | Chạy lại phần chủ đề và VADER với 12 định nghĩa nhãn |
| `tests/text/` | Kiểm thử làm sạch, khử trùng, log-odds, Holm, VADER, kiểm chứng |

**Dữ liệu trung gian** (`data/processed/text/`): `reviews.parquet` (review đã làm sạch, có ngôn ngữ và nhãn), `extract_summary.json`, `keywords.csv`, `nmf_stability.csv`, `topics_terms.csv`, `topics_summary.csv`, `vader_metrics.csv`, `vader_scores.parquet`, `supervised_baseline.csv`, `supervised_summary.json`, thư mục `robustness/`, thư mục `human/`.

**Báo cáo** (`report/text/`): `ket_qua.md` và `do_ben.md` (tự sinh), `nhan_xet.md` (viết tay), và `figures/`.

---

## 3. Quy trình thực hiện

### 3.1 Trích xuất và làm sạch

1. Đọc mọi review của 12.945 game có nhãn, khử trùng theo `recommendationid`.
2. Làm sạch bằng biểu thức chính quy:
   - bỏ thẻ BBCode dạng `[tag]` hoặc `[tag=...]`;
   - bỏ URL bắt đầu bằng `http(s)://` hoặc `www.`;
   - rút gọn khoảng trắng và cắt đầu cuối.
   Chữ hoa và chữ thường được giữ nguyên, vì VADER dùng dấu hiệu này (chữ in hoa nhấn mạnh cảm xúc).
3. Nhận diện ngôn ngữ bằng langdetect với `DetectorFactory.seed = 0` để kết quả tái lập được. Nhãn `language` của API không dùng vì không đáng tin. Review dưới 20 ký tự được gán `unknown`.

### 3.2 Từ khóa phân biệt (`analyze_text.py`)

Hai đại lượng cho mỗi từ $w$:

**Log-odds có prior (Monroe và cộng sự, 2008).** Gọi $y^A_w$, $y^B_w$ là số lần từ $w$ xuất hiện ở nhóm A (success) và B (failure), $n^A$, $n^B$ là tổng số từ của mỗi nhóm, $\alpha_w$ là prior Dirichlet cho $w$ và $\alpha_0 = \sum_w \alpha_w$:

$$\delta_w = \log\frac{y^A_w + \alpha_w}{n^A + \alpha_0 - y^A_w - \alpha_w} - \log\frac{y^B_w + \alpha_w}{n^B + \alpha_0 - y^B_w - \alpha_w}$$

$$\sigma_w^2 = \frac{1}{y^A_w + \alpha_w} + \frac{1}{y^B_w + \alpha_w}, \qquad z_w = \frac{\delta_w}{\sigma_w}$$

Prior $\alpha_w$ phân bổ theo tần suất toàn corpus với tổng $\alpha_0 = 500$. Vì vậy các từ hiếm không tạo $z$ lớn một cách giả tạo. $\delta_w > 0$ nghĩa là từ dùng nhiều hơn ở success.

**TF-IDF trung bình theo nhóm.** Dùng để đối chiếu, không dùng để xếp hạng. Trọng số TF-IDF của từ $t$ trong review $d$:

$$\text{tfidf}(t,d) = \text{tf}(t,d) \cdot \left(\ln\frac{1+N}{1+\text{df}(t)} + 1\right), \quad \text{chuẩn hóa L2 theo } d$$

với $N$ là số review và $\text{df}(t)$ là số review chứa $t$. Cấu hình: uni-gram và bi-gram, `min_df` = 10, `max_df` = 0,5, tối đa 20.000 đặc trưng, bỏ stop word tiếng Anh.

### 3.3 Chủ đề NMF (`analyze_text.py`)

Ma trận TF-IDF $X \in \mathbb{R}^{N \times V}$ được phân rã không âm:

$$X \approx WH, \qquad \min_{W,H \ge 0} \lVert X - WH \rVert_F^2$$

với $k = 10$ chủ đề. Hàng $H_t$ là phân bố từ của chủ đề $t$; từ đại diện là 10 từ có trọng số lớn nhất trong $H_t$. Tỷ lệ chủ đề của review $d$ là:

$$s_{dt} = \frac{W_{dt}}{\sum_{t'} W_{dt'}}, \qquad \sum_t s_{dt} = 1$$

Khởi tạo `nndsvdar` với `random_state = 0`.

**Độ ổn định.** Với mỗi seed, ghép các chủ đề với seed chuẩn bằng thuật toán Hungarian trên ma trận cosine giữa các hàng $H$. Ba seed cho cosine khớp tối ưu gần 1,0 (0,99999999), nên nghiệm hội tụ về cùng một cấu trúc.

### 3.4 So sánh chủ đề giữa hai nhóm

Với mỗi chủ đề $t$, kiểm định Mann-Whitney hai phía trên $s_{dt}$ giữa review success và failure. Sau đó hiệu chỉnh Holm cho 10 chủ đề. Với $m$ kiểm định và các p-value đã sắp tăng dần $p_{(1)} \le \dots \le p_{(m)}$:

$$\tilde p_{(i)} = \max_{j \le i} \min\{1,\ (m - j + 1)\,p_{(j)}\}$$

Chênh lệch trung bình: $\Delta_t = \overline{s_{dt}}^{\,\text{success}} - \overline{s_{dt}}^{\,\text{failure}}$.

### 3.5 VADER so với voted_up (`stats.py`)

VADER trả về điểm compound $c \in [-1, 1]$, tổng hợp từ các từ cảm xúc có điểm trong từ điển, đã chuẩn hóa về $[-1, 1]$. Quy ước: $c \ge 0{,}05$ là khuyến nghị (dương), ngược lại là không khuyến nghị.

Các số đo so với nhãn `voted_up`:

$$\text{độ chính xác} = \frac{TP + TN}{N}, \qquad \text{AUC} = P(c_{+} > c_{-})$$

AUC là xác suất một review khuyến nghị có điểm cao hơn một review không khuyến nghị được chọn ngẫu nhiên. Baseline là tỷ lệ của lớp đa số, tức là đoán mọi review theo lớp phổ biến nhất.

### 3.6 Baseline học có giám sát (`supervised_baseline.py`)

Mô hình hồi quy logistic trên TF-IDF để dự đoán `voted_up`:

$$P(y = 1 \mid x) = \sigma(w^\top x + b), \qquad \min_{w,b} \; \frac{1}{2}\lVert w \rVert^2 + C\sum_i \log(1 + e^{-y_i(w^\top x_i + b)})$$

với $C = 1$ và kiểm định chéo 5 lần phân tầng (seed 0). Mục đích: mốc so sánh cho VADER, không phải mô hình triển khai.

### 3.7 Kiểm chứng độ bền (`robustness_text.py`)

- **Giới hạn 20 review mỗi game.** Lấy ngẫu nhiên tối đa 20 review mỗi game (seed 0), chạy lại từ khóa và VADER. So sánh thứ tự từ khóa bằng hệ số tương quan hạng Spearman:

$$\rho = 1 - \frac{6\sum_i d_i^2}{n(n^2-1)}$$

với $d_i$ là hiệu hạng của từ $i$ giữa hai bản.

- **Số chủ đề k = 8 và 12.** Chạy NMF với k khác và ghép từng chủ đề của k = 10 với chủ đề gần nhất (Jaccard tập từ đại diện).
- **Lỗi VADER theo độ dài.** Chia review theo số ký tự và tính độ chính xác từng bin.

### 3.8 Định nghĩa nhãn và kiểm tra độ nhạy

Chạy lại phần chủ đề và VADER với 12 biến thể nhãn (chi tiết ở [report/sensitivity/ket_qua.md](../report/sensitivity/ket_qua.md)). Chỉ đổi nhóm success và failure, không dựng lại chủ đề, để so sánh trực tiếp.

---

## 4. Kết quả

### 4.1 Từ khóa phân biệt

Dương: dùng nhiều hơn ở success. Âm: dùng nhiều hơn ở failure.

| Success | $z$ | Failure | $z$ |
|---|---|---|---|
| best | 61,4 | players | −55,1 |
| amazing | 60,4 | developer | −43,6 |
| love | 58,8 | controls | −41,7 |
| fun | 54,5 | puzzle | −39,3 |
| story | 53,4 | vr | −38,7 |
| great | 47,3 | potential | −36,5 |
| combat | 44,5 | levels | −36,2 |
| genuinely | 43,9 | price | −34,9 |
| dlc | 43,8 | minutes | −32,4 |
| absolutely | 40,7 | screen | −31,9 |

Nhận xét: success dùng từ khen ngợi và từ về nội dung (story, combat, dlc, mods). Failure dùng từ về trải nghiệm kỹ thuật (controls, screen, tutorial) và trạng thái phát triển (early access, abandoned, potential).

### 4.2 Chủ đề NMF

| Chủ đề | Từ đại diện | TB success | TB failure | $\Delta_t$ | $\tilde p$ (Holm) |
|---|---|---|---|---|---|
| 1 | just, time, story, gameplay | 0,276 | 0,340 | −0,064 | < 0,001 |
| 2 | fun, fun game, friends | 0,094 | 0,076 | +0,018 | < 0,001 |
| 3 | good, good game, pretty good | 0,080 | 0,076 | +0,004 | 0,001 |
| 4 | great, great game, great story | 0,077 | 0,057 | +0,020 | < 0,001 |
| 5 | best, played, best game | 0,084 | 0,047 | +0,037 | < 0,001 |
| 6 | love, love game, amazing | 0,073 | 0,042 | +0,031 | < 0,001 |
| 7 | play, friends, play game | 0,083 | 0,084 | −0,000 | 0,043 |
| 8 | it's, worth, it's fun | 0,072 | 0,102 | −0,030 | < 0,001 |
| 9 | like, games, feels | 0,098 | 0,109 | −0,011 | < 0,001 |
| 10 | really, really fun, enjoyed | 0,062 | 0,066 | −0,004 | < 0,001 |

Nhận xét:
- **Chủ đề 1** là chủ đề khác biệt nhất, nghiêng về failure. Các review mẫu là nhận xét dài về cốt truyện, lối chơi và lỗi, nhiều câu có chê bai.
- **Các chủ đề khen ngợi** (2, 4, 5, 6) nghiêng về success với chênh lệch 0,018 đến 0,037.
- **Chủ đề 8** ("it's worth") nghiêng về failure. Cụm "not worth" xuất hiện trong 2.199 review failure.
- **Chênh lệch nhỏ** (chủ đề 3, 7, 10) có p nhỏ vì mẫu lớn, nhưng độ lớn không đáng kể. Vì vậy nên đọc độ lớn song song với p.

Độ ổn định NMF: cosine khớp tối ưu giữa ba seed là 1,0; 1,0 và 1,0.

### 4.3 VADER so với khuyến nghị

| Nhóm | Số review | AUC | Độ chính xác | Baseline lớp đa số |
|---|---|---|---|---|
| Tất cả | 287.213 | 0,772 | 0,786 | 0,784 |
| Success | 170.612 | 0,762 | 0,803 | 0,867 |
| Failure | 116.601 | 0,787 | 0,762 | 0,662 |

Nhận xét: VADER có khả năng xếp hạng khá (AUC 0,76 đến 0,79), nhưng độ chính xác tổng thể gần baseline. Ở nhóm failure VADER tốt hơn baseline. Ở nhóm success VADER kém hơn baseline (0,803 so với 0,867).

**Theo độ dài review** (độ chính xác VADER so với baseline):

| Nhóm | Độ dài (ký tự) | Độ chính xác | Baseline |
|---|---|---|---|
| success | dưới 50 | 0,716 | 0,931 |
| success | 50 đến 199 | 0,816 | 0,898 |
| success | 200 đến 499 | 0,837 | 0,847 |
| success | từ 500 | 0,796 | 0,778 |
| failure | dưới 50 | 0,741 | 0,692 |
| failure | 50 đến 199 | 0,785 | 0,683 |
| failure | 200 đến 499 | 0,774 | 0,661 |
| failure | từ 500 | 0,728 | 0,627 |

Review success ngắn là điểm yếu lớn nhất của VADER: từ lóng như "peak" hoặc "goat" không có điểm trong từ điển. Đây là giả thuyết, chưa được mã hóa thủ công.

**Baseline học có giám sát** (TF-IDF + hồi quy logistic, kiểm định chéo 5 lần):

| Phương pháp | AUC | Độ chính xác |
|---|---|---|
| VADER | 0,772 | 0,786 |
| TF-IDF + logistic | 0,947 ± 0,002 | 0,902 ± 0,001 |
| Đoán lớp đa số | — | 0,784 |

Văn bản chứa tín hiệu khuyến nghị mạnh. Từ điển chung không khai thác được tín hiệu đó, còn mô hình học từ dữ liệu thì khai thác được rất nhiều.

### 4.4 Kiểm chứng độ bền

- **Giới hạn 20 review mỗi game:** còn 120.150 review. Thứ tự từ khóa giữ nguyên với Spearman $\rho = 0{,}855$. Trong 20 từ đầu, 18 từ success và 15 từ failure trùng với bản đầy đủ. AUC của VADER đổi từ 0,772 sang 0,770.
- **Số chủ đề k = 8 và 12:** chiều hướng của các chủ đề khen ngợi và chủ đề 1 giữ nguyên. Từ đại diện của chủ đề 1 thay đổi theo k, nên tên chủ đề phụ thuộc k. Chủ đề "like" và "really" không khớp rõ ở k = 8.

### 4.5 Kiểm tra độ nhạy với định nghĩa nhãn

Đã chạy lại với 12 biến thể nhãn:
- Chủ đề 1 nghiêng về failure, có ý nghĩa (Holm) ở **12/12** biến thể. Chênh lệch từ −0,055 đến −0,144.
- VADER không vượt baseline lớp đa số một cách đáng kể ở **12/12** biến thể. Ở quần thể "mọi game đủ điều kiện", độ chính xác 0,798 đến 0,800 còn baseline 0,817 đến 0,825, tức là VADER **kém hơn** đoán lớp đa số.
- Thứ tự ưu tiên khi xung đột không đổi nhãn nào.

---

## 5. Hạn chế

- **Phụ thuộc giữa các review.** Review của cùng game không độc lập. Game có nhiều review chi phối từ khóa và chủ đề. Kiểm chứng bằng giới hạn 20 review mỗi game cho thấy kết quả không do game lớn quyết định, nhưng mới thử một mức giới hạn.
- **Nhãn gắn ở cấp game.** Mọi so sánh là tương quan ở mức review, không phải nhân quả.
- **p-value với mẫu lớn.** Với gần 287 nghìn review, hầu hết chênh lệch có p nhỏ. Đọc độ lớn chênh lệch quan trọng hơn p.
- **Tên chủ đề là gợi ý.** Tên được suy ra từ các từ đại diện và vài review mẫu, chưa được kiểm chứng bởi người đọc độc lập.
- **Nguyên nhân lỗi VADER là giả thuyết.** Chưa mã hóa thủ công các ca sai.
- **Dữ liệu chỉ có 200 review gần nhất** mỗi game, nên phản ánh review gần đây.
- **Loại bỏ review ngắn.** 43.141 review dưới 20 ký tự không được phân tích văn bản.

---

## 6. Việc còn lại

Hai việc cần người đọc độc lập thực hiện (chưa có kết quả):

1. **Đặt tên chủ đề:** mỗi thành viên đặt tên cho 30 review mẫu của từng chủ đề trong `data/processed/text/human/topic_naming_sample.csv`, không trao đổi. Sau đó đối chiếu.
2. **Mã hóa 100 ca VADER sai** trong `data/processed/text/human/vader_error_codebook.csv`, theo bảng mã trong `codebook.md`. Sau đó chạy `scripts/text/score_human_tasks.py` để tính Cohen's kappa.

Khi có kết quả, cập nhật tên chủ đề và phần lỗi VADER trong [report/text/nhan_xet.md](../report/text/nhan_xet.md).

---

## 7. Cách chạy lại

```bash
uv run python scripts/text/extract_reviews.py       # bước 1: trích xuất, làm sạch, ngôn ngữ
uv run python scripts/text/analyze_text.py          # bước 2: từ khóa, chủ đề, VADER
uv run python scripts/text/supervised_baseline.py   # bước 3: baseline học có giám sát
uv run python scripts/text/robustness_text.py       # bước 4: kiểm chứng độ bền
uv run python scripts/text/make_human_tasks.py      # bước 5: tài liệu cho người đọc
uv run pytest tests/text -q                         # kiểm thử
```

Tham số nằm trong `configs/default.yaml`, mục `text`: `min_chars_for_lang`, `lang_target`, `tfidf_min_df`, `tfidf_max_df`, `tfidf_max_features`, `nmf_topics`, `nmf_seeds`, `vader_threshold`.
