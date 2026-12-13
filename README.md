# webmining-steam

Đồ án môn Web Mining của nhóm 22: khai phá dữ liệu công khai của nền tảng Steam để tìm hiểu điều gì phân biệt game thành công với game không thành công, và có thể dự đoán điều đó từ thông tin lúc ra mắt hay không.

**Dữ liệu.** Dự án thu thập metadata và review của mọi game đã phát hành trên Steam tính đến ngày 21/11/2026, gồm 139.486 game. Nguồn là Steam Web API (danh sách ứng dụng, thông tin cửa hàng, review người dùng) và SteamSpy (số liệu ước lượng về người chơi, thời gian chơi, giá và thẻ tag). Dữ liệu raw nằm trong `data/raw/` và không đưa lên repo.

**Nhãn thành công.** Một game được gán nhãn khi có ít nhất 30 review. Game thành công khi nằm trong nhóm phổ biến nhất của năm phát hành (phân vị trên 0,75) và tỷ lệ review tích cực có cận dưới Wilson từ 0,80 trở lên. Game thất bại khi nằm trong nhóm ít phổ biến nhất (phân vị dưới 0,25) hoặc tỷ lệ review tích cực dưới 0,50. Có 29.148 game đủ điều kiện nhãn; trong đó 4.889 game thành công và 8.056 game thất bại, tổng 12.945 game, là nhóm dùng cho học máy. Số còn lại thuộc nhóm trung gian, không đưa vào so sánh chính. Các ngưỡng này được kiểm tra độ nhạy bằng 12 định nghĩa nhãn khác nhau.

**Năm hướng phân tích.**
1. **Mạng thể loại và tag:** xây đồ thị đồng xuất hiện, tìm cụm và so sánh tỷ lệ thành công giữa các cụm.
2. **Văn bản review:** từ khóa, chủ đề (NMF), cảm xúc (VADER) và mô hình có giám sát, trên các review tiếng Anh của nhóm thành công và thất bại.
3. **Hành vi người chơi:** thời gian chơi, độ dài review và số vote hữu ích, so sánh có kiểm soát năm phát hành và độ phổ biến.
4. **Học máy:** dự đoán nhãn từ đặc trưng lúc ra mắt, so sánh ba mô hình với hai cơ sở, kèm độ quan trọng đặc trưng, kiểm tra độ bền và dashboard Streamlit.
5. **Đề xuất phương pháp:** thêm lịch sử nhà phát hành theo thời gian vào mô hình hướng 4, với kiểm tra không dùng thông tin tương lai và placebo.

**Nguyên tắc.** Mọi số trong báo cáo đều được sinh từ file đầu ra và kiểm tra tự động. Biến tích lũy sau ra mắt (số tag, số người chơi, review, thống kê từ review) không được dùng để dự đoán. Tập test theo thời gian không được dùng để chọn siêu tham số hay mô hình; siêu tham số được chọn bằng CV trên tập train.

Mô tả đầy đủ đề tài: [notebooks/GIOI_THIEU.md](notebooks/GIOI_THIEU.md).

## Tiến độ từng hướng

| Hướng | Nội dung | Ghi chú | Notebook |
|---|---|---|---|
| 1 | Cấu trúc thể loại và tag (mạng đồng xuất hiện) | xong | [I_NETWORK.md](notebooks/I_NETWORK.md) |
| 2 | Khai phá văn bản review | chờ hai thành viên điền nhãn chủ đề và mã hóa lỗi VADER | [II_TEXT.md](notebooks/II_TEXT.md) |
| 3 | Hành vi người chơi trong review | xong | [III_BEHAVIOUR.md](notebooks/III_BEHAVIOUR.md) |
| 4 | Học máy dự đoán nhãn từ metadata và dashboard | xong, chưa kiểm tra dashboard trên trình duyệt | [IV_ML.md](notebooks/IV_ML.md) |
| 5 | Đề xuất: lịch sử nhà phát hành theo thời gian | xong | [V_DE_XUAT.md](notebooks/V_DE_XUAT.md) |

Báo cáo tiến độ gửi giảng viên: [report/Group22_ProgressReport.pdf](report/Group22_ProgressReport.pdf) (mới cập nhật hướng 1–3).

## Cài đặt

Cần khóa Steam Web API trong `.env` (xem `.env.example`). Không chia sẻ file `.env`.

