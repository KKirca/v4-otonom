# Otonom çalışma raporu: HEDEFLER.md Adım 2–8

> **15 Aralık 2026'nın durumudur.** Adım 3 ve 6 sonradan bitti (K-11, K-17), varsayılan model `temiz_seed1` oldu (K-18), sayfa artık internetsiz çalışıyor. Güncel durum `DURUM.md`'de.

- Tarih: 2026-12-15. Dal: `v4-otonom`. v4 ve main dallarına dokunulmadı.
- Her sayı bir komut çıktısından alındı; ayrıntılar DURUM.md'de, yöntem açıklamaları `docs/ACIKLAMA_ADIM_<N>.md` dosyalarında.
- Son durumda testler `52 passed`, `run_emsr AOI17` hasarsız 4270 m, R=25'te `25,26,282,ACIK,4522,253,0` veriyor. Bu temel değerler hiçbir adımda değişmedi.

## Özet tablo

| Adım | Konu | Durum | Ana sonuç |
|---|---|---|---|
| 2 | Deprem günü haritası | **TAMAM** | AOI17'de yol sayısı 228 (2023-02-05) ve 583 (bugün); hasarsız rota 4081 m ve 4270 m |
| 3 | EMSR otomatik indirme | **ATLANDI** (otomatik indirme) | EMSR648 hesap istiyor (HTTP 403); modül EMSR656'da çalışıyor; elle indirme için `--yerel` var |
| 4 | Fay kırığı | **TAMAM** | AOI17'de etkisiz (en yakın kırık 890 m); AOI16'da R=20 ile 48 kenar kapandı |
| 5 | Sıvılaşma | **TAMAM** | Eşik 0,10'da 433 kenar (%19,5); 100 rastgele çiftte ortalama uzama %0,85 |
| 6 | Türkiye verisiyle yeniden eğitim | **KISMİ** (ölçüt tutmadı) | Yeni modeller daha kötü ve Maxar'da kör; eski model varsayılan |
| 7 | "Emin değilim" katmanı | **TAMAM** | κ=3'te 26/100 rota değişti; belirsiz yol rota başına 88,3 m'den 33,0 m'ye indi, rota ortalama +64,1 m uzadı |
| 8 | Web harita arayüzü | **TAMAM** | Flask + Leaflet, `bash web/baslat.sh`; Chrome'da denendi |

## Adım 2: Deprem günü haritası (TAMAM)

- `load_graph(..., tarih="2023-02-05")`, Overpass attic sorgusu ile çalışıyor. Değişiklik yalnız `load_graph`'ta; `edge_cost`, A* ve sezgisel fonksiyona dokunulmadı.
- `dr/overpass.py` birden çok sunucuyu sırayla dener, her sunucuda 3 deneme yapar ve aralarda üstel olarak bekler.
- AOI17:

  | Harita | Düğüm | Kenar | Yol km | Hasarsız rota |
  |---|---|---|---|---|
  | Bugün | 762 | 2219 | 200,06 | 4270 m |
  | 2023-02-05 | 397 | 1130 | 122,63 | 4081 m |

- Deprem günü haritasıyla R=25: 10 kenar kapalı, temizleme gerekiyor (2 segment), 4391 m.

## Adım 3: EMSR otomatik indirme (ATLANDI: otomatik indirme)

Güncelleme 2026-12-23: TAMAM (K-11)

