# PLAN_KUZEY.md ile bizim sistemin farkları

Plan bu gece okundu; sistem daha önce planı görmeden yapılmıştı (`ENGELLER.md`). "Eski" sütunu `otonom-kamyon` dalı (`041598a`) ve orada aynen duruyor. Yeni ayar `sim/ortak.py`; eski ayar da çalışmaya devam ediyor.

## Koşul
| Konu | Plan | Eski | Ne yapılacak |
|---|---|---|---|
| Hız | 25 km/sa | 30 km/sa | Ortak düzende 25 |
| Engel yanında hız | 10 km/sa | ayrı sınır yok, boşluğa göre yavaşlar | `yavas_hiz` eklendi: yoldaki engele 2 m'den yakın planlanan yerde 10 km/sa. Hakem 1 m içindeki en yüksek hızı CSV'ye yazar |
| Direksiyon | en çok 35° | 40° | 35°; gidilecek çizginin eğrilik sınırı da ona göre küçülür |
| Tepki | 0,2 s gecikme | 0,25 s birinci derece gecikme | 0,2 s saf gecikme (komut 0,2 s sonra ulaşır); direksiyonun 30°/s hız sınırı kalır |
| Kamyon | 8 × 2,5 m, dingil 4,5 m | aynı | Değişmez |
| Lidar | 360°, 40 m, 0,5°, 3 cm | 360°, 60 m, 0,5°, 2 cm | 40 m ve 3 cm. Dikey 48 kanal planda yok, bizim seçimimiz |
| Geçme sınırı | iki yanda en az 0,3 m (3,1 m) | 2,8–2,9 m'den de geçiyordu | `gecit` eklendi: 3,1 m'lik dairenin sığmadığı yer dolu sayılır |
| Yol dışı | 0,5 m | 0,30 m | Ortak düzende 0,5 m; ölçülen değer yine yazılır |
| Hiç yol yoksa | güvenle durur, "açık yol yok" der | modelin kapattığı yolları deniyordu | "Son çare" ayar oldu, varsayılanı KAPALI |
| Sonsuz bekleme | yok | sınır yoktu | 90 s kıpırdamayan kamyon pes eder |

## Harita
| Konu | Plan | Eski | Ne yapılacak |
|---|---|---|---|
| Izgara | elle yapılmış 4 × 4 | her tohumda rastgele 4 × 4 | Sabit ızgara `ortak.izgara()`. Yerleri plan vermiyor; öbür bilgisayardaki ızgarayla aynı **değildir** |
| Türkoğlu | 700 m kare, 37.387, 36.848 | yok | Eklendi, OSM 5 Şubat 2023 |
| Bina | plan söylemiyor | rastgele bina sıraları | Ortak düzende bina yok; yalnız senaryodaki engel poligonları |
| Kahramanmaraş | 37.5800, 36.9300, yarı 500 m | aynı yer (merkez farkı < 1 m) | Değişmez |
| CARLA | Town02 ya da Town01 | Town02_Opt | Değişmez |
| CARLA kamyonu | ölç, şeride sığanı seç | itfaiye 8,46 × 2,9 m | Değişmez; geçme sınırı 2,9 + 0,6 = 3,5 m |
| OpenDRIVE ile gerçek mahalle | Aşama 6 | yapılmadı | Yapıldı: `maras_xodr.py`, `carla_maras.py`; yalnız yol yüzeyi, bina ve enkaz yok |

## Kayıt
| Konu | Plan | Eski | Ne yapılacak |
|---|---|---|---|
| Senaryo dosyası | `sim/senaryolar/<aşama>_<tohum>.json` | yok, tohumdan üretiliyordu | Eklendi; sınav bu dosyalardan koşulur. Biçim: `sim/senaryolar/OKU.md` |
| Sonuç | `sim/sonuclar/<aşama>_<simülatör>.csv` | `logs/*.json` (git dışı) | Eklendi. Planın altı sütunu önde, bizim eklerimiz arkada |
| Bildirim | `bildirimler.jsonl`: zaman, enlem/boylam, yol, kanıt | yalnız bellekte | Eklendi (`sim/bildirim.py`), git dışı. Hayalî ızgarada enlem/boylam boştur |
| Başka sistemin senaryosu | çalışabilmeli | yok | `python -m sim.ortak_kos dosya.json` |

## Deney
| Konu | Plan | Eski | Ne yapılacak |
|---|---|---|---|
| Geliştirme / sınav tohumu | 0–99 / 1000+ | 0–999 / 1000, 2000, 3000 | 0–99 / 4000, gerekirse 5000 ve 6000 |
| Sürüş | 10'da ≥ 9 | 30 | 10 |
| Engel geçme | 10'da ≥ 8, dar engeller de | 70, dar olanlar "kapalı" ailesinde | 10; üçü geçilemeyecek kadar dar |
| Kapalı yol | 5'te ≥ 4 | 50 | 5 |
| Yaya ve çekilen araç | yok | var | Ortak düzende yok; eski sınavda kalır |
| Bütün zincir | 5 yolculuk, bildirim açık / kapalı | 20 çift, model işaretli / işaretsiz | 5 yolculuk + 20 koşu son çare kapalı / açık |
