# Kết quả huấn luyện: Cơ sở: tỷ lệ train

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

## Kết quả trên tập test

Ngưỡng phân loại 0,5. Lớp dương là success. Khoảng tin cậy 95% bằng bootstrap theo game.

| Chỉ số | Giá trị | KTC 95% dưới | KTC 95% trên |
|---|---|---|---|
| AUC | 0,500 | 0,500 | 0,500 |
| F1 | 0,000 | 0,000 | 0,000 |
| Độ chính xác | 0,613 | 0,601 | 0,624 |

Tỷ lệ success trong test: 0,387.

## Thời gian

Tổng thời gian chạy: 2,9 giây.
