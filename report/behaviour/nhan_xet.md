# Hướng 3: nhận xét hành vi người dùng trong review

Đây là phần nhận xét dựa trên kết quả tự sinh. Số liệu đầy đủ nằm trong [ket_qua.md](ket_qua.md). Các bảng dữ liệu nằm trong [data/processed/behaviour/](../../data/processed/behaviour/). Kiểm tra độ nhạy với định nghĩa nhãn nằm trong [sensitivity/ket_qua.md](../sensitivity/ket_qua.md).

**Phạm vi.** 341.479 review (sau khử trùng) của 12.945 game có nhãn: 4.889 success và 8.056 failure. Đơn vị phân tích là review, nhưng review của cùng game không độc lập, nên kết luận được kiểm tra bằng bootstrap theo game và phương pháp cấp game.

## 1. Tóm tắt

- **Độ dài review và số vote hữu ích** là kết quả ổn định nhất. Sau khi so khớp theo năm phát hành và độ phổ biến, review của game success ngắn hơn và nhận ít vote hữu ích hơn. Kết luận đúng ở mọi phương pháp và mọi biến thể nhãn.
- **Giờ chơi lúc viết review** không có khác biệt có ý nghĩa sau khi so khớp. Ở mô hình OLS hiệu ứng đổi dấu tùy đặc tả, nên không dùng để kết luận.
- **Số review của người viết** dương khi so khớp, nhưng không có ý nghĩa ở cấp game và đa mức. Chưa đủ chắc chắn để kết luận.
- **Độ phổ biến của game là confounder chính**, vì nhãn phụ thuộc trực tiếp vào tổng review.

## 2. Thống kê mô tả và Mann-Whitney

| Biến | Trung vị success | Trung vị failure | Hiệu ứng rank-biserial |
|---|---|---|---|
| giờ chơi lúc viết review (log) | 2,63 | 1,16 | +0,60 |
| tổng giờ chơi (log) | 2,91 | 1,44 | +0,57 |
| số từ của review (log) | 3,14 | 3,61 | −0,17 |
| số vote hữu ích (log) | 0,00 | 0,69 | −0,40 |
| điểm hữu ích có trọng số | 0,50 | 0,50 | −0,03 |
| số review của người viết (log) | 2,30 | 3,09 | −0,29 |

Mọi chênh lệch có p đã hiệu chỉnh Holm dưới 0,001. Đây là chênh lệch thô: giờ chơi cao hơn ở success, nhưng chênh lệch này phần lớn đến từ độ phổ biến của game, như các phần sau cho thấy.

## 3. So khớp theo tầng (kết quả chính)

So khớp theo tầng so sánh review success và failure trong cùng năm phát hành và cùng decile tổng review. Đây là so sánh "trong cùng mức phổ biến".

| Biến | Chênh lệch (log) | KTC 95% (bootstrap theo game) | % tương đương |
|---|---|---|---|
| số từ | −0,304 | [−0,565; −0,032] | khoảng −26% |
| số vote hữu ích | −0,503 | [−0,730; −0,288] | khoảng −40% |
| giờ chơi lúc viết review | −0,053 | [−0,252; 0,188] | không có ý nghĩa |
| số review của người viết | +0,279 | [+0,137; +0,421] | khoảng +32% |

Kết luận: review success ngắn hơn và nhận ít vote hữu ích hơn trong cùng mức phổ biến. Khác biệt về giờ chơi không có ý nghĩa. Số review của người viết cao hơn ở success là kết quả duy nhất chỉ có ý nghĩa ở so khớp.

## 4. OLS, cấp game và đa mức (kiểm tra phụ)

OLS có kiểm soát năm và log tổng review (sai số HC3) cho cùng hướng: review success ngắn hơn khoảng 48% và ít vote hơn khoảng 42%, còn giờ chơi lúc viết review thấp hơn khoảng 10%. Hiệu ứng số review của người viết dương khoảng 6%.

Phân tích cấp game (mỗi game một quan sát, trung vị) và đa mức (intercept theo game) cho số từ và số vote âm với ý nghĩa rõ, nhưng giờ chơi và số review của người viết không có ý nghĩa. Đây là điểm khác với OLS đối với giờ chơi, và là lý do không kết luận về biến này.

![Chênh lệch có kiểm soát](figures/forest_ols.png)

## 5. Độ nhạy với định nghĩa nhãn

Kết luận được chạy lại với 12 biến thể nhãn:

- Số từ và số vote hữu ích luôn âm ở **12/12** biến thể.
- Giờ chơi có KTC chứa 0 ở **12/12** biến thể.
- Số review của người viết dương ở **12/12** biến thể khi so khớp, nhưng không ổn định ở cấp game và đa mức.

Chi tiết: [sensitivity/ket_qua.md](../sensitivity/ket_qua.md).

## 6. Độ phổ biến và vì sao so khớp là kết quả chính

Nhãn success và failure phụ thuộc vào thứ hạng tổng review trong năm và tỷ lệ positive. Vì vậy kiểm soát tổng review không phải là kiểm soát một biến độc lập. Khi bỏ kiểm soát độ phổ biến, hệ số giờ chơi và số review của người viết đảo dấu (giờ chơi +1,44 trên thang log; người viết −0,87). Điều này cho thấy độ phổ biến là confounder mạnh, và các so sánh thô không đáng tin.

So khớp theo tầng giải quyết điều này bằng cách chỉ so sánh trong cùng mức phổ biến. Đối tượng ước lượng vì vậy được ghi rõ: đây không phải hiệu ứng tổng thể của việc game thành công.

## 7. Hạn chế

- **Tương quan, không phải nhân quả.** Game success có review ngắn hơn không có nghĩa viết review ngắn làm game thành công.
- **Số vote hữu ích phụ thuộc thời gian.** Review cũ có nhiều thời gian nhận vote hơn. Mô hình chưa kiểm soát tuổi review.
- **Kết luận về số review người viết chưa ổn định** qua các phương pháp.
- **Chỉ 200 review gần nhất mỗi game** (bộ lọc `recent`), nên kết quả phản ánh review gần đây.
- **Thiên lệch sống sót:** chỉ có game còn trên Steam tại thời điểm thu thập.
- **Giờ chơi** chỉ là thời gian được Steam ghi nhận.
