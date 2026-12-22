# Adım 3 — Uzman hasar haritasını otomatik indirme (TAMAM (K-11, 2026-12-23))

## Durum

**TAMAM (K-11, 2026-12-23).** Yusuf orijinal ZIP'lerle denedi: hasarsız 4270 m, R=25 için 4522 m. Otomatik indirme hâlâ mümkün değil, veri elle indirilen ZIP'ten açılıyor.

Not (Kuzey'in bilgisayarı, 2026-12-23): Kuzey Copernicus'a giriş yaptıktan sonra EMSR648 sayfası (mapping.emergency.copernicus.eu/activations/EMSR648/) açıldı. Vektör ZIP bağlantıları açık bir S3 adresine gidiyor (`https://cems-mapping-website.s3.eu-west-1.amazonaws.com/static/activations/EMSR648/<ad>_vector.zip`) ve `curl` ile girişsiz indi (HTTP 200; AOI04 7,07 MB, AOI16 0,48 MB, AOI17 v2 0,35 MB). `fetch_emsr --yerel ... --hedef data/emsr648_indirilen` ve `run_emsr AOI17 --veri data/emsr648_indirilen`: hasarsız 4270 m, R=10 4352 m, R=25 4522 m, R=40 4522 m. `fetch_emsr`'nin kullandığı eski API bu gece yeniden denenmedi; 15 Aralık'taki 403 kaydı duruyor. Bu S3 adresiyle otomatik indirme mümkün olabilir; bu ayrı bir karar.

**İlk durum (2026-12-15): ATLANDI.** Kabul ölçütü ("indirilen veri mevcut `data/emsr648` ile aynı AOI17 sonucunu verir") sağlanamadı, çünkü EMSR648 artık herkese açık API'den indirilemiyor. İndirme modülü yazıldı ve **açık** bir aktivasyonda (EMSR656) gerçek API ile çalıştığı gösterildi.

## Ne denendi (2026-12-15, hepsi komut çıktısı)

| İstek | Sonuç |
|---|---|
| `GET .../dashboard-api/public-activations/?code=EMSR648` (3 deneme, 5–10 sn bekleme) | HTTP 403 `{"detail":"Authentication credentials were not provided."}` |
| `GET .../dashboard-api/public-activations-info/?limit=300` | 272 aktivasyon; en eskisi EMSR656. **EMSR648 listede yok** |
| `GET .../public-activations/?code=EMSR940` ve `EMSR656` | HTTP 200 (açık) |
| `GET .../backend/EMSR648/EMSR648_products.zip` ve tek ürün ZIP kalıpları | HTTP 404 `{"detail":"No Activation matches the given query."}` |
| S3 kovası `rapidmapping-viewer/EMSR648/AOI17/...json` | HTTP 403 AccessDenied |

| Eski portal `emergency.copernicus.eu/mapping/list-of-components/EMSR648` ve `/mapping/download/...` | HTTP 404 |
| GDACS aynası `gdacs.org/contentdata/maps/copernicus/API/EQ/...` | "Request Rejected" |
| HDX (data.humdata.org) `name:*emsr648*` | 0 kayıt |
| Backend `.../EMSR648/AOI17/GRA_PRODUCT/...zip?type=vectors` | HTTP 404 "No Activation matches" |

Yorum: EMSR648 (Türkiye depremi) aktivasyonu herkese açık listeden çıkarılmış; ayrıntısı oturum açmış kullanıcıya veriliyor. Bu bir hesap/erişim kısıtı; kurala göre adım atlandı.

## Ne yapıldı

- `scripts/fetch_emsr.py`:
  1. `aktivasyon(kod)`: detay uç noktasını çağırır.
  2. `urunler(akt, tur="GRA", aoi=None)`: `aois[].products[].downloadPath` alanlarını süzer (GRA = hasar derecelendirme haritası).
  3. `indir_ve_ac(url, hedef)`: ZIP'i indirir, `<hedef>/<zip adı>/` içine açar, iç içe ZIP'leri de açar.
  4. Hata yönetimi: 401/403/404 kalıcı (tekrar yok), 5xx ve bağlantı hataları için 3 deneme, `5·2^i` sn bekleme (Adım 2 ile aynı mantık).
  5. Güvenlik: ZIP içinde `..` veya mutlak yol varsa açmaz (zip-slip).
- Canlı kanıt (açık aktivasyon): `python -m scripts.fetch_emsr EMSR656 --aoi AOI01 --hedef <geçici>` → `1 urun`, `EMSR656_AOI01_GRA_PRODUCT_v2 | 8 shp`, 71 MB. (Veri repoya girmedi.)
- Canlı kanıt (EMSR648): çıkış kodu 2, mesaj `ERISIM YOK: ... HTTP 403`.
- `tests/test_fetch_emsr.py`: 5 internetsiz test (403'te beklemeden hata, 5xx'te üstel bekleme, ürün süzme, `run_emsr` arama kalıbına uyum, zip-slip engeli).

## Neden bu yöntem

- Kullanıcı arayüzü yerine **API**: Tekrarlanabilir. Tez savunmasında "veriyi şu komutla, şu sürümüyle aldım" denebilir.
- Sadece **GRA** ürünü: Rota için bina hasar sınıfı (`damage_gra`: Destroyed / Damaged / Possibly damaged / No visible damage) gerekiyor; FEP (ilk tahmin) ve DEL (afet sınırı) ürünleri bina düzeyinde değil.
- 403'te tekrar denememek: Kimlik eksikse 3 kez sormak sonucu değiştirmez, sadece süre kaybı.

## Elle indirilen ZIP ile tamamlama (`--yerel`)

Hesapla indirilen ZIP'ler aynı kodla açılıp doğrulanır:

```bash
LC_ALL=C python -m scripts.fetch_emsr EMSR648 --yerel ~/Downloads/EMSR648_AOI*_vector.zip --hedef data/emsr648_indirilen
# ekrana yazılan komut, örn.:
LC_ALL=C python -m scripts.run_emsr AOI17 --veri data/emsr648_indirilen/EMSR648_AOI17_GRA_PRODUCT_r1_RTP01_v2_vector
```

Uçtan uca deneme (2026-12-15): mevcut `data/emsr648` AOI17 klasörü ZIP'lenip `--yerel` ile açıldı → 9 shp → `run_emsr` → `Hasarsiz rota: 4270 m`, `25,26,282,ACIK,4522,253,0`. Yani hesapla indirilen dosya aynıysa kabul ölçütü tek komutla sınanır.

## Sınırlamalar ve kullanıcının yapması gerekenler

- EMSR648'i otomatik indirmek için Copernicus hesabı gerekiyor. Hesapla giriş yapılırsa API'nin hangi kimlik doğrulamasını (oturum çerezi / token) beklediği **doğrulanmadı**. `_get` fonksiyonu `headers=` / `cookies=` parametrelerini `requests.get`'e aktaracak şekilde yazıldı; hesap alınınca denenebilir.
- Yeni ürünlerin ZIP içi düzeni bir klasör daha derin (`<zip>/<zip>/…shp`); `run_emsr`'nin `*/*<ad>*.shp` kalıbı yeni düzeni bulmaz. EMSR648 eski düzende olduğu için şimdilik değiştirilmedi.
- Mevcut `data/emsr648` (Adım 1'de elle kopyalandı) kullanılmaya devam ediyor; AOI17 sonucu değişmedi (4270 m / 4522 m).
- Lisans: Copernicus EMS verisi ücretsiz; kullanırken kaynak belirtmek zorunlu ("Copernicus Emergency Management Service (EMSR648)").
