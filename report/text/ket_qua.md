# Hướng 2: khai phá văn bản review

Báo cáo này được sinh tự động bởi `scripts/text/analyze_text.py`. Nhận xét bằng văn bản nằm ở [nhan_xet.md](nhan_xet.md).

## Dữ liệu và cấu hình

- Nhóm so sánh: game success và failure (nhãn từ hướng 1, xem [ket_qua.md](../network/ket_qua.md)). Game middle không đưa vào phân tích chính.
- Số game success: 4,889; failure: 8,056.
- Review đọc được: 342,014. Sau khử trùng: 341,479. Tiếng Anh theo langdetect: 287,213 (84.1%).
- Review tiếng Anh success: 170,612; failure: 116,601.
- Làm sạch: bỏ BBCode, URL, khoảng trắng thừa. Giữ chữ hoa/thường cho VADER.
- Ngôn ngữ: langdetect với seed 0. Review dưới 20 ký tự không nhận diện được.
- TF-IDF: min_df = 10, max_df = 0.5, tối đa 20,000 đặc trưng, uni-gram và bi-gram, bỏ stop word tiếng Anh.
- NMF: 10 chủ đề, seed chuẩn 0, đo độ ổn định với seed [0, 1, 2].
- VADER: ngưỡng compound ≥ 0.05 là khuyến nghị (positive).

## 1. Từ khóa phân biệt

Top 20 từ mỗi nhóm theo z của log-odds có prior. Đầy đủ trong [keywords.csv](../../data/processed/text/keywords.csv).

| nhóm | từ | z | log-odds | số lần ở success | số lần ở failure |
|---|---|---|---|---|---|
| success | best | 61.449 | 0.839 | 18786 | 7496 |
| success | amazing | 60.411 | 1.108 | 12713 | 3875 |
| success | love | 58.768 | 0.646 | 25371 | 12288 |
| success | fun | 54.507 | 0.390 | 50646 | 31687 |
| success | story | 53.402 | 0.467 | 35663 | 20662 |
| success | great | 47.319 | 0.416 | 34099 | 20773 |
| success | combat | 44.469 | 0.637 | 14864 | 7261 |
| success | genuinely | 43.915 | 1.404 | 5292 | 1199 |
| success | dlc | 43.834 | 1.506 | 4986 | 1021 |
| success | absolutely | 40.736 | 0.844 | 8203 | 3257 |
| success | mods | 40.264 | 2.299 | 3618 | 335 |
| success | incredible | 39.794 | 1.627 | 3897 | 707 |
| success | hours | 38.728 | 0.472 | 18427 | 10614 |
| success | peak | 36.691 | 2.277 | 3002 | 284 |
| success | favorite | 36.180 | 1.090 | 4653 | 1444 |
| success | played | 35.908 | 0.397 | 21339 | 13245 |
| success | love game | 35.672 | 0.961 | 5282 | 1865 |
| success | absolute | 34.213 | 1.205 | 3719 | 1028 |
| success | great game | 33.817 | 0.679 | 7779 | 3641 |
| success | loved | 33.422 | 0.814 | 5808 | 2375 |
| failure | players | -55.129 | -0.871 | 5820 | 12821 |
| failure | developer | -43.648 | -1.217 | 1700 | 5293 |
| failure | controls | -41.680 | -0.844 | 3578 | 7671 |
| failure | puzzle | -39.311 | -0.701 | 4830 | 8981 |
| failure | vr | -38.652 | -1.022 | 1988 | 5095 |
| failure | potential | -36.505 | -0.927 | 2218 | 5167 |
| failure | levels | -36.177 | -0.637 | 5082 | 8857 |
| failure | price | -34.901 | -0.558 | 6346 | 10221 |
| failure | minutes | -32.428 | -0.736 | 2953 | 5683 |
| failure | screen | -31.870 | -0.746 | 2765 | 5376 |
| failure | click | -30.528 | -0.831 | 1987 | 4207 |
| failure | steam | -30.105 | -0.512 | 5693 | 8764 |
| failure | menu | -28.928 | -0.929 | 1384 | 3233 |
| failure | early access | -28.711 | -0.712 | 2493 | 4685 |
| failure | tutorial | -28.555 | -0.934 | 1334 | 3130 |
| failure | interface | -28.215 | -1.480 | 453 | 1836 |
| failure | abandoned | -27.785 | -1.323 | 568 | 1968 |
| failure | access | -27.712 | -0.614 | 3227 | 5502 |
| failure | arcade | -27.375 | -1.079 | 880 | 2389 |
| failure | bad | -27.206 | -0.365 | 9728 | 12924 |

## 2. Chủ đề NMF

### Độ ổn định qua các seed

Cosine khớp tối ưu giữa các chủ đề của seed chuẩn và seed khác. Gần 1 là ổn định.

| seed | cosine_khớp_với_seed_chuẩn |
|---|---|
| 0.000 | 1.000 |
| 1.000 | 1.000 |
| 2.000 | 1.000 |

