# Otonom çalışma planı (Adım 2–8)

Tarih: 2026-12-15. Dal: `v4-otonom` (v4'ten açıldı). Bilgisayar: Kuzey'in laptopu (RTX 5000 Ada 16 GB, disk 30 GB boş).

## 0. Durum analizi (başlangıçta ölçülen)

| Konu | Durum | Kanıt |
|---|---|---|
| Adım 1 | Tamam. Dosyalar Drive'da (Maxar tif'leri), checkpoint'ler `~/disaster_routing_V3/checkpoints`, tif'ler `~/disaster_routing_V3/inputs` | Kullanıcı notu + Drive klasör listesi |
| Checkpoint'ler | `checkpoints/post_best.pth`, `best_model.pth` V3'ten kopyalandı; `data/kate_cd` → V3'teki KATE-CD'ye sembolik bağ | `ls checkpoints` |
| Testler | `14 passed` (T6 artık atlanmıyor: `ayri 0.5129, mozaik 0.5098, fark 0.0031`) | `pytest -q tests -s` |
| AOI17 | `Hasarsiz rota: 4270 m`, `25,26,282,ACIK,4522,253,0` | `python -m scripts.run_emsr AOI17` |
| Overpass | overpass-api.de bu IP'yi **kalıcı engellemiş** (HTTP 200 + `"permanently banned"`); AOI17 eski önbellekten geliyor. kumi/private.coffee sunucuları arızalı; maps.mail.ru çalışıyor ama ara ara 504 | curl çıktıları |
| Copernicus | Liste uç noktası açık (272 aktivasyon, EMSR656'dan yenisi). EMSR648 listede yok; `public-activations/?code=EMSR648` → 403 "Authentication credentials were not provided" | curl, 3 deneme |

### Verinin yeri (bu laptop)

| Veri | Yer | Kaynak |
|---|---|---|
| Fay kırığı çizgileri (Reitman ve ark. 2023, v1.1) | `data/fay/surface_rupture_lines_v1.1_202402.geojson` | ScienceBase 644ad9afd34e45f6ddccf736 (DOI 10.5066/P985I7U2), indirildi. Yusuf'taki kopya bu laptopta yoktu. |
| Sıvılaşma (Zhu 2017 genel model) | `data/sivilasma/zhu_2017_general_model.tif` (572 109 bayt) | USGS olay us6000jllz, ground-failure ürünü (gf_version 14), indirildi. Boyut Yusuf'taki dosyayla aynı (572 KB). |
| EBD (Türkiye depremi bina hasarı) | `data/ebd_turkey/EARTHQUAKE-TURKEY/{images,masks}` (3776 dosya) | Laptopta zaten vardı |
| KATE-CD | `~/disaster_routing_V3/data/kate_cd` (bağ: `data/kate_cd`) | V3 |
| Maxar görüntüleri | `~/disaster_routing_V3/inputs/*.tif` | V3 |

## Adım başına yöntem, veri, kabul ölçütü

| Adım | Yöntem | Veri | Kabul ölçütü |
|---|---|---|---|
| 2 Deprem günü haritası | `load_graph(..., tarih=)`; OSMnx Overpass ayarına `[date:"2023-02-05T00:00:00Z"]`; istekler `dr/overpass.py` üzerinden: sunucu listesi, sunucu başına 3 deneme, 5·2^i sn bekleme, sunucudan bağımsız önbellek; eski OSMnx önbelleği önce kullanılır | Overpass (attic) | AOI17 tarihli grafı kurulur; bugünkü grafla düğüm/kenar farkı raporlanır; internetsiz test |
| 3 Copernicus indirme | `scripts/fetch_emsr.py`: resmî dashboard API'si → `downloadPath`/`productsPath` ZIP'leri, 3 deneme üstel bekleme | Copernicus EMS | İndirilen veri `data/emsr648` ile aynı AOI17 sonucunu verir. Erişim kısıtlıysa **atla, nedenini yaz** |
| 4 Fay hattı | Çizgileri grafın UTM'ine çevir, `close_edges_near(G, cizgiler, R)` | `data/fay/...geojson` | Test + AOI17'de kapanan kenar sayısı ve rota farkı (AOI17'yi fay kesmiyorsa bunu sayıyla göster; kesen AOI16'yı da raporla) |
| 5 Sıvılaşma | Kenar orta noktasında rasterdan olasılık oku; eşiği aşan kenara `delay` ekle (kapatma yok) | `data/sivilasma/zhu_2017_general_model.tif` | Test + eşik 0,05/0,10/0,20 duyarlılık tablosu |
| 6 Model yeniden eğitimi | EBD maskelerinden ikili hasar etiketi; augmentation (çevirme, döndürme, renk); yeni checkpoint adı (`checkpoints/ebd_*.pth`), eskilerin üzerine yazılmaz | EBD, KATE-CD, Maxar | KATE-CD test Dice/IoU/P/R eski 3 kanal modelle (Dice 0,4897) aynı eşikte karşılaştırılır; negatif kontrol: 2022-07-26 güçlü tespit < ½ × 2023-02-11. Tutmazsa dürüstçe yaz, eski model varsayılan kalır |
| 7 "Emin değilim" | Olasılık [alt, üst) aralığı belirsiz; belirsiz kenarlar ayrı işaret (`uncertain`); iki rota: en kısa ve en güvenli (belirsiz kenarlara ceza) | Model olasılık haritası / EMSR "Possibly damaged" | Test + AOI17 iki rotanın uzunluk ve risk karşılaştırması |
| 8 Web arayüzü | Flask + Leaflet; `/api/rota` iki nokta alır, iki rota + katmanlar (GeoJSON) döner | Adım 2–7 çıktıları | Sunucu açılır, API testi rota döndürür, README'de talimat |

## Her adım sonunda

1. `LC_ALL=C python -m pytest -q tests` → FAILED yok.
2. `LC_ALL=C python -m scripts.run_emsr AOI17` → 4270 m ve R=25 için 4522 m.
3. `docs/ACIKLAMA_ADIM_N.md`, DURUM.md tarihli bölüm, commit "Adım N: ...", `myrepo v4-otonom`'a push (origin'e izin yoksa).

Dış nedenle tıkanma: 3 deneme, üstel bekleme; olmazsa DURUM.md'ye neden, adım atlanır.
