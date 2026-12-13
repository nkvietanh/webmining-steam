# Phân tích thị trường Steam qua metadata và đánh giá người chơi

**Môn học:** Web Mining
**Nhóm:** 22. Nguyễn Khắc Việt Anh (20235471), Phạm Quốc Thái (20235558), Trần Quốc Tuấn (20235569)
**Mã nguồn và tái lập:** https://github.com/nkvietanh/webmining-steam (hướng dẫn chạy lại ở từng mục và trong README)

---

## Tóm tắt

Báo cáo khai phá dữ liệu công khai của nền tảng Steam để trả lời một câu hỏi: điều gì phân biệt game thành công với game không thành công, và có thể dự đoán điều đó từ thông tin lúc ra mắt không? Dữ liệu gồm 139.486 game đã phát hành đến ngày 21/11/2026, cùng 967.026 review đã lưu (tối đa 200 review gần nhất mỗi game).

Một game được gán nhãn khi có ít nhất 30 review. Trong 29.148 game có nhãn, 4.889 game là thành công và 8.056 game là thất bại; phần còn lại thuộc nhóm trung gian. Nhãn dựa trên độ phổ biến tương đối trong cùng năm phát hành và tỷ lệ review tích cực.

Năm hướng phân tích cho năm kết luận chính:

1. **Thể loại và tag** tạo thành các cụm có cấu trúc rõ. Tỷ lệ thành công giữa các cụm khác nhau có ý nghĩa thống kê (chi bình phương $p \approx 7 \cdot 10^{-6}$), nhưng mức chênh lệch nhỏ, từ 0,153 đến 0,201 so với nền 0,176.
2. **Văn bản review** cho thấy review thành công nhiều lời khen và nội dung về câu chuyện, còn review thất bại nhiều phàn nàn về kỹ thuật. Từ điển cảm xúc VADER chỉ đạt AUC khoảng 0,77; mô hình học từ dữ liệu đạt AUC 0,947.
3. **Hành vi người chơi:** review thành công ngắn hơn và nhận ít vote hữu ích hơn, sau khi so khớp theo năm và độ phổ biến. Thời gian chơi không có khác biệt đáng tin cậy.
4. **Học máy** dự đoán nhãn từ thông tin lúc ra mắt đạt AUC khoảng 0,72 trên tập test theo thời gian. Giá là đặc trưng quan trọng nhất.
5. **Lịch sử nhà phát hành** là đề xuất của nhóm. Thêm đặc trưng này nâng AUC từ 0,722 lên 0,781 trên tập test, với kiểm tra placebo không tăng.

Kết quả có giới hạn: tương quan chứ không phải nhân quả, phụ thuộc định nghĩa nhãn, và một phần tín hiệu của hướng 5 chỉ áp dụng cho 34% game có lịch sử nhà phát hành.

---

## 1. Giới thiệu

### 1.1 Bối cảnh và mục tiêu

Steam là nền tảng phân phối game lớn nhất trên máy tính, với hàng trăm nghìn ứng dụng và hàng triệu review. Người phát triển và nhà phát hành muốn biết yếu tố nào gắn với thành công; người chơi muốn biết đánh giá của cộng đồng phản ánh điều gì. Dữ liệu công khai cho phép trả lời những câu hỏi này bằng phương pháp định lượng.

Mục tiêu của dự án là xây dựng một quy trình khai phá web hoàn chỉnh: thu thập dữ liệu, định nghĩa nhãn, phân tích theo nhiều góc nhìn, và đánh giá kết quả một cách có kiểm soát.

### 1.2 Câu hỏi nghiên cứu

Dự án trả lời năm câu hỏi, mỗi câu tương ứng một hướng:

1. Thể loại và tag đi cùng nhau thế nào? Có cụm nào hình thành tự nhiên, và tỷ lệ thành công có khác nhau giữa các cụm không?
2. Review của game thành công và thất bại khác nhau về nội dung và cảm xúc như thế nào?
3. Hành vi của người viết review (thời gian chơi, độ dài, số vote hữu ích) khác nhau thế nào giữa hai nhóm?
4. Có thể dự đoán nhãn thành công từ thông tin lúc ra mắt không, và đặc trưng nào quan trọng?
5. Lịch sử nhà phát hành có làm tăng khả năng dự đoán không?

### 1.3 Phạm vi và đóng góp

Dự án tập trung vào game đã phát hành trên Steam tính đến ngày chụp dữ liệu. Các phân tích dùng chung một định nghĩa nhãn, một tập dữ liệu và cùng một bộ kiểm tra độ nhạy, để kết quả của các hướng có thể đối chiếu với nhau.

Đóng góp chính gồm: (i) một bộ dữ liệu thu thập từ hai nguồn, có kiểm soát trạng thái và thử lại; (ii) định nghĩa nhãn có kiểm tra độ nhạy với 12 biến thể; (iii) kiểm soát rò rỉ thông tin có kiểm thử tự động; (iv) đề xuất lịch sử nhà phát hành với placebo và các kiểm tra độ bền.

---

## 2. Dữ liệu

### 2.1 Nguồn dữ liệu

Dữ liệu đến từ hai nguồn công khai:

- **Steam Web API.** Gồm danh sách ứng dụng (`IStoreService/GetAppList`), thông tin cửa hàng theo lô 50 ứng dụng (`IStoreBrowseService/GetItems`), và review người dùng theo trang con trỏ (`IUserReviewsService/GetAppReviews`). Cần khóa API.
- **SteamSpy.** Trang `appdetails` cung cấp thể loại, tag có số vote, giá, và các số liệu ước lượng về số người chơi và thời gian chơi.

Hai nguồn bổ sung cho nhau. Steam cho thông tin chính thức về nền tảng, ngày phát hành và review; SteamSpy cho thể loại và tag đầy đủ, vốn không có trong phản hồi cửa hàng.

### 2.2 Khung mẫu và thời điểm chụp dữ liệu

Khung mẫu gồm mọi ứng dụng trong danh sách Steam. Một game được coi là đủ điều kiện nếu là game (không phải phần mềm hay bộ công cụ), đã phát hành thành công, không ở trạng thái sắp ra mắt, và ngày phát hành không sau ngày chụp dữ liệu là 21/11/2026. Có 139.489 file SteamSpy; sau khi áp dụng điều kiện, 139.486 game được giữ lại.

Thời điểm chụp dữ liệu được cố định trong cấu hình (`sampling.snapshot_date`) để mọi phân tích dùng cùng một trạng thái.

### 2.3 Quy trình thu thập

Thu thập chạy theo bốn giai đoạn có thứ tự: khung mẫu, thông tin cửa hàng, review, SteamSpy. Trạng thái của từng ứng dụng ở mỗi giai đoạn được lưu trong cơ sở dữ liệu SQLite (`data/state.sqlite`), gồm các bảng `frame`, `task`, `app_store`, `review_progress` và `meta`. Nhờ vậy quy trình có thể dừng và tiếp tục mà không tải lại dữ liệu đã có.

Mỗi lần gọi API có thử lại, tối đa 3 lần, với thời gian chờ 60 giây giữa các lần. Lỗi được ghi vào bảng `task`.

Trong quá trình thu thập, nhóm gặp và sửa một số lỗi:
- **Dừng phân trang sớm.** Điều kiện dừng ban đầu bỏ sót trang cuối. Đã sửa và kiểm tra lại trên mẫu.
- **Phân tích thể loại và tag.** Trường SteamSpy có định dạng không đồng nhất; đã viết hàm phân tích riêng và kiểm thử.
- **Store API bị chặn cho một số truy vấn.** Chuyển sang `GetItems` theo lô.
- **Nhận diện ngôn ngữ không đáng tin.** Nhãn `language` của API không ổn định, nên dùng langdetect với seed cố định.

Khóa API được lưu trong `.env`, không đưa lên repo.

### 2.4 Số liệu tổng quan

