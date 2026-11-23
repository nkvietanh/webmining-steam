# Hướng 2: kiểm chứng độ bền

Báo cáo này được sinh tự động bởi `scripts/text/robustness_text.py`. Nhận xét bằng văn bản nằm ở [nhan_xet.md](nhan_xet.md).

## 1. Giới hạn số review mỗi game

Mỗi game chỉ giữ tối đa 20 review tiếng Anh (lấy ngẫu nhiên, seed 0). Mục đích: kiểm tra xem kết quả có do vài game lớn chi phối không. 10% game nhiều review nhất chiếm 52% review tiếng Anh, và game success trung bình có 35 review so với 15,5 của failure.

| kiểm tra | toàn bộ | giới hạn |
|---|---|---|
| số review tiếng Anh | 287,213 | 120,150 |
| tương quan Spearman của z từ khóa |  | 0.855 |
| 20 từ success trùng nhau (trên 20) |  | 18 |
| 20 từ failure trùng nhau (trên 20) |  | 15 |
| VADER AUC (tất cả) | 0.772 | 0.770 |
| VADER độ chính xác (tất cả) | 0.786 | 0.782 |
| VADER AUC (success) | 0.762 | 0.755 |
| VADER độ chính xác (success) | 0.803 | 0.795 |
| VADER AUC (failure) | 0.787 | 0.784 |
| VADER độ chính xác (failure) | 0.762 | 0.770 |

Chênh lệch chủ đề giữa toàn bộ và bản giới hạn (ghép chủ đề theo Jaccard tập từ đại diện):

| chủ đề (toàn bộ) | từ (toàn bộ) | chênh lệch toàn bộ | chủ đề khớp (giới hạn) | độ khớp Jaccard | chênh lệch giới hạn |
|---|---|---|---|---|---|
| 1 | just, time, story, gameplay, way, make | -0.064 | 1 | 0.667 | -0.055 |
| 2 | fun, fun game, game fun, friends, really fun, super | 0.017 | 3 | 0.818 | 0.016 |
| 3 | good, good game, game good, really good, pretty good, pretty | 0.004 | 2 | 1.000 | 0.003 |
| 4 | great, great game, game great, story, great story, it's great | 0.020 | 4 | 0.667 | 0.015 |
| 5 | best, played, best game, games, i've, i've played | 0.037 | 6 | 1.000 | 0.031 |
| 6 | love, love game, game love, amazing, absolutely, absolutely love | 0.031 | 5 | 0.667 | 0.027 |
| 7 | play, game play, friends, play game, play friends, fun play | -0.000 | 7 | 0.818 | -0.002 |
| 8 | it's, game it's, worth, it's fun, it's good, it's just | -0.030 | 8 | 0.818 | -0.024 |
| 9 | like, games, like game, feels, game like, feels like | -0.011 | 9 | 0.818 | -0.008 |
| 10 | really, game really, really fun, really good, enjoyed, really enjoyed | -0.004 | 10 | 0.818 | -0.003 |

## 2. Số chủ đề khác nhau

Chạy NMF với k = 8 và 12, so với k = 10. Mỗi chủ đề của k = 10 được ghép với chủ đề gần nhất của k khác.

| k | chủ đề k=10 | từ (k=10) | chênh lệch k=10 | chủ đề khớp (k) | từ khớp (k) | độ khớp Jaccard | chênh lệch k |
|---|---|---|---|---|---|---|---|
| 8 | 1 | just, time, story, gameplay, way | -0.064 | 1 | like, just, really, time, story | 0.429 | -0.072 |
| 8 | 2 | fun, fun game, game fun, friends, really fun | 0.017 | 2 | fun, fun game, game fun, really fun, really | 0.818 | 0.019 |
| 8 | 3 | good, good game, game good, really good, pretty good | 0.004 | 3 | good, good game, game good, really good, pretty good | 0.818 | 0.004 |
| 8 | 4 | great, great game, game great, story, great story | 0.020 | 4 | great, great game, game great, story, great story | 0.818 | 0.020 |
| 8 | 5 | best, played, best game, games, i've | 0.037 | 5 | best, played, best game, games, i've | 1.000 | 0.039 |
| 8 | 6 | love, love game, game love, amazing, absolutely | 0.031 | 6 | love, love game, game love, amazing, absolutely | 1.000 | 0.033 |
| 8 | 7 | play, game play, friends, play game, play friends | -0.000 | 7 | play, game play, friends, play game, play friends | 0.818 | -0.003 |
| 8 | 8 | it's, game it's, worth, it's fun, it's good | -0.030 | 8 | it's, game it's, worth, it's fun, price | 1.000 | -0.042 |
| 8 | 9 | like, games, like game, feels, game like | -0.011 | 1 | like, just, really, time, story | 0.176 | -0.072 |
| 8 | 10 | really, game really, really fun, really good, enjoyed | -0.004 | 2 | fun, fun game, game fun, really fun, really | 0.111 | 0.019 |
| 12 | 1 | just, time, story, gameplay, way | -0.064 | 1 | just, time, don't, make, way | 0.538 | -0.065 |
| 12 | 2 | fun, fun game, game fun, friends, really fun | 0.017 | 2 | fun, fun game, game fun, friends, really fun | 1.000 | 0.016 |
| 12 | 3 | good, good game, game good, really good, pretty good | 0.004 | 3 | good, good game, game good, really good, pretty good | 0.818 | 0.003 |
| 12 | 4 | great, great game, game great, story, great story | 0.020 | 4 | great, great game, game great, great story, it's great | 0.538 | 0.013 |
| 12 | 5 | best, played, best game, games, i've | 0.037 | 5 | best, played, best game, games, i've | 1.000 | 0.031 |
| 12 | 6 | love, love game, game love, amazing, absolutely | 0.031 | 6 | love, love game, game love, absolutely love, absolutely | 0.538 | 0.024 |
| 12 | 7 | play, game play, friends, play game, play friends | -0.000 | 7 | play, game play, friends, play game, play friends | 1.000 | 0.000 |
| 12 | 8 | it's, game it's, worth, it's fun, it's good | -0.030 | 8 | it's, game it's, worth, it's fun, it's good | 0.818 | -0.025 |
| 12 | 9 | like, games, like game, feels, game like | -0.011 | 9 | like, games, like game, feels, game like | 1.000 | -0.010 |
| 12 | 10 | really, game really, really fun, really good, enjoyed | -0.004 | 10 | really, really fun, game really, really good, enjoyed | 0.818 | -0.005 |

