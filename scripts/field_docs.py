"""Mô tả ý nghĩa các trường dữ liệu raw (đã làm phẳng bằng dấu chấm).

Dùng bởi scripts/export_samples.py để ghi mục "Giải thích các trường" vào file mẫu.
Mã số không có bảng tra trong dữ liệu được ghi rõ là "mã số, ý nghĩa chưa xác định".
"""

from __future__ import annotations

# --- store: metadata từ IStoreBrowseService/GetItems ---------------------------
STORE: dict[str, str] = {
    "item_type": "Loại item. Với app Steam, 0 là app (game, DLC, phần mềm... phân biệt bằng `type`).",
    "id": "Mã app (trùng `appid`).",
    "appid": "Mã app trên Steam, khóa chính để nối với các bảng khác.",
    "success": "1 nếu Steam trả về metadata thành công, 0 nếu lỗi.",
    "visible": "true nếu app hiển thị công khai trên store.",
    "name": "Tên game.",
    "type": "Loại app. Dự án dùng 0 là game, các giá trị khác là DLC, công cụ, phần mềm... theo Steam.",
    "store_url_path": "Đường dẫn trang store của app, ví dụ `app/10/CounterStrike`.",
    "store_url_slug": "Phần slug của tên trong URL trang store.",
    "is_free": "true nếu app miễn phí (free to play hoặc không mất phí).",
    "is_coming_soon": "true nếu app chưa phát hành (sắp ra mắt).",
    "is_early_access": "true nếu app đang ở chế độ Truy cập sớm (Early Access).",
    "unlisted": "true nếu app không niêm yết công khai.",
    "unvailable_for_country_restriction": (
        "true nếu app bị hạn chế theo quốc gia. Tên trường trong dữ liệu gốc viết thiếu chữ `a`."
    ),
    "purchase_notes": "Ghi chú về việc mua app, nếu có.",
    "purchase_options": "Danh sách các lựa chọn mua (gói, phiên bản) của app.",
    "package_groups": "Nhóm gói bán của app (các gói và cách hiển thị).",
    "content_descriptorids": (
        "Danh sách mã mô tả nội dung (ví dụ bạo lực, khỏa thân). Mã số, ý nghĩa chưa xác định."
    ),
    "related_items.demo_appid": "Mã app của bản demo liên kết với game này.",
    "related_items.standalone_demo_appid": "Mã app của bản demo đứng riêng.",
    "related_items.demos": "Danh sách demo liên kết (đối tượng gồm mã và tên).",
    "related_items.standalone_demos": "Danh sách demo đứng riêng.",
    "related_items.playtests": "Danh sách bản playtest liên kết.",
    "related_items.parent_appid": "Mã app cha nếu app này là phụ thuộc (ví dụ DLC hoặc công cụ).",
    "related_items.provides_engine_appid": "Mã app của công cụ/engine mà game cung cấp.",
    "categories.supported_player_categoryids": (
        "Mã chế độ chơi được hỗ trợ (ví dụ một người, nhiều người). Mã số, ý nghĩa chưa xác định."
    ),
    "categories.feature_categoryids": (
        "Mã tính năng (ví dụ thành tích, đám mây). Mã số, ý nghĩa chưa xác định."
    ),
    "categories.controller_categoryids": (
        "Mã hỗ trợ tay cầm (ví dụ đầy đủ, một phần). Mã số, ý nghĩa chưa xác định."
    ),
    "basic_info.short_description": "Mô tả ngắn của game (một đoạn văn).",
    "basic_info.publishers": "Danh sách nhà phát hành: tên và `creator_clan_account_id`.",
    "basic_info.developers": "Danh sách nhà phát triển: tên và `creator_clan_account_id`.",
    "basic_info.franchises": "Danh sách thương hiệu (franchise) mà game thuộc về.",
    "basic_info.first_franchise_clan_account_id": "Mã tài khoản của thương hiệu đầu tiên.",
    "basic_info.featured_creator_home_clan_account_ids": (
        "Mã tài khoản của các nhà sáng tạo được nổi bật trên trang game."
    ),
    "basic_info.capsule_headline": "Tiêu đề in trên ảnh bìa (capsule) của game.",
    "release.steam_release_date": "Ngày phát hành trên Steam, dạng Unix time (giây từ 1970-01-01 UTC).",
    "release.original_release_date": "Ngày phát hành gốc, dạng chuỗi hiển thị.",
    "release.original_steam_release_date": "Ngày phát hành gốc trên Steam, dạng Unix time.",
    "release.mac_release_date": "Ngày phát hành bản Mac, dạng Unix time.",
    "release.is_coming_soon": "true nếu app sắp ra mắt (theo phần release).",
    "release.coming_soon_display": "Cách hiển thị trạng thái sắp ra mắt trên store.",
    "release.custom_release_date_message": "Thông báo ngày phát hành tùy chỉnh (ví dụ 'Coming Q3').",
    "release.is_early_access": "true nếu app đang Truy cập sớm (theo phần release).",
    "release.release_from_early_access_date": "Ngày dự kiến rời chế độ Truy cập sớm, dạng Unix time.",
    "release.release_from_early_access_style": "Kiểu hiển thị ngày rời Truy cập sớm.",
    "platforms.windows": "true nếu hỗ trợ Windows.",
    "platforms.mac": "true nếu hỗ trợ macOS.",
    "platforms.steamos_linux": "true nếu hỗ trợ Linux/SteamOS.",
    "platforms.vr_support": "Thông tin hỗ trợ VR, tách theo thiết bị (xem các trường con).",
    "platforms.vr_support.vrhmd": "true nếu hỗ trợ tai nghe VR nói chung.",
    "platforms.vr_support.vrhmd_only": "true nếu chỉ chơi được bằng tai nghe VR.",
    "platforms.vr_support.oculus_rift": "true nếu hỗ trợ Oculus Rift.",
    "platforms.vr_support.windows_mr": "true nếu hỗ trợ Windows Mixed Reality.",
    "platforms.vr_support.valve_index": "true nếu hỗ trợ Valve Index.",
    "platforms.vr_support.htc_vive": "true nếu hỗ trợ HTC Vive.",
    "platforms.vr_support.show_optional_vr_mode_notice": "true nếu hiển thị thông báo chế độ VR tùy chọn.",
    "platforms.steam_deck_compat_category": (
        "Mã phân loại tương thích với Steam Deck. Mã số, ý nghĩa chưa xác định."
    ),
    "platforms.steam_os_compat_category": (
        "Mã phân loại tương thích với SteamOS. Mã số, ý nghĩa chưa xác định."
    ),
    "platforms.steam_frame_compat_category": (
        "Mã phân loại tương thích với Steam Frame. Mã số, ý nghĩa chưa xác định."
    ),
    "platforms.steam_machine_compat_category": (
        "Mã phân loại tương thích với Steam Machine. Mã số, ý nghĩa chưa xác định."
    ),
    "best_purchase_option.packageid": "Mã gói của lựa chọn mua tốt nhất hiện tại.",
    "best_purchase_option.purchase_option_name": "Tên lựa chọn mua (ví dụ tên bản thường hoặc gói).",
    "best_purchase_option.final_price_in_cents": "Giá cuối (sau giảm) theo đơn vị cent của tiền tệ `cc`.",
    "best_purchase_option.formatted_final_price": "Giá cuối dạng chuỗi có ký hiệu tiền tệ, ví dụ `$9.99`.",
    "best_purchase_option.original_price_in_cents": "Giá gốc trước giảm, theo cent.",
    "best_purchase_option.formatted_original_price": "Giá gốc dạng chuỗi có ký hiệu tiền tệ.",
    "best_purchase_option.discount_pct": "Phần trăm giảm giá hiện tại (0 nếu không giảm).",
    "best_purchase_option.active_discounts": "Danh sách đợt giảm giá đang áp dụng và thời hạn.",
    "best_purchase_option.user_can_purchase_as_gift": "true nếu có thể mua làm quà tặng.",
    "best_purchase_option.hide_discount_pct_for_compliance": "true nếu ẩn phần trăm giảm vì quy định.",
    "best_purchase_option.included_game_count": "Số game có trong gói.",
    "best_purchase_option.must_purchase_as_set": "true nếu gói phải mua nguyên bộ.",
    "best_purchase_option.package_group": "Tên nhóm gói chứa lựa chọn mua này.",
    "best_purchase_option.price_cannot_be_displayed_as_discount": (
        "true nếu giá không thể hiển thị dưới dạng phần trăm giảm."
    ),
    "best_purchase_option.free_with_master_sub_appid": (
        "Mã app của gói đăng ký nếu game được tặng kèm miễn phí khi có gói đó."
    ),
    "best_purchase_option.bundleid": "Mã gói combo (bundle), nếu lựa chọn mua là combo.",
    "best_purchase_option.bundle_discount_pct": "Phần trăm giảm của combo.",
    "best_purchase_option.price_before_bundle_discount": "Giá trước khi giảm combo, theo cent.",
    "best_purchase_option.formatted_price_before_bundle_discount": (
        "Giá trước giảm combo dạng chuỗi có ký hiệu tiền tệ."
    ),
    "best_purchase_option.combined_discount_pct": "Phần trăm giảm tổng hợp (giảm thường và combo).",
}

