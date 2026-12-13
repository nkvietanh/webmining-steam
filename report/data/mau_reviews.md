# Mẫu bảng reviews (GetAppReviews)

Mỗi mẫu là một review, lấy ngẫu nhiên từ một trang review khác nhau. Trường `app_id` được thêm vào để biết review thuộc game nào.

- Tổng số mục trong nguồn: 193,120
- Số mẫu trong file này: 3
- Seed lấy mẫu: 42
- Giá trị dài hơn 200 ký tự được cắt ngắn.

## Giải thích các trường

Chỉ liệt kê các trường có trong các mẫu bên dưới. Trường lồng nhau dùng dấu chấm.

| Trường | Ý nghĩa |
|---|---|
| app_id | Mã app mà review thuộc về (do script thêm vào để nối bảng). |
| recommendationid | Mã định danh của review. |
| author.num_reviews | Số review mà người viết đã đăng trên Steam. |
| author.playtime_forever | Tổng thời gian đã chơi game, tính đến lúc lấy dữ liệu, đơn vị phút. |
| author.playtime_last_two_weeks | Thời gian chơi trong 2 tuần gần nhất, đơn vị phút. |
| author.playtime_at_review | Thời gian đã chơi tại thời điểm viết review, đơn vị phút. |
| author.last_played | Lần chơi gần nhất, Unix time (giây). |
| language | Nhãn ngôn ngữ do API gắn. Không đáng tin, cần nhận diện lại từ nội dung. |
| review | Nội dung review (văn bản thô, có thể chứa BBCode hoặc URL). |
| timestamp_created | Thời điểm tạo review, Unix time (giây). |
| timestamp_updated | Thời điểm sửa review gần nhất, Unix time (giây). |
| voted_up | true nếu khuyến nghị game (positive), false nếu không (negative). |
| votes_up | Số người bấm 'hữu ích' cho review. |
| votes_funny | Số người bấm 'hài hước' cho review. |
| weighted_vote_score | Điểm hữu ích có trọng số của Steam, từ 0 đến 1. Dùng để xếp hạng review. |
| comment_count | Số bình luận dưới review. |
| steam_purchase | true nếu người viết mua game trên Steam. |
| received_for_free | true nếu người viết nhận game miễn phí (ví dụ key tặng). |
| written_during_early_access | true nếu review được viết khi game còn Truy cập sớm. |
| primarily_steam_deck | true nếu người viết chủ yếu chơi trên Steam Deck. |
| refunded | true nếu người viết đã được hoàn tiền cho game. |

## Mẫu 1

Nguồn: `1791410/p001.json.gz`

| Trường | Giá trị |
|---|---|
| app_id | 1791410 |
| recommendationid | 108349559 |
| author.num_reviews | 13 |
| author.playtime_forever | 88 |
| author.playtime_last_two_weeks | 0 |
| author.playtime_at_review | 88 |
| author.last_played | 1641507283 |
| language | english |
| review | You build a sect. |
| timestamp_created | 1642625170 |
| timestamp_updated | 1642625170 |
| voted_up | true |
| votes_up | 0 |
| votes_funny | 0 |
| weighted_vote_score | 0.4790419042110443 |
| comment_count | 0 |
| steam_purchase | true |
| received_for_free | false |
| written_during_early_access | false |
| primarily_steam_deck | false |
| refunded | false |

## Mẫu 2

Nguồn: `214170/p001.json.gz`

| Trường | Giá trị |
|---|---|
| app_id | 214170 |
| recommendationid | 238015413 |
| author.num_reviews | 12 |
| author.playtime_forever | 4232 |
| author.playtime_last_two_weeks | 0 |
| author.playtime_at_review | 4232 |
| author.last_played | 1791674695 |
| language | english |
| review | [h3] A few tips: [/h3] ⏎ choose any class you like - there are no class-based restrictions on skills or abilities in the game, ⏎ buy or scavenge for chicken meat - it’s cheap and very useful for mages… |
| timestamp_created | 1792327082 |
| timestamp_updated | 1792669648 |
| voted_up | true |
| votes_up | 7 |
| votes_funny | 0 |
| weighted_vote_score | 0.6311923265457153 |
| comment_count | 0 |
| steam_purchase | true |
| received_for_free | false |
| written_during_early_access | false |
| primarily_steam_deck | false |
| refunded | false |

## Mẫu 3

Nguồn: `2149000/p001.json.gz`

| Trường | Giá trị |
|---|---|
| app_id | 2149000 |
| recommendationid | 124981433 |
| author.num_reviews | 20 |
| author.playtime_forever | 19 |
| author.playtime_last_two_weeks | 0 |
| author.playtime_at_review | 19 |
| author.last_played | 1667641258 |
| language | english |
| review | For $2 this game could give you hours of entertainment. ⏎  ⏎ Love how the UI looks, i think it's really unique but doesn't take anything away from the gameplay. Shooting feels solid and rewarding, the… |
| timestamp_created | 1667643895 |
| timestamp_updated | 1667643895 |
| voted_up | true |
| votes_up | 2 |
| votes_funny | 0 |
| weighted_vote_score | 0.5454545617103577 |
| comment_count | 0 |
| steam_purchase | true |
| received_for_free | false |
| written_during_early_access | false |
| primarily_steam_deck | false |
| refunded | false |
