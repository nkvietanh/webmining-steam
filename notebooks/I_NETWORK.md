# Hướng 1: mạng thể loại và tag, tiến độ và ghi chép

Hướng 1 trả lời: thể loại và tag đi cùng nhau thế nào trên Steam, thể loại nào là trung tâm, và các nhóm nào tự nhiên hình thành. Mục tiêu giải thích chi tiết nằm ở [GIOI_THIEU.md](GIOI_THIEU.md), mục 4, hướng 1. Hướng 2 (khai phá văn bản review) có tài liệu riêng: [II_TEXT.md](II_TEXT.md).

## 1. Dữ liệu đầu vào

- Nguồn: `data/raw/steamspy/`, lấy `genre` (chuỗi) và `tags` (dict tag → số vote).
- Quần thể: 139.486 game đủ điều kiện, lấy từ `app_store.eligible = 1` trong `data/state.sqlite`.
- Chênh lệch: có 139.489 file SteamSpy, nhưng 3 game (4563290, 5398150, 5013430) không đủ điều kiện ở snapshot 2026-11-21, nên bị loại.

## 2. Các bước đã làm

| Bước | Mô tả | Trạng thái |
|---|---|---|
| Trích xuất | Đọc raw, ghi ba bảng parquet, không cắt tag | xong |
| Dựng đồ thị | Đồng xuất hiện thể loại và tag, có jaccard, lift, số game chung | xong |
| Chỉ số | Degree, strength, betweenness, PageRank | xong |
| Cộng đồng | Louvain qua 10 seed, chọn modularity cao nhất, đo NMI | xong |
| Cắt nhiễu | Ngưỡng số game tối thiểu cho mục, ngưỡng jaccard cho cạnh | xong, đã chốt |
| Báo cáo | Bảng, cộng đồng, hai biểu đồ | xong |
| Kiểm thử | 9 test trên dữ liệu nhỏ có kết quả tính tay | xong, đạt |

Đồ thị hai phía game–thể loại chưa được dựng thành đồ thị riêng. Thông tin đó nằm trong `game_genre.parquet`, và support của mỗi thể loại chính là bậc của nó trong đồ thị hai phía.

## 3. File đã tạo hoặc sửa

**Mã nguồn:**
- `src/webmining/network/__init__.py`: gói mới.
- `src/webmining/network/build.py`: trích xuất từ raw SteamSpy ra parquet.
- `src/webmining/network/graphs.py`: dựng đồ thị đồng xuất hiện, có tham số cắt `CutParams`.
- `src/webmining/network/metrics.py`: chỉ số trung tâm cho từng node.
- `src/webmining/network/communities.py`: Louvain nhiều seed, modularity, NMI.
- `scripts/network/extract_network_data.py`: chạy bước trích xuất.
- `scripts/network/analyze_network.py`: chạy phân tích, ghi báo cáo và biểu đồ.
- `tests/network/test_network.py`, `tests/network/test_outcomes.py`: các test hướng 1.

**Cấu hình và tài liệu:**
- `configs/default.yaml`: thêm mục `network`.
- `README.md`: thêm thứ tự chạy và bảng cấu trúc đầu ra.
- `pyproject.toml`: thêm `networkx>=3.7`.
- `notebooks/I_NETWORK.md`: file này.

**Đầu ra dẫn xuất (có thể tạo lại từ raw):**
- `data/processed/network/games.parquet`, `game_genre.parquet`, `game_tag.parquet`.
- `data/processed/network/metrics_<loại>_<biến thể>.csv` và `communities_<loại>_<biến thể>.csv`, với loại là `genre` hoặc `tag`, biến thể là `khong_cat`, `nguong_20` hoặc `nguong_50`.

