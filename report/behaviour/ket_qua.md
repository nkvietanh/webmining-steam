# Hướng 3: hành vi người dùng trong review

Báo cáo này được sinh tự động bởi `scripts/behaviour/analyze_behaviour.py`. Nhận xét bằng văn bản nằm ở [nhan_xet.md](nhan_xet.md).

## Dữ liệu và phương pháp

- Game success: 4,889; failure: 8,056.
- Review sau khử trùng: 341,479 (success 209,210, failure 132,269).
- **Đối tượng ước lượng chính:** chênh lệch giữa review success và failure trong cùng tầng (năm phát hành × decile tổng review của game). Đây là so sánh trong cùng mức phổ biến, không phải hiệu ứng tổng thể.
- **Khoảng tin cậy:** bootstrap theo game (500 lần), vì review cùng game không độc lập.
- **Kiểm tra phụ:** OLS log-transform ~ success + C(năm) + log(tổng review), sai số HC3; phân tích cấp game (trung vị mỗi game); mô hình đa mức với intercept ngẫu nhiên theo game.
- Mann-Whitney hai phía, hiệu chỉnh Holm; hiệu ứng rank-biserial dương nghĩa là success lớn hơn.
- Nhãn phụ thuộc tổng review, nên mọi kiểm soát độ phổ biến chỉ là một phần cơ chế tạo nhãn.

## 1. Thống kê mô tả

| biến | mô tả | nhóm | n | trung vị | trung bình |
|---|---|---|---|---|---|
| log_hours_at_review | log(1 + giờ chơi tại lúc viết review) | success | 209204 | 2.629 | 2.800 |
| log_hours_at_review | log(1 + giờ chơi tại lúc viết review) | failure | 131638 | 1.163 | 1.410 |
| log_hours_forever | log(1 + tổng giờ chơi) | success | 209210 | 2.912 | 3.022 |
| log_hours_forever | log(1 + tổng giờ chơi) | failure | 132269 | 1.439 | 1.675 |
| log_words | log(1 + số từ của review) | success | 209210 | 3.135 | 3.138 |
| log_words | log(1 + số từ của review) | failure | 132269 | 3.611 | 3.561 |
| log_votes_up | log(1 + số vote hữu ích) | success | 209210 | 0.000 | 0.339 |
| log_votes_up | log(1 + số vote hữu ích) | failure | 132269 | 0.693 | 0.985 |
| weighted_vote_score | điểm hữu ích có trọng số (0 đến 1) | success | 209210 | 0.500 | 0.507 |
| weighted_vote_score | điểm hữu ích có trọng số (0 đến 1) | failure | 132269 | 0.500 | 0.512 |
| log_author_reviews | log(1 + số review của người viết) | success | 209210 | 2.303 | 2.424 |
| log_author_reviews | log(1 + số review của người viết) | failure | 132269 | 3.091 | 3.302 |

## 2. Mann-Whitney

| biến | n_success | n_failure | median_success | median_failure | rank_biserial | p | p_holm | có ý nghĩa (Holm) |
|---|---|---|---|---|---|---|---|---|
| log_hours_at_review | 209204 | 131638 | 2.629 | 1.163 | 0.601 | 0.000 | 0.000 | có |
| log_hours_forever | 209210 | 132269 | 2.912 | 1.439 | 0.566 | 0.000 | 0.000 | có |
| log_words | 209210 | 132269 | 3.135 | 3.611 | -0.175 | 0.000 | 0.000 | có |
| log_votes_up | 209210 | 132269 | 0.000 | 0.693 | -0.397 | 0.000 | 0.000 | có |
| weighted_vote_score | 209210 | 132269 | 0.500 | 0.500 | -0.030 | 1.63e-61 | 1.63e-61 | có |
| log_author_reviews | 209210 | 132269 | 2.303 | 3.091 | -0.287 | 0.000 | 0.000 | có |

## 3. So khớp theo tầng (kết quả chính)

Chênh lệch trên thang log(1 + x) cho các biến log. Khoảng tin cậy bootstrap theo game.

| biến | mô tả | chênh lệch | ci_low | ci_high | số tầng dùng |
|---|---|---|---|---|---|
| log_hours_at_review | log(1 + giờ chơi tại lúc viết review) | -0.053 | -0.252 | 0.188 | 53 |
| log_hours_forever | log(1 + tổng giờ chơi) | 0.154 | -0.135 | 0.485 | 53 |
| log_words | log(1 + số từ của review) | -0.304 | -0.565 | -0.032 | 53 |
| log_votes_up | log(1 + số vote hữu ích) | -0.503 | -0.730 | -0.288 | 53 |
| weighted_vote_score | điểm hữu ích có trọng số (0 đến 1) | -0.010 | -0.022 | 4.35e-04 | 53 |
| log_author_reviews | log(1 + số review của người viết) | 0.279 | 0.137 | 0.421 | 53 |

## 4. Kiểm soát bằng OLS (kiểm tra phụ)

Hệ số success là chênh lệch trên thang log. Cột % là chênh lệch tương đối đã đổi về phần trăm.

