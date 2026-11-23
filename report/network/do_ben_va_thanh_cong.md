# Hướng 1: độ bền của cụm và tỷ lệ thành công theo cụm

Báo cáo này bổ sung cho [nhan_xet.md](nhan_xet.md) và [ket_qua.md](ket_qua.md). Số liệu sinh bởi `scripts/network/analyze_network.py`.

## 1. Ba biến thể được so sánh

| Biến thể | Ý nghĩa |
|---|---|
| không cắt | giữ mọi mục và mọi cạnh có ít nhất một game chung |
| ngưỡng 20 game | bỏ thể loại và tag có dưới 20 game, bỏ cạnh có jaccard dưới 0,05 |
| ngưỡng 50 game | bỏ thể loại và tag có dưới 50 game, cùng ngưỡng cạnh |

Biến thể chính cho biểu đồ và nhận xét là ngưỡng 20 game.

## 2. Độ bền khi đổi ngưỡng

Chỉ số đo: NMI trên các mục xuất hiện ở cả hai đồ thị. Gần 1 nghĩa là hai phân hoạch giống nhau.

**Tag:**

| So sánh | Số tag chung | NMI |
|---|---|---|
| không cắt và ngưỡng 20 | 371 | 0,558 |
| không cắt và ngưỡng 50 | 359 | 0,581 |
| ngưỡng 20 và ngưỡng 50 | 359 | **0,958** |

**Thể loại:**

| So sánh | Số thể loại chung | NMI |
|---|---|---|
| không cắt và ngưỡng 20 | 20 | 0,785 |
| không cắt và ngưỡng 50 | 16 | 0,633 |
| ngưỡng 20 và ngưỡng 50 | 16 | 1,000 |

Nhận xét:
- **Tag ở ngưỡng 20 và 50 gần như giống nhau (NMI 0,958).** Đây là bằng chứng mạnh nhất rằng cấu trúc cụm không phụ thuộc vào ngưỡng cắt trong khoảng này. Với ngưỡng 50 vẫn có 24 cụm, và 7 cụm lớn nhất ở ngưỡng 20 khớp với ngưỡng 50 ở mức jaccard từ 0,86 đến 1,00. Bảng khớp chi tiết nằm trong [ket_qua.md](ket_qua.md).
- **Không cắt khác rõ với có cắt (NMI khoảng 0,56).** Khi không cắt, phần lớn tag chung chung (Singleplayer, 2D, 3D…) nối với hầu hết các tag khác, làm các cụm chuyên biệt bị hòa vào nhau. Cụm lớn nhất ở ngưỡng 20 chỉ khớp 0,64 với một cụm ở biến thể không cắt. Vì vậy các cụm chuyên biệt như chiến thuật, nhập vai, phương tiện, nhạc chỉ xuất hiện sau khi cắt.
- **Thể loại: cụm nội dung và cụm giải trí chính bền; cụm phần mềm không bền.** Cụm Violent, Gore, Nudity, Sexual Content và cụm Free To Play, Massively Multiplayer giữ nguyên ở cả ngưỡng 20 và 50. Riêng cụm Utilities, Education, Game Development, Design & Illustration biến mất ở ngưỡng 50, vì các thể loại này chỉ có khoảng 20 đến 40 game. Nhận xét "cụm công cụ" trong báo cáo trước chỉ đúng ở ngưỡng 20.

## 3. Tỷ lệ thành công theo cụm

### 3.1. Cách tính

- Nhãn lấy từ định nghĩa hướng 4 trong [GIOI_THIEU.md](../../notebooks/GIOI_THIEU.md). Chỉ game có ít nhất 30 review được gán nhãn. Trên toàn bộ game đủ điều kiện có 29.148 game có nhãn: 4.889 success, 8.056 failure, 16.203 middle.
- Tỷ lệ success = số success / số game có nhãn trong cụm. Khoảng tin cậy là Wilson 95%.
- Tỷ lệ success trung bình toàn bộ game có nhãn là **0,176** (tag) và **0,171** (thể loại).

Có hai cách gán game vào cụm, cho kết quả khác nhau. Đây là điểm cần bạn xác nhận (xem mục 5).

- **Cách A: mỗi game vào một cụm.** Game thuộc cụm chứa nhiều tag nhất của nó. Đây là cách có thể kiểm định chi bình phương.
- **Cách B: game thuộc mọi cụm có tag của nó.** Một game có thể đếm ở nhiều cụm.