## 3. Lỗi VADER

Độ chính xác theo độ dài review. Cột cuối cho thấy tỷ lệ review không khuyến nghị trong bin đó.

| nhóm | độ dài (ký tự) | n | độ chính xác | baseline (lớp đa số) | tỷ lệ voted_up = không |
|---|---|---|---|---|---|
| success | <50 | 23677 | 0.716 | 0.931 | 0.069 |
| success | 50–199 | 72202 | 0.816 | 0.898 | 0.102 |
| success | 200–499 | 41561 | 0.837 | 0.847 | 0.153 |
| success | >=500 | 33172 | 0.796 | 0.778 | 0.222 |
| failure | <50 | 11972 | 0.741 | 0.692 | 0.308 |
| failure | 50–199 | 39881 | 0.785 | 0.683 | 0.317 |
| failure | 200–499 | 31772 | 0.774 | 0.661 | 0.339 |
| failure | >=500 | 32976 | 0.728 | 0.627 | 0.373 |

Ví dụ VADER sai (6 mỗi loại, lấy ngẫu nhiên, seed 0):

| loại | app_id | label | voted_up | compound | len_chars | review_text |
|---|---|---|---|---|---|---|
| sai: success nhưng VADER âm | 1285670 | success | 1 | -0.782 | 89 | Extremely fast-paced with no downtime. Great style and low price elevate it even further. |
| sai: success nhưng VADER âm | 632470 | success | 1 | -0.077 | 246 | Stayed sober, invested in empathy, Inland Empire and perception. Became an increasingly esoteric fella who loves talking to people and insulting all bigots and fascists. Working class Agent Cooper basically and Kim Kitsuragi is my Sherrif Truman. |
| sai: success nhưng VADER âm | 2231450 | success | 1 | 0.000 | 21 | Game where pepino run |
| sai: success nhưng VADER âm | 246620 | success | 1 | 0.000 | 37 | Music is peak. News tickers are peak. |
| sai: success nhưng VADER âm | 34030 | success | 1 | -0.599 | 54 | goat of the game in the genre of Napoleonic war games. |
| sai: success nhưng VADER âm | 204360 | success | 1 | -0.874 | 326 | I did two tours in Syria with Tom Fulp, and given our time in Wagner Group together I can safely say he is the most vile, untrustworthy, evil man I have ever met. A real monster, entirely devoid of humanity and morality. He'd shoot a dog for a dollar. Oh uh, the games alright I guess, volleyball min |
| sai: failure nhưng VADER dương | 511790 | failure | 0 | 0.939 | 428 | Loved the concept of this game and much work had obviously been put into it, but the developer seems to have lost interest in its progress. Its like going back into the old Champ Manager days, but with the additional delights of being able to go back into the history of your favourite club. It alway |
| sai: failure nhưng VADER dương | 449820 | failure | 0 | 0.075 | 981 | The graphics are extremely pixalated, it wouldn't be a problem but you can see where they took an image they made and cut, copy, and pasted which makes it worse than it really is. The tutorial teaches you next to nothing on how to play the game, the keys blend so well into the background I had to te |
| sai: failure nhưng VADER dương | 1001980 | failure | 0 | 0.236 | 326 | This game could be awesome... if only I could understand how to play it! Lots of glitches, typos, and unclear rules. Tutorials are unlocked by successfully completing difficult campaigns, which is frustrating. On the whole, unless some major fixes and changes are made I don't recommend wasting your  |
| sai: failure nhưng VADER dương | 672860 | failure | 0 | 0.238 | 32 | Good Idea but it feel unfinshed. |
| sai: failure nhưng VADER dương | 263140 | failure | 0 | 0.362 | 795 | Not worth the price IMO. There is only one "act" (one level of the game to play through) which took me 30 minutes when I spoke to every person in the room and went into a couple of side rooms. Each conversation with each NPC can become a very long, very boring dialogue you cannot get out of until yo |
| sai: failure nhưng VADER dương | 609410 | failure | 0 | 0.991 | 2431 | Pros: + Nice atmosphere, + good writing + good music, + proper Vikings culture, + fun warrior voices + neat character progression makes me want to see this game completed. Cons: - Poor tactical scope. - Fights become too repetitive, because of simplistic square-based battleground, - most fighters ca |