| Chỉ số | Giá trị |
|---|---|
| Game đủ điều kiện | 139.486 |
| Cặp (game, thể loại) | 331.674 |
| Cặp (game, tag) | 1.176.167 |
| Tag khác nhau | 473 |
| Game không có tag | 57.665 (41%) |
| Game không có thể loại | 22.133 |
| Trang review đã tải | 193.120 |
| Review đã lưu | 967.026 |
| Game có nhãn (ít nhất 30 review) | 29.148 |
| Game nhãn success | 4.889 |
| Game nhãn failure | 8.056 |
| Game nhãn middle | 16.203 |
| Game chưa có nhãn | 110.338 |

Nguồn: `data/processed/network/` và `data/processed/headline.json`.

### 2.5 Mẫu dữ liệu thu thập

Để minh họa dữ liệu thô, các bảng dưới đây lấy một bản ghi thật của Counter-Strike 2 (mã ứng dụng 730) từ mỗi nguồn. Mỗi bảng chỉ liệt kê các trường được dùng trong phân tích. Bản ghi đầy đủ có trong `report/data/`.

**Bảng 2.1. Steam Store (`IStoreBrowseService/GetItems`)**

| Trường | Giá trị mẫu | Ý nghĩa |
|---|---|---|
| `appid` | 730 | Mã ứng dụng, khóa nối với các nguồn khác |
| `name` | Counter-Strike 2 | Tên game theo Steam |
| `type` | 0 | Loại ứng dụng; 0 là game |
| `success` | 1 | Steam trả về metadata thành công |
| `release.steam_release_date` | 1345568400 | Ngày phát hành, Unix time (ngày 21/08/2012) |
| `platforms` | windows, steamos_linux: đúng; mac: không có | Nền tảng hỗ trợ, dùng để tạo cờ Mac và Linux |
| `basic_info.developers`, `basic_info.publishers` | Valve | Nhà phát triển và nhà phát hành, dùng để nhóm |

**Bảng 2.2. SteamSpy (`appdetails`)**

| Trường | Giá trị mẫu | Ý nghĩa |
|---|---|---|
| `appid` | 730 | Mã ứng dụng |
| `name` | Counter-Strike: Global Offensive | Tên trong SteamSpy, còn là tên cũ; khác với tên trên Steam Store |
| `developer`, `publisher` | Valve, Valve | Nhà phát triển và nhà phát hành |
| `positive`, `negative` | 7642084, 1173003 | Số review tích cực và tiêu cực theo SteamSpy; cấu thành tổng review trong nhãn |
| `owners` | khoảng 100 đến 200 triệu | Ước lượng số chủ sở hữu theo khoảng; không dùng làm đặc trưng |
| `price` | 0 | Giá hiện tại, đơn vị cent USD; 0 nghĩa là miễn phí |
| `discount` | 0 | Phần trăm giảm giá tại thời điểm chụp |
| `genre` | Action, Free To Play | Thể loại, tách theo dấu phẩy |
| `median_forever` | 0 | Thời gian chơi trung vị, đơn vị phút; gần như luôn bằng 0 nên không dùng |

**Bảng 2.3. Review (`IUserReviewsService/GetAppReviews`)**

| Trường | Giá trị mẫu | Ý nghĩa |
|---|---|---|
| `recommendationid` | 237163238 | Mã review, dùng để khử trùng |
| `voted_up` | true | Người viết khuyến nghị game |
| `votes_up` | 276 | Số người bình chọn hữu ích |
| `author.num_reviews` | 1 | Số review người viết đã đăng |
| `author.playtime_at_review` | 50378 | Thời gian chơi lúc viết review, đơn vị phút |
| `timestamp_created` | 1791410039 | Thời điểm viết review, Unix time (ngày 07/10/2026) |
| `review` | the game is fun but the anti cheat software is terrible | Nội dung review, 55 ký tự, không bị cắt |

Các bảng cho thấy hai điều đã nêu ở mục 2.6. Thứ nhất, một số trường như `owners` và `median_forever` cho biết thông tin sau khi ra mắt hoặc không đủ dùng. Thứ hai, thời gian chơi trong review là thời điểm viết review, không phải tổng thời gian chơi đến nay. Ngoài ra, tên game khác nhau giữa Steam Store và SteamSpy, nên dự án khóa dữ liệu theo mã ứng dụng, không theo tên.

### 2.6 Các trường dữ liệu và thời điểm có sẵn

Mỗi biến được phân loại theo thời điểm có sẵn: lúc ra mắt, hay chỉ có sau đó. Phân loại này quyết định biến nào được dùng để dự đoán ở hướng 4 và 5.

| Nhóm | Biến | Thời điểm |
|---|---|---|
| Metadata | năm phát hành, giá, thể loại, nhà phát hành, nền tảng | Lúc ra mắt (giá là giá hiện tại khi chụp) |
| Cấu trúc | số thể loại, số tag | Tag tích lũy theo thời gian |
| Thống kê SteamSpy | số chủ sở hữu, số người chơi đồng thời, thời gian chơi | Sau ra mắt |
| Review | số từ, số vote, thời gian chơi lúc viết review, số review của người viết | Sau ra mắt |
| Nhãn | tổng review, tỷ lệ tích cực, phân vị, cận dưới Wilson | Sau ra mắt (dùng để gán nhãn) |

### 2.7 Hạn chế của dữ liệu

- **Giá là giá hiện tại** tại thời điểm chụp, không phải giá lúc ra mắt.
- **Chỉ 200 review gần nhất** mỗi game được lưu, nên review của game lâu năm có thể bị cắt.
- **Thiên lệch sống sót:** chỉ có game còn trên Steam tại thời điểm chụp.
- **Tag do người dùng bình chọn** và tích lũy theo thời gian, nên không đồng đều giữa các game.
- **41% game không có tag**, và 22.133 game không có thể loại.

---

## 3. Định nghĩa nhãn thành công

### 3.1 Quy tắc gán nhãn

Nhãn được gán cho game có ít nhất 30 review. Hai đại lượng được tính:

- **Thứ hạng độ phổ biến** $r_g$: phần trăm của tổng số review trong các game có nhãn cùng năm phát hành.
- **Cận dưới Wilson 95%** $W_g$ của tỷ lệ review tích cực $\hat p_g$, với $T_g$ là tổng số review:

$$W_g = \frac{\hat p_g + \frac{z^2}{2T_g} - z\sqrt{\frac{\hat p_g(1-\hat p_g)}{T_g} + \frac{z^2}{4T_g^2}}}{1 + \frac{z^2}{T_g}}, \qquad z = 1{,}96$$

| Nhãn | Điều kiện |
|---|---|
| success | $r_g \ge 0{,}75$ và $W_g \ge 0{,}80$ |
| failure | $r_g \le 0{,}25$ hoặc $\hat p_g < 0{,}50$ |
| middle | có nhãn nhưng không thuộc hai nhóm trên |
| unlabelled | dưới 30 review |

Điều kiện success và failure không thể cùng đúng: $r_g \le 0{,}25$ loại trừ $r_g \ge 0{,}75$, và $W_g \le \hat p_g < 0{,}50$ loại trừ $W_g \ge 0{,}80$. Vì vậy quy tắc ưu tiên khi xung đột không bao giờ thay đổi nhãn. Điều này được kiểm thử tự động.

### 3.2 Phân bố nhãn

Số game có nhãn tăng theo năm phát hành, vì game mới có ít review hơn và nhiều game cũ đã đủ 30 review. Tỷ lệ success trong các năm dao động quanh 0,33–0,40 từ năm 2014 trở đi.

### 3.3 Kiểm tra độ nhạy

Định nghĩa nhãn được chọn bằng một số quy ước. Mỗi kết luận được chạy lại với 12 biến thể: 2 quần thể xếp hạng (chỉ game có nhãn, hoặc mọi game đủ điều kiện) × 2 thứ tự ưu tiên × 3 ngưỡng Wilson (0,75; 0,80; 0,85). Kết quả chi tiết ở `report/sensitivity/ket_qua.md`.

