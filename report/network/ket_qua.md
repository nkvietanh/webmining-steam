# Hướng 1: cấu trúc thể loại và tag

Báo cáo này được sinh tự động bởi `scripts/network/analyze_network.py`. Nhận xét bằng văn bản nằm ở [nhan_xet.md](nhan_xet.md).

## Cấu hình

- Số game của quần thể: 139,486
- Ba biến thể: **không cắt** (khong_cat), **ngưỡng 20 game** (nguong_20), **ngưỡng 50 game** (nguong_50). Các ngưỡng số game đọc từ `network.cut_thresholds` (hiện là 20, 50).
- Biến thể chính cho biểu đồ và nhận xét: **ngưỡng 20 game**.
- Cạnh của các biến thể đã cắt: jaccard ≥ 0.05. Biến thể không cắt giữ mọi cạnh có ít nhất một game chung.
- Louvain: 10 seed, độ phân giải 1.0. Trọng số cạnh là jaccard. Betweenness dùng khoảng cách 1/jaccard.

## Nhãn thành công (hướng 4)

- Chỉ game có ít nhất 30 review được gán nhãn.
- **success**: thứ hạng tổng review trong năm phát hành ≥ top 25%, và cận dưới Wilson 95% của tỷ lệ positive ≥ 0.8.
- **failure**: thứ hạng ≤ bottom 25%, hoặc tỷ lệ positive < 0.5. Game thỏa cả hai thì tính là success.
- **middle**: có nhãn nhưng không thuộc success hay failure.
- Thứ hạng năm phát hành chỉ tính trên các game đã có nhãn.
- Gán cụm: mỗi game vào cụm chứa nhiều tag nhất của nó. Hòa thì lấy cụm có số thứ tự nhỏ hơn. Game không có tag nào trong đồ thị không được gán.

Phân bố nhãn trên toàn bộ game đủ điều kiện: unlabelled 110,338, middle 16,203, failure 8,056, success 4,889.

## Thể loại

### Tổng quan ba biến thể

| loại | biến thể | số node | số cạnh | số cụm | modularity | NMI (độ ổn định) |
|---|---|---|---|---|---|---|
| thể loại | không cắt | 34 | 371 | 4 | 0.414 | 1.000 |
| thể loại | ngưỡng 20 game | 20 | 44 | 5 | 0.462 | 1.000 |
| thể loại | ngưỡng 50 game | 16 | 38 | 4 | 0.352 | 1.000 |

### Độ bền khi đổi ngưỡng

NMI trên node chung đo mức giống nhau giữa hai phân hoạch. Gần 1 là giống nhau.

| biến thể A | biến thể B | số node chung | NMI trên node chung |
|---|---|---|---|
| không cắt | ngưỡng 20 game | 20 | 0.785 |
| không cắt | ngưỡng 50 game | 16 | 0.633 |
| ngưỡng 20 game | ngưỡng 50 game | 16 | 1.000 |

Khớp cụm của biến thể chính (ngưỡng 20 game) với biến thể **không cắt**. Jaccard gần 1 nghĩa là cụm còn nguyên.

| cụm A | số mục | cụm B khớp | jaccard khớp | mục đại diện | mục khớp trong B |
|---|---|---|---|---|---|
| 1 | 8 | 4 | 0.615 | Indie, Casual, Action, Adventure, Simulation | 8 |
| 2 | 4 | 2 | 0.500 | Utilities, Education, Game Development, Design & Illustration | 4 |
| 3 | 4 | 3 | 1.000 | Violent, Gore, Nudity, Sexual Content | 4 |
| 4 | 2 | 4 | 0.154 | Free To Play, Massively Multiplayer | 2 |
| 5 | 2 | 4 | 0.154 | Sports, Racing | 2 |

Khớp cụm của biến thể chính (ngưỡng 20 game) với biến thể **ngưỡng 50 game**. Jaccard gần 1 nghĩa là cụm còn nguyên.

| cụm A | số mục | cụm B khớp | jaccard khớp | mục đại diện | mục khớp trong B |
|---|---|---|---|---|---|
| 1 | 8 | 2 | 1.000 | Indie, Casual, Action, Adventure, Simulation | 8 |
| 2 | 4 |  | 0.000 | Utilities, Education, Game Development, Design & Illustration | 0 |
| 3 | 4 | 3 | 1.000 | Violent, Gore, Nudity, Sexual Content | 4 |
| 4 | 2 | 1 | 1.000 | Free To Play, Massively Multiplayer | 2 |
| 5 | 2 | 4 | 1.000 | Sports, Racing | 2 |

### Thể loại: không cắt

#### Top 20 theo strength

| item | support | degree | strength | betweenness | pagerank |
|---|---|---|---|---|---|
| 360 V | 1 | 18 | 5.958 | 0.000 | 0.050 |
| Documentary | 1 | 18 | 5.958 | 0.000 | 0.050 |
| Episodic | 1 | 18 | 5.958 | 0.000 | 0.050 |
| Short | 1 | 18 | 5.958 | 0.000 | 0.050 |
| Tutorial | 1 | 18 | 5.958 | 0.000 | 0.050 |
| Movie | 2 | 23 | 3.697 | 0.000 | 0.033 |
| Web Publishing | 3 | 20 | 2.821 | 0.007 | 0.027 |
| Photo Editing | 3 | 22 | 2.817 | 0.007 | 0.027 |
| Accounting | 4 | 23 | 2.376 | 0.288 | 0.024 |
| Video Production | 6 | 22 | 2.048 | 0.061 | 0.022 |
| Indie | 85283 | 33 | 1.962 | 0.027 | 0.054 |
| Audio Production | 12 | 24 | 1.545 | 0.019 | 0.019 |
| Animation & Modeling | 14 | 25 | 1.539 | 0.053 | 0.019 |
| Casual | 52583 | 33 | 1.524 | 0.068 | 0.043 |
| Adventure | 46208 | 27 | 1.518 | 0.000 | 0.043 |
| Software Training | 14 | 25 | 1.515 | 0.072 | 0.019 |
| Action | 47127 | 26 | 1.478 | 0.009 | 0.042 |
| Education | 32 | 26 | 1.282 | 0.004 | 0.017 |
| Simulation | 26318 | 26 | 1.244 | 0.074 | 0.037 |
| Game Development | 23 | 28 | 1.154 | 0.515 | 0.016 |

