# Hướng 1: nhận xét kết quả đồ thị thể loại và tag

Đây là phần nhận xét dựa trên các kết quả đã tạo tự động. Số liệu đầy đủ nằm trong [ket_qua.md](ket_qua.md). Các bảng dữ liệu nằm trong [data/processed/network/](../../data/processed/network/).

**Cấu hình:** quần thể 139.486 game đủ điều kiện. Biến thể "toàn bộ" không cắt. Biến thể "đã cắt" bỏ mục có ít hơn 20 game và cạnh có jaccard dưới 0,05. Louvain chạy 10 seed.

## 1. Tóm tắt

- Thể loại có cấu trúc rõ. Bản đã cắt chia thành 5 cụm và độ ổn định của cộng đồng là tuyệt đối (NMI = 1,000 trên 10 seed).
- Thể loại trung tâm nhất là Indie, sau đó là Adventure, Casual, Action và Simulation. Simulation nổi bật về betweenness: nó là cầu nối giữa cụm giải trí chính và cụm thể thao, đua xe.
- Cụm nội dung (Violent, Gore, Nudity, Sexual Content) tách biệt khỏi cụm chính. Đây là cụm có support thấp nhưng kết nối chặt.
- Tag có cấu trúc phức tạp hơn nhiều: 371 tag, 3.370 cạnh, 24 cộng đồng. Nhưng chỉ 8 cộng đồng có từ 10 tag trở lên, chứa 314 trên 371 tag.
- Không cắt, cộng đồng tag không ổn định (NMI 0,635). Cắt xong độ ổn định đạt 0,899. Vì vậy mọi kết luận về tag nên dựa trên biến thể đã cắt.

## 2. Thể loại

### 2.1. Mức độ trung tâm

Top 10 thể loại đã cắt theo strength (xem [bảng đầy đủ](../../data/processed/network/metrics_genre_nguong_20.csv)):

| Thể loại | Số game | Degree | Strength | Betweenness | PageRank |
|---|---|---|---|---|---|
| Indie | 85.283 | 7 | 1,823 | 0,064 | 0,079 |
| Adventure | 46.208 | 7 | 1,407 | 0,000 | 0,062 |
| Casual | 52.583 | 7 | 1,376 | 0,000 | 0,061 |
| Action | 47.127 | 7 | 1,307 | 0,006 | 0,058 |
| Simulation | 26.318 | 9 | 1,176 | 0,082 | 0,061 |
| RPG | 21.675 | 7 | 0,986 | 0,000 | 0,046 |
| Strategy | 23.978 | 7 | 0,981 | 0,000 | 0,046 |
| Violent | 343 | 3 | 0,665 | 0,000 | 0,057 |
| Early Access | 11.025 | 7 | 0,632 | 0,000 | 0,032 |
| Gore | 215 | 3 | 0,631 | 0,000 | 0,054 |

Nhận xét:
- **Indie là trung tâm rõ nhất.** Indie có số game lớn nhất và strength cao nhất. Trong bản đã cắt, Indie có degree 7, tức là nối với 7 thể loại khác trên tổng 19 thể loại còn lại.
- **Simulation là cầu nối.** Simulation có degree cao nhất (9) và betweenness cao nhất (0,082). Trong hình mạng, Simulation là điểm duy nhất nối cụm giải trí chính với Racing và Sports. Điều này khớp với bản chất: mô phỏng lái xe và mô phỏng thể thao thường được xếp chung với mô phỏng.
- **Early Access nằm giữa cụm chính.** Early Access có degree 7 và nối với các thể loại lớn. Đây là trạng thái phát hành, không phải thể loại. Việc nó nằm trong cụm giải trí chính có thể là dấu hiệu nhiễu: trạng thái phát hành chồng lên nhãn thể loại. Nên cân nhắc khi viết báo cáo, ví dụ loại Early Access khỏi đồ thị thể loại trong một lần chạy thử.

### 2.2. Các cụm thể loại

| Cụm | Thành viên chính | Ý nghĩa |
|---|---|---|
| 1 (8 thể loại) | Indie, Casual, Action, Adventure, Simulation, RPG, Strategy, Early Access | Cụm giải trí chính, các thể loại đại chúng |
| 2 (4) | Utilities, Education, Game Development, Design & Illustration | Phần mềm và công cụ, không phải game giải trí |
| 3 (4) | Violent, Gore, Nudity, Sexual Content | Nhóm nội dung nhạy cảm |
| 4 (2) | Free To Play, Massively Multiplayer | Mô hình kinh doanh và quy mô, tách khỏi cụm chính |
| 5 (2) | Sports, Racing | Thể thao và đua xe |

