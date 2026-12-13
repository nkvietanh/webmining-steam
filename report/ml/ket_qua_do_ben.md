# Kiểm tra độ bền: mô hình hướng 4

File này do `scripts/ml/robustness.py` sinh ra. Không sửa tay.

Mô hình: tăng cường gradient với siêu tham số đã chọn ở Phần 4, không dò lại. Tập test: game phát hành từ năm cắt trở đi, nhãn của từng biến thể. Hiệu AUC = mô hình − cơ sở "chỉ năm", bootstrap ghép cặp 500 lần theo game.

Dòng "≥ 50 review" chỉ giữ game có ít nhất 50 review.

| Kiểm tra | Train | Test | Tỷ lệ success | AUC | AUC chỉ năm | Hiệu AUC | KTC hiệu |
|---|---|---|---|---|---|---|---|
| eligible|failure|w0.75 | 7,167 | 8,573 | 0,956 | 0,645 | 0,540 | 0,105 | [0,068; 0,146] |
| eligible|failure|w0.80 | 5,860 | 6,846 | 0,945 | 0,654 | 0,545 | 0,109 | [0,068; 0,150] |
| eligible|failure|w0.85 | 4,423 | 4,886 | 0,922 | 0,674 | 0,546 | 0,128 | [0,091; 0,169] |
| eligible|success|w0.75 | 7,167 | 8,573 | 0,956 | 0,645 | 0,540 | 0,105 | [0,068; 0,146] |
| eligible|success|w0.80 | 5,860 | 6,846 | 0,945 | 0,654 | 0,545 | 0,109 | [0,068; 0,150] |
| eligible|success|w0.85 | 4,423 | 4,886 | 0,922 | 0,674 | 0,546 | 0,128 | [0,091; 0,169] |
| labelled|failure|w0.75 | 7,164 | 6,596 | 0,423 | 0,728 | 0,502 | 0,226 | [0,208; 0,243] |
| labelled|failure|w0.80 | 6,732 | 6,213 | 0,387 | 0,722 | 0,498 | 0,224 | [0,205; 0,241] |
| labelled|failure|w0.85 | 6,195 | 5,692 | 0,331 | 0,716 | 0,500 | 0,216 | [0,195; 0,236] |
| labelled|success|w0.75 | 7,164 | 6,596 | 0,423 | 0,728 | 0,502 | 0,226 | [0,208; 0,243] |
| labelled|success|w0.80 | 6,732 | 6,213 | 0,387 | 0,722 | 0,498 | 0,224 | [0,205; 0,241] |
| labelled|success|w0.85 | 6,195 | 5,692 | 0,331 | 0,716 | 0,500 | 0,216 | [0,195; 0,236] |
| default, ≥ 50 reviews | 3,832 | 2,838 | 0,847 | 0,640 | 0,489 | 0,151 | [0,116; 0,188] |
