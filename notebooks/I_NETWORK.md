# Hướng 1: Cấu trúc mạng thể loại và tag

**Câu hỏi nghiên cứu.** Thể loại và tag đi cùng nhau thế nào trên Steam? Thể loại nào là trung tâm? Các nhóm nào hình thành tự nhiên, và tỷ lệ game thành công có khác nhau giữa các nhóm đó không?

Mục tiêu chi tiết và chuẩn đầu ra nằm ở [GIOI_THIEU.md](GIOI_THIEU.md), mục 4, hướng 1. Hướng 2 (văn bản review) xem [II_TEXT.md](II_TEXT.md), hướng 3 (hành vi người chơi) xem [III_BEHAVIOUR.md](III_BEHAVIOUR.md).

---

## 1. Dữ liệu đầu vào

| Thông tin | Giá trị |
|---|---|
| Nguồn | SteamSpy `appdetails`, file raw `data/raw/steamspy/<app_id>.json.gz` |
| Trường dùng | `genre` (chuỗi, phân tách bằng dấu phẩy), `tags` (dict: tên tag → số vote) |
| Quần thể | 139.486 game đủ điều kiện (`app_store.eligible = 1` trong `data/state.sqlite`) |
| Nhãn thành công | `data/processed/network/game_labels.parquet` (xem mục 3.4) |

**Điều kiện đủ.** Một app là game đủ điều kiện nếu là game (type = 0), phát hành thành công, không ở trạng thái sắp ra mắt, và ngày phát hành không sau ngày snapshot 21/11/2026.

**Ghi chú về dữ liệu.** Có 139.489 file SteamSpy, nhưng 3 game (4563290, 5398150, 5013430) không đủ điều kiện ở snapshot nên bị loại.

---

## 2. Các file liên quan

**Mã nguồn**

| File | Vai trò |
|---|---|
| `src/webmining/network/build.py` | Đọc raw SteamSpy, tách thể loại và tag, ghi ba bảng parquet |
| `src/webmining/network/graphs.py` | Dựng đồ thị đồng xuất hiện, tính Jaccard và lift, áp dụng ngưỡng cắt |
| `src/webmining/network/metrics.py` | Chỉ số trung tâm: bậc, strength, betweenness, PageRank |
| `src/webmining/network/communities.py` | Louvain qua nhiều seed, chọn phân hoạch tốt nhất, đo độ ổn định NMI |
| `src/webmining/network/outcomes.py` | Nhãn thành công, Wilson, gán cụm, tỷ lệ success theo cụm, chi bình phương |
| `src/webmining/network/robustness.py` | So sánh phân hoạch giữa các biến thể (NMI, khớp cụm theo Jaccard) |
| `src/webmining/sensitivity/permutation.py` | Kiểm định hoán vị cho độ chênh tỷ lệ giữa các cụm |
| `scripts/network/extract_network_data.py` | Chạy bước trích xuất |
| `scripts/network/analyze_network.py` | Chạy toàn bộ phân tích và ghi báo cáo, biểu đồ |
| `tests/network/test_network.py`, `test_outcomes.py` | Kiểm thử đồ thị, cụm, nhãn, gán cụm, độ bền |

**Cấu hình**: mục `network` và `analysis.success` trong `configs/default.yaml`.

**Dữ liệu trung gian** (`data/processed/network/`)

| File | Nội dung |
|---|---|
| `games.parquet` | 139.486 dòng: app_id, tên, nhà phát triển, nhà phát hành, giá, số review, số thể loại, số tag |
| `game_genre.parquet` | 331.674 cặp (game, thể loại) |
| `game_tag.parquet` | 1.176.167 cặp (game, tag, số vote) |
| `game_labels.parquet` | Nhãn success / failure / middle / unlabelled của từng game |
| `metrics_<loại>_<biến thể>.csv` | Chỉ số từng mục, xếp theo strength |
| `communities_<loại>_<biến thể>.csv` | Bảng cụm: số thứ tự, kích thước, mục đại diện |
| `outcomes_<loại>_<biến thể>.csv` | Tỷ lệ success theo cụm, cách gán mỗi game vào một cụm |
| `outcomes_any_<loại>_<biến thể>.csv` | Như trên, cách gán game vào mọi cụm có tag của nó |

**Báo cáo** (`report/network/`): `ket_qua.md` (tự sinh), `nhan_xet.md` và `do_ben_va_thanh_cong.md` (viết tay), và các hình trong `figures/`.

---

## 3. Quy trình thực hiện

### 3.1 Trích xuất (`extract_network_data.py`)

