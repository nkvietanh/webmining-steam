# Hướng 4: nhận xét tổng hợp

Viết tay. Mọi số trong file này đối chiếu với các file đầu ra trong `data/processed/ml/`; bài kiểm tra `tests/report/test_numbers.py` kiểm tra điều đó. Chi tiết từng bước nằm ở [notebooks/IV_ML.md](../../notebooks/IV_ML.md).

## Câu hỏi

Có thể dự đoán nhãn thành công của game (success hoặc failure) từ metadata, giá, thể loại và số liệu SteamSpy không? Biến tích lũy sau ra mắt (số tag, số lượt chơi, số review, mọi thống kê từ review) bị loại khỏi mô hình.

## Kết quả chính

- **Mô hình hơn cơ sở rõ rệt.** Trên tập test (6.213 game, tỷ lệ success 0,387), cơ sở "chỉ năm phát hành" có AUC 0,498. Ba mô hình đạt AUC 0,716–0,722, và khoảng tin cậy thấp nhất (0,702) cao hơn cận trên của cơ sở (0,513).
- **Ba mô hình ngang nhau về AUC.** Tăng cường gradient 0,722 [0,709; 0,735], hồi quy logistic 0,718 [0,704; 0,730], rừng ngẫu nhiên 0,716 [0,702; 0,727]. Khoảng tin cậy chồng nhau, nên không chọn được mô hình tốt nhất về thứ hạng.
- **Phân loại ở ngưỡng 0,5 còn yếu.** F1 từ 0,516 đến 0,583. Độ chính xác từ 0,695 đến 0,704, so với 0,613 của việc luôn đoán lớp đa số (failure).
- **Giá là đặc trưng quan trọng nhất.** Xáo trộn giá làm AUC giảm 0,1793. Các nhóm còn lại: giảm giá 0,0348, thể loại (21 cột, xáo cùng lúc) 0,0163, Mac 0,0155. Năm phát hành và cờ thiếu giá không đóng góp.
- **Tỷ lệ success tăng đều theo giá.** Game miễn phí 0,148; dưới 5 USD 0,203; 5–10 USD 0,320; 10–20 USD 0,514; từ 20 USD trở lên 0,715 (12.577 game có giá).

## Độ bền

- Với nhãn mặc định, mô hình hơn cơ sở "chỉ năm" 0,224 (KTC 0,205 đến 0,241). Hiệu này dương ở cả sáu biến thể của quần thể labelled (ngưỡng Wilson 0,75–0,85; hai thứ tự ưu tiên cho kết quả giống hệt nhau): AUC từ 0,716 đến 0,728.
- Với nhóm game có ít nhất 50 review, AUC là 0,640 và hiệu là 0,151 (KTC 0,116 đến 0,188).
- Các biến thể quần thể "eligible" cho AUC 0,645–0,674, nhưng tập nhãn lệch mạnh: 11.147 success so với 1.559 failure ở ngưỡng 0,80. Tỷ lệ success trên test là 0,92–0,96. Các biến thể này đo một bài toán khác, không so sánh trực tiếp với nhãn chính.

## Liên hệ với hướng 1 và 3

- **Hướng 1 (thể loại và tag):** các cụm tag có tỷ lệ success từ 0,153 đến 0,201, so với nền 0,176. Nhóm thể loại trong mô hình có mức giảm AUC 0,0163. Cả hai cho thấy cấu trúc thể loại có tín hiệu, nhưng khiêm tốn so với giá.
- **Hướng 3 (hành vi người chơi):** số từ của review (hiệu −0,304) và số vote hữu ích (hiệu −0,503) khác nhau giữa nhóm success và failure khi so khớp theo năm và độ phổ biến. Tuy nhiên đây là biến sau ra mắt, và nhãn được tính từ chính số review. Chúng không được đưa vào mô hình.

## Hạn chế

- **Giá là giá hiện tại tại thời điểm thu thập**, không phải giá lúc ra mắt. Mối liên hệ giữa giá và success là quan hệ thống kê, không phải nhân quả.
- **Kết quả phụ thuộc định nghĩa nhãn.** AUC dao động từ khoảng 0,64 đến 0,73 khi đổi quần thể xếp hạng hoặc tập con. Không nên báo cáo một con số duy nhất.
- **Một mô hình thử một lần trên test.** Không có tập validation thứ hai để kiểm tra lại lựa chọn siêu tham số.
- **Dashboard chưa được kiểm tra bằng mắt** trên trình duyệt; chỉ kiểm tra bằng `AppTest`.

## Kết luận

Metadata có sẵn lúc ra mắt dự đoán được nhãn thành công ở mức vừa phải, với AUC khoảng 0,72 trên tập test theo thời gian. Mô hình hơn hẳn cơ sở chỉ dùng năm phát hành, và kết luận này giữ qua các kiểm tra độ bền. Phần lớn tín hiệu đến từ giá. Thể loại có đóng góp nhỏ, khớp với kết quả hướng 1. Các biến hành vi review của hướng 3 có liên hệ với nhãn nhưng không dùng được để dự đoán, vì chúng xuất hiện sau khi nhãn đã được xác định.