Nhận xét:
- Cụm 2 cho thấy trên Steam có nhiều app không phải game nhưng vẫn mang nhãn thể loại. Phân tích thể loại nên lọc theo loại app, hoặc ghi rõ trong báo cáo.
- Cụm 3 khá chặt: Violent và Gore có jaccard cao với nhau. Cụm này có support thấp, nên strength và PageRank của chúng cao hơn so với số game thực tế. Đây là hiệu ứng của chuẩn hóa jaccard trên mẫu nhỏ, không phải là bằng chứng rằng chúng quan trọng hơn Action.
- Cụm 4 tách rời khỏi cụm chính. Trong bản đã cắt, Free To Play và Massively Multiplayer chỉ nối với nhau, không nối với thể loại nào khác vượt ngưỡng jaccard 0,05. Đây là một cấu trúc đáng chú ý về mô hình kinh doanh, nhưng cần kiểm tra lại trước khi kết luận.

### 2.3. Biểu đồ

- Ma trận jaccard toàn bộ thể loại: [figures/heatmap_the_loai.png](figures/heatmap_the_loai.png)
- Mạng thể loại đã cắt: [figures/mang_the_loai_nguong_20.png](figures/mang_the_loai_nguong_20.png)

Trong mạng đã cắt, cụm lớn là một khối dày với nhiều cạnh chéo. Bốn cụm còn lại là các hình tròn hoặc cặp nối đơn giản, tách biệt rõ.

## 3. Tag

### 3.1. Vì sao cần cắt

Bản toàn bộ có 473 tag và 79.710 cạnh. Top tag theo strength là Singleplayer, 2D, 3D, Atmospheric, Action. Các tag này có degree gần 470, tức là gần như nối với mọi tag khác. Đây là các tag chung chung, không mang nhiều thông tin về cấu trúc. Vì vậy cộng đồng toàn bộ không ổn định (NMI 0,635).

Sau khi cắt tag có ít hơn 20 game và cạnh yếu, số cạnh giảm còn 3.370, và cấu trúc cụm rõ hơn (NMI 0,899, modularity 0,457).

### 3.2. Top tag đã cắt

Top 10 tag theo strength (xem [bảng đầy đủ](../../data/processed/network/metrics_tag_nguong_20.csv)):

| Tag | Số game | Degree | Strength | Betweenness |
|---|---|---|---|---|
| Singleplayer | 50.461 | 80 | 9,573 | 0,056 |
| 2D | 26.969 | 78 | 8,701 | 0,046 |
| Action | 36.424 | 76 | 8,436 | 0,036 |
| Atmospheric | 16.305 | 83 | 8,219 | 0,018 |
| Adventure | 34.925 | 72 | 8,185 | 0,017 |
| Exploration | 13.280 | 83 | 7,821 | 0,022 |
| 3D | 18.118 | 75 | 7,705 | 0,015 |
| Story Rich | 13.269 | 72 | 7,570 | 0,081 |
| Colorful | 14.380 | 69 | 7,089 | 0,009 |
| Indie | 48.467 | 62 | 6,874 | 0,002 |

Nhận xét:
- Vẫn có các tag chung chung đứng đầu (Singleplayer, 2D). Chúng nối với nhiều tag khác vì nhiều game có chúng, nhưng ít phân biệt được nhóm.
- **Story Rich và Strategy có betweenness cao** trong bản đã cắt (Story Rich 0,081; Strategy 0,088). Điều này gợi ý hai tag này nằm trên nhiều đường nối giữa các cụm, nên có thể là cầu nối. Chưa kiểm chứng cụ thể từng cặp cụm, nên chỉ nên xem đây là gợi ý.

### 3.3. Các cụm tag (bản đã cắt)

Chỉ liệt kê 8 cụm lớn nhất (từ 12 tag trở lên). Đầy đủ trong [communities_tag_nguong_20.csv](../../data/processed/network/communities_tag_nguong_20.csv).

| Cụm | Số tag | Các tag đại diện | Chủ đề |
|---|---|---|---|
| 1 | 55 | Singleplayer, Indie, Casual, Action, Adventure | Game đơn người chơi, phổ thông |
| 2 | 49 | Strategy, Tactical, Turn-Based Strategy, Turn-Based Combat | Chiến thuật |
| 3 | 45 | RPG, Fantasy, Shooter, Sci-fi, Combat | Nhập vai và bắn súng |
| 4 | 41 | Multiplayer, Co-op, PvP, Free to Play, Sports | Nhiều người chơi |
| 5 | 39 | Simulation, Early Access, Open World, VR, Sandbox | Mô phỏng và thế giới mở |
| 6 | 38 | 3D, Atmospheric, Exploration, First-Person, Horror | Khám phá, góc nhìn thứ nhất, kinh dị |
| 7 | 35 | Story Rich, Anime, Female Protagonist, Choices Matter, Visual Novel | Cốt truyện, tiểu thuyết tương tác |
| 8 | 12 | Snow, Offroad, Motorbike, Bikes, Cycling | Phương tiện hai bánh và địa hình |