Kết luận của hướng 2 và hướng 3 giữ nguyên ở các biến thể đã kiểm tra. Kết luận của hướng 1 về cụm nào có tỷ lệ thấp nhất phụ thuộc quần thể (xem mục 5.5).

---

## 4. Phương pháp chung

### 4.1 Chia dữ liệu theo thời gian

Mọi mô hình dự đoán và mọi so sánh có tính đến thời gian đều dùng cùng một cách chia: train là game phát hành trước năm 2022, test là game từ năm 2022 trở đi. Năm cắt được chọn để tỷ lệ test gần 50% và cả hai nhãn đều có đủ số lượng ở mỗi tập.

Tập test không được dùng để chọn siêu tham số hay mô hình. Siêu tham số được chọn bằng kiểm định chéo trên train.

### 4.2 Rò rỉ thông tin và nguyên tắc loại biến

Một biến bị loại nếu nó (a) cấu thành nhãn, hoặc (b) được tích lũy sau thời điểm ra mắt và phản ánh kết quả. Các biến bị loại gồm: tổng review, tỷ lệ tích cực, phân vị, cận dưới Wilson, số chủ sở hữu, số người chơi đồng thời, thời gian chơi của SteamSpy, số tag tích lũy, và mọi thống kê từ review.

Danh sách được lưu trong mã (`LEAKAGE_COLUMNS`) và có kiểm thử xác nhận đặc trưng không chứa cột nào trong danh sách. Biến `n_tags` ban đầu được giữ có điều kiện; sau khi thấy nó làm kết quả CV và test lệch nhau, nhóm đã bỏ hẳn biến này khỏi mô hình học máy (mục 8.1).

### 4.3 Tái lập và kiểm tra số liệu

- Mọi ngẫu nhiên dùng seed 42 hoặc seed được cấu hình.
- Tham số nằm trong `configs/default.yaml`.
- Mỗi kết quả được ghi thành file CSV hoặc JSON trong `data/processed/`. Báo cáo tự sinh được tạo từ các file này.
- Số liệu viết tay trong báo cáo được kiểm tra tự động: mỗi số phải khớp với một giá trị trong file đầu ra (sai số làm tròn cho phép).
- Mã có kiểm thử đơn vị (`tests/`) và linter (`ruff`) đạt.

---

## 5. Hướng 1: mạng thể loại và tag

### 5.1 Dữ liệu và xây dựng đồ thị

Thể loại và tag từ SteamSpy được tách, giữ thứ tự, bỏ khoảng trắng thừa ở hai đầu, và không đổi chữ hoa. Có 331.674 cặp (game, thể loại) và 1.176.167 cặp (game, tag), với 473 tag khác nhau.

Mỗi mục (thể loại hoặc tag) là một nút. Hai mục nối với nhau nếu cùng xuất hiện ở ít nhất một game. Với $N = 139.486$, $n_a$ là số game có mục $a$, và $c_{ab}$ là số game có cả $a$ và $b$:

$$J_{ab} = \frac{c_{ab}}{n_a + n_b - c_{ab}}, \qquad L_{ab} = \frac{c_{ab} \cdot N}{n_a \cdot n_b}$$

$J_{ab}$ (Jaccard) là trọng số cạnh. $L_{ab}$ (lift) lớn hơn 1 nghĩa là hai mục đi cùng nhau nhiều hơn ngẫu nhiên.

Để loại nhiễu, chỉ giữ mục có $n_a \ge k$ với $k \in \{20, 50\}$, và cạnh có $J_{ab} \ge 0{,}05$. Lý do: mục có support 1 đến 4 có $J$ bằng 1 với các mục cùng game duy nhất, nên đứng đầu bảng nhưng không có ý nghĩa.

### 5.2 Chỉ số trung tâm và cộng đồng

Bốn chỉ số trung tâm được tính: bậc, strength $s_a = \sum_b J_{ab}$, betweenness với khoảng cách cạnh $1/J_{ab}$, và PageRank với hệ số giảm $\alpha = 0{,}85$.

Cộng đồng được tìm bằng thuật toán Louvain với trọng số Jaccard, độ phân giải $\gamma = 1{,}0$, chạy 10 seed. Phân hoạch có modularity $Q$ cao nhất được chọn. Độ ổn định được đo bằng NMI trung bình giữa các cặp seed.

Các đồ thị được so sánh:

| Đồ thị | Nút | Cạnh | Cụm | $Q$ | NMI giữa seed |
|---|---|---|---|---|---|
| Thể loại, không cắt | 34 | 371 | 4 | 0,414 | 1,00 |
| Thể loại, ngưỡng 20 | 20 | 44 | 5 | 0,462 | 1,00 |
| Tag, không cắt | 473 | 79.710 | 7 | 0,209 | 0,64 |
| Tag, ngưỡng 20 | 371 | 3.370 | 24 | 0,457 | 0,90 |
| Tag, ngưỡng 50 | 359 | 3.350 | 24 | 0,453 | 0,86 |

Đồ thị thể loại rất nhỏ và các cụm ổn định (NMI 1,00). Đồ thị tag không cắt có nhiều cạnh nhiễu, nên cụm kém ổn định hơn (NMI 0,64). Khi cắt theo ngưỡng 20, độ ổn định tăng lên 0,90.

Độ bền theo ngưỡng: NMI giữa tag ngưỡng 20 và 50 trên các nút chung là 0,958, và bảy cụm lớn nhất khớp với Jaccard từ 0,86 đến 1,00.

![Mạng thể loại với ngưỡng 20](../report/network/figures/mang_the_loai_nguong_20.png)

*Hình 1. Mạng đồng xuất hiện giữa các thể loại, ngưỡng 20 game. Độ dày cạnh tương ứng với Jaccard.*

![Mạng tag top 50](../report/network/figures/mang_tag_top50.png)

*Hình 2. Mạng tag top 50 theo strength, ngưỡng 20 game.*

Các cụm thể loại ở ngưỡng 20 gồm: nhóm lõi (Indie, Casual, Action, Adventure, Simulation, RPG, Strategy, Early Access); nhóm công cụ (Utilities, Education, Game Development), chỉ tồn tại ở ngưỡng 20 vì support dưới 50; nhóm nội dung (Violent, Gore, Nudity, Sexual Content); nhóm free-to-play và nhiều người chơi; nhóm thể thao và đua xe.

### 5.3 Trung tâm của mạng

Indie có strength cao nhất trong mạng thể loại ở ngưỡng 20, tiếp theo là Adventure, Casual, Action và Simulation. Simulation có betweenness cao nhất trong toàn mạng thể loại ở ngưỡng 20 (0,082), trên Indie (0,064), nên đóng vai trò cầu nối giữa các cụm.

### 5.4 Tỷ lệ thành công theo cụm

Gán mỗi game vào cụm có nhiều tag nhất của nó (cách dominant, ngưỡng 20). Tỷ lệ nền $p_0 = 0{,}176$.

| Cụm | Đại diện | Game có nhãn | Tỷ lệ success |
|---|---|---|---|
| 1 | Singleplayer, Indie, Casual, Action | 12.193 | 0,168 |
| 2 | Strategy, Tactical, Turn-Based | 1.944 | 0,172 |
| 3 | RPG, Fantasy, Shooter | 1.976 | 0,201 |
| 4 | Multiplayer, Co-op, PvP | 803 | 0,193 |
| 5 | Simulation, Early Access, Open World | 1.725 | 0,192 |
| 6 | 3D, Atmospheric, Exploration | 2.531 | 0,199 |
| 7 | Story Rich, Anime, Visual Novel | 1.577 | 0,153 |