| biến | coef | ci_low | ci_high | p | % khác biệt | % CI thấp | % CI cao | n |
|---|---|---|---|---|---|---|---|---|
| log_hours_at_review | -0.102 | -0.121 | -0.082 | 1.64e-24 | -9.658 | -11.401 | -7.881 | 340842 |
| log_hours_forever | -0.139 | -0.159 | -0.119 | 1.50e-41 | -12.963 | -14.699 | -11.191 | 341479 |
| log_words | -0.654 | -0.675 | -0.632 | 0.000 | -47.993 | -49.090 | -46.872 | 341479 |
| log_votes_up | -0.552 | -0.564 | -0.539 | 0.000 | -42.393 | -43.115 | -41.662 | 341479 |
| weighted_vote_score | -0.008 | -0.009 | -0.007 | 2.55e-111 |  |  |  | 341479 |
| log_author_reviews | 0.058 | 0.036 | 0.079 | 1.10e-07 | 5.943 | 3.710 | 8.225 | 341479 |

![Chênh lệch có kiểm soát](figures/forest_ols.png)

## 5. Phân tích cấp game và đa mức

Cấp game: mỗi game một quan sát (trung vị của review). Đa mức: intercept ngẫu nhiên theo game.

**Cấp game (OLS HC3):**

| biến | coef | ci_low | ci_high | p | n | n_games |
|---|---|---|---|---|---|---|
| log_hours_at_review | 0.021 | -0.054 | 0.096 | 0.584 | 12939 | 12939 |
| log_hours_forever | 0.011 | -0.068 | 0.090 | 0.787 | 12944 | 12944 |
| log_words | -0.314 | -0.388 | -0.239 | 1.46e-16 | 12944 | 12944 |
| log_votes_up | -0.253 | -0.286 | -0.219 | 3.23e-50 | 12944 | 12944 |
| weighted_vote_score | -0.003 | -0.004 | -0.002 | 4.77e-12 | 12944 | 12944 |
| log_author_reviews | -0.021 | -0.102 | 0.060 | 0.618 | 12944 | 12944 |

**Đa mức (REML):**

| biến | coef | ci_low | ci_high | p | n_reviews | n_games | var_game |
|---|---|---|---|---|---|---|---|
| log_hours_at_review | 0.025 | -0.036 | 0.086 | 0.430 | 340842 | 12939 | 0.422 |
| log_hours_forever | -0.016 | -0.083 | 0.051 | 0.648 | 341479 | 12944 | 0.535 |
| log_words | -0.427 | -0.481 | -0.374 | 1.15e-55 | 341479 | 12944 | 0.253 |
| log_votes_up | -0.349 | -0.384 | -0.314 | 1.14e-84 | 341479 | 12944 | 0.119 |
| weighted_vote_score | -0.007 | -0.008 | -0.005 | 5.37e-20 | 341479 | 12944 | 1.19e-04 |
| log_author_reviews | 0.016 | -0.056 | 0.088 | 0.663 | 341479 | 12944 | 0.555 |

## 6. Độ bền

Các kiểm tra: SE cụm theo game, game có ngưỡng review tối thiểu cao hơn, nhãn dùng ngưỡng Wilson 0.85 thay vì 0,80, không kiểm soát độ phổ biến, và kiểm soát voted_up.

