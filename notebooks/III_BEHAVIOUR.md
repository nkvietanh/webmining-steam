# Hướng 3: Hành vi người chơi trong review

**Câu hỏi nghiên cứu.** Thời gian chơi, độ dài review và số vote hữu ích khác nhau thế nào giữa review của game thành công và không thành công, sau khi kiểm soát năm phát hành và độ phổ biến của game?

Mục tiêu chi tiết và chuẩn đầu ra nằm ở [GIOI_THIEU.md](GIOI_THIEU.md), mục 4, hướng 3. Hướng 1 (cấu trúc thể loại và tag) xem [I_NETWORK.md](I_NETWORK.md), hướng 2 (khai phá văn bản) xem [II_TEXT.md](II_TEXT.md).

---

## 1. Dữ liệu đầu vào

| Thông tin | Giá trị |
|---|---|
| Nguồn | Steam `IUserReviewsService/GetAppReviews`, file raw `data/raw/reviews/<app_id>/pNNN.json.gz` |
| Trường dùng | `voted_up`, `votes_up`, `weighted_vote_score`, `comment_count`, cờ mua và nhận game, `author.num_reviews`, `author.playtime_at_review`, `author.playtime_forever`, nội dung `review` |
| Quần thể | 12.945 game có nhãn (4.889 success, 8.056 failure) |
| Nhãn | `data/processed/network/game_labels.parquet`, cùng định nghĩa với hướng 1 |
| Năm phát hành, tổng review | `data/state.sqlite` (bảng `app_store`, `review_progress`) |
| Số review | 342.014 đọc được, 535 trùng bỏ, còn **341.479** (209.210 success, 132.269 failure) |

**Ghi chú.** Mỗi game chỉ có tối đa 200 review gần nhất (bộ lọc `recent`). Review của cùng một game không độc lập, nên mọi kết luận được kiểm tra bằng phương pháp có tính đến cấu trúc theo game.

---

## 2. Các file liên quan

**Mã nguồn**

| File | Vai trò |
|---|---|
| `src/webmining/behaviour/extract.py` | Đọc các trường hành vi từ trang review, tính số từ và số ký tự sau khi làm sạch |
| `src/webmining/behaviour/stats.py` | Rank-biserial, Mann-Whitney, mô hình OLS có kiểm soát |
| `src/webmining/behaviour/matching.py` | So khớp theo tầng năm × decile độ phổ biến; bootstrap theo game |
| `src/webmining/behaviour/game_level.py` | Phân tích cấp game (trung vị mỗi game) và mô hình đa mức |
| `scripts/behaviour/extract_behaviour.py` | Trích xuất trường hành vi cho quần thể có nhãn |
| `scripts/behaviour/analyze_behaviour.py` | Thống kê mô tả, Mann-Whitney, so khớp, OLS, cấp game, đa mức, độ bền, biểu đồ, báo cáo |
| `scripts/sensitivity/run_sensitivity.py` | Chạy lại so khớp và OLS với 12 định nghĩa nhãn |
| `tests/behaviour/test_behaviour.py`, `tests/sensitivity/test_sensitivity.py` | Kiểm thử các hàm thống kê và so khớp |

**Cấu hình:** mục `behaviour` và `analysis.success` trong `configs/default.yaml`.

**Dữ liệu trung gian** (`data/processed/behaviour/`): `reviews_behaviour.parquet`, `extract_summary.json`, `descriptives.csv`, `mann_whitney.csv`, `matched.csv`, `ols_main.csv`, `game_level.csv`, `mixed.csv`, `robustness.csv`, `summary.json`.

**Báo cáo** (`report/behaviour/`): `ket_qua.md` (tự sinh), `nhan_xet.md` (viết tay), `figures/forest_ols.png`.

---

## 3. Quy trình thực hiện

### 3.1 Trích xuất (`extract_behaviour.py`)

1. Lấy các game có nhãn success hoặc failure từ `game_labels.parquet`.
2. Đọc mọi trang review của các game đó. Với mỗi review, lấy các trường hành vi và nội dung.
3. Làm sạch nội dung (bỏ BBCode và URL), đếm số ký tự và số từ.
4. Khử trùng theo `recommendationid`. Ghi `reviews_behaviour.parquet` với một dòng mỗi review.

