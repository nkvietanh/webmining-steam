# Mẫu bảng store (metadata từ GetItems)

Mỗi file là metadata một app từ `IStoreBrowseService/GetItems`, nguyên gốc.

- Tổng số mục trong nguồn: 202,035
- Số mẫu trong file này: 3
- Seed lấy mẫu: 42
- Giá trị dài hơn 200 ký tự được cắt ngắn.

## Giải thích các trường

Chỉ liệt kê các trường có trong các mẫu bên dưới. Trường lồng nhau dùng dấu chấm.

| Trường | Ý nghĩa |
|---|---|
| item_type | Loại item. Với app Steam, 0 là app (game, DLC, phần mềm... phân biệt bằng `type`). |
| id | Mã app (trùng `appid`). |
| success | 1 nếu Steam trả về metadata thành công, 0 nếu lỗi. |
| visible | true nếu app hiển thị công khai trên store. |
| name | Tên game. |
| store_url_path | Đường dẫn trang store của app, ví dụ `app/10/CounterStrike`. |
| store_url_slug | Phần slug của tên trong URL trang store. |
| appid | Mã app trên Steam, khóa chính để nối với các bảng khác. |
| type | Loại app. Dự án dùng 0 là game, các giá trị khác là DLC, công cụ, phần mềm... theo Steam. |
| is_early_access | true nếu app đang ở chế độ Truy cập sớm (Early Access). |
| related_items.demo_appid | Mã app của bản demo liên kết với game này. |
| related_items.standalone_demo_appid | Mã app của bản demo đứng riêng. |
| related_items.demos | Danh sách demo liên kết (đối tượng gồm mã và tên). |
| related_items.standalone_demos | Danh sách demo đứng riêng. |
| categories.supported_player_categoryids | Mã chế độ chơi được hỗ trợ (ví dụ một người, nhiều người). Mã số, ý nghĩa chưa xác định. |
| categories.feature_categoryids | Mã tính năng (ví dụ thành tích, đám mây). Mã số, ý nghĩa chưa xác định. |
| categories.controller_categoryids | Mã hỗ trợ tay cầm (ví dụ đầy đủ, một phần). Mã số, ý nghĩa chưa xác định. |
| basic_info.short_description | Mô tả ngắn của game (một đoạn văn). |
| basic_info.publishers | Danh sách nhà phát hành: tên và `creator_clan_account_id`. |
| basic_info.developers | Danh sách nhà phát triển: tên và `creator_clan_account_id`. |
| basic_info.franchises | Danh sách thương hiệu (franchise) mà game thuộc về. |
| release.steam_release_date | Ngày phát hành trên Steam, dạng Unix time (giây từ 1970-01-01 UTC). |
| release.is_early_access | true nếu app đang Truy cập sớm (theo phần release). |
| platforms.windows | true nếu hỗ trợ Windows. |
| platforms.vr_support | Thông tin hỗ trợ VR, tách theo thiết bị (xem các trường con). |
| platforms.steam_deck_compat_category | Mã phân loại tương thích với Steam Deck. Mã số, ý nghĩa chưa xác định. |
| platforms.steam_os_compat_category | Mã phân loại tương thích với SteamOS. Mã số, ý nghĩa chưa xác định. |
| platforms.steam_frame_compat_category | Mã phân loại tương thích với Steam Frame. Mã số, ý nghĩa chưa xác định. |
| platforms.steam_machine_compat_category | Mã phân loại tương thích với Steam Machine. Mã số, ý nghĩa chưa xác định. |
| best_purchase_option.packageid | Mã gói của lựa chọn mua tốt nhất hiện tại. |
| best_purchase_option.purchase_option_name | Tên lựa chọn mua (ví dụ tên bản thường hoặc gói). |
| best_purchase_option.final_price_in_cents | Giá cuối (sau giảm) theo đơn vị cent của tiền tệ `cc`. |
| best_purchase_option.formatted_final_price | Giá cuối dạng chuỗi có ký hiệu tiền tệ, ví dụ `$9.99`. |
| best_purchase_option.user_can_purchase_as_gift | true nếu có thể mua làm quà tặng. |
| best_purchase_option.hide_discount_pct_for_compliance | true nếu ẩn phần trăm giảm vì quy định. |
| best_purchase_option.included_game_count | Số game có trong gói. |
| best_purchase_option.must_purchase_as_set | true nếu gói phải mua nguyên bộ. |
| best_purchase_option.package_group | Tên nhóm gói chứa lựa chọn mua này. |
| best_purchase_option.price_cannot_be_displayed_as_discount | true nếu giá không thể hiển thị dưới dạng phần trăm giảm. |
| purchase_options | Danh sách các lựa chọn mua (gói, phiên bản) của app. |
| is_free | true nếu app miễn phí (free to play hoặc không mất phí). |
| platforms.mac | true nếu hỗ trợ macOS. |

## Mẫu 1

Nguồn: `5084850.json.gz`