#### Cộng đồng (Louvain, bản tốt nhất theo modularity)

| community | size | top_items |
|---|---|---|
| 1 | 13 | Indie, Casual, Action, Adventure, Simulation |
| 2 | 9 | Accounting, Photo Editing, Web Publishing, Movie, 360 V |
| 3 | 8 | Utilities, Education, Game Development, Design & Illustration, Animation & Modeling |
| 4 | 4 | Violent, Gore, Nudity, Sexual Content |

#### Tỷ lệ thành công theo cụm (mỗi game vào một cụm)

Tỷ lệ success trung bình của các game có nhãn trong biến thể này: 0.171. P-value chi bình phương so sánh các cụm có ít nhất 100 game có nhãn: nan.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Indie, Casual, Action, Adventure, Simulation | 117295 | 28225 | 4831 | 0.171 [0.167; 0.176] | 0.274 |
| 2 | Accounting, Photo Editing, Web Publishing, Movie, 360 V | 1 | 0 | 0 | — | — |
| 3 | Utilities, Education, Game Development, Design & Illustration, Animation & Model | 19 | 3 | 0 | 0.000 [0.000; 0.562] | 0.333 |
| 4 | Violent, Gore, Nudity, Sexual Content | 38 | 5 | 1 | 0.200 [0.036; 0.624] | 0.600 |

#### Tỷ lệ thành công theo cụm (game thuộc mọi cụm có tag của nó)

Cách này cho cùng một game xuất hiện ở nhiều cụm, nên không kiểm định chi bình phương trên bảng này.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Indie, Casual, Action, Adventure, Simulation | 117343 | 28233 | 4832 | 0.171 [0.167; 0.176] | 0.274 |
| 2 | Accounting, Photo Editing, Web Publishing, Movie, 360 V | 9 | 2 | 0 | 0.000 [0.000; 0.658] | 1.000 |
| 3 | Utilities, Education, Game Development, Design & Illustration, Animation & Model | 97 | 12 | 0 | 0.000 [0.000; 0.243] | 0.250 |
| 4 | Violent, Gore, Nudity, Sexual Content | 432 | 78 | 5 | 0.064 [0.028; 0.141] | 0.500 |

### Thể loại: ngưỡng 20 game

#### Top 20 theo strength

| item | support | degree | strength | betweenness | pagerank |
|---|---|---|---|---|---|
| Indie | 85283 | 7 | 1.823 | 0.064 | 0.079 |
| Adventure | 46208 | 7 | 1.407 | 0.000 | 0.062 |
| Casual | 52583 | 7 | 1.376 | 0.000 | 0.061 |
| Action | 47127 | 7 | 1.307 | 0.006 | 0.058 |
| Simulation | 26318 | 9 | 1.176 | 0.082 | 0.061 |
| RPG | 21675 | 7 | 0.986 | 0.000 | 0.046 |
| Strategy | 23978 | 7 | 0.981 | 0.000 | 0.046 |
| Violent | 343 | 3 | 0.665 | 0.000 | 0.057 |
| Early Access | 11025 | 7 | 0.632 | 0.000 | 0.032 |
| Gore | 215 | 3 | 0.631 | 0.000 | 0.054 |
| Nudity | 79 | 3 | 0.511 | 0.006 | 0.047 |
| Sexual Content | 75 | 3 | 0.458 | 0.000 | 0.042 |
| Education | 32 | 3 | 0.398 | 0.000 | 0.057 |
| Design & Illustration | 21 | 3 | 0.348 | 0.000 | 0.051 |
| Game Development | 23 | 3 | 0.321 | 0.000 | 0.047 |
| Utilities | 38 | 3 | 0.310 | 0.000 | 0.046 |
| Sports | 4880 | 2 | 0.253 | 0.047 | 0.027 |
| Racing | 4052 | 2 | 0.217 | 0.000 | 0.025 |
| Free To Play | 5562 | 1 | 0.088 | 0.000 | 0.050 |
| Massively Multiplayer | 1981 | 1 | 0.088 | 0.000 | 0.050 |

#### Cộng đồng (Louvain, bản tốt nhất theo modularity)

| community | size | top_items |
|---|---|---|
| 1 | 8 | Indie, Casual, Action, Adventure, Simulation |
| 2 | 4 | Utilities, Education, Game Development, Design & Illustration |
| 3 | 4 | Violent, Gore, Nudity, Sexual Content |
| 4 | 2 | Free To Play, Massively Multiplayer |
| 5 | 2 | Sports, Racing |

#### Tỷ lệ thành công theo cụm (mỗi game vào một cụm)

Tỷ lệ success trung bình của các game có nhãn trong biến thể này: 0.171. P-value chi bình phương so sánh các cụm có ít nhất 100 game có nhãn: 6.36e-01.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Indie, Casual, Action, Adventure, Simulation | 116424 | 27954 | 4790 | 0.171 [0.167; 0.176] | 0.275 |
| 2 | Utilities, Education, Game Development, Design & Illustration | 11 | 0 | 0 | — | — |
| 3 | Violent, Gore, Nudity, Sexual Content | 38 | 5 | 1 | 0.200 [0.036; 0.624] | 0.600 |
| 4 | Free To Play, Massively Multiplayer | 183 | 21 | 1 | 0.048 [0.008; 0.227] | 0.190 |
| 5 | Sports, Racing | 695 | 253 | 40 | 0.158 [0.118; 0.208] | 0.213 |

#### Tỷ lệ thành công theo cụm (game thuộc mọi cụm có tag của nó)

Cách này cho cùng một game xuất hiện ở nhiều cụm, nên không kiểm định chi bình phương trên bảng này.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Indie, Casual, Action, Adventure, Simulation | 116783 | 28085 | 4813 | 0.171 [0.167; 0.176] | 0.274 |
| 2 | Utilities, Education, Game Development, Design & Illustration | 88 | 9 | 0 | 0.000 [0.000; 0.299] | 0.333 |
| 3 | Violent, Gore, Nudity, Sexual Content | 432 | 78 | 5 | 0.064 [0.028; 0.141] | 0.500 |
| 4 | Free To Play, Massively Multiplayer | 6935 | 812 | 98 | 0.121 [0.100; 0.145] | 0.276 |
| 5 | Sports, Racing | 7675 | 1777 | 243 | 0.137 [0.122; 0.154] | 0.298 |