### 3.2 Biến hành vi

Các biến kết quả được biến đổi để giảm độ lệch phải:

| Biến | Định nghĩa |
|---|---|
| Giờ chơi lúc viết review | $\log(1 + \text{playtime\_at\_review}/60)$ |
| Tổng giờ chơi | $\log(1 + \text{playtime\_forever}/60)$ |
| Số từ | $\log(1 + \text{số từ của review})$ |
| Số vote hữu ích | $\log(1 + \text{votes\_up})$ |
| Điểm hữu ích có trọng số | $\text{weighted\_vote\_score} \in [0, 1]$, không biến đổi |
| Số review của người viết | $\log(1 + \text{author.num\_reviews})$ |

Playtime của Steam tính bằng phút, nên chia 60 để đổi sang giờ.

### 3.3 Thống kê mô tả và Mann-Whitney

Với mỗi biến, tính trung vị và trung bình theo nhóm. Kiểm định Mann-Whitney hai phía giữa nhóm success và failure, với thống kê $U$. Hiệu ứng kích thước là rank-biserial:

$$r_{rb} = \frac{2U}{n_1 n_2} - 1$$

$r_{rb} > 0$ nghĩa là giá trị của success lớn hơn. Sáu p-value được hiệu chỉnh Holm.

### 3.4 So khớp theo tầng (kết quả chính)

Đối tượng ước lượng: chênh lệch giữa review success và failure **trong cùng tầng**, với tầng là năm phát hành × decile của $\log$ tổng review của game. Đây là so sánh trong cùng mức phổ biến, không phải hiệu ứng tổng thể.

Gọi $\mathcal{S}_t$ là tập các tầng có cả review success và failure, $\bar y_{t}^{\,1}$ và $\bar y_{t}^{\,0}$ là trung bình của biến kết quả trong tầng $t$ cho success và failure, và $W_t$ là tổng trọng số review của tầng $t$:

$$\hat\delta = \frac{\sum_{t \in \mathcal{S}} W_t\,(\bar y_t^{\,1} - \bar y_t^{\,0})}{\sum_{t \in \mathcal{S}} W_t}$$

Trọng số của tầng là tổng số review trong tầng. Số tầng dùng: 53.

**Khoảng tin cậy bootstrap theo game.** Vì review của cùng game không độc lập, lấy mẫu lại theo game: rút $G$ game có hoàn lại (trọng số đa thức $\text{Multinomial}(G; 1/G, \dots)$), tính lại $\hat\delta$. Lặp $B = 500$ lần. Khoảng 95% là phân vị 2,5% và 97,5%.

### 3.5 OLS có kiểm soát (kiểm tra phụ)

$$y_{ig} = \beta_0 + \beta_1\,\text{success}_g + \sum_t \gamma_t\,\mathbb{1}[\text{năm}_g = t] + \delta\,\log(\text{tổng review}_g) + \varepsilon_{ig}$$

với $i$ là review, $g$ là game, sai số chuẩn HC3 (không cụm theo game). Phần trăm khác biệt của biến log: $(e^{\beta_1} - 1) \times 100\%$, xấp xỉ.

### 3.6 Cấp game và đa mức (kiểm tra phụ)

- **Cấp game:** thay mỗi game bằng trung vị của các review, rồi chạy OLS với HC3 trên 12.944 game (12.939 game với giờ chơi lúc viết review, vì một số game thiếu dữ liệu này).
- **Đa mức:** mô hình tuyến tính với intercept ngẫu nhiên theo game $u_g$:

$$y_{ig} = \beta_0 + \beta_1\,\text{success}_g + \sum_t \gamma_t\,\mathbb{1}[\text{năm}_g = t] + \delta\,\log(\text{tổng review}_g) + u_g + \varepsilon_{ig}, \qquad u_g \sim N(0, \sigma_u^2)$$

Ước lượng REML, thuật toán powell (lbfgs không hội tụ với dữ liệu này).

### 3.7 Độ bền

