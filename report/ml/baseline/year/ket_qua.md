# Kết quả huấn luyện: Cơ sở: chỉ năm phát hành

File này do `src/webmining/ml/runner.py` sinh ra khi chạy script huấn luyện. Không sửa tay; chạy lại script để cập nhật.

## Dữ liệu

- Train (phát hành trước năm cắt): 6,732 game.
- Test (phát hành từ năm cắt): 6,213 game.
- Số đặc trưng: 1.
- Hạt giống ngẫu nhiên: 42.

Đặc trưng:

```
release_year
```

## Kết quả trên tập test

Ngưỡng phân loại 0,5. Lớp dương là success. Khoảng tin cậy 95% bằng bootstrap theo game.

| Chỉ số | Giá trị | KTC 95% dưới | KTC 95% trên |
|---|---|---|---|
| AUC | 0,498 | 0,484 | 0,513 |
| F1 | 0,000 | 0,000 | 0,000 |
| Độ chính xác | 0,613 | 0,601 | 0,624 |

Tỷ lệ success trong test: 0,387.

## Thời gian

Tổng thời gian chạy: 3,1 giây.