### Thể loại: ngưỡng 50 game

#### Top 20 theo strength

| item | support | degree | strength | betweenness | pagerank |
|---|---|---|---|---|---|
| Indie | 85283 | 7 | 1.823 | 0.105 | 0.099 |
| Adventure | 46208 | 7 | 1.407 | 0.000 | 0.078 |
| Casual | 52583 | 7 | 1.376 | 0.000 | 0.077 |
| Action | 47127 | 7 | 1.307 | 0.010 | 0.073 |
| Simulation | 26318 | 9 | 1.176 | 0.133 | 0.076 |
| RPG | 21675 | 7 | 0.986 | 0.000 | 0.058 |
| Strategy | 23978 | 7 | 0.981 | 0.000 | 0.058 |
| Violent | 343 | 3 | 0.665 | 0.000 | 0.071 |
| Early Access | 11025 | 7 | 0.632 | 0.000 | 0.040 |
| Gore | 215 | 3 | 0.631 | 0.000 | 0.068 |
| Nudity | 79 | 3 | 0.511 | 0.010 | 0.058 |
| Sexual Content | 75 | 3 | 0.458 | 0.000 | 0.053 |
| Sports | 4880 | 2 | 0.253 | 0.076 | 0.034 |
| Racing | 4052 | 2 | 0.217 | 0.000 | 0.031 |
| Free To Play | 5562 | 1 | 0.088 | 0.000 | 0.062 |
| Massively Multiplayer | 1981 | 1 | 0.088 | 0.000 | 0.062 |

#### Cộng đồng (Louvain, bản tốt nhất theo modularity)

| community | size | top_items |
|---|---|---|
| 1 | 8 | Indie, Casual, Action, Adventure, Simulation |
| 2 | 4 | Violent, Gore, Nudity, Sexual Content |
| 3 | 2 | Free To Play, Massively Multiplayer |
| 4 | 2 | Sports, Racing |

#### Tỷ lệ thành công theo cụm (mỗi game vào một cụm)

Tỷ lệ success trung bình của các game có nhãn trong biến thể này: 0.171. P-value chi bình phương so sánh các cụm có ít nhất 100 game có nhãn: 6.36e-01.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Indie, Casual, Action, Adventure, Simulation | 116427 | 27954 | 4790 | 0.171 [0.167; 0.176] | 0.275 |
| 2 | Violent, Gore, Nudity, Sexual Content | 38 | 5 | 1 | 0.200 [0.036; 0.624] | 0.600 |
| 3 | Free To Play, Massively Multiplayer | 183 | 21 | 1 | 0.048 [0.008; 0.227] | 0.190 |
| 4 | Sports, Racing | 695 | 253 | 40 | 0.158 [0.118; 0.208] | 0.213 |

#### Tỷ lệ thành công theo cụm (game thuộc mọi cụm có tag của nó)

Cách này cho cùng một game xuất hiện ở nhiều cụm, nên không kiểm định chi bình phương trên bảng này.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Indie, Casual, Action, Adventure, Simulation | 116783 | 28085 | 4813 | 0.171 [0.167; 0.176] | 0.274 |
| 2 | Violent, Gore, Nudity, Sexual Content | 432 | 78 | 5 | 0.064 [0.028; 0.141] | 0.500 |
| 3 | Free To Play, Massively Multiplayer | 6935 | 812 | 98 | 0.121 [0.100; 0.145] | 0.276 |
| 4 | Sports, Racing | 7675 | 1777 | 243 | 0.137 [0.122; 0.154] | 0.298 |

## Tag

### Tổng quan ba biến thể

| loại | biến thể | số node | số cạnh | số cụm | modularity | NMI (độ ổn định) |
|---|---|---|---|---|---|---|
| tag | không cắt | 473 | 79710 | 7 | 0.209 | 0.635 |
| tag | ngưỡng 20 game | 371 | 3370 | 24 | 0.457 | 0.899 |
| tag | ngưỡng 50 game | 359 | 3350 | 24 | 0.453 | 0.862 |

### Độ bền khi đổi ngưỡng

NMI trên node chung đo mức giống nhau giữa hai phân hoạch. Gần 1 là giống nhau.

| biến thể A | biến thể B | số node chung | NMI trên node chung |
|---|---|---|---|
| không cắt | ngưỡng 20 game | 371 | 0.558 |
| không cắt | ngưỡng 50 game | 359 | 0.581 |
| ngưỡng 20 game | ngưỡng 50 game | 359 | 0.958 |

Khớp cụm của biến thể chính (ngưỡng 20 game) với biến thể **không cắt**. Jaccard gần 1 nghĩa là cụm còn nguyên.

