# Hướng 5: đề xuất phương pháp

**Bài toán.** Dự đoán nhãn success/failure của một game ngay lúc ra mắt, chỉ dùng thông tin đã biết tại thời điểm đó: metadata và lịch sử của nhà phát hành tính đến năm ra mắt.

**Lý do chọn.** Hướng 4 cho thấy metadata có tín hiệu (AUC 0,722 trên tập test), nhưng phần lớn đến từ giá, và một số đặc trưng là snapshot sau ra mắt. Nhà phát hành là thông tin có sẵn lúc ra mắt và có khả năng mang tín hiệu mạnh. Trong tập test, 1.595 trên 5.856 game có nhà phát hành (khoảng 27%) có nhà phát hành đã xuất hiện trong tập train, nên có thể kiểm chứng trực tiếp.

**Trạng thái.** Bước 1 đến bước 6 đã xong. Nhận xét tổng hợp viết tay nằm ở [report/method/nhan_xet.md](../report/method/nhan_xet.md).

---

**Các file liên quan.**

| Nhóm | File |
|---|---|
| Đặc trưng lịch sử | `src/webmining/method/{publisher,history,cv,experiment}.py` |
| Kiểm thử | `tests/method/` (chuẩn hóa tên, không dùng tương lai, CV, thực nghiệm, độ nhạy) |
| Chạy các bước | `scripts/method/{variables,history,cv,experiment,sensitivity,report}.py` |
| Đầu ra | `data/processed/method/` (thống kê nhà phát hành, đặc trưng, CV, kết quả, nhóm con, độ nhạy, độ quan trọng); dùng lại `data/processed/ml/` của hướng 4 |
| Báo cáo | `report/method/ket_qua.md` (tự sinh bởi `scripts/method/report.py`), `report/method/nhan_xet.md` (viết tay) |

---

## 1. Bảng biến và kiểm tra rò rỉ

### 1.1 Biến dùng trong phương pháp

| Biến | Nguồn | Thời điểm có sẵn | Ghi chú |
|---|---|---|---|
| Đặc trưng hướng 4 (giá, giảm giá, thể loại, cờ nền tảng, năm phát hành, số thể loại) | `features.parquet` | Giá và giảm giá là snapshot lúc thu thập, không phải giá lúc ra mắt | Giữ nguyên để so sánh trực tiếp với hướng 4 |
| **Lịch sử nhà phát hành** (mới) | Nhãn của game cùng nhà phát hành, phát hành trước năm `y − L` | Xấp xỉ lúc ra mắt | Xem 1.3 về thời điểm nhãn |
| Tên nhà phát hành đã chuẩn hóa | `publisher` của `games.parquet` | Lúc ra mắt | Chỉ dùng để nhóm, không làm đặc trưng trực tiếp |

### 1.2 Biến bị loại

Mọi biến bị loại ở hướng 4 tiếp tục bị loại: nhãn và các đại lượng cấu thành nhãn, số lượt chơi và đánh giá tích lũy của SteamSpy, số tag tích lũy (`n_tags`), và mọi thống kê từ review. Danh sách nằm trong `LEAKAGE_COLUMNS` (`src/webmining/ml/features.py`).

Không dùng **lịch sử nhà phát triển (developer)** trong kết quả chính. Quyết định này đã chốt ở bước 0: developer thường trùng nhà phát hành, nên để làm biến thể phụ sau.

### 1.3 Thời điểm của nhãn trong lịch sử

Nhãn của game cũ được tính từ số review thu thập đến năm 2026, không phải đến năm game đó phát hành. Vì vậy lịch sử nhà phát hành dựa trên thông tin về sau một phần. Đây là hạn chế cần nêu rõ trong báo cáo. Cửa sổ lùi `L = 1` giảm bớt ảnh hưởng, và kiểm tra độ nhạy `L ∈ {0, 1, 2}` sẽ cho thấy kết quả có phụ thuộc vào điều này không.

---

## 2. Thống kê nhà phát hành và độ phủ