1. Lấy danh sách game đủ điều kiện từ `app_store`.
2. Với mỗi game, đọc file SteamSpy:
   - Tách chuỗi `genre` theo dấu phẩy, bỏ khoảng trắng và phần trùng, giữ thứ tự.
   - Với mỗi tag, bỏ khoảng trắng thừa ở hai đầu. Không đổi chữ hoa, chữ thường.
3. Ghi ba bảng parquet. **Không cắt** tag hay thể loại ở bước này.

**Kết quả:** 139.486 game, 331.674 cặp thể loại, 1.176.167 cặp tag. Có 473 tag khác nhau. khoảng 59% game có ít nhất một tag; 57.665 game không có tag. 22.133 game không có thể loại.

### 3.2 Dựng đồ thị đồng xuất hiện (`graphs.py`)

Mỗi mục (thể loại hoặc tag) là một nút. Hai mục nối với nhau nếu có ít nhất một game chung.

Ký hiệu:
- $N$: số game của quần thể ($N = 139.486$).
- $n_a$: số game có mục $a$ (gọi là **support** của $a$).
- $c_{ab}$: số game có cả $a$ và $b$ (**co-occurrence**).

Ba số đo trên mỗi cạnh:

$$J_{ab} = \frac{c_{ab}}{n_a + n_b - c_{ab}} \qquad \text{(Jaccard)}$$

$$L_{ab} = \frac{c_{ab} \cdot N}{n_a \cdot n_b} \qquad \text{(lift)}$$

Jaccard nằm trong $[0, 1]$ và được dùng làm trọng số chính. Lift trên 1 nghĩa là hai mục đi cùng nhau nhiều hơn ngẫu nhiên.

**Cắt nhiễu.** Hai ngưỡng:
- Mục chỉ được giữ nếu $n_a \ge k$ (với $k$ là ngưỡng số game, thử $k = 20$ và $50$).
- Cạnh chỉ được giữ nếu $J_{ab} \ge 0{,}05$.
- Nút không còn cạnh nào sau khi cắt bị loại.

Lý do cần cắt: mục có support 1 đến 4 có $J$ bằng 1 với các mục cùng game duy nhất, nên đứng đầu bảng strength nhưng không có ý nghĩa.

### 3.3 Chỉ số trung tâm (`metrics.py`)

| Chỉ số | Công thức |
|---|---|
| Bậc (degree) | $d_a = \lvert\{b : (a,b) \text{ là cạnh}\}\rvert$ |
| Strength | $s_a = \sum_{b} J_{ab}$ |
| Betweenness | $g_a = \sum_{s \ne a \ne t} \frac{\sigma_{st}(a)}{\sigma_{st}}$, chuẩn hóa, với khoảng cách cạnh $d_{ab} = 1 / J_{ab}$ |
| PageRank | $PR(a) = \frac{1-\alpha}{n} + \alpha \sum_{b \to a} PR(b)\,\frac{J_{ba}}{\sum_c J_{bc}}$, $\alpha = 0{,}85$ |

$\sigma_{st}$ là số đường ngắn nhất từ $s$ đến $t$, $\sigma_{st}(a)$ là số đường đó đi qua $a$. Với betweenness, cạnh có $J$ cao được coi là gần nhau.

### 3.4 Nhãn thành công (`outcomes.py`)

Chỉ game có ít nhất 30 review được gán nhãn.

- **Thứ hạng độ phổ biến** $r_g$: phần trăm của tổng review $T_g$ trong các game có nhãn cùng năm phát hành.
- **Cận dưới Wilson 95%** của tỷ lệ positive $\hat p = P_g / T_g$, với $z = 1{,}96$:

$$W_g = \frac{\hat p + \frac{z^2}{2T_g} - z\sqrt{\frac{\hat p(1-\hat p)}{T_g} + \frac{z^2}{4T_g^2}}}{1 + \frac{z^2}{T_g}}$$

Quy tắc gán nhãn:

| Nhãn | Điều kiện |
|---|---|
| success | $r_g \ge 0{,}75$ và $W_g \ge 0{,}80$ |
| failure | $r_g \le 0{,}25$ hoặc $\hat p < 0{,}50$ |
| middle | có nhãn nhưng không thuộc hai nhóm trên |
| unlabelled | dưới 30 review |

**Ghi chú về xung đột.** Điều kiện success và failure không thể cùng đúng: $r_g \le 0{,}25$ loại trừ $r_g \ge 0{,}75$, và $W_g \le \hat p < 0{,}50$ loại trừ $W_g \ge 0{,}80$. Vì vậy quy tắc ưu tiên khi xung đột không bao giờ thay đổi nhãn nào. Điều này được kiểm chứng trên dữ liệu thật trong kiểm tra độ nhạy.