# --- steamspy: dữ liệu appdetails của SteamSpy ----------------------------------
STEAMSPY: dict[str, str] = {
    "appid": "Mã app trên Steam.",
    "name": "Tên game.",
    "developer": "Nhà phát triển (chuỗi, nhiều tên cách nhau bằng dấu phẩy).",
    "publisher": "Nhà phát hành (chuỗi).",
    "score_rank": "Thứ hạng theo điểm của SteamSpy, thường để trống.",
    "positive": "Số review tích cực (theo SteamSpy).",
    "negative": "Số review tiêu cực (theo SteamSpy).",
    "userscore": "Điểm do người dùng SteamSpy chấm, thường là 0.",
    "owners": "Ước lượng số chủ sở hữu, dạng khoảng, ví dụ `100,000 .. 200,000`.",
    "average_forever": "Thời gian chơi trung bình từ trước đến nay, đơn vị phút.",
    "average_2weeks": "Thời gian chơi trung bình trong 2 tuần gần nhất, đơn vị phút.",
    "median_forever": "Thời gian chơi trung vị từ trước đến nay, đơn vị phút.",
    "median_2weeks": "Thời gian chơi trung vị trong 2 tuần gần nhất, đơn vị phút.",
    "price": "Giá hiện tại, theo cent USD (999 nghĩa là 9,99 USD). 0 nghĩa là miễn phí.",
    "initialprice": "Giá gốc, theo cent USD.",
    "discount": "Phần trăm giảm giá hiện tại.",
    "ccu": "Số người chơi đồng thời cao nhất gần đây (ước lượng của SteamSpy).",
    "languages": "Danh sách ngôn ngữ hỗ trợ, cách nhau bằng dấu phẩy.",
    "genre": "Thể loại, cách nhau bằng dấu phẩy (ví dụ `Action, Indie`).",
    "tags": "Danh sách tag người dùng gắn cho game, dạng dict tag → số vote. Có thể rỗng.",
}