## Thứ tự chạy

Chạy từ thư mục gốc dự án. Mỗi bước phụ thuộc vào bước trước, nên chạy theo thứ tự.

**Thu thập và chuẩn bị dữ liệu**

1. `python3 scripts/setup_env.py`: kiểm tra và cài môi trường.
2. `uv run python scripts/collect.py`: thu thập dữ liệu raw (chạy lại được).
3. `uv run python scripts/export_samples.py`: xuất mẫu dữ liệu.

**Hướng 1: mạng thể loại và tag**

4. `uv run python scripts/network/extract_network_data.py`
5. `uv run python scripts/network/analyze_network.py`

**Hướng 2: văn bản review**

6. `uv run python scripts/text/extract_reviews.py`
7. `uv run python scripts/text/analyze_text.py`
8. `uv run python scripts/text/supervised_baseline.py`
9. `uv run python scripts/text/robustness_text.py`
10. `uv run python scripts/text/make_human_tasks.py`: tài liệu để hai thành viên đặt tên chủ đề và mã hóa lỗi VADER. Sau khi họ điền `data/processed/text/human/`, chạy `uv run python scripts/text/score_human_tasks.py` để tính độ đồng thuận.

**Hướng 3: hành vi người chơi**

11. `uv run python scripts/behaviour/extract_behaviour.py`
12. `uv run python scripts/behaviour/analyze_behaviour.py`

**Độ nhạy với định nghĩa nhãn (dùng chung hướng 1–3)**

13. `uv run python scripts/sensitivity/build_union.py`
14. `uv run python scripts/sensitivity/run_sensitivity.py`
15. `uv run python scripts/sensitivity/report_sensitivity.py`

**Hướng 4: học máy**

16. `uv run python scripts/ml/extract_raw_fields.py`: discount và cờ nền tảng từ raw.
17. `uv run python scripts/ml/extract_features.py`: bảng đặc trưng.
18. `uv run python scripts/ml/make_splits.py`: chia train/test theo năm và nhóm.
19. `uv run python scripts/ml/baseline/train.py`: hai mô hình cơ sở.
20. `uv run python scripts/ml/logreg/train.py`
21. `uv run python scripts/ml/random_forest/train.py`
22. `uv run python scripts/ml/gradient_boosting/train.py`
23. `uv run python scripts/ml/compare.py`: bảng so sánh.
24. `uv run python scripts/ml/importance.py`: độ quan trọng đặc trưng.
25. `uv run python scripts/ml/robustness.py`: độ bền.
26. `uv run streamlit run scripts/ml/dashboard.py`: dashboard (mở trên trình duyệt, không cần chạy trong script).

**Hướng 5: lịch sử nhà phát hành** (cần bước 16–22 đã xong)

27. `uv run python scripts/method/variables.py`: thống kê nhà phát hành và độ phủ.
28. `uv run python scripts/method/history.py`: đặc trưng lịch sử.
29. `uv run python scripts/method/cv.py`: CV trên train.
30. `uv run python scripts/method/experiment.py`: thực nghiệm chính trên tập test.
31. `uv run python scripts/method/sensitivity.py`: độ nhạy, độ quan trọng, Brier.
32. `uv run python scripts/method/report.py`: sinh `report/method/ket_qua.md`.

**Báo cáo và kiểm thử**

33. `uv run python scripts/report/collect_headline.py`: số liệu chính cho kiểm tra báo cáo.
34. `uv run pytest -q`: toàn bộ kiểm thử, gồm kiểm tra số liệu trong notebook và báo cáo.

Tham số nằm trong `configs/default.yaml`.

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `src/webmining/` | mã thư viện: `network/`, `text/`, `behaviour/`, `sensitivity/`, `ml/`, `method/` |
| `scripts/` | các script chạy từng bước, chia theo hướng |
| `tests/` | kiểm thử, chia theo hướng và kiểm tra số liệu báo cáo |
| `notebooks/` | báo cáo từng hướng (I–V) và mô tả đề tài |
| `data/raw/` | dữ liệu gốc Steam và SteamSpy (không đưa lên repo) |
| `data/processed/` | bảng trung gian và kết quả phân tích |
| `report/` | báo cáo và biểu đồ từng hướng, mẫu dữ liệu raw |