Chuẩn hóa tên: gộp khoảng trắng thừa, bỏ đầu cuối, đổi về chữ thường (`src/webmining/method/publisher.py`). Số liệu lấy từ `data/processed/method/publisher_stats.json`, tạo bởi `scripts/method/variables.py`.

| Chỉ số | Giá trị |
|---|---|
| Game có nhãn | 12.945 |
| Tên nhà phát hành khác nhau, trước chuẩn hóa | 7.328 |
| Tên nhà phát hành khác nhau, sau chuẩn hóa | 7.302 |
| Game không có nhà phát hành | 425 |
| Game tập test | 6.213 |
| Game tập test có nhà phát hành | 5.856 |
| Game tập test có nhà phát hành đã xuất hiện trong train | 1.595 |
| Tỷ lệ trên, trong nhóm có nhà phát hành | 0,272 |

Chuẩn hóa làm giảm 26 tên trùng lặp và tăng độ phủ từ 1.592 (trước chuẩn hóa, theo kiểm tra sơ bộ) lên 1.595 game. Độ phủ thấp là giới hạn chính của phương pháp; kết quả sẽ báo cáo riêng cho nhóm có lịch sử.

---

## 3. Đặc trưng lịch sử (Bước 2)

**Công thức.** Với game `i` phát hành năm `y`, nhà phát hành `p` đã chuẩn hóa, tập tham chiếu gồm các game `j` cùng `p`, có nhãn, phát hành năm `y − L` hoặc trước đó, và `j ≠ i`. Gọi `S` là số success và `N` là số game trong tập tham chiếu:

$$\text{hist\_rate}_i = \frac{k \cdot p_0 + S}{k + N}$$

`p₀` là tỷ lệ success của tập train (0,369). Với `k = 5` và `L = 1` là mặc định. Nếu `N = 0` hoặc nhà phát hành rỗng, `hist_rate = p₀`, `hist_n = 0`, `hist_missing = 1`.

**Quy tắc tham chiếu.**
- Đánh giá trên test: dùng mọi game có nhãn, lọc theo năm. Game test có thể dùng nhãn của game test phát hành sớm hơn, vì đó là thông tin có sẵn khi ra mắt.
- Huấn luyện: cũng chỉ lấy game phát hành sớm hơn, nên game train không dùng nhãn của test.
- Dò tham số bằng CV (bước 3): sẽ giới hạn tham chiếu trong fold huấn luyện.

**Kiểm thử** (`tests/method/test_history.py`, 14 test): ví dụ tính tay; cửa sổ lùi loại game cùng năm; `lag = 0` loại chính game đó; đảo nhãn tương lai không đổi đặc trưng; mặt nạ tham chiếu; đối chiếu với cách tính trực tiếp trên dữ liệu ngẫu nhiên. Tất cả đạt.

**Độ phủ** (`data/processed/method/history_stats.json`). Mức phủ cao hơn bước 1 ở tập test, vì tham chiếu nay gồm cả game test phát hành sớm.

| Tập | Số game | Có lịch sử | Tỷ lệ |
|---|---|---|---|
| Train | 6.732 | 2.578 | 0,383 |
| Test | 6.213 | 2.108 | 0,339 |

**Tín hiệu trên train** (chưa đụng test). AUC của `hist_rate` trên 2.578 game train có lịch sử là 0,862. Đặc trưng này không có tham số được học từ nhãn, chỉ có `k`, `L` và `p₀`, nên AUC không phải kết quả đã tinh chỉnh. Để kiểm tra có phải rò rỉ không, tăng cửa sổ lùi và đo lại trên train:

| Cửa sổ lùi L | Game train có lịch sử | AUC train |
|---|---|---|
| 0 | 3.161 | 0,889 |
| 1 | 2.578 | 0,862 |
| 2 | 2.015 | 0,839 |
| 3 | 1.556 | 0,826 |