## 4. Ví dụ review theo chủ đề

Ba review có tỷ lệ chủ đề cao nhất cho mỗi chủ đề, dùng để đặt tên chủ đề.

| chủ đề | từ đại diện | tỷ lệ chủ đề trong review | nhóm | review |
|---|---|---|---|---|
| 1 | just, time, story, gameplay, way, make | 1.000 | success | Getting all the way to the end is not what's important. :feelscry: |
| 1 | just, time, story, gameplay, way, make | 1.000 | success | stuck with the navajo boss, bugged inputs |
| 1 | just, time, story, gameplay, way, make | 1.000 | success | A legendary role playing adventure expands upon the foundation of its predecessor with deeper storytelling, richer character development, and a larger world filled with memorable quests. The journey through cities, dungeons, and forgotten ruins constantly rewards exploration, while the central narra |
| 2 | fun, fun game, game fun, friends, really fun, super | 1.000 | failure | Fun, light and very humorous! |
| 2 | fun, fun game, game fun, friends, really fun, super | 1.000 | success | This game is SO much fun! |
| 2 | fun, fun game, game fun, friends, really fun, super | 1.000 | success | fun and necroa virus is impossible |
| 3 | good, good game, game good, really good, pretty good, pretty | 1.000 | failure | Good fap material. :) |
| 3 | good, good game, game good, really good, pretty good, pretty | 1.000 | failure | This game has many bugs, but still a good game. |
| 3 | good, good game, game good, really good, pretty good, pretty | 1.000 | success | its a good invasion game. |
| 4 | great, great game, game great, story, great story, it's great | 1.000 | success | Still a great game in 2026! |
| 4 | great, great game, game great, story, great story, it's great | 1.000 | success | Great game, attachd to it since the first click |
| 4 | great, great game, game great, story, great story, it's great | 1.000 | success | It is a great game and always will be |
| 5 | best, played, best game, games, i've, i've played | 1.000 | success | I threw a car into a group of protesters and they burned. best game ever. |
| 5 | best, played, best game, games, i've, i've played | 1.000 | success | this is the best game Eve r |
| 5 | best, played, best game, games, i've, i've played | 1.000 | success | proffesor chaos and mitch conner are in the top 10 best written villains in all of fiction and its not even a debate |
| 6 | love, love game, game love, amazing, absolutely, absolutely love | 1.000 | success | i love this game so much |
| 6 | love, love game, game love, amazing, absolutely, absolutely love | 1.000 | success | I love love love this game! wish it was longer |
| 6 | love, love game, game love, amazing, absolutely, absolutely love | 1.000 | success | I love this game! <3 |
| 7 | play, game play, friends, play game, play friends, fun play | 1.000 | success | A toddler without arms could play this |
| 7 | play, game play, friends, play game, play friends, fun play | 1.000 | failure | cant play do to glitch |
| 7 | play, game play, friends, play game, play friends, fun play | 1.000 | success | Must play for south asian |
| 8 | it's, game it's, worth, it's fun, it's good, it's just | 1.000 | success | This game is horribly slow and awkward. It's an exercise in tedium. |
| 8 | it's, game it's, worth, it's fun, it's good, it's just | 1.000 | success | It's only a dollar so why not |
| 8 | it's, game it's, worth, it's fun, it's good, it's just | 1.000 | failure | What if we made Painkiller but it's dogshit? |
| 9 | like, games, like game, feels, game like, feels like | 1.000 | success | i very like this game |
| 9 | like, games, like game, feels, game like, feels like | 1.000 | success | i like the tricks you can do in this game |
| 9 | like, games, like game, feels, game like, feels like | 1.000 | success | i like vampires so take a wild guess if i like the game or not |
| 10 | really, game really, really fun, really good, enjoyed, really enjoyed | 1.000 | success | Something about crossbreeding bees and the in depth detail in this game really tickle my brain, 10/10. |
| 10 | really, game really, really fun, really good, enjoyed, really enjoyed | 1.000 | success | this game really tickles my fancy |
| 10 | really, game really, really fun, really good, enjoyed, really enjoyed | 1.000 | success | i really liked this :> |