| cụm A | số mục | cụm B khớp | jaccard khớp | mục đại diện | mục khớp trong B |
|---|---|---|---|---|---|
| 1 | 55 | 5 | 0.636 | Singleplayer, Indie, Casual, Action, Adventure | 42 |
| 2 | 49 | 6 | 0.284 | Strategy, Tactical, Turn-Based Strategy, Turn-Based Combat, Turn-Based Tactics | 23 |
| 3 | 45 | 6 | 0.220 | RPG, Fantasy, Shooter, Sci-fi, Combat | 18 |
| 4 | 41 | 1 | 0.345 | Multiplayer, Co-op, PvP, Free to Play, Sports | 39 |
| 5 | 39 | 2 | 0.240 | Simulation, Early Access, Open World, VR, Sandbox | 35 |
| 6 | 38 | 4 | 0.323 | 3D, Atmospheric, Exploration, First-Person, Horror | 32 |
| 7 | 35 | 4 | 0.347 | Story Rich, Anime, Female Protagonist, Choices Matter, Visual Novel | 33 |
| 8 | 12 | 1 | 0.108 | Snow, Offroad, Motorbike, Bikes, Cycling | 12 |
| 9 | 8 | 2 | 0.056 | Job Simulator, Incremental, Shop Keeper, Hobby Sim, Animals | 8 |
| 10 | 7 | 2 | 0.042 | Collectathon, Cats, Creature Collector, Cozy, Wholesome | 6 |
| 11 | 6 | 2 | 0.042 | Pirates, Underwater, Naval, Sailing, Naval Combat | 6 |
| 12 | 5 | 3 | 0.294 | Electronic Music, Instrumental Music, 8-bit Music, Rock Music, Electronic | 5 |
| 13 | 4 | 4 | 0.043 | Lovecraftian, Gothic, Vampire, Werewolves | 4 |
| 14 | 4 | 3 | 0.167 | Music, Rhythm, Soundtrack, Music-Based Procedural Generation | 3 |
| 15 | 3 | 2 | 0.021 | Animation & Modeling, Audio Production, Video Production | 3 |
| 16 | 3 | 1 | 0.018 | Bullet Time, Time Manipulation, Time Travel | 2 |
| 17 | 3 | 3 | 0.176 | Classic, Remake, Cult Classic | 3 |
| 18 | 2 | 1 | 0.009 | America, Western | 1 |
| 19 | 2 | 1 | 0.018 | Basketball, Baseball | 2 |
| 20 | 2 | 3 | 0.118 | Kickstarter, Crowdfunded | 2 |
| 21 | 2 | 1 | 0.018 | Football (American), Rugby | 2 |
| 22 | 2 | 2 | 0.014 | Games Workshop, Warhammer 40K | 2 |
| 23 | 2 | 1 | 0.018 | Golf, Mini Golf | 2 |
| 24 | 2 | 2 | 0.014 | Software, Utilities | 2 |

Khớp cụm của biến thể chính (ngưỡng 20 game) với biến thể **ngưỡng 50 game**. Jaccard gần 1 nghĩa là cụm còn nguyên.

| cụm A | số mục | cụm B khớp | jaccard khớp | mục đại diện | mục khớp trong B |
|---|---|---|---|---|---|
| 1 | 55 | 6 | 0.909 | Singleplayer, Indie, Casual, Action, Adventure | 50 |
| 2 | 49 | 10 | 0.980 | Strategy, Tactical, Turn-Based Strategy, Turn-Based Combat, Turn-Based Tactics | 49 |
| 3 | 45 | 16 | 1.000 | RPG, Fantasy, Shooter, Sci-fi, Combat | 45 |
| 4 | 41 | 9 | 0.976 | Multiplayer, Co-op, PvP, Free to Play, Sports | 41 |
| 5 | 39 | 15 | 0.864 | Simulation, Early Access, Open World, VR, Sandbox | 38 |
| 6 | 38 | 7 | 0.974 | 3D, Atmospheric, Exploration, First-Person, Horror | 37 |
| 7 | 35 | 17 | 0.919 | Story Rich, Anime, Female Protagonist, Choices Matter, Visual Novel | 34 |
| 8 | 12 | 12 | 0.583 | Snow, Offroad, Motorbike, Bikes, Cycling | 7 |
| 9 | 8 | 18 | 0.250 | Job Simulator, Incremental, Shop Keeper, Hobby Sim, Animals | 2 |
| 10 | 7 | 3 | 1.000 | Collectathon, Cats, Creature Collector, Cozy, Wholesome | 7 |
| 11 | 6 | 14 | 1.000 | Pirates, Underwater, Naval, Sailing, Naval Combat | 6 |
| 12 | 5 | 8 | 0.600 | Electronic Music, Instrumental Music, 8-bit Music, Rock Music, Electronic | 3 |
| 13 | 4 | 22 | 1.000 | Lovecraftian, Gothic, Vampire, Werewolves | 4 |
| 14 | 4 | 13 | 1.000 | Music, Rhythm, Soundtrack, Music-Based Procedural Generation | 4 |
| 15 | 3 | 1 | 1.000 | Animation & Modeling, Audio Production, Video Production | 3 |
| 16 | 3 | 21 | 1.000 | Bullet Time, Time Manipulation, Time Travel | 3 |
| 17 | 3 | 5 | 1.000 | Classic, Remake, Cult Classic | 3 |
| 18 | 2 | 24 | 1.000 | America, Western | 2 |
| 19 | 2 | 2 | 1.000 | Basketball, Baseball | 2 |
| 20 | 2 | 4 | 1.000 | Kickstarter, Crowdfunded | 2 |
| 21 | 2 |  | 0.000 | Football (American), Rugby | 0 |
| 22 | 2 | 23 | 1.000 | Games Workshop, Warhammer 40K | 2 |
| 23 | 2 | 11 | 1.000 | Golf, Mini Golf | 2 |
| 24 | 2 | 20 | 1.000 | Software, Utilities | 2 |

### Tag: không cắt

#### Top 20 theo strength

| item | support | degree | strength | betweenness | pagerank |
|---|---|---|---|---|---|
| Singleplayer | 50461 | 469 | 14.400 | 0.052 | 0.006 |
| 2D | 26969 | 465 | 13.102 | 0.041 | 0.006 |
| 3D | 18118 | 461 | 12.565 | 0.017 | 0.006 |
| Atmospheric | 16305 | 458 | 12.353 | 0.021 | 0.006 |
| Action | 36424 | 457 | 12.290 | 0.034 | 0.006 |
| Adventure | 34925 | 459 | 12.279 | 0.016 | 0.006 |
| Colorful | 14380 | 458 | 12.024 | 0.012 | 0.006 |
| Exploration | 13280 | 449 | 11.867 | 0.015 | 0.005 |
| Story Rich | 13269 | 454 | 11.635 | 0.082 | 0.005 |
| Casual | 36522 | 471 | 11.403 | 0.012 | 0.005 |
| First-Person | 12307 | 453 | 11.213 | 0.037 | 0.005 |
| Indie | 48467 | 467 | 11.130 | 0.001 | 0.005 |
| Cute | 12689 | 462 | 11.125 | 0.023 | 0.005 |
| Pixel Graphics | 13962 | 451 | 10.867 | 0.003 | 0.005 |
| Fantasy | 11536 | 452 | 10.857 | 0.026 | 0.005 |
| Strategy | 17853 | 462 | 10.615 | 0.077 | 0.005 |
| RPG | 15586 | 457 | 10.595 | 0.040 | 0.005 |
| Simulation | 17884 | 465 | 10.465 | 0.070 | 0.005 |
| Funny | 9901 | 459 | 10.427 | 0.023 | 0.005 |
| Puzzle | 16343 | 451 | 10.345 | 0.025 | 0.005 |