AUC giảm chậm khi lùi xa hơn, không sụp đổ. Điều này cho thấy tín hiệu phần lớn đến từ sự khác biệt ổn định giữa các nhà phát hành, không phải từ nhãn của các game sát năm ra mắt. Tuy nhiên đây mới là kiểm tra trên train; hiệu quả thật phải đo trên test ở bước 4.

**Lưu ý so sánh.** AUC 0,862 trên tập con có lịch sử không so sánh trực tiếp được với AUC 0,722 của mô hình hướng 4 trên toàn bộ test. Bước 4 sẽ so sánh trên cùng một tập.

## 4. Chia dữ liệu và dò tham số không rò rỉ (Bước 3)

**Giữ chia theo thời gian.** Train là game phát hành trước 2022, test là từ 2022. Tập test không được dùng ở bước này.

**Dò tham số và so sánh trên train.** Siêu tham số là của mô hình tăng cường gradient đã chọn ở hướng 4 (không dò lại). Lịch sử của mọi dòng trong một fold CV chỉ được tính từ nhãn của phần huấn luyện của fold đó, với prior là tỷ lệ success của phần huấn luyện. Nhãn fold kiểm định không đi vào đặc trưng của bất kỳ dòng nào. Kiểm thử: `tests/method/test_cv.py`.

**Sai khác có chủ đích so với hướng 4: KFold phân tầng, không GroupKFold theo nhà phát hành.** Với GroupKFold theo nhà phát hành, mọi game cùng nhà phát hành nằm chung một fold, nên lịch sử của fold kiểm định gần như rỗng. Kiểm tra trên dữ liệu thật (train, 5 fold):

| Fold | Tỷ lệ fold kiểm định có lịch sử (GroupKFold) | Tỷ lệ (KFold phân tầng) |
|---|---|---|
| 0 | 0,005 | 0,342 |
| 1 | 0,010 | 0,368 |
| 2 | 0,017 | 0,360 |
| 3 | 0,002 | 0,363 |
| 4 | 0,004 | 0,347 |

GroupKFold sẽ đo gần như không có lịch sử, nên không đo được phương pháp đề xuất. Việc chống rò rỉ được đảm bảo bằng quy tắc tính lịch sử từ fold huấn luyện và cửa sổ lùi, không bằng cách tách nhà phát hành.

**Kết quả CV trên train** (`data/processed/method/cv_history.csv`, `cv_stats.json`):

| Chỉ số | Giá trị |
|---|---|
| AUC trung bình không có lịch sử | 0,808 |
| AUC trung bình có lịch sử | 0,845 |
| Hiệu trung bình ghép cặp theo fold | 0,037 |
| Độ lệch chuẩn của hiệu giữa các fold | 0,008 |
| KTC xấp xỉ 95% của hiệu | [0,027; 0,047] |

Hiệu dương ở cả 5 fold (từ 0,026 đến 0,046). Khoảng tin cậy dùng phân phối t với 4 bậc tự do, nên chỉ là xấp xỉ với 5 fold.

**Hai điểm cần lưu ý khi đọc kết quả:**
- AUC CV không có lịch sử (0,808) cao hơn AUC test (0,722) của hướng 4, và cao hơn cả 0,791 của hướng 4 khi dò tham số bằng GroupKFold. Nguyên nhân là KFold ngẫu nhiên trộn các năm phát hành, nên không mô phỏng đúng tình huống dự đoán game tương lai. Vì vậy hiệu 0,037 ở đây là đo trên CV, chưa phải đo trên test theo thời gian. Bước 4 sẽ kiểm chứng.
- Hiệu này đo trên tập train, nơi lịch sử của mỗi dòng chỉ đến từ các fold cùng tập train.

## 5. Thực nghiệm chính trên tập test (Bước 4)

**Thiết lập.** Đề xuất là mô hình tăng cường gradient với đặc trưng hướng 4 cộng ba đặc trưng lịch sử (`k = 5`, `L = 1`, prior là tỷ lệ success của train). Huấn luyện trên train, dự đoán trên test, cùng siêu tham số với hướng 4. Lịch sử của game test dùng mọi game có nhãn phát hành sớm hơn một năm, kể cả game test. Cơ sở là chính dự đoán đã lưu của hướng 4 và của cơ sở chỉ năm, nên hai mô hình được so sánh trên cùng tập test.