### Từ đại diện

| chủ đề | từ đại diện (top 10) |
|---|---|
| 1 | just, time, story, gameplay, way, make, don't, playing, hours, experience |
| 2 | fun, fun game, game fun, friends, really fun, super, fun play, super fun, lot fun, pretty fun |
| 3 | good, good game, game good, really good, pretty good, pretty, good story, story, it's good, graphics |
| 4 | great, great game, game great, story, great story, it's great, amazing, gameplay, graphics, story great |
| 5 | best, played, best game, games, i've, i've played, best games, game played, games i've, game i've |
| 6 | love, love game, game love, amazing, absolutely, absolutely love, love love, amazing game, really love, art |
| 7 | play, game play, friends, play game, play friends, fun play, want, just play, want play, dont |
| 8 | it's, game it's, worth, it's fun, it's good, it's just, pretty, price, it's worth, don't |
| 9 | like, games, like game, feels, game like, feels like, feel, feel like, games like, really like |
| 10 | really, game really, really fun, really good, enjoyed, really enjoyed, cool, really like, nice, really really |

### Tỷ lệ chủ đề theo nhóm

Mann-Whitney hai phía trên tỷ lệ chủ đề của từng review, hiệu chỉnh Holm cho 10 chủ đề. Với mẫu lớn, p nhỏ là dễ đạt; nên đọc độ lớn chênh lệch song song với p.

| chủ đề | từ đại diện | tỷ lệ TB success | tỷ lệ TB failure | chênh lệch (success - failure) | U | p | p_holm | dominant_share_success | dominant_share_failure |
|---|---|---|---|---|---|---|---|---|---|
| 1 | just, time, story, gameplay, way, make | 0.276 | 0.340 | -0.064 | 8389138754.500 | 0.000 | 0.000 | 0.309 | 0.390 |
| 2 | fun, fun game, game fun, friends, really fun, super | 0.094 | 0.076 | 0.017 | 10249111195.000 | 0.000 | 0.000 | 0.075 | 0.055 |
| 3 | good, good game, game good, really good, pretty good, pretty | 0.080 | 0.076 | 0.004 | 9879548944.500 | 0.001 | 0.001 | 0.079 | 0.071 |
| 4 | great, great game, game great, story, great story, it's great | 0.076 | 0.057 | 0.020 | 10753329045.500 | 0.000 | 0.000 | 0.079 | 0.057 |
| 5 | best, played, best game, games, i've, i've played | 0.084 | 0.047 | 0.037 | 11138033804.000 | 0.000 | 0.000 | 0.076 | 0.032 |
| 6 | love, love game, game love, amazing, absolutely, absolutely love | 0.073 | 0.042 | 0.031 | 11559677439.500 | 0.000 | 0.000 | 0.079 | 0.043 |
| 7 | play, game play, friends, play game, play friends, fun play | 0.083 | 0.084 | -0.000 | 9905029932.000 | 0.043 | 0.043 | 0.080 | 0.079 |
| 8 | it's, game it's, worth, it's fun, it's good, it's just | 0.072 | 0.102 | -0.030 | 8544892767.500 | 0.000 | 0.000 | 0.073 | 0.108 |
| 9 | like, games, like game, feels, game like, feels like | 0.098 | 0.109 | -0.011 | 9612336575.500 | 0.000 | 0.000 | 0.094 | 0.106 |
| 10 | really, game really, really fun, really good, enjoyed, really enjoyed | 0.062 | 0.066 | -0.004 | 9858997355.000 | 0.000 | 0.000 | 0.057 | 0.058 |

## 3. VADER so với khuyến nghị

AUC đo khả năng xếp hạng của điểm compound so với voted_up. Độ chính xác dùng ngưỡng 0.05. Baseline đoán theo lớp đa số.

| nhóm | n | auc | độ chính xác | baseline (lớp đa số) | precision (positive) | recall (positive) | tn | fp | fn | tp |
|---|---|---|---|---|---|---|---|---|---|---|
| tất cả | 287213 | 0.772 | 0.786 | 0.784 | 0.876 | 0.847 | 35223 | 26931 | 34430 | 190629 |
| success | 170612 | 0.762 | 0.803 | 0.867 | 0.926 | 0.840 | 12761 | 9969 | 23588 | 124294 |
| failure | 116601 | 0.787 | 0.762 | 0.662 | 0.796 | 0.860 | 22462 | 16962 | 10842 | 66335 |

## Biểu đồ

![keywords_log_odds.png](figures/keywords_log_odds.png)
![topic_prevalence.png](figures/topic_prevalence.png)
![vader_roc.png](figures/vader_roc.png)

## Ghi chú

- Các review của cùng một game không độc lập. Game có nhiều review chi phối kết quả.
- Nhãn gắn ở cấp game, nên mọi so sánh là tương quan ở mức review, không phải nhân quả.
- Dữ liệu chỉ có review tối đa 200 gần nhất mỗi game (bộ lọc `recent`),
  không phải toàn bộ review.