#### Cộng đồng (Louvain, bản tốt nhất theo modularity)

| community | size | top_items |
|---|---|---|
| 1 | 142 | Simulation, Open World, Sandbox, Management, Building |
| 2 | 111 | Early Access, Multiplayer, Shooter, Sci-fi, Combat |
| 3 | 93 | Atmospheric, Exploration, Story Rich, First-Person, Horror |
| 4 | 55 | RPG, Fantasy, Rogue-like, Rogue-lite, Character Customization |
| 5 | 53 | Singleplayer, Indie, Casual, Action, Adventure |
| 6 | 17 | Classic, Music, Rhythm, Remake, Cult Classic |
| 7 | 2 | Xianxia, Wuxia |

#### Tỷ lệ thành công theo cụm (mỗi game vào một cụm)

Tỷ lệ success trung bình của các game có nhãn trong biến thể này: 0.176. P-value chi bình phương so sánh các cụm có ít nhất 100 game có nhãn: 1.31e-03.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Simulation, Open World, Sandbox, Management, Building | 6952 | 3092 | 577 | 0.187 [0.173; 0.201] | 0.240 |
| 2 | Early Access, Multiplayer, Shooter, Sci-fi, Combat | 10074 | 3008 | 527 | 0.175 [0.162; 0.189] | 0.250 |
| 3 | Atmospheric, Exploration, Story Rich, First-Person, Horror | 14851 | 5266 | 985 | 0.187 [0.177; 0.198] | 0.254 |
| 4 | RPG, Fantasy, Rogue-like, Rogue-lite, Character Customization | 5538 | 2045 | 386 | 0.189 [0.172; 0.206] | 0.228 |
| 5 | Singleplayer, Indie, Casual, Action, Adventure | 44393 | 9352 | 1537 | 0.164 [0.157; 0.172] | 0.309 |
| 6 | Classic, Music, Rhythm, Remake, Cult Classic | 13 | 3 | 1 | 0.333 [0.061; 0.792] | 0.333 |

#### Tỷ lệ thành công theo cụm (game thuộc mọi cụm có tag của nó)

Cách này cho cùng một game xuất hiện ở nhiều cụm, nên không kiểm định chi bình phương trên bảng này.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Simulation, Open World, Sandbox, Management, Building | 44342 | 13952 | 2732 | 0.196 [0.189; 0.202] | 0.250 |
| 2 | Early Access, Multiplayer, Shooter, Sci-fi, Combat | 52993 | 15029 | 2944 | 0.196 [0.190; 0.202] | 0.251 |
| 3 | Atmospheric, Exploration, Story Rich, First-Person, Horror | 55992 | 17742 | 3448 | 0.194 [0.189; 0.200] | 0.249 |
| 4 | RPG, Fantasy, Rogue-like, Rogue-lite, Character Customization | 40026 | 11849 | 2338 | 0.197 [0.190; 0.205] | 0.242 |
| 5 | Singleplayer, Indie, Casual, Action, Adventure | 81260 | 22609 | 4005 | 0.177 [0.172; 0.182] | 0.271 |
| 6 | Classic, Music, Rhythm, Remake, Cult Classic | 4249 | 2201 | 587 | 0.267 [0.249; 0.286] | 0.185 |
| 7 | Xianxia, Wuxia | 8 | 0 | 0 | — | — |

### Tag: ngưỡng 20 game

#### Top 20 theo strength

| item | support | degree | strength | betweenness | pagerank |
|---|---|---|---|---|---|
| Singleplayer | 50461 | 80 | 9.573 | 0.056 | 0.009 |
| 2D | 26969 | 78 | 8.701 | 0.046 | 0.009 |
| Action | 36424 | 76 | 8.436 | 0.036 | 0.008 |
| Atmospheric | 16305 | 83 | 8.219 | 0.018 | 0.008 |
| Adventure | 34925 | 72 | 8.185 | 0.017 | 0.008 |
| Exploration | 13280 | 83 | 7.821 | 0.022 | 0.008 |
| 3D | 18118 | 75 | 7.705 | 0.015 | 0.008 |
| Story Rich | 13269 | 72 | 7.570 | 0.081 | 0.008 |
| Colorful | 14380 | 69 | 7.089 | 0.009 | 0.007 |
| Indie | 48467 | 62 | 6.874 | 0.002 | 0.007 |
| Casual | 36522 | 59 | 6.677 | 0.012 | 0.007 |
| First-Person | 12307 | 60 | 6.661 | 0.038 | 0.007 |
| Cute | 12689 | 66 | 6.623 | 0.024 | 0.007 |
| Fantasy | 11536 | 70 | 6.517 | 0.019 | 0.007 |
| Arcade | 11577 | 69 | 6.479 | 0.042 | 0.007 |
| Pixel Graphics | 13962 | 65 | 6.451 | 0.004 | 0.006 |
| Strategy | 17853 | 71 | 6.431 | 0.088 | 0.007 |
| RPG | 15586 | 64 | 6.262 | 0.048 | 0.007 |
| Horror | 9678 | 55 | 6.177 | 0.029 | 0.007 |
| Puzzle | 16343 | 56 | 6.130 | 0.024 | 0.006 |

#### Cộng đồng (Louvain, bản tốt nhất theo modularity)

