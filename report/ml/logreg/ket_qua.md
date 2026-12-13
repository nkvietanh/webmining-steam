# Kết quả huấn luyện: Hồi quy logistic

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

Tham số tốt nhất: `C=10.0`.

Dò bằng GroupKFold trên tập train, chỉ số là AUC. Tập test không được dùng.

| tham số | AUC CV trung bình | độ lệch chuẩn | hạng | thời gian fit TB (s) |
|---|---|---|---|---|
| C=10.0 | 0,781 | 0,015 | 1 | 0,04 |
| C=1.0 | 0,781 | 0,015 | 2 | 0,04 |
| C=0.1 | 0,781 | 0,015 | 3 | 0,03 |
| C=0.01 | 0,780 | 0,013 | 4 | 0,03 |

## Kết quả trên tập test

Ngưỡng phân loại 0,5. Lớp dương là success. Khoảng tin cậy 95% bằng bootstrap theo game.

| Chỉ số | Giá trị | KTC 95% dưới | KTC 95% trên |
|---|---|---|---|
| AUC | 0,718 | 0,704 | 0,730 |
| F1 | 0,516 | 0,495 | 0,536 |
| Độ chính xác | 0,695 | 0,683 | 0,706 |

Tỷ lệ success trong test: 0,387.

## Thời gian

Tổng thời gian chạy: 4,1 giây.
