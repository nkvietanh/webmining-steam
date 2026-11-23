# Kiểm tra độ nhạy với định nghĩa nhãn

Báo cáo này được sinh tự động bởi `scripts/sensitivity/report_sensitivity.py`.

## 1. Mục đích

Nhãn success và failure được suy ra từ một định nghĩa do nhóm chọn. Mục này kiểm tra xem các kết luận của ba hướng có còn đúng khi đổi định nghĩa hay không. Ba lựa chọn được đổi: quần thể xếp hạng (chỉ game có nhãn hay mọi game đủ điều kiện), thứ tự ưu tiên khi xung đột, và ngưỡng Wilson (0,75, 0,80, 0,85). Tổng cộng 12 biến thể, biến thể mặc định là quần thể có nhãn, failure ưu tiên, Wilson 0,80.

## 2. Các biến thể

| biến thể | quần thể xếp hạng | ưu tiên khi xung đột | Wilson | success | failure |
|---|---|---|---|---|---|
| labelled\|failure\|w0.75 | có nhãn | failure | 0.75 | 5,704 | 8,056 |
| labelled\|failure\|w0.80 (mặc định) | có nhãn | failure | 0.80 | 4,889 | 8,056 |
| labelled\|failure\|w0.85 | có nhãn | failure | 0.85 | 3,831 | 8,056 |
| labelled\|success\|w0.75 | có nhãn | success | 0.75 | 5,704 | 8,056 |
| labelled\|success\|w0.80 | có nhãn | success | 0.80 | 4,889 | 8,056 |
| labelled\|success\|w0.85 | có nhãn | success | 0.85 | 3,831 | 8,056 |
| eligible\|failure\|w0.75 | mọi game đủ điều kiện | failure | 0.75 | 14,181 | 1,559 |
| eligible\|failure\|w0.80 | mọi game đủ điều kiện | failure | 0.80 | 11,147 | 1,559 |
| eligible\|failure\|w0.85 | mọi game đủ điều kiện | failure | 0.85 | 7,750 | 1,559 |
| eligible\|success\|w0.75 | mọi game đủ điều kiện | success | 0.75 | 14,181 | 1,559 |
| eligible\|success\|w0.80 | mọi game đủ điều kiện | success | 0.80 | 11,147 | 1,559 |
| eligible\|success\|w0.85 | mọi game đủ điều kiện | success | 0.85 | 7,750 | 1,559 |

**Ghi chú về thứ tự ưu tiên:** hai thứ tự cho nhãn giống hệt nhau. Lý do: điều kiện failure (bottom 25% hoặc tỷ lệ positive < 0,50) và điều kiện success (top 25% và Wilson ≥ 0,80) không thể cùng đúng cho một game. Vì vậy quy tắc ưu tiên không ảnh hưởng nhãn; biến thể này được giữ để chứng minh điều đó trên dữ liệu.

## 3. Kết luận có giữ nguyên không

Mỗi dòng là một kết luận, mỗi cột là một biến thể. "có" nghĩa là kết luận đúng ở biến thể đó.

| kết luận | kết quả mặc định | số biến thể (trên 12) giữ nguyên |
|---|---|---|
| H1: cụm tag có tỷ lệ success khác biệt (hoán vị p < 0,05) | có | 10 |
| H2: chủ đề 1 nghiêng về failure (p Holm < 0,05, chênh lệch < 0) | có | 12 |
| H2: VADER không vượt baseline đoán lớp đa số (độ chính xác − baseline < 0,01) | có | 12 |
| H3: review success ngắn hơn sau so khớp (KTC không chứa 0) | có | 12 |
| H3: ít vote hữu ích hơn sau so khớp (KTC không chứa 0) | có | 12 |
| H3: giờ chơi lúc viết review không khác biệt có ý nghĩa sau so khớp (KTC chứa 0) | có | 12 |
| H3: người viết success có nhiều review hơn sau so khớp (KTC không chứa 0) | có | 12 |