| community | size | top_items |
|---|---|---|
| 1 | 55 | Singleplayer, Indie, Casual, Action, Adventure |
| 2 | 49 | Strategy, Tactical, Turn-Based Strategy, Turn-Based Combat, Turn-Based Tactics |
| 3 | 45 | RPG, Fantasy, Shooter, Sci-fi, Combat |
| 4 | 41 | Multiplayer, Co-op, PvP, Free to Play, Sports |
| 5 | 39 | Simulation, Early Access, Open World, VR, Sandbox |
| 6 | 38 | 3D, Atmospheric, Exploration, First-Person, Horror |
| 7 | 35 | Story Rich, Anime, Female Protagonist, Choices Matter, Visual Novel |
| 8 | 12 | Snow, Offroad, Motorbike, Bikes, Cycling |
| 9 | 8 | Job Simulator, Incremental, Shop Keeper, Hobby Sim, Animals |
| 10 | 7 | Collectathon, Cats, Creature Collector, Cozy, Wholesome |
| 11 | 6 | Pirates, Underwater, Naval, Sailing, Naval Combat |
| 12 | 5 | Electronic Music, Instrumental Music, 8-bit Music, Rock Music, Electronic |
| 13 | 4 | Lovecraftian, Gothic, Vampire, Werewolves |
| 14 | 4 | Music, Rhythm, Soundtrack, Music-Based Procedural Generation |
| 15 | 3 | Animation & Modeling, Audio Production, Video Production |
| 16 | 3 | Bullet Time, Time Manipulation, Time Travel |
| 17 | 3 | Classic, Remake, Cult Classic |
| 18 | 2 | America, Western |
| 19 | 2 | Basketball, Baseball |
| 20 | 2 | Kickstarter, Crowdfunded |
| 21 | 2 | Football (American), Rugby |
| 22 | 2 | Games Workshop, Warhammer 40K |
| 23 | 2 | Golf, Mini Golf |
| 24 | 2 | Software, Utilities |

#### Tỷ lệ thành công theo cụm (mỗi game vào một cụm)

Tỷ lệ success trung bình của các game có nhãn trong biến thể này: 0.176. P-value chi bình phương so sánh các cụm có ít nhất 100 game có nhãn: 6.78e-06.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Singleplayer, Indie, Casual, Action, Adventure | 53463 | 12193 | 2047 | 0.168 [0.161; 0.175] | 0.303 |
| 2 | Strategy, Tactical, Turn-Based Strategy, Turn-Based Combat, Turn-Based Tactics | 4485 | 1944 | 334 | 0.172 [0.156; 0.189] | 0.231 |
| 3 | RPG, Fantasy, Shooter, Sci-fi, Combat | 6162 | 1976 | 398 | 0.201 [0.184; 0.220] | 0.209 |
| 4 | Multiplayer, Co-op, PvP, Free to Play, Sports | 2126 | 803 | 155 | 0.193 [0.167; 0.222] | 0.215 |
| 5 | Simulation, Early Access, Open World, VR, Sandbox | 3755 | 1725 | 331 | 0.192 [0.174; 0.211] | 0.239 |
| 6 | 3D, Atmospheric, Exploration, First-Person, Horror | 7702 | 2531 | 504 | 0.199 [0.184; 0.215] | 0.252 |
| 7 | Story Rich, Anime, Female Protagonist, Choices Matter, Visual Novel | 4085 | 1577 | 242 | 0.153 [0.137; 0.172] | 0.261 |
| 8 | Snow, Offroad, Motorbike, Bikes, Cycling | 12 | 8 | 1 | 0.125 [0.022; 0.471] | 0.375 |
| 11 | Pirates, Underwater, Naval, Sailing, Naval Combat | 14 | 6 | 0 | 0.000 [0.000; 0.390] | 0.333 |
| 14 | Music, Rhythm, Soundtrack, Music-Based Procedural Generation | 13 | 3 | 1 | 0.333 [0.061; 0.792] | 0.333 |
| 23 | Golf, Mini Golf | 3 | 0 | 0 | — | — |
| 24 | Software, Utilities | 1 | 0 | 0 | — | — |

#### Tỷ lệ thành công theo cụm (game thuộc mọi cụm có tag của nó)

Cách này cho cùng một game xuất hiện ở nhiều cụm, nên không kiểm định chi bình phương trên bảng này.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Singleplayer, Indie, Casual, Action, Adventure | 80738 | 22389 | 3985 | 0.178 [0.173; 0.183] | 0.270 |
| 2 | Strategy, Tactical, Turn-Based Strategy, Turn-Based Combat, Turn-Based Tactics | 30098 | 8969 | 1673 | 0.187 [0.179; 0.195] | 0.253 |
| 3 | RPG, Fantasy, Shooter, Sci-fi, Combat | 50884 | 15242 | 3061 | 0.201 [0.195; 0.207] | 0.242 |
| 4 | Multiplayer, Co-op, PvP, Free to Play, Sports | 26430 | 8211 | 1773 | 0.216 [0.207; 0.225] | 0.226 |
| 5 | Simulation, Early Access, Open World, VR, Sandbox | 39120 | 11697 | 2293 | 0.196 [0.189; 0.203] | 0.254 |
| 6 | 3D, Atmospheric, Exploration, First-Person, Horror | 51234 | 15692 | 3168 | 0.202 [0.196; 0.208] | 0.242 |
| 7 | Story Rich, Anime, Female Protagonist, Choices Matter, Visual Novel | 33086 | 11251 | 2318 | 0.206 [0.199; 0.214] | 0.235 |
| 8 | Snow, Offroad, Motorbike, Bikes, Cycling | 989 | 326 | 59 | 0.181 [0.143; 0.226] | 0.196 |
| 9 | Job Simulator, Incremental, Shop Keeper, Hobby Sim, Animals | 489 | 109 | 20 | 0.183 [0.122; 0.266] | 0.229 |
| 10 | Collectathon, Cats, Creature Collector, Cozy, Wholesome | 5049 | 1547 | 330 | 0.213 [0.194; 0.234] | 0.234 |
| 11 | Pirates, Underwater, Naval, Sailing, Naval Combat | 1385 | 512 | 100 | 0.195 [0.163; 0.232] | 0.246 |
| 12 | Electronic Music, Instrumental Music, 8-bit Music, Rock Music, Electronic | 289 | 69 | 16 | 0.232 [0.148; 0.344] | 0.261 |
| 13 | Lovecraftian, Gothic, Vampire, Werewolves | 1767 | 746 | 162 | 0.217 [0.189; 0.248] | 0.229 |
| 14 | Music, Rhythm, Soundtrack, Music-Based Procedural Generation | 2536 | 855 | 185 | 0.216 [0.190; 0.245] | 0.232 |
| 15 | Animation & Modeling, Audio Production, Video Production | 222 | 43 | 7 | 0.163 [0.081; 0.300] | 0.209 |
| 16 | Bullet Time, Time Manipulation, Time Travel | 1590 | 453 | 104 | 0.230 [0.193; 0.270] | 0.227 |
| 17 | Classic, Remake, Cult Classic | 1707 | 1277 | 396 | 0.310 [0.285; 0.336] | 0.156 |
| 18 | America, Western | 990 | 328 | 65 | 0.198 [0.159; 0.245] | 0.247 |
| 19 | Basketball, Baseball | 216 | 52 | 5 | 0.096 [0.042; 0.206] | 0.462 |
| 20 | Kickstarter, Crowdfunded | 230 | 170 | 45 | 0.265 [0.204; 0.336] | 0.147 |
| 21 | Football (American), Rugby | 117 | 55 | 4 | 0.073 [0.029; 0.173] | 0.345 |
| 22 | Games Workshop, Warhammer 40K | 102 | 72 | 26 | 0.361 [0.260; 0.476] | 0.083 |
| 23 | Golf, Mini Golf | 226 | 67 | 9 | 0.134 [0.072; 0.236] | 0.299 |
| 24 | Software, Utilities | 377 | 77 | 15 | 0.195 [0.122; 0.297] | 0.312 |

