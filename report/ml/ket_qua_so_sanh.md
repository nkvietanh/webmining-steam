# So sánh các mô hình trên tập test

File này do `src/webmining/ml/compare.py` sinh ra. Không sửa tay.

Ngưỡng 0,5. Khoảng tin cậy 95% bằng bootstrap theo game trên tập test.

| Mô hình | AUC | KTC AUC | F1 | KTC F1 | Độ chính xác | KTC độ chính xác |
|---|---|---|---|---|---|---|
| Cơ sở: tỷ lệ train | 0,500 | [0,500; 0,500] | 0,000 | [0,000; 0,000] | 0,613 | [0,601; 0,624] |
| Cơ sở: chỉ năm | 0,498 | [0,484; 0,513] | 0,000 | [0,000; 0,000] | 0,613 | [0,601; 0,624] |
| Hồi quy logistic | 0,718 | [0,704; 0,730] | 0,516 | [0,495; 0,536] | 0,695 | [0,683; 0,706] |
| Rừng ngẫu nhiên | 0,716 | [0,702; 0,727] | 0,553 | [0,532; 0,570] | 0,697 | [0,685; 0,709] |
| Tăng cường gradient | 0,722 | [0,709; 0,735] | 0,583 | [0,565; 0,601] | 0,704 | [0,692; 0,715] |

Đọc bảng: một mô hình chỉ đáng kể nếu AUC hơn hẳn cơ sở "chỉ năm", và khoảng tin cậy không chồng lên cơ sở. Phần 6 kiểm tra điều này bằng so sánh ghép cặp.