Kiểm định chi bình phương trên các cụm có ít nhất 100 game có nhãn cho $p \approx 7 \cdot 10^{-6}$: tỷ lệ success khác nhau giữa các cụm. Kiểm định hoán vị, xáo nhãn trong cùng năm phát hành 300 lần, cho chênh lệch quan sát $T = 0{,}048$ (max − min) với $p = 0{,}013$. Vậy chênh lệch vượt mức ngẫu nhiên khi giữ cấu trúc năm.

![Tỷ lệ thành công theo cụm tag](../report/network/figures/thanh_cong_theo_cum_tag.png)

*Hình 3. Tỷ lệ thành công của từng cụm tag, với khoảng tin cậy Wilson 95%. Các cụm 8, 11 và 14 có dưới 100 game có nhãn, chỉ để minh họa và không đưa vào kiểm định; Bảng 8 chỉ liệt kê các cụm từ 100 game trở lên.*

Chênh lệch này nhỏ: cụm thấp nhất 0,153 và cao nhất 0,201. Cách gán "any" (game thuộc mọi cụm có tag của nó) cho cụm 7 tăng lên 0,206, nên thứ hạng cụm phụ thuộc cách gán. Cách dominant được chọn làm chính vì mỗi game được đếm một lần.

### 5.5 Độ nhạy

Trong 12 biến thể nhãn, chênh lệch giữa các cụm có ý nghĩa ($p < 0{,}05$) ở 10/12 biến thể. Hai biến thể không đạt đều dùng ngưỡng Wilson 0,85 với quần thể có nhãn ($p = 0{,}179$).

Với quần thể "mọi game đủ điều kiện", tỷ lệ nền tăng từ 0,17 lên 0,38, và cụm thấp nhất đổi từ cụm 7 sang cụm 5. Vì vậy kết luận về cụm nào thấp nhất không ổn định; kết luận về việc các cụm khác nhau thì ổn định.

### 5.6 Hạn chế

- **Tương quan, không phải nhân quả.** Gắn một tag không chứng minh tag đó làm game thành công.
- **Tag thiếu.** 41% game không có tag, nên kết quả chỉ phản ánh nhóm game có tag.
- **Tag do cộng đồng gắn** có thể không nhất quán.
- **Cách gán cụm** ảnh hưởng thứ hạng cụm; chọn dominant là quyết định phương pháp có lý do.
- **Thiên lệch sống sót** do chỉ có game còn trên Steam.

---

## 6. Hướng 2: khai phá văn bản review

### 6.1 Dữ liệu và làm sạch

Review được đọc từ 12.945 game có nhãn: 342.014 review, sau khi khử trùng theo `recommendationid` còn 341.479 (535 review trùng bị bỏ). Văn bản được làm sạch bằng biểu thức chính quy: bỏ thẻ BBCode, bỏ URL, rút gọn khoảng trắng. Chữ hoa được giữ vì VADER dùng dấu hiệu này.

Ngôn ngữ được nhận diện bằng langdetect với seed cố định. Review dưới 20 ký tự không đủ thông tin và bị bỏ khỏi phân tích văn bản (43.141 review). Sau bước này còn 287.213 review tiếng Anh: 170.612 của nhóm success và 116.601 của nhóm failure. Mỗi game chỉ có tối đa 200 review gần nhất, và 120.150 review thuộc tập con giới hạn 20 review mỗi game dùng cho kiểm chứng.

### 6.2 Từ khóa phân biệt

Mỗi từ $w$ được đo bằng log-odds có prior (Monroe và cộng sự, 2008). Với $y^A_w$, $y^B_w$ là số lần từ xuất hiện ở nhóm success và failure, $n^A$, $n^B$ là tổng số từ mỗi nhóm, và prior Dirichlet $\alpha_w$ phân bổ theo tần suất toàn corpus với $\alpha_0 = 500$:

$$\delta_w = \log\frac{y^A_w + \alpha_w}{n^A + \alpha_0 - y^A_w - \alpha_w} - \log\frac{y^B_w + \alpha_w}{n^B + \alpha_0 - y^B_w - \alpha_w}, \qquad z_w = \frac{\delta_w}{\sqrt{\frac{1}{y^A_w + \alpha_w} + \frac{1}{y^B_w + \alpha_w}}}$$

Prior ngăn các từ hiếm tạo $z$ lớn một cách giả tạo.

| Dùng nhiều ở success | $z$ | Dùng nhiều ở failure | $z$ |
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

Review thành công dùng từ khen ngợi và từ về nội dung (story, combat, dlc). Review thất bại dùng từ về trải nghiệm kỹ thuật (controls, screen) và về trạng thái phát triển (potential, early access).

### 6.3 Chủ đề NMF

Ma trận TF-IDF (uni-gram và bi-gram, `min_df` = 10, `max_df` = 0,5, tối đa 20.000 đặc trưng, bỏ stop word tiếng Anh) được phân rã không âm $X \approx WH$ với $k = 10$ chủ đề, khởi tạo nndsvdar, seed 0. Tỷ lệ chủ đề của review $d$ là $s_{dt} = W_{dt} / \sum_{t'} W_{dt'}$.

Ba seed cho cosine khớp tối ưu 1,0; 1,0 và 1,0, nên nghiệm hội tụ về cùng cấu trúc. Với mỗi chủ đề, kiểm định Mann-Whitney hai phía giữa hai nhóm, và hiệu chỉnh Holm cho 10 kiểm định.

| Chủ đề | Từ đại diện | TB success | TB failure | $\Delta$ | Holm $\tilde p$ |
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

- **Chủ đề 1** là chủ đề khác biệt nhất, nghiêng về failure: các review về cốt truyện, lối chơi và lỗi, nhiều câu có chê bai.
- **Các chủ đề khen ngợi** (2, 4, 5, 6) nghiêng về success với chênh lệch 0,018 đến 0,037.
- **Chủ đề 8** ("it's worth") nghiêng về failure; cụm "not worth" xuất hiện thường xuyên trong review failure.
- **Chênh lệch nhỏ** ở các chủ đề 3, 7 và 10 có p nhỏ vì mẫu lớn, nhưng độ lớn không đáng kể. Vì vậy cần đọc độ lớn cùng với p.

![Tỷ lệ chủ đề theo nhóm](../report/text/figures/topic_prevalence.png)

*Hình 4. Tỷ lệ trung bình của từng chủ đề NMF trong nhóm success và failure.*

### 6.4 VADER và baseline học có giám sát

VADER cho điểm compound $c \in [-1, 1]$. Quy ước: $c \ge 0{,}05$ là khuyến nghị. Độ chính xác và AUC được so với nhãn `voted_up`, và baseline là đoán lớp đa số.

| Nhóm | Số review | AUC | Độ chính xác | Baseline lớp đa số |
|---|---|---|---|---|
| Tất cả | 287.213 | 0,772 | 0,786 | 0,784 |
| Success | 170.612 | 0,762 | 0,803 | 0,867 |
| Failure | 116.601 | 0,787 | 0,762 | 0,662 |

VADER xếp hạng khá tốt (AUC 0,76–0,79), nhưng độ chính xác tổng thể gần baseline. Ở nhóm failure VADER hơn baseline; ở nhóm success VADER kém hơn đoán đa số.

![ROC của VADER](../report/text/figures/vader_roc.png)

*Hình 5. Đường ROC của điểm VADER so với nhãn voted_up.*

Theo độ dài, VADER yếu nhất với review success ngắn: độ chính xác 0,716 so với baseline 0,931 ở nhóm dưới 50 ký tự. Nguyên nhân có thể là từ lóng không có trong từ điển, nhưng đây là giả thuyết chưa được kiểm chứng bằng mã hóa thủ công.

Baseline học có giám sát (TF-IDF và hồi quy logistic, $C = 1$, kiểm định chéo 5 lần phân tầng) đạt AUC 0,947 ± 0,002 và độ chính xác 0,902 ± 0,001. Văn bản chứa tín hiệu khuyến nghị mạnh; từ điển chung không khai thác được tín hiệu đó.