# --- reviews: review từ IUserReviewsService/GetAppReviews ------------------------
REVIEWS: dict[str, str] = {
    "app_id": "Mã app mà review thuộc về (do script thêm vào để nối bảng).",
    "recommendationid": "Mã định danh của review.",
    "author.num_reviews": "Số review mà người viết đã đăng trên Steam.",
    "author.playtime_forever": "Tổng thời gian đã chơi game, tính đến lúc lấy dữ liệu, đơn vị phút.",
    "author.playtime_last_two_weeks": "Thời gian chơi trong 2 tuần gần nhất, đơn vị phút.",
    "author.playtime_at_review": "Thời gian đã chơi tại thời điểm viết review, đơn vị phút.",
    "author.last_played": "Lần chơi gần nhất, Unix time (giây).",
    "author.deck_playtime_at_review": "Thời gian chơi trên Steam Deck tại thời điểm viết review, phút.",
    "language": "Nhãn ngôn ngữ do API gắn. Không đáng tin, cần nhận diện lại từ nội dung.",
    "review": "Nội dung review (văn bản thô, có thể chứa BBCode hoặc URL).",
    "timestamp_created": "Thời điểm tạo review, Unix time (giây).",
    "timestamp_updated": "Thời điểm sửa review gần nhất, Unix time (giây).",
    "voted_up": "true nếu khuyến nghị game (positive), false nếu không (negative).",
    "votes_up": "Số người bấm 'hữu ích' cho review.",
    "votes_funny": "Số người bấm 'hài hước' cho review.",
    "weighted_vote_score": "Điểm hữu ích có trọng số của Steam, từ 0 đến 1. Dùng để xếp hạng review.",
    "comment_count": "Số bình luận dưới review.",
    "steam_purchase": "true nếu người viết mua game trên Steam.",
    "received_for_free": "true nếu người viết nhận game miễn phí (ví dụ key tặng).",
    "written_during_early_access": "true nếu review được viết khi game còn Truy cập sớm.",
    "primarily_steam_deck": "true nếu người viết chủ yếu chơi trên Steam Deck.",
    "refunded": "true nếu người viết đã được hoàn tiền cho game.",
    "developer_response": "Phản hồi của nhà phát triển dưới review, nếu có.",
    "timestamp_dev_responded": "Thời điểm nhà phát triển phản hồi, Unix time (giây).",
    "hardware.os": "Hệ điều hành người viết khai báo (chỉ có ở một phần review).",
    "hardware.cpu_name": "Tên CPU người viết khai báo.",
    "hardware.adapter_description": "Tên card đồ họa người viết khai báo.",
    "hardware.system_ram": "Dung lượng RAM người viết khai báo.",
    "hardware.vram_size": "Dung lượng VRAM người viết khai báo.",
}

# Trường tag động: tags.<tên tag> là số vote của tag đó.
TAG_PREFIX = "tags."
TAG_DESCRIPTION = "Số vote người dùng SteamSpy gắn tag này cho game (tên tag nằm trong tên trường)."

SOURCES: dict[str, dict[str, str]] = {
    "store": STORE,
    "steamspy": STEAMSPY,
    "reviews": REVIEWS,
}

UNKNOWN = "Chưa có mô tả cho trường này."


def describe(source: str, field: str) -> str:
    """Trả về mô tả của một trường trong một nguồn dữ liệu."""
    docs = SOURCES.get(source, {})
    if field in docs:
        return docs[field]
    if source == "steamspy" and field.startswith(TAG_PREFIX):
        return TAG_DESCRIPTION
    return UNKNOWN