**Báo cáo:**
- `report/ket_qua.md`.
- `report/network/figures/heatmap_the_loai.png`: ma trận jaccard giữa các thể loại, một tông xanh, sắp theo số game.
- `report/network/figures/mang_the_loai_nguong_20.png`: mạng thể loại ở ngưỡng 20 game, màu theo cộng đồng, ghi tên trực tiếp. Mỗi thành phần liên thông được vẽ riêng rồi xếp thành lưới, để tránh nhãn chồng nhau.

## 4. Phương pháp

- **Cạnh:** hai mục nối với nhau nếu có ít nhất một game chung. Jaccard = số game chung / số game có một trong hai mục. Lift = số game chung × N / (n_a × n_b).
- **Trọng số:** jaccard dùng cho Louvain và PageRank. Betweenness dùng khoảng cách 1/jaccard.
- **Cộng đồng:** Louvain chạy 10 seed. Phân hoạch có modularity cao nhất là kết quả chính. NMI trung bình giữa các lần chạy đo độ ổn định.
- **Biến thể:** "toàn bộ" không cắt, để thấy nhiễu. "đã cắt" bỏ mục có ít hơn 20 game và cạnh có jaccard dưới 0,05, rồi bỏ nút cô lập.

## 5. Ngưỡng đã chốt

Xác nhận ngày 23/11/2026:

| Tham số | Giá trị | Ghi chú |
|---|---|---|
| `network.cut.genre_min_games` | 20 | bạn tự nhập, thay cho đề xuất 100 |
| `network.cut.tag_min_games` | 20 | bạn tự nhập, thay cho đề xuất 200 |
| `network.cut.edge_min_jaccard` | 0,05 | giữ nguyên |

Ngưỡng 20 giữ lại nhiều mục hiếm hơn đề xuất ban đầu. Vì vậy đồ thị đã cắt vẫn còn một phần nhiễu, đặc biệt ở tag. Đây là lựa chọn của bạn và đã được ghi lại ở đây.

## 6. Kết quả hiện tại

| Loại | Biến thể | Node | Cạnh | Cộng đồng | Modularity | NMI |
|---|---|---|---|---|---|---|
| thể loại | toàn bộ | 34 | 371 | 4 | 0,414 | 1,000 |
| thể loại | đã cắt | 20 | 44 | 5 | 0,462 | 1,000 |
| tag | toàn bộ | 473 | 79.710 | 7 | 0,209 | 0,635 |
| tag | đã cắt | 371 | 3.370 | 24 | 0,457 | 0,899 |

Nhận xét:
- **Thể loại đã cắt:** 5 cụm.
  - Cụm lớn: Indie, Casual, Action, Adventure, Simulation, RPG, Strategy, Early Access.
  - Cụm công cụ: Utilities, Education, Game Development, Design & Illustration.
  - Cụm nội dung: Violent, Gore, Nudity, Sexual Content.
  - Cụm nền tảng: Free To Play, Massively Multiplayer.
  - Cụm thể thao: Sports, Racing.
- **Thể loại toàn bộ:** bảng strength đứng đầu bởi các mục có 1 đến 4 game ("360 V", "Documentary"). Đây là nhiễu: jaccard bằng 1 với các mục cùng game duy nhất. Bản đã cắt loại bỏ phần này.
- **Tag đã cắt:** 24 cụm, nhiều cụm nhỏ 2 đến 4 tag (ví dụ "Basketball, Baseball", "Kickstarter, Crowdfunded"). Cụm lớn nhất là "Singleplayer, Indie, Casual, Action, Adventure" với 55 tag. Ổn định 0,899 là khá tốt, nhưng cụm nhỏ có thể chỉ phản ánh vài game.
- **Tag toàn bộ:** NMI 0,635, cộng đồng không ổn định. Sau khi cắt, NMI tăng lên 0,899 và modularity tăng từ 0,209 lên 0,457.

## 7. Hạn chế và việc còn lại