| Trường | Giá trị |
|---|---|
| item_type | 0 |
| id | 5084850 |
| success | 1 |
| visible | true |
| name | POMOLOGIA |
| store_url_path | app/5084850/POMOLOGIA |
| store_url_slug | POMOLOGIA |
| appid | 5084850 |
| type | 0 |
| is_early_access | true |
| related_items.demo_appid | [5178410] |
| related_items.standalone_demo_appid | [5178410] |
| related_items.demos | [{"appid": 5178410, "show_above_purchase": true}] |
| related_items.standalone_demos | [{"appid": 5178410, "show_above_purchase": true}] |
| categories.supported_player_categoryids | [2] |
| categories.feature_categoryids | [22, 66, 68, 74, 80, 62] |
| categories.controller_categoryids | [55, 56, 57, 58, 18] |
| basic_info.short_description | Collect 200 real-world fruits and combine their abilities in this deck-building match-3 puzzle. |
| basic_info.publishers | [{"name": "NT-Labo"}] |
| basic_info.developers | [{"name": "NT-Labo"}] |
| basic_info.franchises | [{"name": "POMOLOGIA"}] |
| release.steam_release_date | 1791551448 |
| release.is_early_access | true |
| platforms.windows | true |
| platforms.vr_support | {} |
| platforms.steam_deck_compat_category | 0 |
| platforms.steam_os_compat_category | 0 |
| platforms.steam_frame_compat_category | 0 |
| platforms.steam_machine_compat_category | 0 |
| best_purchase_option.packageid | 1761970 |
| best_purchase_option.purchase_option_name | ポモロジア |
| best_purchase_option.final_price_in_cents | 399 |
| best_purchase_option.formatted_final_price | $3.99 |
| best_purchase_option.user_can_purchase_as_gift | true |
| best_purchase_option.hide_discount_pct_for_compliance | false |
| best_purchase_option.included_game_count | 1 |
| best_purchase_option.must_purchase_as_set | false |
| best_purchase_option.package_group | default |
| best_purchase_option.price_cannot_be_displayed_as_discount | false |
| purchase_options | [{"packageid": 1761970, "purchase_option_name": "ポモロジア", "final_price_in_cents": "399", "formatted_final_price": "$3.99", "user_can_purchase_as_gift": true, "hide_discount_pct_for_compliance": false, … |

## Mẫu 2

Nguồn: `1709060.json.gz`

| Trường | Giá trị |
|---|---|
| item_type | 0 |
| id | 1709060 |
| success | 1 |
| visible | true |
| name | Secrets of the Lost Tomb |
| store_url_path | app/1709060/Secrets_of_the_Lost_Tomb |
| store_url_slug | Secrets_of_the_Lost_Tomb |
| appid | 1709060 |
| type | 0 |
| is_free | true |
| categories.supported_player_categoryids | [2, 1, 9, 38] |
| categories.feature_categoryids | [62] |
| basic_info.short_description | Explore a new world of twists and turns where you will be at the edge of your seat. Secrets of the Lost Tomb is an Egyptian-themed role-playing game with puzzles, first and third-person perspectives, … |
| basic_info.publishers | [{"name": "Theoreticle Games"}] |
| basic_info.developers | [{"name": "Pranav Pullabhotla"}, {"name": "Suhas Palwai"}, {"name": "Spandan Goel"}] |
| release.steam_release_date | 1633529989 |
| platforms.windows | true |
| platforms.mac | true |
| platforms.vr_support | {} |
| platforms.steam_deck_compat_category | 0 |
| platforms.steam_os_compat_category | 0 |
| platforms.steam_frame_compat_category | 0 |
| platforms.steam_machine_compat_category | 0 |

## Mẫu 3

Nguồn: `1156990.json.gz`

| Trường | Giá trị |
|---|---|
| item_type | 0 |
| id | 1156990 |
| success | 1 |
| visible | true |
| name | Return to Shironagasu Island |
| store_url_path | app/1156990/Return_to_Shironagasu_Island |
| store_url_slug | Return_to_Shironagasu_Island |
| appid | 1156990 |
| type | 0 |
| categories.supported_player_categoryids | [2] |
| categories.feature_categoryids | [22, 29, 23, 62] |
| basic_info.short_description | A mystery adventure game and visual novel set on solitary Shironagasu Island. Discover its secrets, solve its mysteries, and escape from the ominous island! |
| basic_info.publishers | [{"name": "TABINOMICHI"}] |
| basic_info.developers | [{"name": " ONIMUSHI Hyogo"}] |
| release.steam_release_date | 1583195953 |
| platforms.windows | true |
| platforms.mac | true |
| platforms.vr_support | {} |
| platforms.steam_deck_compat_category | 3 |
| platforms.steam_os_compat_category | 2 |
| platforms.steam_frame_compat_category | 0 |
| platforms.steam_machine_compat_category | 3 |
| best_purchase_option.packageid | 394572 |
| best_purchase_option.purchase_option_name | Return to Shironagasu Island |
| best_purchase_option.final_price_in_cents | 499 |
| best_purchase_option.formatted_final_price | $4.99 |
| best_purchase_option.user_can_purchase_as_gift | true |
| best_purchase_option.hide_discount_pct_for_compliance | false |
| best_purchase_option.included_game_count | 1 |
| best_purchase_option.must_purchase_as_set | false |
| best_purchase_option.package_group | default |
| best_purchase_option.price_cannot_be_displayed_as_discount | false |
| purchase_options | [{"packageid": 394572, "purchase_option_name": "Return to Shironagasu Island", "final_price_in_cents": "499", "formatted_final_price": "$4.99", "user_can_purchase_as_gift": true, "hide_discount_pct_fo… |