**Kết quả nhãn** (quần thể mặc định): 29.148 game có nhãn, gồm 4.889 success, 8.056 failure và 16.203 middle.

### 3.5 Phát hiện cộng đồng (`communities.py`)

Dùng thuật toán Louvain với trọng số Jaccard, độ phân giải $\gamma = 1{,}0$, chạy 10 seed.

Modularity của một phân hoạch:

$$Q = \frac{1}{2m}\sum_{ij}\left[w_{ij} - \gamma\frac{k_i k_j}{2m}\right]\delta(c_i, c_j)$$

với $w_{ij}$ là trọng số cạnh (Jaccard), $k_i$ là strength của nút $i$, $m$ là tổng trọng số cạnh. Phân hoạch có $Q$ cao nhất trong 10 seed được chọn làm kết quả.

**Độ ổn định.** Với mỗi cặp seed, đo NMI (Normalized Mutual Information) trên các nút chung:

$$\text{NMI}(X, Y) = \frac{2\,I(X;Y)}{H(X) + H(Y)}$$

Độ ổn định là trung bình NMI của mọi cặp. NMI gần 1 nghĩa là các seed cho cùng một nhóm.

### 3.6 Gán game vào cụm và tỷ lệ success (`outcomes.py`)

Hai cách gán:
- **Dominant (cách chính):** mỗi game vào cụm chứa nhiều tag nhất của nó. Hòa thì chọn cụm có số thứ tự nhỏ hơn. Game không có tag nào trong đồ thị không được gán.
- **Any (cách so sánh):** game thuộc mọi cụm có ít nhất một tag của nó. Một game có thể đếm ở nhiều cụm.

Tỷ lệ success của cụm $k$ và của toàn bộ:

$$p_k = \frac{S_k}{G_k}, \qquad p_0 = \frac{\sum_k S_k}{\sum_k G_k}$$

với $S_k$ là số game success, $G_k$ là số game có nhãn (success, failure, middle) trong cụm $k$. Khoảng tin cậy của $p_k$ là Wilson 95%.

**Kiểm định chi bình phương.** Dùng bảng $2 \times K$ (success, không success) trên các cụm có ít nhất 100 game có nhãn. Kiểm định giả thuyết: tỷ lệ success giống nhau giữa các cụm.

### 3.7 Kiểm định hoán vị (`permutation.py`)

Chênh lệch quan sát:

$$T_{obs} = \max_k p_k - \min_k p_k \qquad (G_k \ge 100)$$

Phân phối nền: xáo nhãn success trong cùng năm phát hành (giữ số game mỗi năm), tính lại $T$ trên nhãn đã xáo. Lặp $B = 300$ lần.