### 6.5 Kiểm chứng độ bền

- **Giới hạn 20 review mỗi game** (120.150 review): thứ tự từ khóa giữ nguyên với Spearman $\rho = 0{,}855$; 18 trong 20 từ success và 15 trong 20 từ failure trùng với bản đầy đủ; AUC của VADER đổi từ 0,772 sang 0,770.
- **Số chủ đề k = 8 và 12:** chiều hướng của các chủ đề khen ngợi và chủ đề 1 giữ nguyên. Tên chủ đề phụ thuộc k, nên tên chỉ là gợi ý.
- **12 biến thể nhãn:** chủ đề 1 nghiêng về failure có ý nghĩa ở 12/12 biến thể, chênh lệch từ −0,055 đến −0,144. VADER không vượt baseline lớp đa số ở 12/12 biến thể.

### 6.6 Hạn chế

- Review của cùng game không độc lập; game có nhiều review chi phối từ khóa và chủ đề. Kiểm chứng bằng giới hạn 20 review mỗi game chỉ thử một mức giới hạn.
- Mọi so sánh là tương quan ở mức review, không phải nhân quả.
- Với gần 287 nghìn review, hầu hết chênh lệch có p nhỏ, nên độ lớn chênh lệch quan trọng hơn p.
- Tên chủ đề được suy ra từ các từ đại diện và vài review mẫu. Chưa có đánh giá độc lập của người đọc để xác nhận tên.
- Nguyên nhân lỗi VADER là giả thuyết; chưa mã hóa thủ công các ca sai.
- Chỉ có 200 review gần nhất mỗi game nên phản ánh review gần đây.

---

## 7. Hướng 3: hành vi người chơi

### 7.1 Biến hành vi và thống kê mô tả

Từ mỗi review, lấy giờ chơi lúc viết, tổng giờ chơi, số từ, số vote hữu ích, điểm hữu ích có trọng số, và số review của người viết. Các biến đếm được biến đổi $\log(1 + x)$ để giảm độ lệch phải. Phút chơi của Steam được đổi sang giờ.

Dữ liệu sau khử trùng có 341.479 review (209.210 success và 132.269 failure). Kiểm định Mann-Whitney hai phía, với hiệu ứng kích thước rank-biserial $r_{rb} = 2U/(n_1 n_2) - 1$:

| Biến | $r_{rb}$ | Holm $p$ |
|---|---|---|
| Giờ chơi lúc viết review | +0,60 | < 0,001 |
| Tổng giờ chơi | +0,57 | < 0,001 |
| Số từ | −0,18 | < 0,001 |
| Số vote hữu ích | −0,40 | < 0,001 |
| Điểm hữu ích có trọng số | −0,03 | < 0,001 |
| Số review của người viết | −0,29 | < 0,001 |

Chênh lệch thô cho thấy review thành công có người chơi nhiều giờ hơn, nhưng ngắn hơn và ít vote hơn. Đây là chênh lệch chưa kiểm soát, và phần sau cho thấy phần lớn đến từ độ phổ biến của game.

### 7.2 So khớp theo tầng (kết quả chính)

Vì nhãn phụ thuộc trực tiếp vào tổng số review, độ phổ biến là confounder mạnh. Phương pháp chính so sánh review success và failure trong cùng tầng, với tầng là năm phát hành × decile của $\log$ tổng review của game:

$$\hat\delta = \frac{\sum_{t} W_t\,(\bar y_t^{\,\text{S}} - \bar y_t^{\,\text{F}})}{\sum_{t} W_t}$$

với $W_t$ là tổng trọng số review trong tầng $t$ (chỉ các tầng có cả hai nhóm). Có 53 tầng. Khoảng tin cậy được tính bằng bootstrap theo game (500 lần), vì review của cùng game không độc lập.

| Biến (log) | Chênh lệch | KTC 95% |
|---|---|---|
| Số từ | −0,304 | [−0,566; −0,032] |
| Số vote hữu ích | −0,503 | [−0,730; −0,289] |
| Giờ chơi lúc viết review | −0,053 | [−0,252; 0,188] |
| Số review của người viết | +0,279 | [+0,137; +0,421] |

Số từ và số vote hữu ích khác nhau có ý nghĩa: trong cùng năm và cùng độ phổ biến, review success ngắn hơn và nhận ít vote hơn. Giờ chơi không có khác biệt đáng tin cậy.

### 7.3 Các phương pháp kiểm tra

- **OLS có kiểm soát** (HC3): hồi quy $\log(1 + y)$ theo nhóm, năm và $\log$ tổng review. Số từ giảm 48,0% và số vote giảm 42,4% (đều có ý nghĩa); giờ chơi giảm 9,7%; số review của người viết tăng 5,9%.
- **Cấp game** (trung vị mỗi game, OLS): số từ −0,314 và số vote −0,253, đều có ý nghĩa. Giờ chơi và số review của người viết không có ý nghĩa.
- **Đa mức** (intercept ngẫu nhiên theo game, REML): số từ −0,427 và số vote −0,349, đều có ý nghĩa. Giờ chơi (+0,025) và số review của người viết (+0,016) không có ý nghĩa.

Số từ và số vote âm ở cả bốn phương pháp. Giờ chơi có dấu khác nhau tùy phương pháp, nên không kết luận được. Số review của người viết chỉ có ý nghĩa ở so khớp và OLS.

### 7.4 Độ bền và lý do chọn so khớp

Kiểm tra độ bền:
- SE cụm theo game: giờ chơi p = 0,060; số review của người viết p = 0,136.
- Ngưỡng 50 và 100 review: số từ và số vote vẫn âm, mạnh hơn.
- Nhãn Wilson 0,85: số từ −0,686 và số vote −0,544.
- Kiểm soát `voted_up`: số từ giảm còn −0,516, số vote còn −0,393. Cảm xúc giải thích một phần nhưng không toàn bộ.
- Bỏ kiểm soát độ phổ biến: giờ chơi đổi dấu (+1,442) và số review của người viết đổi dấu (−0,871). Các so sánh thô không đáng tin.
- Mười hai biến thể nhãn: số từ âm ở 12/12, số vote âm ở 12/12, giờ chơi có khoảng tin cậy chứa 0 ở 12/12.

Lý do chọn so khớp là kết quả chính: nó chỉ so sánh trong cùng độ phổ biến và không phụ thuộc dạng hàm tuyến tính của độ phổ biến.

![Hệ số OLS](../report/behaviour/figures/forest_ols.png)

*Hình 6. Hệ số OLS có khoảng tin cậy cho các biến hành vi.*

### 7.5 Hạn chế

- Tương quan, không phải nhân quả.
- Hiệu ứng là có điều kiện trên tầng; không phải hiệu ứng tổng thể của việc game thành công.
- Số vote phụ thuộc thời gian: review cũ có nhiều thời gian nhận vote hơn. Mô hình chưa kiểm soát tuổi review.
- Giờ chơi và số review của người viết không ổn định qua các phương pháp.

---

## 8. Hướng 4: học máy dự đoán nhãn

### 8.1 Đặc trưng và loại rò rỉ

Bảng đặc trưng gồm 12.945 game có nhãn success hoặc failure, 32 cột:

- **Đặc trưng lúc ra mắt:** giá (`price_cents`, giá hiện tại khi chụp), năm phát hành, số thể loại, cờ Mac và Linux (từ phản hồi cửa hàng), giảm giá tại thời điểm chụp (`discount_pct`), và cờ giá thiếu.
- **Thể loại:** 20 thể loại phổ biến nhất, mỗi thể loại một cột 0/1, cộng cột "khác" cho game có thể loại ngoài top. Hai tên khác chữ hoa được gộp (ví dụ "Free To Play" và "Free to Play").