**Quy tắc đặt trước (Bước 0).** Đề xuất được coi là cải thiện nếu cận dưới của khoảng tin cậy bootstrap (500 lần theo game, seed 42) của hiệu AUC so với hướng 4 lớn hơn 0.

**Kết quả trên toàn bộ tập test** (6.213 game, `data/processed/method/results.csv`):

| Mô hình | AUC | F1 | Độ chính xác |
|---|---|---|---|
| Đề xuất: GBM + lịch sử | 0,781 | 0,652 | 0,747 |
| Cơ sở: GBM hướng 4 | 0,723 | 0,583 | 0,705 |
| Cơ sở: chỉ năm | 0,498 | 0,000 | 0,613 |
| Ablation: logistic năm + lịch sử | 0,690 | 0,514 | 0,721 |
| Ablation: logistic chỉ lịch sử | 0,691 | 0,514 | 0,720 |
| Placebo: GBM + lịch sử ngẫu nhiên | 0,720 | 0,574 | 0,699 |

| Hiệu AUC ghép cặp | Hiệu | KTC 95% |
|---|---|---|
| Đề xuất − GBM hướng 4 (đã đặt trước) | 0,058 | [0,051; 0,066] |
| Đề xuất − chỉ năm | 0,283 | [0,263; 0,300] |
| Placebo − GBM hướng 4 | −0,003 | [−0,006; 0,001] |

**Kết luận theo quy tắc đặt trước: đạt.** Cận dưới của KTC là 0,051 > 0.

**Kiểm tra đối chứng.** Placebo gán ngẫu nhiên nhà phát hành cho các game, tính lại đặc trưng và huấn luyện lại đúng như đề xuất. Placebo không cải thiện gì (−0,003). Vì vậy mức tăng của đề xuất đến từ thông tin nhà phát hành thật, không phải từ việc huấn luyện lại mô hình.

**Theo nhóm có và không có lịch sử** (`data/processed/method/subgroups.csv`):

| Nhóm | n | AUC đề xuất | AUC hướng 4 | Hiệu | KTC 95% |
|---|---|---|---|---|---|
| Có lịch sử | 2.108 | 0,857 | 0,728 | 0,129 | [0,107; 0,149] |
| Không có lịch sử | 4.105 | 0,696 | 0,687 | 0,009 | [0,003; 0,014] |

Mức tăng lớn nằm gần như hoàn toàn ở nhóm có lịch sử, đúng với kỳ vọng. Nhóm không có lịch sử vẫn có mức tăng nhỏ 0,009, KTC không chạm 0, trong khi placebo ở cùng nhóm cho −0,002. Mục 6 đã kiểm tra nguyên nhân: mức tăng này đến từ cờ "nhà phát hành mới" (không có game cũ), chứ không phải từ lịch sử thành công.

**Đọc kết quả:**
- Đề xuất và placebo khác nhau rõ về F1 và độ chính xác, dù AUC gần nhau ở placebo. Điều này do ngưỡng 0,5 cố định: mô hình đề xuất dự đoán nhiều success hơn.
- Logistic chỉ dùng lịch sử (0,691) kém GBM kết hợp (0,781). Tín hiệu nhà phát hành mạnh, nhưng phát huy hết khi đi cùng đặc trưng khác.
- Lịch sử của game test dùng nhãn của các game test phát hành sớm hơn. Đây là thông tin có sẵn khi ra mắt, nhưng vẫn là nhãn tính sau thời điểm đó (xem mục 1.3).

## 6. Độ nhạy, độ quan trọng và Brier (Bước 5)

Cùng mô hình, siêu tham số và tập test như mục 5. Mọi biến thể được so với GBM hướng 4 bằng bootstrap ghép cặp (500 lần, seed 42). Nguồn: `data/processed/method/sensitivity.csv`.