- SE cụm theo game cho OLS.
- Ngưỡng số review tối thiểu của game: 30, 50, 100.
- Nhãn dùng ngưỡng Wilson 0,85 thay vì 0,80.
- Bỏ kiểm soát độ phổ biến.
- Thêm kiểm soát `voted_up` để kiểm tra xem hiệu ứng có phải chỉ là cảm xúc không.

---

## 4. Kết quả

### 4.1 Thống kê mô tả

| Biến | $r_{rb}$ | $p_{Holm}$ |
|---|---|---|
| Giờ chơi lúc viết review (log) | +0,60 | < 0,001 |
| Tổng giờ chơi (log) | +0,57 | < 0,001 |
| Số từ (log) | −0,18 | < 0,001 |
| Số vote hữu ích (log) | −0,40 | < 0,001 |
| Điểm hữu ích có trọng số | −0,03 | < 0,001 |
| Số review của người viết (log) | −0,29 | < 0,001 |

Chênh lệch thô: review success có người chơi nhiều giờ hơn, nhưng ít vote hơn và ngắn hơn. Đây là chênh lệch chưa kiểm soát gì, và phần sau cho thấy phần lớn đến từ độ phổ biến của game.

### 4.2 Kết quả chính: so khớp theo tầng

| Biến (log) | Chênh lệch | KTC 95% (bootstrap theo game) | Tương đương % |
|---|---|---|---|
| Số từ | −0,304 | [−0,566; −0,032] | khoảng −26% |
| Số vote hữu ích | −0,503 | [−0,730; −0,289] | khoảng −40% |
| Giờ chơi lúc viết review | −0,053 | [−0,252; 0,188] | không có ý nghĩa |
| Số review của người viết | +0,279 | [+0,137; +0,421] | khoảng +32% |

Kết luận:
- **Số từ và số vote hữu ích** âm và có ý nghĩa: trong cùng năm và cùng mức phổ biến, review success ngắn hơn và nhận ít vote hơn.
- **Giờ chơi** không có khác biệt đáng tin: khoảng tin cậy chứa 0.
- **Số review của người viết** dương khi so khớp và OLS, nhưng không có ý nghĩa ở cấp game và đa mức (xem mục 4.3).

### 4.3 So sánh các phương pháp

| Biến (log) | So khớp | OLS (% khác biệt) | Cấp game | Đa mức |
|---|---|---|---|---|
| Số từ | −0,304 | −0,654 (−48,0%) | −0,314 | −0,427 |
| Số vote hữu ích | −0,503 | −0,552 (−42,4%) | −0,253 | −0,349 |
| Giờ chơi lúc viết review | −0,053 | −0,102 (−9,7%) | +0,021 | +0,025 |
| Số review của người viết | +0,279 | +0,058 (+5,9%) | −0,021 | +0,016 |

Nhận xét:
- **Số từ và số vote** âm ở cả bốn phương pháp, có ý nghĩa ở so khớp, OLS, cấp game và đa mức. Đây là kết quả ổn định nhất.
- **Giờ chơi** cho dấu khác nhau tùy phương pháp, và không có ý nghĩa ở so khớp, cấp game và đa mức. Chỉ OLS cho kết quả âm có ý nghĩa, nhưng OLS không đáng tin ở đây vì lý do trình bày ở mục 5.
- **Số review của người viết** chỉ có ý nghĩa ở so khớp và OLS. Cấp game và đa mức không cho kết quả có ý nghĩa, nên chưa đủ bằng chứng để kết luận.

### 4.4 Kiểm tra độ bền (OLS)

Các giá trị dưới đây là hệ số log của OLS (không phải phần trăm). Chỉ ghi những giá trị đã đối chiếu với `robustness.csv`.

| Kiểm tra | Số từ | Số vote | Giờ chơi | Số review người viết |
|---|---|---|---|---|
| Chính (HC3) | −0,654 | −0,552 | −0,102 | +0,058 |
| SE cụm theo game | — | — | p = 0,060 | p = 0,136 |
| Game có ≥ 50 review | −0,755 | −0,702 | — | — |
| Game có ≥ 100 review | −0,732 | −0,736 | — | +0,181 |
| Nhãn Wilson 0,85 | −0,686 | −0,544 | — | +0,059 |
| Có kiểm soát `voted_up` | −0,516 | −0,393 | −0,245 | +0,118 |