Các biến bị loại: mọi biến cấu thành nhãn, số chủ sở hữu, số người chơi đồng thời, thời gian chơi SteamSpy (số liệu trung vị gần như toàn 0, chỉ 23 trên 12.945 game khác 0), và mọi thống kê từ review.

Biến `n_tags` ban đầu được đưa vào và có điều kiện. Sau khi kiểm tra, nhóm thấy AUC trên train (0,876) cao hơn rõ rệt AUC trên test (0,671), trong khi khi bỏ biến này khoảng cách thu hẹp (0,781 so với 0,718). Biến này tích lũy theo độ phổ biến, nên vi phạm nguyên tắc đặc trưng lúc ra mắt. Nhóm đã bỏ hẳn biến này khỏi mô hình và chạy lại toàn bộ.

Giá trị thiếu: 368 game thiếu giá. Chúng được đánh dấu bằng cờ `price_is_missing`, và giá trị thiếu được điền bằng trung vị trong pipeline (chỉ học từ fold huấn luyện).

### 8.2 Chia dữ liệu và mô hình

| Tập | Số game | Tỷ lệ success |
|---|---|---|
| Train (trước 2022) | 6.732 | 0,369 |
| Test (từ 2022) | 6.213 | 0,387 |

Ba mô hình được so sánh với hai cơ sở, trên cùng bộ đặc trưng và cùng seed:

- **Hồi quy logistic** có chuẩn hóa, dò $C \in \{0{,}01; 0{,}1; 1; 10\}$.
- **Rừng ngẫu nhiên**, 300 cây, dò độ sâu tối đa và số mẫu tối thiểu mỗi lá.
- **Tăng cường gradient** (`HistGradientBoostingClassifier`), dò tốc độ học, số vòng và số lá.
- **Cơ sở tỷ lệ train:** luôn dự đoán tỷ lệ success của train.
- **Cơ sở chỉ năm:** hồi quy logistic chỉ dùng năm phát hành.

Siêu tham số được chọn bằng GroupKFold 5 fold theo nhà phát hành trên train, với chỉ số AUC. Tập test được dùng một lần để đánh giá.

### 8.3 So sánh mô hình

Kết quả trên tập test (6.213 game), ngưỡng 0,5, khoảng tin cậy bootstrap theo game (500 lần):

| Mô hình | AUC | KTC AUC | F1 | Độ chính xác |
|---|---|---|---|---|
| Cơ sở: tỷ lệ train | 0,500 | — | 0,000 | 0,613 |
| Cơ sở: chỉ năm | 0,498 | [0,484; 0,513] | 0,000 | 0,613 |
| Hồi quy logistic | 0,718 | [0,704; 0,730] | 0,516 | 0,695 |
| Rừng ngẫu nhiên | 0,716 | [0,702; 0,727] | 0,553 | 0,697 |
| Tăng cường gradient | 0,722 | [0,709; 0,735] | 0,583 | 0,704 |

Ba mô hình hơn hẳn cơ sở chỉ năm: khoảng tin cậy thấp nhất của chúng (0,702) cao hơn cận trên của cơ sở (0,513). Về AUC, ba mô hình gần như ngang nhau, nên chưa chọn được mô hình tốt nhất. Về F1 ở ngưỡng 0,5, tăng cường gradient cao nhất, nhưng F1 phụ thuộc ngưỡng nên đây không phải so sánh năng lực phân biệt.

Siêu tham số tốt nhất: hồi quy logistic $C = 10$ (AUC CV 0,781); rừng ngẫu nhiên độ sâu 16, số mẫu tối thiểu 5 (AUC CV 0,790); tăng cường gradient tốc độ học 0,05, 200 vòng, 15 lá (AUC CV 0,791). Hồi quy logistic gần như không nhạy với $C$.

### 8.4 Độ quan trọng đặc trưng

Permutation importance theo nhóm trên tập test cho tăng cường gradient, 30 lần xáo trộn mỗi nhóm, seed 42. Các cột thể loại được xáo cùng một hoán vị hàng để giữ tương quan giữa chúng.

| Nhóm | Mức giảm AUC | Độ lệch chuẩn |
|---|---|---|
| Giá (`price_cents`) | 0,1793 | 0,0068 |
| Giảm giá (`discount_pct`) | 0,0348 | 0,0020 |
| Thể loại (21 cột) | 0,0163 | 0,0035 |
| Mac | 0,0155 | 0,0022 |
| Số thể loại | 0,0019 | 0,0011 |
| Linux | 0,0005 | 0,0007 |
| Năm phát hành | 0,0000 | 0,0000 |
| Cờ giá thiếu | 0,0000 | 0,0000 |

![Độ quan trọng đặc trưng](../report/ml/figures/permutation_importance_gradient_boosting.png)

*Hình 7. Mức giảm AUC trên tập test khi xáo trộn từng nhóm đặc trưng.*

Tỷ lệ success tăng đều theo giá, trên 12.577 game có giá: miễn phí 0,148; dưới 5 USD 0,203; 5–10 USD 0,320; 10–20 USD 0,514; từ 20 USD trở lên 0,715. Đây là quan hệ thống kê; giá trong dữ liệu là giá hiện tại tại thời điểm chụp, không phải giá lúc ra mắt.

**So với hướng 1 và 3:** các cụm tag có tỷ lệ success từ 0,153 đến 0,201, và nhóm thể loại trong mô hình có mức giảm AUC 0,016. Cả hai cho thấy cấu trúc thể loại có tín hiệu nhưng khiêm tốn so với giá. Số từ và số vote của hướng 3 có liên hệ với nhãn, nhưng chúng là biến sau ra mắt và được tính từ chính số review dùng để gán nhãn, nên không được đưa vào mô hình.

### 8.5 Kiểm tra độ bền

Chạy lại với 12 biến thể nhãn và với nhóm chỉ có game từ 50 review trở lên. Với mỗi kiểm tra, mô hình được so sánh với cơ sở chỉ năm trên cùng tập test bằng hiệu AUC ghép cặp. Biến thể mặc định tái tạo đúng AUC 0,7225 của mô hình chính.

| Kiểm tra | AUC | Hiệu so với cơ sở chỉ năm | KTC |
|---|---|---|---|
| Nhãn mặc định (Wilson 0,80) | 0,722 | 0,224 | [0,205; 0,241] |
| Nhãn Wilson 0,75 | 0,728 | 0,226 | [0,208; 0,243] |
| Nhãn Wilson 0,85 | 0,716 | 0,216 | [0,195; 0,236] |
| Quần thể "mọi game đủ điều kiện" (6 biến thể) | 0,645–0,674 | 0,105–0,128 | dương |
| Chỉ game từ 50 review trở lên | 0,640 | 0,151 | [0,116; 0,188] |

Mô hình hơn cơ sở chỉ năm trong mọi kiểm tra, nên kết quả không chỉ đến từ năm phát hành. Tuy nhiên AUC phụ thuộc định nghĩa nhãn, trong khoảng khoảng 0,64–0,73. Quần thể "mọi game đủ điều kiện" có tập nhãn lệch mạnh (11.147 success so với 1.559 failure ở ngưỡng 0,80), nên AUC ở đó đo một bài toán khác và không so sánh trực tiếp với nhãn chính. Nhóm từ 50 review trở lên cũng lệch về success (0,847 trên test).

### 8.6 Dashboard

Dashboard Streamlit (`scripts/ml/dashboard.py`) chỉ đọc các file đầu ra, không huấn luyện lại. Dashboard có ba trang: so sánh mô hình với khoảng tin cậy và kiểm tra độ bền; độ quan trọng đặc trưng và tỷ lệ success theo khoảng giá; và tỷ lệ success theo năm phát hành và thể loại có bộ lọc. Dashboard được kiểm tra tự động trên cả ba trang; việc kiểm tra bố cục trên trình duyệt chưa được thực hiện.

### 8.7 Hạn chế

