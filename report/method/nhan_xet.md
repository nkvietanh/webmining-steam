# Hướng 5: đề xuất phương pháp và nhận xét tổng hợp

Viết tay. Mọi số trong file này đối chiếu với các file trong `data/processed/method/` và `data/processed/ml/`; bài kiểm tra `tests/report/test_numbers.py` kiểm tra điều đó. Chi tiết từng bước nằm ở [notebooks/V_DE_XUAT.md](../../notebooks/V_DE_XUAT.md).

## Bài toán

Dự đoán nhãn success/failure của game ngay lúc ra mắt, chỉ dùng thông tin có sẵn khi đó: metadata và lịch sử của nhà phát hành tính đến năm ra mắt. Các biến tích lũy sau ra mắt (số tag, số lượt chơi, số review và mọi thống kê từ review) bị loại, như ở hướng 4.

## Phương pháp đề xuất

Thêm ba đặc trưng lịch sử vào mô hình tăng cường gradient của hướng 4: tỷ lệ success đã làm trơn của các game cùng nhà phát hành phát hành trước năm `y − 1`, số game lịch sử, và cờ "không có lịch sử". Công thức `(k·p₀ + S) / (k + N)` với `k = 5`, `p₀` là tỷ lệ success của train. Lịch sử không bao giờ dùng nhãn cùng năm hoặc tương lai; kiểm thử riêng bảo đảm điều này.

Cơ sở so sánh: chính mô hình hướng 4 (cùng đặc trưng, cùng siêu tham số), và cơ sở chỉ năm phát hành.

## Kết quả chính

- **Trên tập test theo thời gian (6.213 game), đề xuất đạt AUC 0,781, so với 0,722 của hướng 4.** Hiệu ghép cặp là 0,058, KTC 95% [0,051; 0,066]. Quy tắc đặt trước (cận dưới > 0) được đáp ứng.
- **So với cơ sở chỉ năm** (AUC 0,498), hiệu là 0,283, KTC [0,263; 0,300].
- **Mức tăng đặc hiệu cho thông tin nhà phát hành.** Placebo, gán ngẫu nhiên nhà phát hành và huấn luyện lại đúng như đề xuất, cho hiệu −0,003, KTC [−0,006; 0,001].
- **Mức tăng tập trung ở nhóm có lịch sử.** Nhóm 2.108 game có lịch sử đạt AUC 0,857 so với 0,728, hiệu 0,129, KTC [0,107; 0,149].
- **Đề xuất dự đoán xác suất tốt hơn.** Brier 0,180, so với 0,204 của hướng 4.
- **Kết luận ổn định qua độ nhạy.** Hiệu dương ở mọi biến thể (`k` ∈ {1, 5, 20}; `L` ∈ {0, 1, 2}; tên nhà phát hành nguyên bản). Dao động từ 0,047 đến 0,073.

## Nhóm không có lịch sử

Có một hiệu nhỏ, 0,009 với KTC [0,003; 0,014], ở 4.105 game không có lịch sử. Nguyên nhân được kiểm tra: cờ "không có lịch sử" một mình tái tạo gần đủ hiệu này (0,010, KTC [0,006; 0,014]). Lý do là game không có lịch sử thường là nhà phát hành mới, với tỷ lệ success thấp hơn hẳn: 0,316 trên test so với 0,526 của nhóm có lịch sử. Với game không có nhà phát hành, tỷ lệ success chỉ là 0,134. Đây là thông tin có sẵn khi ra mắt, nhưng không phải lịch sử thành công.

## Liên hệ với hướng 1 đến 4

- **Hướng 4:** nhà phát hành là nguồn tín hiệu mà hướng 4 chưa khai thác. Mô hình hướng 4 không biết nhà phát hành mới hay cũ.
- **Hướng 4 (đặc trưng quan trọng):** giá vẫn là đặc trưng có tác động lớn nhất trong hướng 4 (0,179), nhưng khi thêm lịch sử nhà phát hành, mức này giảm xuống 0,095. Lịch sử nhà phát hành là đặc trưng quan trọng nhất (0,116). Tín hiệu giá và nhà phát hành có vẻ trùng nhau một phần, nhưng đây là giả thuyết chưa kiểm chứng.
- **Hướng 1 và 3:** không đưa thêm đặc trưng nào. Hướng 3 đã cho thấy các biến review có liên hệ với nhãn nhưng không dùng được để dự đoán.

## Hạn chế

- **Độ phủ thấp.** Chỉ 34% game tập test (2.108/6.213) có lịch sử nhà phát hành. Hiệu trung bình trên toàn tập test (0,058) phụ thuộc vào tỷ lệ này.
- **Thời điểm của nhãn.** Nhãn của game cũ được tính từ số review thu thập đến 2026, không phải đến năm game đó phát hành. Lịch sử vì vậy dựa trên thông tin về sau một phần. Khi lùi cửa sổ xa hơn (`L = 2`), hiệu giảm xuống 0,047 nhưng vẫn dương.
- **Kết quả phụ thuộc vào cửa sổ lùi.** `L = 0` cho hiệu lớn hơn (0,073), nhưng dùng nhãn cùng năm nên không được chọn làm mặc định.
- **Nhà phát hành mới không có lợi.** Với nhóm không có lịch sử, mức tăng gần như hoàn toàn đến từ cờ "mới", không từ lịch sử thành công.
- **CV trên train không mô phỏng đúng dự đoán theo thời gian.** AUC CV không có lịch sử (0,808) cao hơn test (0,722), nên hiệu CV 0,037 không dùng để kết luận; kết luận dựa trên tập test.
- **Một lần đánh giá trên test, một mô hình.** Chỉ có một lần chạy chính trên tập test. Kết quả không kiểm chứng qua nhiều mô hình khác.

## Kết luận

Lịch sử nhà phát hành là nguồn tín hiệu có ích, chưa được khai thác ở hướng 4. Trên tập test theo thời gian, nó nâng AUC từ 0,722 lên 0,781, với mức tăng đặc hiệu (placebo không tăng) và ổn định qua các biến thể độ nhạy. Mức tăng này tập trung vào 34% game có nhà phát hành đã từng ra game, và cần được báo cáo với giới hạn đó. Phần nhỏ còn lại ở nhóm nhà phát hành mới đến từ cờ "mới" chứ không phải từ lịch sử thành công.