### Tag: ngưỡng 50 game

#### Top 20 theo strength

| item | support | degree | strength | betweenness | pagerank |
|---|---|---|---|---|---|
| Singleplayer | 50461 | 80 | 9.573 | 0.059 | 0.009 |
| 2D | 26969 | 78 | 8.701 | 0.047 | 0.009 |
| Action | 36424 | 76 | 8.436 | 0.038 | 0.009 |
| Atmospheric | 16305 | 83 | 8.219 | 0.018 | 0.008 |
| Adventure | 34925 | 72 | 8.185 | 0.018 | 0.008 |
| Exploration | 13280 | 83 | 7.821 | 0.022 | 0.008 |
| 3D | 18118 | 75 | 7.705 | 0.015 | 0.008 |
| Story Rich | 13269 | 72 | 7.570 | 0.083 | 0.008 |
| Colorful | 14380 | 69 | 7.089 | 0.008 | 0.007 |
| Indie | 48467 | 62 | 6.874 | 0.002 | 0.007 |
| Casual | 36522 | 59 | 6.677 | 0.011 | 0.007 |
| First-Person | 12307 | 60 | 6.661 | 0.040 | 0.007 |
| Cute | 12689 | 66 | 6.623 | 0.024 | 0.007 |
| Fantasy | 11536 | 70 | 6.517 | 0.019 | 0.007 |
| Arcade | 11577 | 69 | 6.479 | 0.039 | 0.007 |
| Pixel Graphics | 13962 | 65 | 6.451 | 0.004 | 0.007 |
| Strategy | 17853 | 71 | 6.431 | 0.090 | 0.007 |
| RPG | 15586 | 64 | 6.262 | 0.050 | 0.007 |
| Horror | 9678 | 55 | 6.177 | 0.030 | 0.007 |
| Puzzle | 16343 | 56 | 6.130 | 0.026 | 0.006 |

#### Cộng đồng (Louvain, bản tốt nhất theo modularity)

| community | size | top_items |
|---|---|---|
| 1 | 50 | Singleplayer, Indie, Casual, Action, Adventure |
| 2 | 50 | Strategy, Tactical, Turn-Based Strategy, Turn-Based Combat, Turn-Based Tactics |
| 3 | 45 | RPG, Fantasy, Shooter, Sci-fi, Combat |
| 4 | 43 | Simulation, Early Access, Open World, VR, Sandbox |
| 5 | 42 | Multiplayer, Co-op, PvP, Free to Play, Sports |
| 6 | 37 | 3D, Atmospheric, Exploration, First-Person, Horror |
| 7 | 36 | Story Rich, Anime, Female Protagonist, Choices Matter, Visual Novel |
| 8 | 7 | Motorbike, Bikes, Cycling, Skateboarding, Motocross |
| 9 | 7 | Collectathon, Cats, Creature Collector, Cozy, Wholesome |
| 10 | 6 | Pirates, Underwater, Naval, Sailing, Naval Combat |
| 11 | 4 | Lovecraftian, Gothic, Vampire, Werewolves |
| 12 | 4 | Music, Rhythm, Soundtrack, Music-Based Procedural Generation |
| 13 | 3 | Electronic Music, Instrumental Music, 8-bit Music |
| 14 | 3 | Animation & Modeling, Audio Production, Video Production |
| 15 | 3 | Bullet Time, Time Manipulation, Time Travel |
| 16 | 3 | Classic, Remake, Cult Classic |
| 17 | 2 | America, Western |
| 18 | 2 | Basketball, Baseball |
| 19 | 2 | Kickstarter, Crowdfunded |
| 20 | 2 | Games Workshop, Warhammer 40K |
| 21 | 2 | Golf, Mini Golf |
| 22 | 2 | Job Simulator, Shop Keeper |
| 23 | 2 | Snow, Skiing |
| 24 | 2 | Software, Utilities |

#### Tỷ lệ thành công theo cụm (mỗi game vào một cụm)

Tỷ lệ success trung bình của các game có nhãn trong biến thể này: 0.176. P-value chi bình phương so sánh các cụm có ít nhất 100 game có nhãn: 2.74e-06.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Singleplayer, Indie, Casual, Action, Adventure | 52743 | 12005 | 2006 | 0.167 [0.161; 0.174] | 0.303 |
| 2 | Strategy, Tactical, Turn-Based Strategy, Turn-Based Combat, Turn-Based Tactics | 4674 | 2012 | 342 | 0.170 [0.154; 0.187] | 0.229 |
| 3 | RPG, Fantasy, Shooter, Sci-fi, Combat | 6227 | 1980 | 403 | 0.204 [0.186; 0.222] | 0.209 |
| 4 | Simulation, Early Access, Open World, VR, Sandbox | 4357 | 1923 | 371 | 0.193 [0.176; 0.211] | 0.238 |
| 5 | Multiplayer, Co-op, PvP, Free to Play, Sports | 2018 | 764 | 152 | 0.199 [0.172; 0.229] | 0.208 |
| 6 | 3D, Atmospheric, Exploration, First-Person, Horror | 7712 | 2528 | 498 | 0.197 [0.182; 0.213] | 0.254 |
| 7 | Story Rich, Anime, Female Protagonist, Choices Matter, Visual Novel | 4054 | 1542 | 240 | 0.156 [0.138; 0.175] | 0.267 |
| 8 | Motorbike, Bikes, Cycling, Skateboarding, Motocross | 4 | 3 | 0 | 0.000 [0.000; 0.562] | 0.667 |
| 10 | Pirates, Underwater, Naval, Sailing, Naval Combat | 14 | 6 | 0 | 0.000 [0.000; 0.390] | 0.333 |
| 12 | Music, Rhythm, Soundtrack, Music-Based Procedural Generation | 13 | 3 | 1 | 0.333 [0.061; 0.792] | 0.333 |
| 21 | Golf, Mini Golf | 3 | 0 | 0 | — | — |
| 23 | Snow, Skiing | 1 | 0 | 0 | — | — |
| 24 | Software, Utilities | 1 | 0 | 0 | — | — |