- Neden atlandı: EMSR648 için Copernicus API "Authentication credentials were not provided" (403) dönüyor. Açık listede yok (liste EMSR656'dan başlıyor). Eski portal, GDACS, HDX ve ürün zip adresleri de kapalı.
- Ne çalışıyor:
  - `scripts/fetch_emsr.py`, EMSR656 AOI01'den GRA ürününü indirip açtı.
  - `--yerel` seçeneği elle indirilen ZIP'lerle uçtan uca denendi: 4270 m / 4522 m.
- EMSR648 hesaplaması bundan **etkilenmiyor**; mevcut veriyle çalışıyor.

## Adım 4: Fay kırığı (TAMAM)

- Veri: USGS Reitman 2023 yüzey kırığı çizgileri. Kırığa R=20 m yakın kenar kapanır (K-6).
- AOI17: Yakındaki 9 kırık çizgisinin en yakını ağdan 890 m uzakta. 0 kenar kapandı, rota değişmedi.
- AOI16:
  - R=1/20/50 ile kapanan kenar sayısı 30/48/110.
  - A→B rotası 6290 m (EMSR ile 6400 m).
  - Fayın iki yakası arasındaki rota fay katmanı olmadan 1276 m, fay katmanıyla 3840 m.

## Adım 5: Sıvılaşma (TAMAM)

- Veri: USGS Zhu 2017 modeli. Kenar değeri, kenar boyunca okunan en büyük piksel değeri. Eşik 0,10'u geçen kenara uzunluğu kadar gecikme eklenir; kenar kapatılmaz (K-7).
- AOI17 eşik duyarlılığı:

  | Eşik | Etkilenen kenar | Kenarların oranı |
  |---|---|---|
  | 0,05 | 625 | %28,2 |
  | 0,10 | 433 | %19,5 |
  | 0,20 | 172 | %7,8 |

- Standart A→B rotası değişmedi.
- 100 rastgele çift (eşik 0,10): 21 rota değişti, rotadaki riskli yol 0,246 km'den 0,188 km'ye indi.

## Adım 6: Türkiye verisiyle yeniden eğitim (KISMİ)

- Eğitim: KATE-CD, EBD (sınıf 3–4 = hasar), deprem öncesi görüntüler ve Kilis Maxar zor negatifleri; 3 tohum, her biri yaklaşık 1 saat. Eski checkpoint'lerin üzerine yazılmadı.
- Sonuçlar (KATE-CD testi, eşik 0,5):

  | Model | KATE-CD Dice | EBD Dice | Tespit 2022 (güçlü) | Tespit 2023-02-11 (güçlü) |
  |---|---|---|---|---|
  | Eski (`post_best.pth`) | **0,4898** | 0,0127 | 84 (17) | 69 (11) |
  | Seed 1 | 0,2374 | 0,0000 | 0 | 0 |
  | Seed 2 | 0,2556 | 0,0000 | 0 | 0 |
  | Seed 3 | 0,3802 | 0,0000 | 0 | 0 |

- Negatif kontrol ölçütünü (güçlü tespit 2022 < 0,5 × güçlü tespit 2023) hiçbir model geçmedi.
- Neden:
  - Maxar görüntüleri eğitimde yalnız negatif olarak vardı. Model "Maxar görünümü = hasarsız" kısayolunu öğrendi; Maxar'da en büyük olasılık 0,000.
  - Yaklaşık 25. epoch'tan sonra model her yere "hasarsız" demeye başladı. Kayıp ortalamasına dayalı seçim kuralı bu çökmüş epoch'ları seçti.
- Karar K-9: Varsayılan model eski `post_best.pth` olarak kaldı.

## Adım 7: "Emin değilim" katmanı (TAMAM)

- Belirsiz kenar: EMSR'de "Possibly damaged" olan ya da model olasılığı [0,2; 0,5) aralığında olan yol. Bu işaret maliyeti değiştirmez. En güvenli rota, belirsiz kenarlara κ×uzunluk ek ceza verilen bir kopya grafta aynı A* ile bulunur (K-8).
- AOI17: 133 belirsiz kenar. A→B için iki rota aynı (4522 m); B'ye giden son 676 m'lik belirsiz yol kaçınılmaz.
- 100 rastgele çift (κ=3):
  - 26 rota değişti.
  - Rota başına belirsiz yol 88,3 m'den 33,0 m'ye indi; bunun bedeli ortalama +64,1 m.
- Kalibrasyon (eski model, KATE-CD test): olasılığı [0,2; 0,5) aralığındaki piksellerin %27,6'sı gerçekten hasarlı.

## Adım 8: Web harita arayüzü (TAMAM)

- `web/app.py` (Flask) ve `web/static/index.html` (Leaflet). Başlatmak için: `bash web/baslat.sh`, sonra http://127.0.0.1:5000.
- Arayüz EMSR, fay, sıvılaşma ve belirsiz katmanlarını gösteriyor; tıklanan iki nokta için en kısa ve en güvenli rotayı çiziyor.
- AOI17 gerçek sunucu: 26 kenar kapalı, 686 gecikmeli, 133 belirsiz. Örnek A–B iki rotası 4522 m.
- Bölge dışındaki nokta 400 hatası veriyor. 8 web testi geçiyor.

## Açık riskler

1. **Overpass erişimi:** overpass-api.de bu IP'yi kalıcı engelledi. Tarihli harita indirmesi şu an yalnız maps.mail.ru'ya bağlı ve bu sunucu ara sıra 504 veriyor. Önbellek (`cache/`) silinirse yeniden indirmek zor olabilir.
2. **Hasar modeli sahada güvenilir değil:** Eski model enkazsız 2022 görüntüsünde de 84 tespit veriyor; Adım 6 bunu düzeltemedi. Hasar bilgisi için ana kaynak EMSR uzman haritası olarak kalmalı; model çıktısı yalnızca "belirsiz" bilgisi olarak sunulmalı.
3. **Fay ve sıvılaşma eşikleri:** R=20 m ve eşik 0,10 literatüre ve duyarlılık analizine dayanıyor; sahada doğrulanmadı.
4. **Kilis Maxar parçalarının kesin çekim tarihleri** doğrulanmadı.
5. **Yeni bağımlılık:** Web arayüzü Flask gerektiriyor (environment.yml'e eklendi). Leaflet CDN'den yüklendiği için harita sayfası internet ister.

## Kullanıcının yapması gerekenler

1. **EMSR648 (Adım 3):** rapidmapping.emergency.copernicus.eu'da hesapla AOI17 vektör ZIP'ini indirin, sonra şunu çalıştırın:
   `LC_ALL=C python -m scripts.fetch_emsr EMSR648 --yerel ~/Downloads/EMSR648_AOI*_vector.zip --hedef data/emsr648_indirilen`
   Ekrana yazılan `run_emsr` komutu 4270 m / 4522 m verirse Adım 3 tamamlanmış olur.
2. **Başka bilgisayarda kurulum:** `conda env update -f environment.yml` (Flask için). Fay ve sıvılaşma verisinin indirme komutları README'de.
3. **Adım 6'yı ilerletmek isterseniz:**
   - Seçim kuralını Dice'a çevirin.
   - Maxar 2023-02-11 görüntüsünden elle birkaç pozitif enkaz etiketi ekleyin.
   - Ayrıntılar: `docs/ACIKLAMA_ADIM_6.md`, "Alternatifler".
4. **Birleştirme:** `v4-otonom` dalını inceleyip uygun görürseniz v4'e kendiniz birleştirin (otonom çalışmada v4/main'e dokunulmadı).
5. Depoda git'e eklenmemiş 8 GB'lık `train_images_labels_targets.tar.tar` dosyası duruyor; ne yapılacağına siz karar verin.

> **Not (2026-12-24, K-15):** Bu rapordaki yol uzunluğu toplamları (km) çift yönlü yolları iki kez sayar. Tek sayımla AOI17: bugün 105,57 km, 2023-02-05 66,44 km, fark 39,14 km; sıvılaşma eşiği 0,10'u aşan yol 25,3 km. Rota uzunlukları etkilenmez. Rapordaki sayılar değiştirilmedi.
