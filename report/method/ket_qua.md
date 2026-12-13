# Kết quả: đề xuất lịch sử nhà phát hành (hướng 5)

File này do `scripts/method/report.py` sinh ra từ `data/processed/method/`. Không sửa tay.

## Bước 1: nhà phát hành và độ phủ

- Game có nhãn: 12.945. Không có nhà phát hành: 425.
- Tên nhà phát hành khác nhau: 7.328 trước chuẩn hóa, 7.302 sau chuẩn hóa.
- Tập test có nhà phát hành đã xuất hiện trong train: 1.595 trên 5.856 game.

## Bước 2: đặc trưng lịch sử

k = 5, L = 1, prior (train) = 0,3690.

| Tập | Số game | Có lịch sử | Tỷ lệ |
|---|---|---|---|
| train | 6.732 | 2.578 | 0,383 |
| test | 6.213 | 2.108 | 0,339 |

AUC của đặc trưng trên train (game có lịch sử, không fit): 0,8621.

## Bước 3: CV trên train (KFold phân tầng)

- AUC trung bình không có lịch sử: 0,808.
- AUC trung bình có lịch sử: 0,845.
- Hiệu ghép cặp trung bình: 0,037, độ lệch chuẩn giữa fold 0,008.
- Tỷ lệ fold kiểm định có lịch sử với GroupKFold theo nhà phát hành: 0,005, 0,010, 0,017, 0,001, 0,004.

## Bước 4: thực nghiệm chính trên tập test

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
| đề xuất − GBM hướng 4 (đặt trước) | 0,058 | [0,051; 0,066] |
| đề xuất − chỉ năm | 0,283 | [0,263; 0,300] |
| placebo − GBM hướng 4 | -0,003 | [-0,006; 0,001] |

Quy tắc đặt trước: **đạt: cải thiện có ý nghĩa**.

### Theo nhóm có và không có lịch sử

| Nhóm | n | AUC đề xuất | AUC hướng 4 | Hiệu | KTC 95% |
|---|---|---|---|---|---|
| có lịch sử | 2.108 | 0,857 | 0,728 | 0,129 | [0,107; 0,149] |
| không có lịch sử | 4.105 | 0,696 | 0,687 | 0,009 | [0,003; 0,014] |

## Bước 5: độ nhạy, độ quan trọng và Brier

| Biến thể | AUC | Hiệu | KTC 95% | Hiệu (có lịch sử) | Hiệu (không có lịch sử) | Brier |
|---|---|---|---|---|---|---|
| default: k = 5, L = 1 | 0,781 | 0,058 | [0,051; 0,066] | 0,129 | 0,009 [0,003; 0,014] | 0,180 |
| k = 1 | 0,783 | 0,061 | [0,053; 0,069] | 0,135 | 0,012 [0,006; 0,017] | 0,179 |
| k = 20 | 0,780 | 0,058 | [0,051; 0,066] | 0,127 | 0,009 [0,003; 0,014] | 0,180 |
| L = 0 | 0,795 | 0,073 | [0,064; 0,082] | 0,138 | 0,010 [0,003; 0,016] | 0,175 |
| L = 2 | 0,769 | 0,047 | [0,039; 0,055] | 0,112 | 0,013 [0,009; 0,018] | 0,185 |
| publisher names not normalized | 0,780 | 0,057 | [0,050; 0,066] | 0,124 | 0,011 [0,005; 0,017] | 0,181 |
| only hist_rate (no missing flag, no count) | 0,782 | 0,060 | [0,053; 0,068] | 0,128 | 0,012 [0,006; 0,018] | 0,180 |
| only hist_missing (flag alone) | 0,734 | 0,011 | [0,008; 0,015] | 0,004 | 0,010 [0,006; 0,014] | 0,201 |

Brier của đề xuất (mặc định): 0,180; của GBM hướng 4: 0,204.

| Nhóm đặc trưng | Mức giảm AUC | Độ lệch chuẩn |
|---|---|---|
| history (hist_rate, hist_n, hist_missing) | 0,1156 | 0,0052 |
| price_cents | 0,0953 | 0,0043 |
| genre_* (all genres) | 0,0103 | 0,0015 |
| release_year | 0,0000 | 0,0000 |

## Tỷ lệ success theo nhóm có lịch sử

| Nhóm | Train | Test |
|---|---|---|
| Có lịch sử | 0,464 | 0,526 |
| Không có lịch sử | 0,310 | 0,316 |

Nguồn số liệu: `data/processed/method/`. Báo cáo viết tay và kết luận nằm trong `report/method/nhan_xet.md`.