Các cụm 9 đến 24 nhỏ (2 đến 8 tag). Nhiều cụm trong số này rất cụ thể, ví dụ Basketball/Baseball, Golf/Mini Golf, Warhammer 40K, hoặc Kickstarter/Crowdfunded. Các cụm này phản ánh chủ đề hẹp, và có thể chỉ dựa trên vài chục game. Chúng nên được diễn giải cẩn thận.

### 3.4. Biểu đồ

Chưa có biểu đồ mạng tag, vì đồ thị 371 nút quá dày để đọc trên một hình. Nếu cần, có thể vẽ mạng tag cho top 50 tag theo strength.

## 4. So sánh thể loại và tag

- Thể loại cho một cấu trúc sạch: 5 cụm với NMI bằng 1. Phù hợp để mô tả thị trường ở mức cao.
- Tag cho cấu trúc chi tiết hơn: 24 cụm, trong đó 8 cụm lớn có chủ đề rõ. Phù hợp để mô tả nhóm game cụ thể (ví dụ game chiến thuật theo lượt, game mô phỏng).
- Cả hai cùng cho thấy một trục chính: khối giải trí phổ thông (Indie, Action, Adventure, Casual, Singleplayer), bao quanh bởi các khối chuyên biệt hơn (chiến thuật, nhập vai, mô phỏng, nhiều người chơi, nội dung nhạy cảm, công cụ).

## 5. Hạn chế

- **Tương quan, không phải nhân quả.** Hai thể loại hay đi cùng nhau không có nghĩa một thể loại làm thể loại kia thành công.
- **Tag thiếu.** Khoảng 41% game không có tag (57.665 game). Kết quả tag chỉ phản ánh nhóm game có tag, có thể lệch về game được cộng đồng gắn nhiều tag.
- **Nhiễu từ mục hiếm.** Ngưỡng 20 game giữ lại nhiều mục hiếm, đặc biệt ở tag. Các cụm nhỏ (2 đến 4 tag) có thể chỉ phản ánh vài game.
- **Chuẩn hóa jaccard trên mẫu nhỏ.** Thể loại có support thấp (ví dụ Violent, Gore) có strength cao hơn tỷ lệ thực tế. Không nên xếp hạng thể loại chỉ dựa trên strength.
- **Thiên lệch sống sót.** Chỉ có game còn trên Steam tại thời điểm thu thập.
- **Nhãn không chuẩn.** Thể loại và tag do Steam và cộng đồng gắn, có thể không nhất quán.

## 6. Việc tiếp theo

- Vẽ mạng tag top 50 để đọc trực quan cụm tag.
- Gắn tỷ lệ game thành công (nhãn từ hướng 4) vào từng cụm, để xem cụm nào có tỷ lệ thành công cao hơn. Đây là cầu nối với các hướng khác.
- Thử ngưỡng khác (ví dụ 50 game) để kiểm tra độ bền của các cụm đã nhận xét.

## 6. Kiểm định hoán vị và độ nhạy với định nghĩa nhãn

Để kiểm tra độ chênh tỷ lệ success giữa các cụm có vượt mức ngẫu nhiên không, nhãn được xáo trộn trong cùng năm phát hành (300 hoán vị). Với biến thể mặc định, độ chênh max − min là 0,048 và p hoán vị là 0,013, nên khác biệt giữa các cụm vượt mức ngẫu nhiên ở mức 5%.

Khi đổi định nghĩa nhãn (12 biến thể, xem [sensitivity/ket_qua.md](../sensitivity/ket_qua.md)):

- Khác biệt giữa các cụm có ý nghĩa ở **10/12** biến thể. Hai biến thể không đạt đều dùng ngưỡng Wilson 0,85 với quần thể có nhãn (p = 0,179).
- Khi xếp hạng trên mọi game đủ điều kiện, tỷ lệ success nền tăng từ khoảng 0,17 lên khoảng 0,38 và cụm thấp nhất đổi từ cụm 7 sang cụm 5. Kết luận cụ thể về cụm nào thấp nhất vì vậy phụ thuộc quần thể.
- Thứ tự ưu tiên khi xung đột không ảnh hưởng nhãn.

Kiểm định hoán vị cho thấy có khác biệt giữa các cụm, nhưng không chọn được giữa hai cách gán game vào cụm. Cách "dominant" được giữ làm chính vì mỗi game chỉ được đếm một lần; cách "any" chỉ để so sánh.