- Giá là giá tại thời điểm chụp dữ liệu, không phải giá lúc ra mắt.
- Nhãn phụ thuộc phân vị trong cùng năm và ngưỡng, nên AUC thay đổi khi đổi định nghĩa.
- Mỗi mô hình được đánh giá một lần trên tập test, không có tập validation thứ hai.
- Độ quan trọng và độ bền được đo cho một mô hình (tăng cường gradient).

---

## 9. Hướng 5: đề xuất lịch sử nhà phát hành

### 9.1 Bài toán và lý do chọn

Bài toán: dự đoán nhãn của game ngay lúc ra mắt, chỉ dùng thông tin có sẵn khi đó, gồm metadata và lịch sử của nhà phát hành tính đến năm ra mắt.

Lý do chọn: hướng 4 cho thấy metadata có tín hiệu, nhưng mô hình không biết nhà phát hành đã từng ra game thành công hay chưa. Nhà phát hành có sẵn lúc ra mắt và có khả năng mang tín hiệu mạnh. Trong tập test, 1.595 trên 5.856 game có nhà phát hành (27%) có nhà phát hành đã xuất hiện trong train, nên có thể kiểm chứng trực tiếp.

### 9.2 Phương pháp đề xuất

Với game $i$ phát hành năm $y$ và nhà phát hành $p$ đã chuẩn hóa tên, tập tham chiếu gồm các game $j$ cùng $p$, có nhãn, phát hành năm $y - 1$ hoặc trước đó, và $j \ne i$. Gọi $S$ là số success và $N$ là số game trong tập tham chiếu:

$$\text{hist\_rate}_i = \frac{k \cdot p_0 + S}{k + N}$$

với $k = 5$ và $p_0 = 0{,}369$ (tỷ lệ success của train). Ba đặc trưng được thêm vào mô hình tăng cường gradient của hướng 4: `hist_rate`, `hist_n` (số game tham chiếu) và `hist_missing` (cờ không có lịch sử). Nếu $N = 0$ hoặc nhà phát hành rỗng, `hist_rate` bằng $p_0$.

Quy tắc không dùng tương lai: nhãn của game có năm lớn hơn $y - 1$ không bao giờ đi vào đặc trưng của game $y$. Điều này được kiểm thử tự động, và hàm được đối chiếu với một bản tính trực tiếp trên dữ liệu ngẫu nhiên.

Khi đánh giá trên tập test, lịch sử dùng mọi game có nhãn phát hành sớm hơn, kể cả game trong giai đoạn test. Đây là thông tin có sẵn khi ra mắt. Lịch sử này có độ phủ 38% ở train và 34% ở test.

### 9.3 CV và chống rò rỉ khi dò tham số

Trong CV trên train, lịch sử của mọi dòng trong một fold chỉ được tính từ nhãn của phần huấn luyện của fold đó. Nhãn của fold kiểm định không đi vào đặc trưng của bất kỳ dòng nào.

Nhóm không dùng GroupKFold theo nhà phát hành như hướng 4. Lý do: với GroupKFold, mọi game cùng nhà phát hành nằm chung một fold, nên lịch sử của fold kiểm định gần như rỗng (0,2–1,7%). Với KFold phân tầng, tỷ lệ này khoảng 35%. Đây là sai khác có chủ đích.

Kết quả CV trên train, cùng siêu tham số của hướng 4: AUC trung bình không có lịch sử 0,808 và có lịch sử 0,845, hiệu trung bình 0,037, KTC xấp xỉ [0,027; 0,047]. Hiệu dương ở cả 5 fold. Con số AUC CV cao hơn test vì KFold ngẫu nhiên trộn các năm, nên khoảng tin cậy CV không dùng để kết luận; kết luận dựa trên tập test.

### 9.4 Thực nghiệm chính trên tập test

Cùng mô hình, siêu tham số và tập test như hướng 4. Cơ sở là chính dự đoán đã lưu của hướng 4 và cơ sở chỉ năm. Quy tắc đặt trước: đề xuất được coi là cải thiện nếu cận dưới của khoảng tin cậy bootstrap ghép cặp (500 lần theo game, seed 42) của hiệu AUC so với hướng 4 lớn hơn 0.

| Mô hình | AUC | F1 | Độ chính xác |
|---|---|---|---|
| Đề xuất: GBM + lịch sử | 0,781 | 0,652 | 0,747 |
| Cơ sở: GBM hướng 4 | 0,722 | 0,583 | 0,704 |
| Cơ sở: chỉ năm | 0,498 | 0,000 | 0,613 |
| Ablation: logistic năm + lịch sử | 0,690 | 0,514 | 0,721 |
| Ablation: logistic chỉ lịch sử | 0,691 | 0,514 | 0,720 |
| Placebo: GBM + lịch sử ngẫu nhiên | 0,720 | 0,574 | 0,699 |

| Hiệu AUC ghép cặp | Hiệu | KTC 95% |
|---|---|---|
| Đề xuất − GBM hướng 4 (đặt trước) | 0,058 | [0,051; 0,066] |
| Đề xuất − chỉ năm | 0,283 | [0,263; 0,300] |
| Placebo − GBM hướng 4 | −0,003 | [−0,006; 0,001] |

**Kết luận theo quy tắc đặt trước: đạt**, vì cận dưới của khoảng tin cậy là 0,051 > 0.

**Placebo.** Nhóm gán ngẫu nhiên nhà phát hành cho các game, tính lại đặc trưng và huấn luyện lại đúng như đề xuất. Placebo không cải thiện (−0,003). Vì vậy mức tăng đến từ thông tin nhà phát hành thật, không phải từ việc huấn luyện lại.

**Theo nhóm có và không có lịch sử:**

| Nhóm | n | AUC đề xuất | AUC hướng 4 | Hiệu | KTC 95% |
|---|---|---|---|---|---|
| Có lịch sử | 2.108 | 0,857 | 0,728 | 0,129 | [0,107; 0,149] |
| Không có lịch sử | 4.105 | 0,696 | 0,687 | 0,009 | [0,003; 0,014] |

Mức tăng lớn nằm gần như hoàn toàn ở nhóm có lịch sử. Nhóm không có lịch sử có mức tăng nhỏ 0,009. Placebo ở cùng nhóm cho −0,002.

### 9.5 Độ nhạy, Brier và độ quan trọng

**Độ nhạy.** Hiệu dương ở mọi biến thể: $k \in \{1, 5, 20\}$, cửa sổ lùi $L \in \{0, 1, 2\}$, tên nhà phát hành nguyên bản, và chỉ giữ `hist_rate`. Hiệu dao động từ 0,047 (L = 2) đến 0,073 (L = 0). Cửa sổ lùi ảnh hưởng nhiều nhất; k và chuẩn hóa tên ảnh hưởng ít. Lưu ý $L = 0$ dùng cả nhãn cùng năm nên không được chọn làm mặc định.

**Giải thích mức tăng nhỏ ở nhóm không có lịch sử.** Tỷ lệ success của nhóm không có lịch sử thấp: 0,316 trên test so với 0,526 của nhóm có lịch sử. Trong nhóm đó, game không có nhà phát hành có tỷ lệ success 0,134, còn game có tên nhà phát hành nhưng chưa có game cũ là 0,333. Hai biến thể kiểm tra cho thấy:

- Chỉ giữ cờ `hist_missing` (không có tỷ lệ lịch sử): hiệu ở nhóm không có lịch sử là 0,010, KTC [0,006; 0,014]. Cờ một mình tái tạo gần đủ mức tăng này.
- Chỉ giữ `hist_rate`: hiệu ở nhóm không có lịch sử là 0,012. Lý do: `hist_rate` của game không có lịch sử luôn bằng prior, nên cây quyết định vẫn tách được chúng như một cờ.

