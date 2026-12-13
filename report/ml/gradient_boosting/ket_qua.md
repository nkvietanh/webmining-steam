# Kết quả huấn luyện: Tăng cường gradient

File này do `src/webmining/ml/runner.py` sinh ra khi chạy script huấn luyện. Không sửa tay; chạy lại script để cập nhật.

## Dữ liệu

- Train (phát hành trước năm cắt): 6,732 game.
- Test (phát hành từ năm cắt): 6,213 game.
- Số đặc trưng: 28.
- Hạt giống ngẫu nhiên: 42.

Đặc trưng:

```
price_cents, release_year, n_genres, discount_pct, has_mac, has_linux, price_is_missing, genre_action, genre_adventure, genre_casual, genre_design_illustration, genre_early_access, genre_education, genre_free_to_play, genre_game_development, genre_gore, genre_indie, genre_khac, genre_massively_multiplayer, genre_movie, genre_nudity, genre_racing, genre_rpg, genre_sexual_content, genre_simulation, genre_sports, genre_strategy, genre_violent
```

## Dò siêu tham số

Tham số tốt nhất: `learning_rate=0.05, max_iter=200, max_leaf_nodes=15`.

Dò bằng GroupKFold trên tập train, chỉ số là AUC. Tập test không được dùng.

| tham số | AUC CV trung bình | độ lệch chuẩn | hạng | thời gian fit TB (s) |
|---|---|---|---|---|
| learning_rate=0.05, max_iter=200, max_leaf_nodes=15 | 0,791 | 0,016 | 1 | 0,30 |
| learning_rate=0.1, max_iter=200, max_leaf_nodes=15 | 0,785 | 0,017 | 2 | 0,31 |
| learning_rate=0.05, max_iter=400, max_leaf_nodes=15 | 0,785 | 0,018 | 3 | 0,54 |
| learning_rate=0.05, max_iter=200, max_leaf_nodes=31 | 0,785 | 0,017 | 4 | 0,51 |
| learning_rate=0.1, max_iter=200, max_leaf_nodes=31 | 0,776 | 0,017 | 5 | 0,50 |
| learning_rate=0.1, max_iter=400, max_leaf_nodes=15 | 0,776 | 0,017 | 6 | 0,53 |
| learning_rate=0.05, max_iter=400, max_leaf_nodes=31 | 0,776 | 0,018 | 7 | 0,93 |
| learning_rate=0.1, max_iter=400, max_leaf_nodes=31 | 0,762 | 0,019 | 8 | 0,92 |

## Kết quả trên tập test

Ngưỡng phân loại 0,5. Lớp dương là success. Khoảng tin cậy 95% bằng bootstrap theo game.

| Chỉ số | Giá trị | KTC 95% dưới | KTC 95% trên |
|---|---|---|---|
| AUC | 0,722 | 0,709 | 0,735 |
| F1 | 0,583 | 0,565 | 0,601 |
| Độ chính xác | 0,704 | 0,692 | 0,715 |

Tỷ lệ success trong test: 0,387.

## Thời gian

Tổng thời gian chạy: 27,2 giây.