Số từ và số vote luôn âm ở mọi kiểm tra. Số review của người viết dương ở các kiểm tra có ghi giá trị, nhưng với SE cụm thì p = 0,136 (không có ý nghĩa). Giờ chơi có ý nghĩa ở mô hình chính, nhưng với SE cụm thì p = 0,060 và khi kiểm soát `voted_up` thì hệ số đổi và không ổn định qua các phương pháp (mục 4.3).

Kiểm soát `voted_up` làm hệ số số từ giảm từ −0,654 xuống −0,516 và số vote từ −0,552 xuống −0,393. Cảm xúc giải thích một phần, nhưng không phải toàn bộ.

### 4.5 Kiểm tra độ nhạy với định nghĩa nhãn

Chạy lại so khớp với 12 biến thể nhãn (chi tiết: [sensitivity/ket_qua.md](../report/sensitivity/ket_qua.md)):

- **Số từ** âm ở **12/12** biến thể, chênh lệch từ −0,247 đến −0,412.
- **Số vote** âm ở **12/12** biến thể, chênh lệch từ −0,503 đến −0,612.
- **Giờ chơi** có khoảng tin cậy chứa 0 ở **12/12** biến thể.
- **Số review của người viết** dương ở **12/12** biến thể khi so khớp.

---

## 5. Vì sao so khớp là kết quả chính

Nhãn success và failure phụ thuộc trực tiếp vào tổng review của game và tỷ lệ positive. Vì vậy độ phổ biến là confounder mạnh: nó ảnh hưởng cả nhãn lẫn hành vi viết review.

Bằng chứng: khi không kiểm soát độ phổ biến, hệ số giờ chơi là +1,442 và số review của người viết là −0,871. Khi kiểm soát, chúng đổi dấu (−0,102 và +0,058). Các so sánh thô vì vậy không đáng tin.

So khớp theo tầng chỉ so sánh trong cùng năm và cùng decile độ phổ biến. Nó không dựa vào một dạng hàm tuyến tính của độ phổ biến, nên ít phụ thuộc vào giả định mô hình hơn OLS. Đây là lý do chọn so khớp làm kết quả chính, OLS và các phương pháp khác để kiểm tra.

---

## 6. Hạn chế

- **Tương quan, không phải nhân quả.** Review ngắn hơn ở nhóm success không có nghĩa là viết ngắn làm game thành công.
- **Đối tượng ước lượng có điều kiện.** So khớp chỉ so sánh trong cùng mức phổ biến. Đây không phải hiệu ứng tổng thể của việc game thành công.
- **Số vote phụ thuộc thời gian.** Review cũ có nhiều thời gian để nhận vote hơn. Mô hình chưa kiểm soát tuổi review.
- **Số review của người viết** không ổn định ở cấp game và đa mức.
- **Giờ chơi** cho kết quả không nhất quán qua các phương pháp, nên không kết luận được.
- **Chỉ 200 review gần nhất mỗi game** (bộ lọc `recent`).
- **Thiên lệch sống sót:** chỉ có game còn trên Steam tại thời điểm thu thập.
- **Giờ chơi** chỉ là thời gian được Steam ghi nhận, không tính việc chơi khi không kết nối.

---

## 7. Việc còn lại

- Kiểm soát tuổi review (ngày viết so với ngày phát hành) để xử lý thiên lệch thời gian của số vote.
- Tìm nguyên nhân của chiều hướng không ổn định với giờ chơi và số review của người viết.

---

## 8. Cách chạy lại

```bash
uv run python scripts/behaviour/extract_behaviour.py   # bước 1: trích xuất
uv run python scripts/behaviour/analyze_behaviour.py   # bước 2: phân tích và báo cáo
uv run pytest tests/behaviour tests/sensitivity -q     # kiểm thử
```

Tham số nằm trong `configs/default.yaml`, mục `behaviour`: `population_labels`, `min_reviews_robust` (30, 50, 100), `wilson_alt` (0,85), `alpha` (0,05).