Kết luận: mức tăng nhỏ ở nhóm không có lịch sử đến từ cờ "nhà phát hành mới", không phải từ lịch sử thành công. Biến thể chỉ có cờ cho hiệu tổng khoảng 0,011, so với 0,058 của mô hình đầy đủ.

**Brier.** Brier của đề xuất là 0,180, của GBM hướng 4 là 0,204. Xác suất được dự đoán tốt hơn, không chỉ thứ hạng.

**Độ quan trọng.** Lịch sử nhà phát hành là đặc trưng quan trọng nhất (mức giảm AUC 0,116), trên giá (0,095), thể loại (0,010) và năm phát hành (0). Mức giảm do giá giảm từ 0,179 ở hướng 4 xuống 0,095. Điều này gợi ý tín hiệu giá và tín hiệu nhà phát hành trùng nhau một phần, nhưng đây là giả thuyết chưa kiểm chứng.

### 9.6 Hạn chế

- **Độ phủ thấp:** chỉ 34% game test có lịch sử nhà phát hành. Hiệu trung bình trên toàn tập test phụ thuộc vào tỷ lệ này.
- **Thời điểm nhãn:** nhãn của game cũ được tính từ số review đến 2026, không phải đến năm phát hành của game đó. Lịch sử dựa một phần vào thông tin về sau. Lùi xa hơn (L = 2) làm giảm hiệu xuống 0,047 nhưng vẫn dương.
- **Mức tăng ở nhóm mới không phải lịch sử thành công**, như mục 9.5 đã trình bày.
- **CV không mô phỏng đúng dự đoán theo thời gian:** kết luận dựa trên tập test, không dựa trên CV.
- **Một mô hình và một lần đánh giá trên test.**

---

## 10. Thảo luận tổng hợp

### 10.1 Trả lời các câu hỏi nghiên cứu

**Câu hỏi 1 (thể loại và tag).** Thể loại và tag tạo thành các cụm có cấu trúc rõ, ổn định qua ngưỡng. Tỷ lệ thành công khác nhau có ý nghĩa giữa các cụm, nhưng chênh lệch nhỏ (0,153–0,201 so với nền 0,176).

**Câu hỏi 2 (nội dung review).** Review thành công nhấn mạnh lời khen và nội dung; review thất bại nhấn mạnh kỹ thuật và trạng thái phát triển. VADER không đủ để dự đoán khuyến nghị; mô hình học từ dữ liệu đạt AUC 0,947.

**Câu hỏi 3 (hành vi người viết).** Sau khi so khớp theo năm và độ phổ biến, review thành công ngắn hơn và nhận ít vote hơn. Thời gian chơi không có khác biệt đáng tin cậy.

**Câu hỏi 4 (dự đoán từ thông tin lúc ra mắt).** Có thể dự đoán ở mức vừa phải: AUC khoảng 0,72 trên tập test theo thời gian, hơn hẳn cơ sở chỉ năm. Giá là đặc trưng quan trọng nhất.

**Câu hỏi 5 (lịch sử nhà phát hành).** Lịch sử nhà phát hành nâng AUC lên 0,781, với placebo không tăng. Mức tăng tập trung ở 34% game có lịch sử.

### 10.2 Các hướng bổ trợ lẫn nhau

Hướng 1 và hướng 4 cùng cho thấy cấu trúc thể loại có tín hiệu nhỏ, và giá có tín hiệu lớn hơn. Hướng 3 và hướng 4 cho thấy các biến review có liên hệ với nhãn nhưng không dùng được để dự đoán, vì chúng là hệ quả của cùng quá trình tạo nhãn. Hướng 5 cho thấy nhà phát hành là nguồn tín hiệu chưa được khai thác ở hướng 4.

### 10.3 Hạn chế của cả dự án

- **Tương quan, không phải nhân quả.** Mọi kết luận đều là quan hệ thống kê, và không nên diễn giải như tác động nhân quả của thể loại, giá hay hành vi người viết.
- **Định nghĩa nhãn.** Nhãn dựa trên độ phổ biến tương đối và ngưỡng chọn trước. Dù đã kiểm tra độ nhạy, kết quả học máy vẫn thay đổi theo định nghĩa.
- **Dữ liệu tại một thời điểm.** Dữ liệu chụp ngày 21/11/2026; giá, số tag và số review thay đổi theo thời gian.
- **Thiên lệch sống sót và dữ liệu thiếu.** Game đã ngừng bán không có trong dữ liệu; 41% game không có tag.
- **Đánh giá độc lập của người chưa thực hiện.** Tên chủ đề NMF và nguyên nhân lỗi VADER chưa được người đọc độc lập xác nhận. Báo cáo dùng nhãn và giải thích tự động, và coi đây là hạn chế của hướng 2.
- **Dashboard chưa kiểm tra bố cục trên trình duyệt.** Chỉ được kiểm tra bằng kiểm thử tự động.

---

## 11. Kết luận và hướng phát triển

Dự án xây dựng một quy trình khai phá dữ liệu Steam từ thu thập đến đánh giá, với năm hướng phân tích và một bộ kiểm tra số liệu tự động. Các kết luận chính:

- Cấu trúc thể loại và tag có ý nghĩa, nhưng ảnh hưởng đến thành công là nhỏ.
- Review thành công và thất bại khác nhau về nội dung, và học máy khai thác được nhiều tín hiệu hơn từ điển cảm xúc.
- Hành vi người viết (độ dài và số vote) có liên hệ với nhãn sau khi kiểm soát độ phổ biến.
- Thông tin lúc ra mắt dự đoán được nhãn ở mức vừa phải, và giá là nguồn tín hiệu chính.
- Lịch sử nhà phát hành là đóng góp đề xuất, cải thiện dự đoán có ý nghĩa trên tập test theo thời gian.

**Hướng phát triển:**
- Đánh giá độc lập của người đọc cho tên chủ đề và các ca lỗi VADER.
- Thu thập giá lúc ra mắt, thay cho giá tại thời điểm chụp.
- Kiểm soát tuổi review trong phân tích số vote.
- Kiểm tra lịch sử nhà phát hành trên nhiều mô hình và trên dữ liệu chụp vào các thời điểm khác.
- Mở rộng dashboard và kiểm tra giao diện trên trình duyệt.

---

## Tài liệu tham khảo

1. Blondel, V. D., Guillaume, J.-L., Lambiotte, R., & Lefebvre, E. (2008). Fast unfolding of communities in large networks. *Journal of Statistical Mechanics*.
2. Breiman, L. (2001). Random forests. *Machine Learning*, 45(1), 5–32.
3. Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Monthly Weather Review*.
4. Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*.
5. Friedman, J. H. (2001). Greedy function approximation: a gradient boosting machine. *Annals of Statistics*.
6. Holm, S. (1979). A simple sequential rejection multiple test procedure. *Scandinavian Journal of Statistics*.
7. Hutto, C. J., & Gilbert, E. (2014). VADER: A parsimonious rule-based model for sentiment analysis of social media text. *ICWSM*.
8. Lee, D. D., & Seung, H. S. (1999). Learning the parts of objects by non-negative matrix factorization. *Nature*, 401, 788–791.
9. MacKinnon, J. G., & White, H. (1985). Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties. *Journal of Econometrics*.
10. Mann, H. B., & Whitney, D. R. (1947). On a test of whether one of two random variables is stochastically larger than the other. *Annals of Mathematical Statistics*.
11. Monroe, B. L., Colaresi, M. P., & Quinn, K. M. (2008). Fightin' words: lexical feature selection and evaluation for identifying the content of political conflict. *Political Analysis*.
12. Newman, M. E. J., & Girvan, M. (2004). Finding and evaluating community structure in networks. *Physical Review E*.
13. Pedregosa, F., et al. (2011). Scikit-learn: machine learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830.
14. Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*.
15. Valve Corporation. Steam Web API documentation. https://partner.steamgames.com/doc/webapi
16. SteamSpy. API documentation. https://steamspy.com/api.php