| kiểm tra | biến | hệ số success | CI thấp | CI cao | p | n |
|---|---|---|---|---|---|---|
| chính (HC3) | log_hours_at_review | -0.102 | -0.121 | -0.082 | 1.64e-24 | 340842 |
| chính (HC3) | log_hours_forever | -0.139 | -0.159 | -0.119 | 1.50e-41 | 341479 |
| chính (HC3) | log_words | -0.654 | -0.675 | -0.632 | 0.000 | 341479 |
| chính (HC3) | log_votes_up | -0.552 | -0.564 | -0.539 | 0.000 | 341479 |
| chính (HC3) | weighted_vote_score | -0.008 | -0.009 | -0.007 | 2.55e-111 | 341479 |
| chính (HC3) | log_author_reviews | 0.058 | 0.036 | 0.079 | 1.10e-07 | 341479 |
| SE cụm theo game | log_hours_at_review | -0.102 | -0.207 | 0.004 | 0.060 | 340842 |
| SE cụm theo game | log_hours_forever | -0.139 | -0.256 | -0.022 | 0.020 | 341479 |
| SE cụm theo game | log_words | -0.654 | -0.766 | -0.542 | 3.65e-30 | 341479 |
| SE cụm theo game | log_votes_up | -0.552 | -0.626 | -0.477 | 4.35e-48 | 341479 |
| SE cụm theo game | weighted_vote_score | -0.008 | -0.011 | -0.005 | 4.71e-07 | 341479 |
| SE cụm theo game | log_author_reviews | 0.058 | -0.018 | 0.134 | 0.136 | 341479 |
| không kiểm soát độ phổ biến (chỉ năm) | log_hours_at_review | 1.442 | 1.433 | 1.451 | 0.000 | 340842 |
| không kiểm soát độ phổ biến (chỉ năm) | log_hours_forever | 1.383 | 1.374 | 1.393 | 0.000 | 341479 |
| không kiểm soát độ phổ biến (chỉ năm) | log_words | -0.493 | -0.503 | -0.483 | 0.000 | 341479 |
| không kiểm soát độ phổ biến (chỉ năm) | log_votes_up | -0.655 | -0.661 | -0.648 | 0.000 | 341479 |
| không kiểm soát độ phổ biến (chỉ năm) | weighted_vote_score | -0.007 | -0.008 | -0.007 | 1.64e-287 | 341479 |
| không kiểm soát độ phổ biến (chỉ năm) | log_author_reviews | -0.871 | -0.883 | -0.860 | 0.000 | 341479 |
| có kiểm soát voted_up | log_hours_at_review | -0.245 | -0.265 | -0.226 | 2.12e-133 | 340842 |
| có kiểm soát voted_up | log_hours_forever | -0.337 | -0.357 | -0.317 | 3.66e-237 | 341479 |
| có kiểm soát voted_up | log_words | -0.516 | -0.537 | -0.495 | 0.000 | 341479 |
| có kiểm soát voted_up | log_votes_up | -0.393 | -0.405 | -0.380 | 0.000 | 341479 |
| có kiểm soát voted_up | weighted_vote_score | -0.008 | -0.009 | -0.007 | 1.36e-105 | 341479 |
| có kiểm soát voted_up | log_author_reviews | 0.118 | 0.096 | 0.140 | 3.09e-26 | 341479 |
| game có ≥ 30 review | log_hours_at_review | -0.102 | -0.121 | -0.082 | 1.64e-24 | 340842 |
| game có ≥ 30 review | log_hours_forever | -0.139 | -0.159 | -0.119 | 1.50e-41 | 341479 |
| game có ≥ 30 review | log_words | -0.654 | -0.675 | -0.632 | 0.000 | 341479 |
| game có ≥ 30 review | log_votes_up | -0.552 | -0.564 | -0.539 | 0.000 | 341479 |
| game có ≥ 30 review | weighted_vote_score | -0.008 | -0.009 | -0.007 | 2.55e-111 | 341479 |
| game có ≥ 30 review | log_author_reviews | 0.058 | 0.036 | 0.079 | 1.10e-07 | 341479 |
| game có ≥ 50 review | log_hours_at_review | -0.092 | -0.114 | -0.070 | 1.24e-16 | 250644 |
| game có ≥ 50 review | log_hours_forever | -0.111 | -0.134 | -0.088 | 1.51e-21 | 251021 |
| game có ≥ 50 review | log_words | -0.755 | -0.778 | -0.731 | 0.000 | 251021 |
| game có ≥ 50 review | log_votes_up | -0.702 | -0.717 | -0.687 | 0.000 | 251021 |
| game có ≥ 50 review | weighted_vote_score | -0.008 | -0.009 | -0.007 | 9.20e-67 | 251021 |
| game có ≥ 50 review | log_author_reviews | 0.090 | 0.066 | 0.113 | 1.17e-13 | 251021 |
| game có ≥ 100 review | log_hours_at_review | -0.065 | -0.091 | -0.040 | 5.24e-07 | 225381 |
| game có ≥ 100 review | log_hours_forever | -0.089 | -0.117 | -0.062 | 1.91e-10 | 225575 |
| game có ≥ 100 review | log_words | -0.732 | -0.759 | -0.705 | 0.000 | 225575 |
| game có ≥ 100 review | log_votes_up | -0.736 | -0.755 | -0.717 | 0.000 | 225575 |
| game có ≥ 100 review | weighted_vote_score | -0.009 | -0.010 | -0.008 | 1.26e-49 | 225575 |
| game có ≥ 100 review | log_author_reviews | 0.181 | 0.154 | 0.209 | 2.34e-39 | 225575 |
| nhãn Wilson ≥ 0.85 | log_hours_at_review | -0.058 | -0.079 | -0.037 | 4.77e-08 | 307519 |
| nhãn Wilson ≥ 0.85 | log_hours_forever | -0.103 | -0.124 | -0.081 | 1.45e-20 | 308153 |
| nhãn Wilson ≥ 0.85 | log_words | -0.686 | -0.709 | -0.663 | 0.000 | 308153 |
| nhãn Wilson ≥ 0.85 | log_votes_up | -0.544 | -0.557 | -0.531 | 0.000 | 308153 |
| nhãn Wilson ≥ 0.85 | weighted_vote_score | -0.008 | -0.009 | -0.007 | 1.95e-89 | 308153 |
| nhãn Wilson ≥ 0.85 | log_author_reviews | 0.059 | 0.036 | 0.082 | 3.96e-07 | 308153 |

## Ghi chú

- Đây là tương quan có kiểm soát, không phải nhân quả.
- Dữ liệu chỉ gồm game còn trên Steam tại thời điểm thu thập (thiên lệch sống sót).
- Review được lấy là tối đa 200 review gần nhất mỗi game (bộ lọc `recent`).
