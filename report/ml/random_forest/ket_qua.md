# Kết quả huấn luyện: Rừng ngẫu nhiên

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

Tham số tốt nhất: `max_depth=16, min_samples_leaf=5`.

Dò bằng GroupKFold trên tập train, chỉ số là AUC. Tập test không được dùng.

| tham số | AUC CV trung bình | độ lệch chuẩn | hạng | thời gian fit TB (s) |
|---|---|---|---|---|
| max_depth=16, min_samples_leaf=5 | 0,790 | 0,015 | 1 | 0,87 |
| max_depth=None, min_samples_leaf=5 | 0,789 | 0,014 | 2 | 0,76 |
| max_depth=8, min_samples_leaf=1 | 0,788 | 0,015 | 3 | 0,96 |
| max_depth=8, min_samples_leaf=5 | 0,788 | 0,014 | 4 | 0,87 |
| max_depth=16, min_samples_leaf=20 | 0,786 | 0,015 | 5 | 0,86 |
| max_depth=None, min_samples_leaf=20 | 0,786 | 0,015 | 6 | 0,87 |
| max_depth=8, min_samples_leaf=20 | 0,785 | 0,014 | 7 | 0,83 |
| max_depth=16, min_samples_leaf=1 | 0,771 | 0,012 | 8 | 0,87 |
| max_depth=None, min_samples_leaf=1 | 0,747 | 0,012 | 9 | 1,20 |

## Kết quả trên tập test

Ngưỡng phân loại 0,5. Lớp dương là success. Khoảng tin cậy 95% bằng bootstrap theo game.

| Chỉ số | Giá trị | KTC 95% dưới | KTC 95% trên |
|---|---|---|---|
| AUC | 0,716 | 0,702 | 0,727 |
| F1 | 0,553 | 0,532 | 0,570 |
| Độ chính xác | 0,697 | 0,685 | 0,709 |

Tỷ lệ success trong test: 0,387.

## Thời gian

Tổng thời gian chạy: 50,5 giây.