$$p = \frac{\#\{T_{perm} \ge T_{obs}\} + 1}{B + 1}$$

Kiểm định này trả lời: chênh lệch giữa các cụm có vượt mức ngẫu nhiên không, khi giữ nguyên cấu trúc năm phát hành.

### 3.8 So sánh phân hoạch giữa các biến thể (`robustness.py`)

- NMI trên các nút chung của hai đồ thị.
- Khớp cụm: với mỗi cụm $A_i$, tìm cụm $B_j$ có Jaccard tập lớn nhất:

$$J(A_i, B_j) = \frac{|A_i \cap B_j|}{|A_i \cup B_j|}$$

Jaccard gần 1 nghĩa là cụm còn nguyên khi đổi ngưỡng.

---

## 4. Kết quả

### 4.1 Đồ thị và cụm

| Đồ thị | Nút | Cạnh | Cụm | Modularity $Q$ | NMI giữa seed |
|---|---|---|---|---|---|
| Thể loại, không cắt | 34 | 371 | 4 | 0,414 | 1,00 |
| Thể loại, ngưỡng 20 | 20 | 44 | 5 | 0,462 | 1,00 |
| Tag, không cắt | 473 | 79.710 | 7 | 0,209 | 0,64 |
| Tag, ngưỡng 20 | 371 | 3.370 | 24 | 0,457 | 0,90 |
| Tag, ngưỡng 50 | 359 | 3.350 | 24 | 0,453 | 0,86 |

**Độ bền theo ngưỡng.** NMI giữa tag ngưỡng 20 và 50 trên các nút chung là 0,958. Bảy cụm lớn nhất ở ngưỡng 20 vẫn khớp với ngưỡng 50 với Jaccard từ 0,86 đến 1,00.

**Các cụm thể loại (ngưỡng 20).** Nhóm lõi (Indie, Casual, Action, Adventure, Simulation, RPG, Strategy, Early Access); nhóm công cụ (Utilities, Education, Game Development), biến mất ở ngưỡng 50 vì support dưới 50; nhóm nội dung (Violent, Gore, Nudity, Sexual Content); nhóm free-to-play và MMO; nhóm thể thao và đua xe.

### 4.2 Trung tâm

Top thể loại theo strength (ngưỡng 20): Indie đứng đầu, sau đó là Adventure, Casual, Action, Simulation. Simulation có betweenness cao nhất trong toàn mạng thể loại ở ngưỡng 20 (0,082), trên Indie (0,064), nên đóng vai trò cầu nối giữa các cụm.

### 4.3 Tỷ lệ success theo cụm

Tỷ lệ nền $p_0 = 0{,}176$ (cách dominant, ngưỡng 20 game).

| Cụm tag | Đại diện | Game có nhãn | $p_k$ |
|---|---|---|---|
| 1 | Singleplayer, Indie, Casual, Action | 12.193 | 0,168 |
| 2 | Strategy, Tactical, Turn-Based | 1.944 | 0,172 |
| 3 | RPG, Fantasy, Shooter | 1.976 | 0,201 |
| 4 | Multiplayer, Co-op, PvP | 803 | 0,193 |
| 5 | Simulation, Early Access, Open World | 1.725 | 0,192 |
| 6 | 3D, Atmospheric, Exploration | 2.531 | 0,199 |
| 7 | Story Rich, Anime, Visual Novel | 1.577 | 0,153 |

- Chi bình phương: $p \approx 7 \cdot 10^{-6}$.
- Kiểm định hoán vị (quần thể mặc định): $T_{obs} = 0{,}048$, $p = 0{,}013$.
- Cách "any": cụm 7 tăng lên 0,206. Thứ hạng cụm phụ thuộc cách gán, nên cách dominant được giữ làm chính.

---

## 5. Kiểm tra độ nhạy

Định nghĩa nhãn được chọn bằng một số quy ước. Đã chạy lại kết luận với 12 biến thể: 2 quần thể xếp hạng (chỉ game có nhãn, hoặc mọi game đủ điều kiện) × 2 thứ tự ưu tiên × 3 ngưỡng Wilson (0,75; 0,80; 0,85). Chi tiết ở [report/sensitivity/ket_qua.md](../report/sensitivity/ket_qua.md).

- Khác biệt giữa các cụm có ý nghĩa ($p < 0{,}05$) ở **10/12** biến thể. Hai biến thể không đạt đều dùng ngưỡng Wilson 0,85 với quần thể có nhãn ($p = 0{,}179$).
- Quần thể "mọi game đủ điều kiện": tỷ lệ nền tăng từ 0,17 lên 0,38. Cụm thấp nhất đổi từ cụm 7 sang cụm 5. Kết luận cụ thể về cụm nào thấp nhất phụ thuộc quần thể.
- Thứ tự ưu tiên khi xung đột không đổi nhãn nào (xem mục 3.4).

---

## 6. Hạn chế

- **Tương quan, không phải nhân quả.** Cụm có tỷ lệ success cao không có nghĩa là gắn tag đó làm game thành công.
- **Tag thiếu.** 41% game không có tag, nên kết quả tag chỉ phản ánh nhóm game có tag.
- **Thể loại và tag do người phát hành và cộng đồng gắn**, có thể không nhất quán.
- **Cách gán cụm** ảnh hưởng thứ hạng cụm. Chưa có kiểm định nào chọn giữa dominant và any; chọn dominant là quyết định phương pháp, có lý do (mỗi game được đếm một lần).
- **Thiên lệch sống sót.** Chỉ có game còn trên Steam tại thời điểm thu thập.
- **Chưa dựng đồ thị hai phía game–thể loại** như một đối tượng riêng. Thông tin đó nằm trong `game_genre.parquet`, và support của thể loại chính là bậc của nó trong đồ thị hai phía.

---

## 7. Cách chạy lại

```bash
uv run python scripts/network/extract_network_data.py   # bước 1: trích xuất
uv run python scripts/network/analyze_network.py        # bước 2: phân tích và báo cáo
uv run pytest tests/network -q                          # kiểm thử
```

Các tham số nằm trong `configs/default.yaml`:

| Khóa | Giá trị | Ý nghĩa |
|---|---|---|
| `network.louvain_seeds` | 10 | số seed Louvain |
| `network.louvain_resolution` | 1,0 | độ phân giải $\gamma$ |
| `network.cut_thresholds` | [20, 50] | ngưỡng support $k$ |
| `network.edge_min_jaccard` | 0,05 | ngưỡng Jaccard cạnh |
| `network.main_threshold` | 20 | ngưỡng dùng cho biểu đồ và nhận xét chính |
| `analysis.success.*` | xem mục 3.4 | định nghĩa nhãn |