| kết luận | labelled|failure|w0.75 | labelled|failure|w0.80 | labelled|failure|w0.85 | labelled|success|w0.75 | labelled|success|w0.80 | labelled|success|w0.85 | eligible|failure|w0.75 | eligible|failure|w0.80 | eligible|failure|w0.85 | eligible|success|w0.75 | eligible|success|w0.80 | eligible|success|w0.85 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1: cụm tag có tỷ lệ success khác biệt (hoán vị p < 0,05) | có | có | không | có | có | không | có | có | có | có | có | có |
| H2: chủ đề 1 nghiêng về failure (p Holm < 0,05, chênh lệch < 0) | có | có | có | có | có | có | có | có | có | có | có | có |
| H2: VADER không vượt baseline đoán lớp đa số (độ chính xác − baseline < 0,01) | có | có | có | có | có | có | có | có | có | có | có | có |
| H3: review success ngắn hơn sau so khớp (KTC không chứa 0) | có | có | có | có | có | có | có | có | có | có | có | có |
| H3: ít vote hữu ích hơn sau so khớp (KTC không chứa 0) | có | có | có | có | có | có | có | có | có | có | có | có |
| H3: giờ chơi lúc viết review không khác biệt có ý nghĩa sau so khớp (KTC chứa 0) | có | có | có | có | có | có | có | có | có | có | có | có |
| H3: người viết success có nhiều review hơn sau so khớp (KTC không chứa 0) | có | có | có | có | có | có | có | có | có | có | có | có |

## 4. Chỉ số chính theo biến thể

| biến thể | tỷ lệ success nền | độ chênh cụm | p hoán vị | chênh chủ đề 1 | VADER − baseline | so khớp: từ | so khớp: vote | so khớp: giờ chơi |
|---|---|---|---|---|---|---|---|---|
| labelled\|failure\|w0.75 | 0.196 | 0.094 | 0.003 | -0.055 | 0.007 | -0.247 | -0.516 | 0.015 |
| labelled\|failure\|w0.80 | 0.168 | 0.048 | 0.013 | -0.061 | 0.003 | -0.304 | -0.503 | -0.053 |
| labelled\|failure\|w0.85 | 0.131 | 0.031 | 0.179 | -0.068 | 0.001 | -0.412 | -0.612 | 0.135 |
| labelled\|success\|w0.75 | 0.196 | 0.094 | 0.003 | -0.055 | 0.007 | -0.247 | -0.516 | 0.015 |
| labelled\|success\|w0.80 | 0.168 | 0.048 | 0.013 | -0.061 | 0.003 | -0.304 | -0.503 | -0.053 |
| labelled\|success\|w0.85 | 0.131 | 0.031 | 0.179 | -0.068 | 0.001 | -0.412 | -0.612 | 0.135 |
| eligible\|failure\|w0.75 | 0.487 | 0.227 | 0.003 | -0.132 | -0.019 | -0.301 | -0.560 | 0.076 |
| eligible\|failure\|w0.80 | 0.382 | 0.209 | 0.003 | -0.137 | -0.024 | -0.293 | -0.560 | 0.046 |
| eligible\|failure\|w0.85 | 0.266 | 0.178 | 0.003 | -0.144 | -0.025 | -0.405 | -0.599 | 0.073 |
| eligible\|success\|w0.75 | 0.487 | 0.227 | 0.003 | -0.132 | -0.019 | -0.301 | -0.560 | 0.076 |
| eligible\|success\|w0.80 | 0.382 | 0.209 | 0.003 | -0.137 | -0.024 | -0.293 | -0.560 | 0.046 |
| eligible\|success\|w0.85 | 0.266 | 0.178 | 0.003 | -0.144 | -0.025 | -0.405 | -0.599 | 0.073 |

## 5. Đọc kết quả

- Quần thể xếp hạng là yếu tố ảnh hưởng lớn nhất: tỷ lệ success nền đổi từ khoảng 0,17 lên khoảng 0,38, và cụm tag thấp nhất thay đổi. Kết luận về cụm tag phụ thuộc vào quần thể.
- Chủ đề 1 nghiêng về failure và VADER không vượt baseline ở mọi biến thể.
- Độ dài và số vote hữu ích của review success thấp hơn sau so khớp ở mọi biến thể. Người viết success có nhiều review hơn. Giờ chơi không có khác biệt ổn định.

## 6. Hạn chế

- Các biến thể dùng chung một tập review (đã dựng từ mọi game có thể thuộc nhóm so sánh), nên không kiểm tra được ảnh hưởng của việc đưa thêm game mới vào ngoài tập này.
- Chủ đề NMF và VADER được tính một lần trên tập chung; chỉ đổi nhóm, không dựng lại chủ đề.
- Khoảng tin cậy hướng 3 là bootstrap theo game với 200 lần lặp; p hoán vị hướng 1 dùng 300 hoán vị.