- Tag có khoảng 41% game không có tag (57.665 game). Kết quả tag chỉ phản ánh nhóm game có tag.
- Ngưỡng 20 giữ nhiều mục hiếm. Nếu thấy cụm tag quá nhỏ và không ý nghĩa khi đọc báo cáo, có thể tăng ngưỡng để so sánh.
- Thể loại và tag do Steam và cộng đồng gắn, có thể không nhất quán. Ví dụ "Gore" và "Violent" luôn đi cùng nhau, nhưng đó là cấu trúc của dữ liệu, không phải nhân quả.
- Dữ liệu chỉ gồm game còn trên Steam tại thời điểm thu thập (thiên lệch sống sót).
- Mô tả đây là cấu trúc đồng xuất hiện, không phải quan hệ nhân quả.
- Đồ thị hai phía game–thể loại chưa được dựng riêng (xem mục 2).

## 8. Cập nhật: ba biến thể, độ bền, tỷ lệ thành công theo cụm

Các thay đổi so với mục 5:
- Cấu hình `network.cut` đổi thành `network.cut_thresholds: [20, 50]`, luôn có thêm biến thể "không cắt". Biến thể chính là `network.main_threshold: 20`.
- Thêm `network.top_tag_network: 50` cho mạng tag top 50.
- Nhãn thành công lấy từ mục `analysis.success` trong cấu hình (định nghĩa trong GIOI_THIEU.md, hướng 4). Mã nằm ở `src/webmining/network/outcomes.py`.
- Đo độ bền bằng NMI giữa các biến thể và khớp cụm theo jaccard: `src/webmining/network/robustness.py`.

Kết quả chính (chi tiết trong [do_ben_va_thanh_cong.md](../report/network/do_ben_va_thanh_cong.md)):
- Tag: NMI giữa ngưỡng 20 và 50 là 0,958, nên cụm khá bền với ngưỡng. NMI giữa không cắt và ngưỡng 20 chỉ 0,558.
- Thể loại: cụm phần mềm (Education, Utilities…) mất ở ngưỡng 50 vì các thể loại đó có dưới 50 game.
- Tỷ lệ success trung bình có nhãn là 0,176 (tag). Các cụm tag nằm trong khoảng 0,15 đến 0,20 tùy cách gán.

Đã chốt (23/11/2026):
- Cách gán game vào cụm chính: cách A (mỗi game một cụm). Cách B giữ để so sánh.
- Thứ hạng độ phổ biến: xếp trên game có nhãn trong năm phát hành.
- Game vừa success vừa failure: tính là failure. Quy tắc này do người viết code đặt, không có trong GIOI_THIEU.md.

Đầu ra mới:
- `data/processed/network/outcomes_<loại>_<biến thể>.csv` và `outcomes_any_<loại>_<biến thể>.csv`.
- `data/processed/network/game_labels.parquet`.
- `report/network/figures/mang_tag_top50.png`, `thanh_cong_theo_cum_tag.png`, `thanh_cong_theo_cum_the_loai.png`, `mang_the_loai_nguong_20.png`.

## 9. Kiểm định và độ nhạy (cập nhật)

- **Kiểm định hoán vị** (`src/webmining/sensitivity/permutation.py`): xáo nhãn trong cùng năm phát hành (300 lần). Với biến thể mặc định, độ chênh tỷ lệ success giữa các cụm tag là 0,048, p hoán vị 0,013.
- **Độ nhạy với định nghĩa nhãn** (12 biến thể): khác biệt giữa cụm có ý nghĩa ở 10/12. Hai biến thể không đạt đều dùng ngưỡng Wilson 0,85 với quần thể có nhãn. Quần thể xếp hạng "mọi game đủ điều kiện" làm đổi cụm thấp nhất. Chi tiết: [report/sensitivity/ket_qua.md](../report/sensitivity/ket_qua.md).
- **Cách gán cụm:** giữ "dominant" làm chính; "any" chỉ để so sánh. Kiểm định hoán vị không chọn được giữa hai cách.
- **Báo cáo bằng số** được kiểm tra bằng `tests/report/test_numbers.py`, với số liệu lấy từ `data/processed/headline.json` và các file tự sinh.