### 6.1 Biến thể

| Biến thể | AUC | Hiệu AUC | KTC 95% | Hiệu (có lịch sử) | Hiệu (không có lịch sử) [KTC] | Brier |
|---|---|---|---|---|---|---|
| default: k = 5, L = 1 | 0,781 | 0,058 | [0,051; 0,066] | 0,129 | 0,009 [0,003; 0,014] | 0,180 |
| k = 1 | 0,783 | 0,061 | [0,053; 0,069] | 0,135 | 0,012 [0,006; 0,017] | 0,179 |
| k = 20 | 0,780 | 0,058 | [0,051; 0,066] | 0,127 | 0,009 [0,003; 0,014] | 0,180 |
| L = 0 | 0,795 | 0,073 | [0,064; 0,082] | 0,138 | 0,010 [0,003; 0,016] | 0,175 |
| L = 2 | 0,769 | 0,047 | [0,039; 0,055] | 0,112 | 0,013 [0,009; 0,018] | 0,185 |
| publisher names not normalized | 0,780 | 0,057 | [0,050; 0,066] | 0,124 | 0,011 [0,005; 0,017] | 0,181 |
| only hist_rate (no missing flag, no count) | 0,782 | 0,060 | [0,053; 0,068] | 0,128 | 0,012 [0,006; 0,018] | 0,180 |
| only hist_missing (flag alone) | 0,734 | 0,011 | [0,008; 0,015] | 0,004 | 0,010 [0,006; 0,014] | 0,201 |

Đọc kết quả:
- **Kết luận ổn định qua k và tên nhà phát hành.** Hiệu dương ở mọi biến thể, từ 0,047 (L = 2) đến 0,073 (L = 0). Khi k đổi từ 1 đến 20, hiệu thay đổi không đáng kể.
- **Cửa sổ lùi L ảnh hưởng nhiều nhất.** L = 0 (có cả game cùng năm) cho hiệu lớn hơn, nhưng dùng cả nhãn cùng năm, nên không chọn làm mặc định. L = 2 cho hiệu nhỏ nhất (0,047), vẫn dương. Điều này khớp với hạn chế về thời điểm nhãn ở mục 1.3: lùi xa hơn làm giảm tín hiệu, nhưng không xóa nó.
- **Không chuẩn hóa tên nhà phát hành** cho hiệu 0,057, gần bằng mặc định 0,058. Chuẩn hóa ảnh hưởng ít.

### 6.2 Nguyên nhân mức tăng ở nhóm không có lịch sử

Tỷ lệ success theo nhóm (`data/processed/method/sensitivity.json`):

| Nhóm | Train | Test |
|---|---|---|
| Có lịch sử | 0,464 | 0,526 |
| Không có lịch sử | 0,310 | 0,316 |

Trong nhóm không có lịch sử của tập test, game không có nhà phát hành (357 game) có tỷ lệ success 0,134, còn game có tên nhà phát hành nhưng chưa có game cũ (3.748 game) là 0,333.

Hai biến thể kiểm tra cơ chế:
- **Chỉ giữ `hist_rate`** (bỏ cờ và số đếm): hiệu ở nhóm không có lịch sử vẫn là 0,012. Lý do: `hist_rate` của game không có lịch sử luôn bằng prior, nên cây quyết định vẫn tách được chúng như một cờ.
- **Chỉ giữ cờ `hist_missing`** (không có tỷ lệ lịch sử): hiệu ở nhóm không có lịch sử là **0,010, KTC [0,006; 0,014]**. Cờ một mình tái tạo gần đủ mức tăng này, trong khi ở nhóm có lịch sử chỉ tăng 0,004.

**Kết luận:** mức tăng nhỏ ở nhóm không có lịch sử đến từ cờ "nhà phát hành mới" (game không có game cũ của cùng nhà phát hành). Đây là thông tin có sẵn lúc ra mắt, nhưng không phải lịch sử thành công. Placebo không có thông tin này vì cờ của nó được gán ngẫu nhiên, và kết quả placebo khớp với giải thích.