#### Tỷ lệ thành công theo cụm (game thuộc mọi cụm có tag của nó)

Cách này cho cùng một game xuất hiện ở nhiều cụm, nên không kiểm định chi bình phương trên bảng này.

| cụm | mục đại diện | game gán vào cụm | game có nhãn | success | tỷ lệ success [KTC 95%] | tỷ lệ failure |
|---|---|---|---|---|---|---|
| 1 | Singleplayer, Indie, Casual, Action, Adventure | 80696 | 22375 | 3984 | 0.178 [0.173; 0.183] | 0.270 |
| 2 | Strategy, Tactical, Turn-Based Strategy, Turn-Based Combat, Turn-Based Tactics | 30970 | 9331 | 1771 | 0.190 [0.182; 0.198] | 0.251 |
| 3 | RPG, Fantasy, Shooter, Sci-fi, Combat | 50884 | 15242 | 3061 | 0.201 [0.195; 0.207] | 0.242 |
| 4 | Simulation, Early Access, Open World, VR, Sandbox | 41343 | 12074 | 2347 | 0.194 [0.187; 0.202] | 0.255 |
| 5 | Multiplayer, Co-op, PvP, Free to Play, Sports | 26447 | 8212 | 1773 | 0.216 [0.207; 0.225] | 0.226 |
| 6 | 3D, Atmospheric, Exploration, First-Person, Horror | 51148 | 15683 | 3168 | 0.202 [0.196; 0.208] | 0.242 |
| 7 | Story Rich, Anime, Female Protagonist, Choices Matter, Visual Novel | 33654 | 11398 | 2352 | 0.206 [0.199; 0.214] | 0.235 |
| 8 | Motorbike, Bikes, Cycling, Skateboarding, Motocross | 425 | 180 | 35 | 0.194 [0.143; 0.258] | 0.206 |
| 9 | Collectathon, Cats, Creature Collector, Cozy, Wholesome | 5049 | 1547 | 330 | 0.213 [0.194; 0.234] | 0.234 |
| 10 | Pirates, Underwater, Naval, Sailing, Naval Combat | 1385 | 512 | 100 | 0.195 [0.163; 0.232] | 0.246 |
| 11 | Lovecraftian, Gothic, Vampire, Werewolves | 1767 | 746 | 162 | 0.217 [0.189; 0.248] | 0.229 |
| 12 | Music, Rhythm, Soundtrack, Music-Based Procedural Generation | 2536 | 855 | 185 | 0.216 [0.190; 0.245] | 0.232 |
| 13 | Electronic Music, Instrumental Music, 8-bit Music | 217 | 43 | 9 | 0.209 [0.114; 0.352] | 0.209 |
| 14 | Animation & Modeling, Audio Production, Video Production | 222 | 43 | 7 | 0.163 [0.081; 0.300] | 0.209 |
| 15 | Bullet Time, Time Manipulation, Time Travel | 1590 | 453 | 104 | 0.230 [0.193; 0.270] | 0.227 |
| 16 | Classic, Remake, Cult Classic | 1707 | 1277 | 396 | 0.310 [0.285; 0.336] | 0.156 |
| 17 | America, Western | 990 | 328 | 65 | 0.198 [0.159; 0.245] | 0.247 |
| 18 | Basketball, Baseball | 216 | 52 | 5 | 0.096 [0.042; 0.206] | 0.462 |
| 19 | Kickstarter, Crowdfunded | 230 | 170 | 45 | 0.265 [0.204; 0.336] | 0.147 |
| 20 | Games Workshop, Warhammer 40K | 102 | 72 | 26 | 0.361 [0.260; 0.476] | 0.083 |
| 21 | Golf, Mini Golf | 226 | 67 | 9 | 0.134 [0.072; 0.236] | 0.299 |
| 22 | Job Simulator, Shop Keeper | 248 | 84 | 16 | 0.190 [0.121; 0.287] | 0.226 |
| 23 | Snow, Skiing | 371 | 85 | 18 | 0.212 [0.138; 0.310] | 0.200 |
| 24 | Software, Utilities | 377 | 77 | 15 | 0.195 [0.122; 0.297] | 0.312 |

## Biểu đồ

![heatmap_the_loai.png](figures/heatmap_the_loai.png)
![mang_the_loai_nguong_20.png](figures/mang_the_loai_nguong_20.png)
![mang_tag_top50.png](figures/mang_tag_top50.png)
![thanh_cong_theo_cum_tag.png](figures/thanh_cong_theo_cum_tag.png)
![thanh_cong_theo_cum_the_loai.png](figures/thanh_cong_theo_cum_the_loai.png)

## Ghi chú đọc kết quả

- Mục có support rất thấp (1 đến 4 game) có jaccard cao với các mục cùng game. Chúng dễ đứng đầu bảng strength mà không có ý nghĩa. Đó là lý do có biến thể đã cắt.
- Cụm có ít game có nhãn cho tỷ lệ không chắc chắn. Xem cột khoảng tin cậy và n.
- Đây là mô tả cấu trúc đồng xuất hiện và tương quan, không phải quan hệ nhân quả.
- Dữ liệu chỉ gồm game còn trên Steam tại thời điểm thu thập (thiên lệch sống sót).
