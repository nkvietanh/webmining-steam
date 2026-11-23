# webmining-steam

Phân tích thị trường Steam qua metadata game và review người chơi (môn Web Mining). Mô tả đề tài: [notebooks/GIOI_THIEU.md](notebooks/GIOI_THIEU.md).

Tiến độ từng hướng: [I_NETWORK.md](notebooks/I_NETWORK.md) (hướng 1), [II_TEXT.md](notebooks/II_TEXT.md) (hướng 2), [III_BEHAVIOUR.md](notebooks/III_BEHAVIOUR.md) (hướng 3).

## Cài đặt

Cần khóa Steam Web API trong `.env` (xem `.env.example`). Không chia sẻ file `.env`.

## Thứ tự chạy

Chạy từ thư mục gốc dự án.

1. `python3 scripts/setup_env.py`: cài môi trường và kiểm thử.
2. `uv run python scripts/collect.py`: thu thập dữ liệu raw (chạy lại được).
3. `uv run python scripts/export_samples.py`: xuất mẫu dữ liệu.
4. `uv run python scripts/network/extract_network_data.py`: bảng trung gian hướng 1.
5. `uv run python scripts/network/analyze_network.py`: phân tích hướng 1.
6. `uv run python scripts/text/extract_reviews.py`: review nhóm success/failure, làm sạch, nhận diện ngôn ngữ.
7. `uv run python scripts/text/analyze_text.py`: từ khóa, chủ đề, VADER.
8. `uv run python scripts/text/supervised_baseline.py`: baseline học có giám sát.
9. `uv run python scripts/text/robustness_text.py`: kiểm chứng độ bền hướng 2.
10. `uv run python scripts/text/make_human_tasks.py`: tài liệu để hai thành viên đặt tên chủ đề và mã hóa lỗi VADER.
11. `uv run python scripts/behaviour/extract_behaviour.py`: trường hành vi của review.
12. `uv run python scripts/behaviour/analyze_behaviour.py`: phân tích hướng 3.
13. `uv run python scripts/sensitivity/build_union.py`: tập review cho kiểm tra độ nhạy.
14. `uv run python scripts/sensitivity/run_sensitivity.py`: chạy lại kết luận với 12 định nghĩa nhãn.
15. `uv run python scripts/sensitivity/report_sensitivity.py`: báo cáo độ nhạy.
16. `uv run python scripts/report/collect_headline.py`: số liệu chính cho kiểm tra báo cáo.
17. `uv run pytest -q`: kiểm thử.

Sau khi hai thành viên điền `data/processed/text/human/`, chạy `uv run python scripts/text/score_human_tasks.py` để tính độ đồng thuận.

Tham số nằm trong `configs/default.yaml`.

## Kết quả

| Thư mục | Nội dung |
|---|---|
| `data/raw/` | dữ liệu gốc Steam và SteamSpy (không đưa lên repo) |
| `data/processed/` | bảng trung gian và kết quả phân tích |
| `report/network/`, `report/text/`, `report/behaviour/` | báo cáo và biểu đồ từng hướng |
| `report/sensitivity/` | độ nhạy với định nghĩa nhãn |
| `report/data/` | mẫu dữ liệu raw |