Hệ quả cho cách đọc tổng: biến thể chỉ có cờ cho hiệu tổng khoảng 0,011 (so với 0,058 của mô hình đầy đủ). Phần còn lại, khoảng 0,05, đến từ tỷ lệ lịch sử của nhà phát hành, và chủ yếu nằm ở nhóm có lịch sử.

### 6.3 Brier score

Brier của đề xuất là **0,180**, của GBM hướng 4 là **0,204**. Thấp hơn nghĩa là xác suất được dự đoán tốt hơn, không chỉ thứ hạng. Điều này phù hợp với kết luận về AUC.

### 6.4 Độ quan trọng đặc trưng (mô hình đề xuất, test)

Permutation importance theo nhóm, 30 lần lặp, seed 42. Nguồn: `data/processed/method/importance.csv`.

| Nhóm | Mức giảm AUC | Độ lệch chuẩn |
|---|---|---|
| history (hist_rate, hist_n, hist_missing) | 0,1156 | 0,0052 |
| price_cents | 0,0953 | 0,0043 |
| genre_* (all genres) | 0,0103 | 0,0015 |
| release_year | 0,0000 | 0,0000 |

Nhóm lịch sử nhà phát hành là đặc trưng quan trọng nhất (0,116). Mức giảm do giá ở mô hình đề xuất (0,095) nhỏ hơn ở hướng 4 (0,179). Điều này cho thấy một phần tín hiệu của giá trùng với tín hiệu nhà phát hành: nhà phát hành lớn thường đặt giá cao hơn. Đây là giả thuyết, chưa kiểm chứng.

## 7. Kiểm thử

- `tests/method/test_publisher.py`: chuẩn hóa tên, nhà phát hành rỗng, và thống kê trên dữ liệu nhỏ.
- Kiểm thử không có tương lai và kiểm thử tính theo fold thuộc bước 2–3, chưa làm ở bước này.

## 8. Hạn chế

- **Độ phủ thấp:** 34% game tập test (2.108/6.213) có lịch sử nhà phát hành. Hiệu trung bình trên toàn tập test phụ thuộc vào tỷ lệ này.
- **Thời điểm nhãn:** nhãn của game cũ được tính từ số review đến 2026, không phải đến năm phát hành của game đó. Lịch sử vì vậy dựa một phần vào thông tin về sau (mục 1.3).
- **Mức tăng ở nhóm không có lịch sử** đến từ cờ "nhà phát hành mới", không phải từ lịch sử thành công (mục 6.2).
- **CV trên train không mô phỏng đúng dự đoán theo thời gian** (mục 4): hiệu CV 0,037 không dùng để kết luận. Kết luận dựa trên tập test.
- **Một lần đánh giá trên tập test**, một mô hình, cùng siêu tham số của hướng 4.

## 9. Kết luận

Lịch sử nhà phát hành là nguồn tín hiệu có ích, mà mô hình hướng 4 chưa khai thác. Trên tập test theo thời gian, nó nâng AUC từ 0,722 lên 0,781 (hiệu 0,058, KTC [0,051; 0,066]). Placebo không tăng, nên mức tăng đến từ thông tin nhà phát hành thật. Mức tăng ổn định qua các biến thể độ nhạy, và tập trung vào 34% game có lịch sử. Phần nhỏ ở nhóm nhà phát hành mới đến từ cờ "mới", không phải lịch sử thành công. Chi tiết và giới hạn nằm trong [report/method/nhan_xet.md](../report/method/nhan_xet.md).

## 10. Cách chạy

```bash
uv run python scripts/method/variables.py
uv run python scripts/method/history.py
uv run python scripts/method/cv.py
uv run python scripts/method/experiment.py
uv run python scripts/method/sensitivity.py
uv run python scripts/method/report.py
uv run pytest tests/method -q
```