### 3.2. Kết quả ở ngưỡng 20 game (tag)

| Cụm | Mục đại diện | Cách A: tỷ lệ success [KTC 95%] (n có nhãn) | Cách B: tỷ lệ success (n có nhãn) |
|---|---|---|---|
| 1 | Singleplayer, Indie, Casual, Action | 0,168 [0,161; 0,175] (12.193) | 0,178 (22.389) |
| 2 | Strategy, Tactical, Turn-Based Strategy | 0,172 [0,156; 0,189] (1.944) | 0,187 (8.969) |
| 3 | RPG, Fantasy, Shooter, Sci-fi | 0,201 [0,184; 0,220] (1.976) | 0,201 (15.242) |
| 4 | Multiplayer, Co-op, PvP | 0,193 [0,167; 0,222] (803) | 0,216 (8.211) |
| 5 | Simulation, Early Access, Open World | 0,192 [0,174; 0,211] (1.725) | 0,196 (11.697) |
| 6 | 3D, Atmospheric, Exploration, Horror | 0,199 [0,184; 0,215] (2.531) | 0,202 (15.692) |
| 7 | Story Rich, Anime, Visual Novel | 0,153 [0,137; 0,172] (1.577) | 0,206 (11.251) |

Biểu đồ cách A: [figures/thanh_cong_theo_cum_tag.png](figures/thanh_cong_theo_cum_tag.png)

Nhận xét:
- **Khoảng chênh giữa các cụm nhỏ, từ 0,15 đến 0,20.** Tỷ lệ success của game nói chung là 0,176, nên mọi cụm chỉ lệch vài điểm phần trăm.
- **Chi bình phương cho p ≈ 7·10⁻⁶** khi so sánh các cụm có ít nhất 100 game có nhãn (cách A). Với mẫu lớn như vậy, p nhỏ là đương nhiên; ý nghĩa thực tế nằm ở độ lớn của chênh lệch, không phải ở p.
- **Cụm 7 (Story Rich, Anime, Visual Novel) thấp nhất ở cách A (0,153) nhưng cao nhất ở cách B (0,206).** Đây là khác biệt lớn nhất giữa hai cách. Có thể nguyên nhân là cách A gán game có cả tag cốt truyện lẫn tag chung chung vào cụm 1 (Singleplayer, Indie, Casual…), vì cụm 1 có nhiều tag hơn. Đây mới là giả thuyết, chưa kiểm chứng. Kết luận "cụm cốt truyện có tỷ lệ success thấp" chỉ đúng với cách A.
- **Cụm 3, 6 có tỷ lệ cao ổn định ở cả hai cách** (khoảng 0,20). Đây là kết quả ít phụ thuộc cách gán nhất.
- Các cụm nhỏ (dưới 10 game có nhãn, ví dụ cụm 8, 11, 13 ở biến thể không cắt) có khoảng tin cậy rất rộng. Không nên đọc tỷ lệ của chúng.

### 3.3. Độ bền của tỷ lệ theo ngưỡng

Ở ngưỡng 50 game, thứ tự và độ lớn của các cụm gần như giữ nguyên (cách A):

| Cụm (ngưỡng 50) | Tỷ lệ success | Cụm tương ứng ở ngưỡng 20 |
|---|---|---|
| 1 (Singleplayer…) | 0,167 | 1: 0,168 |
| 2 (Strategy…) | 0,170 | 2: 0,172 |
| 3 (RPG…) | 0,204 | 3: 0,201 |
| 4 (Multiplayer…) | 0,193 | 4: 0,193 |
| 5 (Simulation…) | 0,199 | 5: 0,192 |
| 6 (3D…) | 0,197 | 6: 0,199 |
| 7 (Story Rich…) | 0,156 | 7: 0,153 |

Cụm 7 luôn thấp nhất (0,153 đến 0,156) ở cả hai ngưỡng. Đây là dấu hiệu tốt về độ bền, dù chênh lệch vẫn nhỏ.

## 4. Mạng tag top 50

Biểu đồ: [figures/mang_tag_top50.png](figures/mang_tag_top50.png)

Biểu đồ vẽ 50 tag có strength cao nhất ở ngưỡng 20 game. Màu theo cụm của biến thể chính, độ dày cạnh theo jaccard, tên tag ghi trực tiếp lên nút.

Nhận xét:
- Các tag trung tâm nằm gần giữa là Singleplayer, Casual, Action, Indie, Adventure và Atmospheric. Đây là các tag nối nhiều cụm nhất.
- Cụm xanh dương (cụm 1 và các cụm giải trí) chiếm phần giữa. Cụm xanh lá đậm ở phía dưới (chủ đề kinh dị, khám phá, nội dung tối) và cụm tím ở bên phải (cốt truyện, anime, visual novel) tách rõ hơn.
- Các cụm chuyên biệt nằm ở rìa: Turn-Based Strategy, Rogue-like, PvP, Shooter, Platformer. Phần này chỉ nhận xét bằng mắt từ hình, chưa đo độ trung tâm của từng tag ở rìa.
- Do một số tag nối với nhau qua nhiều đường, vị trí nhãn có thể hơi chồng nhau ở vùng trung tâm. Đây là giới hạn của bố cục, không phải lỗi dữ liệu.

## 5. Quyết định đã xác nhận (ngày 23/11/2026)

- Cách gán cụm chính: **cách A**, mỗi game vào một cụm. Cách B được giữ để so sánh.
- Biến thể chính cho biểu đồ và nhận xét: **ngưỡng 20 game**.
- Thứ hạng độ phổ biến để xác định success/failure: xếp theo năm phát hành, **chỉ trên game có nhãn**. Phương án xếp trên toàn bộ game đủ điều kiện đã được thử nhưng bị loại: khi đó game có nhãn gần như luôn nằm trên top 25%, nên success tăng lên 11.147 và failure chỉ còn 1.559. Chỉ 271 game có nhãn thuộc bottom 25%.
- Game vừa thỏa điều kiện success vừa thỏa điều kiện failure: tính là **failure**. Đây là quy tắc do người viết code đặt; `GIOI_THIEU.md` không quy định thứ tự ưu tiên. Ảnh hưởng nhỏ: chỉ có game bottom 25% về review mà tỷ lệ positive lại cao.

## 6. Hạn chế

- Nhãn success phụ thuộc tổng review. Game nổi tiếng từ lâu có nhiều review hơn, nên nhãn có thể phản ánh tuổi và độ nổi tiếng nhiều hơn chất lượng.
- Chỉ 58,6% game có tag. Game không có tag không được đưa vào phân tích cụm, nên tỷ lệ theo cụm chỉ đại diện cho nhóm game có tag.
- Tương quan, không phải nhân quả: một cụm có tỷ lệ success cao không có nghĩa là gắn tag đó sẽ làm game thành công.
- Thiên lệch sống sót: chỉ có game còn trên Steam tại thời điểm thu thập.

## 6. Kiểm định hoán vị và độ nhạy (tóm tắt)

Để kiểm tra độ chênh tỷ lệ success giữa các cụm có vượt mức ngẫu nhiên không, nhãn được xáo trộn trong cùng năm phát hành (300 hoán vị). Với biến thể mặc định, độ chênh max − min là 0,048 và p hoán vị là 0,013, nên khác biệt giữa các cụm vượt mức ngẫu nhiên ở mức 5%.

Khi đổi định nghĩa nhãn (12 biến thể, xem [sensitivity/ket_qua.md](../sensitivity/ket_qua.md)):

- Khác biệt giữa các cụm có ý nghĩa ở **10/12** biến thể. Hai biến thể không đạt đều dùng ngưỡng Wilson 0,85 với quần thể có nhãn (p = 0,179).
- Khi xếp hạng trên mọi game đủ điều kiện, tỷ lệ success nền tăng từ khoảng 0,17 lên khoảng 0,38 và cụm thấp nhất đổi từ cụm 7 sang cụm 5. Kết luận cụ thể về cụm nào thấp nhất vì vậy phụ thuộc quần thể.
- Thứ tự ưu tiên khi xung đột không ảnh hưởng nhãn.

Kiểm định hoán vị cho thấy có khác biệt giữa các cụm, nhưng không chọn được giữa hai cách gán game vào cụm. Cách "dominant" được giữ làm chính vì mỗi game chỉ được đếm một lần; cách "any" chỉ để so sánh.
