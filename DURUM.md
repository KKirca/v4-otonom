# DURUM

## 2026-12-28 — Yaya final sınavı bitti: ölçüt tuttu (dal `yaya-sinavi`, `kamyon/yaya_sinavi/YUSUF_ICIN_FINAL.md`)
- T5 (`b7430ca`), durulabilir koşularda çarpma: hafif simülatör **0 / 379**, CARLA **0 / 24**; cisme çarpma ve kod hatası 0. Bir kez koşuldu, kesinti yok. Yalnız simülasyon.
- Ölçüt ölçümden önce gönderildi (`2803728`); ayrıntı `kamyon/yaya_sinavi/FINAL.md`, ham sonuç `kamyon/yaya_sinavi/sonuc/`. Finaldeki tohumlar bir daha koşulmaz.
- **Beklenen:** Yusuf ve Kuzey `v4`'e PR'ı birlikte açacak.

**Aktif adım: otonom kamyon simülasyonu, Aşama C — bitti, inceleme ve birleştirme kararı bekliyor (`otonom-kamyon` dalı, `sim/DURUM_SIM.md`)** — `iyilestirme-analiz` `v4`'e birleşti (PR #3) — Adım 6 bitti (K-17); model rotaya ve web'e bağlandı (K-18, `docs/ACIKLAMA_ADIM_7_MODEL.md`); yol kapatma kuralı S7 oldu (K-19); PR metni `docs/PR_ADIM6.md`
Son güncelleme: 2026-12-26

**Bugün geçerli olan:** varsayılan model `temiz_seed1` + Microsoft süzgeci (K-18); model binalarında kural S7 (K-19), EMSR blokları 25 m; testler `299 passed` (`otonom-kamyon`); AOI17 4270 m / R=25 4522 m. Aşağıdaki tarihli kayıtlar o günün hâlidir ("varsayılan `post_best.pth`", "birleştirilmedi" gibi ifadeler eskidir).

## 2026-12-27 — Yaya denemesi (dal `yaya-sinavi`, `kamyon-birlesik` 475a527 üstünden)
- Ölçüt (çarpma 0) **tutmadı**. Hafif simülatör, durulabilir koşular: T4 27 / 107, Kuzey 10 / 115 çarpma. CARLA, T4: 1 / 15. T4'ün 27 çarpmasının hepsi yatan insan. Sürücü kodu değişmedi.
- CARLA'daki alçak engel algısı yatan insanı 9 / 9 koşuda, 8,0–13,9 m kala gördü. Nedenler ve öneriler: `kamyon/yaya_sinavi/RAPOR.md`.
- **Beklenen:** Yusuf'un düzeltmesi, sonra bir kez final (tohum 70000+, koşulmadı): `cd kamyon && bash yaya_sinavi/final.sh`.

## 2026-12-26 — Otonom kamyon simülasyonu (dal `otonom-kamyon`)
- Son kod: basit ortam sürüş 30 / 30, enkaz 70 / 70, kapalı yol 50 / 50; CARLA 10, 10, 9 / 10; Kahramanmaraş işaretsiz 15 / 20 (eşik 17, **kaldı**), bütün zincir 20 / 20. 220 koşuda çarpışma yok. Önceki ölçümler ve kalanlar: `sim/SONUCLAR.md`.
- Sade anlatım `docs/ACIKLAMA_KAMYON.md`, tasarım `sim/TASARIM.md`, çalıştırma `sim/README.md`. `dr/` ve `web/` değişmedi.
- Testler: `299 passed`. AOI17: 4270 m / R=25 4522 m (değişmedi). Tez v4 git dışı: `outputs/tez/tez_metni_v4.md`.
- **Kuzey'den beklenen:** `PLAN_KUZEY.md` bulunamadı, plan mesajdan yazıldı; son çare kuralı ve birleştirme kararı.

## 2026-12-26 — README düzeltmesi (dal `readme-duzeltme`)
- Kurulum komutu artık `v4` dalını indiriyor (birleştirme yapıldı); dosya listesine bugünkü model, süzgeç ve S7 dosyaları eklendi. Testler `277 passed`.

## 2026-12-25 — Gece çalışması
- İş 1 bitti: PR metni K-10 – K-19 oldu (tek PR), `v4` ile birleştirme provası çakışmasız, orada `272 passed`; eskimiş ifadeler düzeltildi.
- İş 2 bitti: var olan `data/model_isaret/<ad>.geojson` artık yalnız `--uzerine-yaz` ile değişir; 4 yeni test, toplam `276 passed` (iş 4 sonunda `277 passed`).
- İş 3 bitti: README'ye "Git'te olmayan dosyalar" ve temiz kurulum eklendi; adında boşluk olan yeni bir klasörde, yeni conda ortamıyla baştan sona uygulandı (PyTorch'suz `247 passed`, 0 hata). `opencv` ortama eklendi, aynı anda iki harita indirilirken tarihin karışması düzeltildi. `docs/HIZLI_BASLANGIC.md` yazıldı; `temiz_seed1` Drive'dan indirilip SHA256'sı doğrulandı.
- İş 4 bitti: sayfa gerçek tarayıcıyla 5 bölge × 2 harita × 2 kural denendi, gösterim akışı internetsiz 3 kez aynı sonucu verdi. Masaüstü simgesi kuruldu, `gio launch` ile açıldı (fareyle tıklama denenmedi). Yedek: `outputs/demo_yedek/`.
- İş 5 bitti: tez v3 (git dışı) – iki yazar, parametre sayıları, karolar bölümü, özet ve sonuç taslağı, 15 kaynaklık giriş notu, eksik listesi, 8 ve 85 daireli Şekil 2b. KATE-CD'de hasarsız piksel %98 değil **%96,4** çıktı.
- İş 6 bitti: 78 sayı kontrolünde uymayan yok (`outputs/tez/sayi_kontrolu.md`).
- İş 7 bitti: `outputs/tez/tez_v3.docx`, 21 sayfa, sayfalar resim olarak tek tek bakıldı. Şekil 1'in kesilen yazısı `scripts/tez_sekil.py`'de düzeltildi.
- İş 8 bitti: git geçmişinde şifre, anahtar veya model bulunmadı. Karar bekleyen: v4-otonom'un açık sürümündeki 5 eski model ve origin/main'deki xBD verisi (`outputs/gece_2026-12-25/gizli_tarama.md`).
- İş 9 bitti: `277 passed`, 0 atlanan; AOI17 4270 / 4522 m; tez dosyaları Drive'daki `tez` klasörüne yüklendi (Şekil 2b JPG olarak).

## 2026-12-24 — K-19 uygulandı: S7 model binaları için varsayılan (dal `iyilestirme-analiz`)
- Yusuf ve Kuzey onayladı, K-19 `KARARLAR.md`'de. Kahramanmaraş bir kez ölçüldü (`logs/maras_s7_olcum.md`, `docs/YOL_KAPATMA.md` Bölüm 12), sonuç kuralı değiştirmedi.
- 1000 çift, 1 km geniş ağ, 25 m → S7: rotasız 362 → 104; belirsiz yoldan geçen 206 → 484; belirsiz yolsuz 432 → 412, bunların saha içinde kalanı (işaretlere göre açık) 194 → 211. Kapanan yol 154 → 66, yanında gerçek yıkık olan %84,4 → %92,4. Kontrol: 25 m'de 638 rota, önceki %63,8 ile aynı.
- Varsayılan S7 yalnız model binalarında; 25 m seçenek (sayfa, `kural="25m"`, `--kural 25m`). EMSR blokları 25 m'de. Kahramanmaraş sayfası iki haritayla açılıyor.
- Testler: `272 passed`. AOI17: 4270 m / R=25 4522 m (değişmedi).
- **Sırada:** `iyilestirme-analiz` dalının incelenmesi ve birleştirme kararı (Yusuf ve Kuzey).

## 2026-12-24 — Yol kapatma kuralı incelemesi (ölçüm ve K-19 öncesi kayıtlar)
- Ayrıntı: `docs/YOL_KAPATMA.md`. İslahiye merkezinde S0 ile kapalı çift: model %36,3, BRIGHT'ın gerçek yıkıklarıyla %92,4. Sorun kuralda.
- Kahramanmaraş: S0 %31,1 açık, yol ağı 1 km genişleyince %63,8 (yarısı saha sınırından). Öbür seçenekler orada denenmedi.
- Etiketleri yapay zekâ verdi. **Kuzey'den beklenen:** `outputs/yol_kontrol/yol_kontrol.html` → CSV → `python -m scripts.yol_kontrol cevap <csv>`.

- K-18 denetimi: iki hata düzeltildi, 12 kaçan bozma için test eklendi (`docs/DENETIM_K18.md`). Gösterim: `docs/DEMO_AKISI.md`; sunucu bölgeleri önceden hazırlıyor, AOI04 8,7 sn → 0,5 sn.
- İslahiye hata incelemesi `logs/islahiye_hata.md` (8 yön ortalaması yalnız aday). Öneriler ve jüri soruları: `docs/IYILESTIRME_ONERILERI.md`. Tez taslakları git dışı: `outputs/tez/`.
- Testler: `242 passed`. AOI17: 4270 m / R=25 4522 m (değişmedi). KARARLAR.md, HEDEFLER.md ve varsayılanlar değişmedi.

- Kuzey'in kontrolü geldi (23 resim, `docs/yol_etiket/kuzey_cevap.csv`): uyum 7 / 10, öneri değişmedi (15 m: kapalı 5 / 5, açığı yanlış kapatma 26 / 44; S0 36 / 44). Karar hâlâ parça 48'e bağlı ve onu insan kontrol etmedi. Şart (1) sağlandı.

- **Taze sınama (181 yeni yol parçası, `docs/YOL_KAPATMA.md` Bölüm 8–9):** yeni seçenek S7. Geçici seçim S7: uyarısız kapalı 0 (15 m: 0), açığı yanlış kapatma 15 / 79 (15 m: 34 / 79), ama kapalı 2 / 19 yola yalnız "belirsiz" dedi. Etiketler yalnız yapay zekânın. Testler: `250 passed`.
- **Kuzey'in ikinci kontrolü işlendi, son seçim S7** (`docs/YOL_KAPATMA.md` Bölüm 10): kapalıyı kapatma 18 / 20 (%90, ek şart %80 tuttu), uyarısız kapalı 0, açığı yanlış kapatma 18 / 84 (15 m: 38 / 84). Uyum: kapalı 18 / 19, kısmen 0 / 4, açık 10 / 12. 142 etiketi insan kontrol etmedi. Parça 48'i Kuzey "kısmen" gördü; ilk 60'ın önerisi 15 m'den S4'e döndü. Testler: `251 passed`.

- **S7 önce seçenek olarak eklendi (2026-12-24; K-19'dan sonra varsayılan oldu):** `senaryo_kur(..., kural="S7")` ve sayfada "Yol kapatma kuralı". Yeni bölge "İslahiye (model)". Rota kodu 181 yolda `scripts/yol_taze.py` ile birebir aynı kararı veriyor (`tests/test_s7.py`). Ekran görüntüleri: `outputs/s7_ekran/` (git dışı).
- Sayfada iki kural için de yeni: belirsiz yoldan geçen rotada uyarı, açık rota yoksa numaralı ve nedenli engeller. EMSR bölgelerinde S7 hiçbir şeyi değiştirmez.
- Testler: `271 passed`. AOI17: 4270 m / R=25 4522 m (değişmedi).

**K-19 taslağı (onaylandı ve uygulandı 2026-12-24; geçerli metin `KARARLAR.md`):**
1. **Kapsam:** yalnız modelin tek tek işaretlediği binalar (K-18 "kapat" işaretleri, p ≥ 0,60). EMSR blokları 25 m'de kalır; AOI17 4522 m değişmez. Modelin 0,50–0,60 işaretleri K-18'deki gibi belirsiz kalır.
2. **Kural S7:** enkaz taşması (9,4 m) düşüldükten sonra yolda 3,5 m'den az yer kalıyorsa yol kapanır. Kapanmıyor ama bina yol çizgisine 15 m ya da daha yakınsa yol belirsiz olur, +50 m gecikme alır.
3. **Belirsiz yol "açık" diye sunulmaz:** rota belirsiz yoldan geçiyorsa sayfa bunu yazar. Sınamada kapalı 20 yolun 2'sine yalnız "belirsiz" denmişti.
4. **Açık rota yoksa:** sayfa "Açık rota yok" der, en az riskli geçişi çizer; engelleri haritada ve listede 1, 2, 3 diye numaralar, her birinin nedenini (EMSR / fay / model) ve uzunluğunu yazar. "Geçilebilir" demez.
5. **Saha dışı:** yol ağı 1 km genişletilir; saha dışından geçen yol ayrı bir "bilinmiyor" renginde çizilir, "açık" denmez.
6. **Dayanak:** İslahiye, 181 yeni yol parçası, önceden yazılan seçim kuralı; enkaz mesafesi Elbistan 2023 ölçümü (Sustainability 17:1254). **Sınır:** 142 etiket yalnız yapay zekânın, tek ilçe.
7. **Onaydan sonra:** KARARLAR.md'ye yazılır, uygulanır, Kahramanmaraş'ta bir kez ölçülür. O sonuç kuralı değiştirmek için kullanılmaz.

## 2026-12-15 — Otonom çalışma başlangıcı (Kuzey'in laptopu)
- Adım 1 tamam sayıldı (kullanıcı notu): dosyalar Drive'da, checkpoint'ler `~/disaster_routing_V3/checkpoints`, tif'ler `~/disaster_routing_V3/inputs`.
- `checkpoints/post_best.pth` ve `best_model.pth` V3'ten kopyalandı; `data/kate_cd` → `~/disaster_routing_V3/data/kate_cd` sembolik bağ. T6 artık çalışıyor: `T6 karolama | ayri: 0.5129 | mozaik: 0.5098 | fark: 0.0031`, `14 passed`.
- overpass-api.de bu IP'yi kalıcı engelledi (cevap: "Your queries are permanently banned"). AOI17 önbellekten çalışıyor.
- Fay (`data/fay/`) ve sıvılaşma (`data/sivilasma/`) verileri USGS'ten indirildi (bu laptopta yoktu).

## 2026-12-15 — Adım 2: Deprem günü haritası — TAMAM
- `load_graph(..., tarih="2023-02-05")` + `dr/overpass.py` (sunucu listesi, 3 deneme, 5·2^i sn bekleme, önbellek). Açıklama: `docs/ACIKLAMA_ADIM_2.md`.
- AOI17: bugün 762 düğüm / 2219 kenar / 105,57 km; 2023-02-05: 397 / 1130 / 66,44 km. Fark 365 / 1089 / 39,14 km (`scripts.graf_karsilastir`; 2026-12-24'te tek sayıma çevrildi, K-15; eski 200,06 / 122,63 / 77,42 iki kez sayıyordu).
- Tarih kontrolü (AOI17 `way["highway"]`): 2023-02-05: 228, 2023-03-01: 384, 2024-01-01: 445, bugün: 583.
- Deprem günü haritasında R=25: TEMİZLEME GEREKLİ (2 segment), 4391 m; bugünkü haritada AÇIK, 4522 m.
- Testler: `21 passed`. AOI17: 4270 m / R=25 4522 m (değişmedi).
- Risk: tarihli veri yalnızca maps.mail.ru'dan alınabildi (ara ara 504).

## 2026-12-15 — Adım 3: Copernicus otomatik indirme — TAMAM (K-11, 2026-12-23)
- Yusuf orijinal ZIP'lerle denedi: hasarsız 4270 m, R=25 için 4522 m. Otomatik indirme hâlâ mümkün değil, veri elle indirilen ZIP'ten açılıyor.
- Not (Kuzey'in bilgisayarı, 2026-12-23): Kuzey Copernicus'a giriş yaptıktan sonra EMSR648 sayfası (mapping.emergency.copernicus.eu/activations/EMSR648/) açıldı. Vektör ZIP bağlantıları açık bir S3 adresine gidiyor (`https://cems-mapping-website.s3.eu-west-1.amazonaws.com/static/activations/EMSR648/<ad>_vector.zip`) ve `curl` ile girişsiz indi (HTTP 200; AOI04 7,07 MB, AOI16 0,48 MB, AOI17 v2 0,35 MB). `fetch_emsr --yerel ... --hedef data/emsr648_indirilen` ve `run_emsr AOI17 --veri data/emsr648_indirilen`: hasarsız 4270 m, R=10 4352 m, R=25 4522 m, R=40 4522 m. `fetch_emsr`'nin kullandığı eski API bu gece yeniden denenmedi; 15 Aralık'taki 403 kaydı duruyor. Bu S3 adresiyle otomatik indirme mümkün olabilir; bu ayrı bir karar.
- Neden: `public-activations/?code=EMSR648` → HTTP 403 "Authentication credentials were not provided." (3 deneme, üstel bekleme). EMSR648 açık listede yok (liste EMSR656'dan başlıyor). ZIP adresleri 404, S3 403.
- Yine de `scripts/fetch_emsr.py` yazıldı; açık aktivasyonda çalıştı: EMSR656 AOI01 → 1 GRA ürünü, 8 shp. Açıklama: `docs/ACIKLAMA_ADIM_3.md`.
- Testler: `26 passed`. AOI17: 4270 m / R=25 4522 m.
- Yapılacak (kullanıcı): Copernicus hesabıyla EMSR648 erişimini denemek.

## 2026-12-15 — Adım 4: Fay hattı — TAMAM
- Veri: USGS Reitman 2023 v1.1 `surface_rupture_lines` → `data/fay/` (ScienceBase'den indirildi). `dr/katmanlar.py` (`fay_kapat`, R=20 m), `scripts/run_fay.py`, `tests/test_fay.py` (5 test). Açıklama: `docs/ACIKLAMA_ADIM_4.md`.
- AOI17: en yakın kırık yol ağına 890 m; kapanan kenar 0 (R=1/20/50); rota değişmedi (4270 / 4522 m).
- AOI16: R=1/20/50 → 30/48/110 kenar kapandı. AOI A→B rotası fayı geçmiyor (6290 m, değişmedi). Fayın iki yakası (400 m) senaryosu: 1276 m → 3840 m.
- Testler: `31 passed`. AOI17: 4270 m / R=25 4522 m.

## Adım 1 "bitti" şartları
- [x] Yusuf'un laptopunda ortam hazır: conda `disaster`, Python 3.11.15, torch 2.11.0+cu128, `torch.cuda.is_available()` = True, RTX 4060 8 GB (kaynak: 2026-11-27 tarama raporu)
- [x] `pytest` kuruldu — taramada YOK çıkmıştı; Yusuf pip install pytest ile kurdu, 2026-11-27 test komutu çalıştı
- [x] V4, GitHub `Meyusun/disaster-routing` reposunun `v4` dalına gönderildi (push) — kanıt: 2026-11-27 `git push -u origin v4` → `* [new branch] v4 -> v4`
- [x] Yusuf'un laptopunda `LC_ALL=C python -m pytest -q tests` FAILED vermiyor — kanıt: 2026-11-27 internetsiz: `10 passed, 1 skipped in 2.02s`; `DR_CANLI=1` ile: `10 passed, 1 skipped in 79.80s`. Atlanan: `tests/test_model.py:7: model dosyasi veya KATE-CD verisi yok`
- [x] EMSR648 verisi `data/emsr648` içine kopyalandı ve `python -m scripts.run_emsr AOI17` çalıştı — kanıt: 2026-11-27 `python -m scripts.run_emsr AOI17 --veri data/emsr648` → `Hasarsiz rota: 4270 m`, R=25 için `4522 m` (V3 ile aynı). İlk denemede Overpass sunucusu `502 Bad Gateway` (sunucu dolu) verdi, ikinci denemede çalıştı.
- [x] Adım 1 için kurulum testi eklendi (tests/test_kurulum.py) — kanıt: 2026-11-27 normal: `LC_ALL=C conda run -n disaster --no-capture-output python -m pytest -q tests` → `13 passed, 1 skipped in 1.60s`; bozuk: `DR_VERI_KOK=/tmp/yok ... pytest -q tests/test_kurulum.py` → `1 failed, 2 passed in 0.78s`, `test_emsr_verisi_var` mesajı: `data/emsr648 eksik: README'deki 'Veri hazırlığı' adımını yap. (bakılan yer: /tmp/yok/emsr648, AOI17'de eksik: areaOfInterestA, builtUpA)`
- [ ] Model dosyaları ve Maxar görüntüleri ikinizin de erişebildiği bir yerde (aşağıdaki "Kuzey'den alınacaklar")
- [ ] Kuzey sadece README'ye bakarak testleri ve `python -m scripts.run_emsr AOI17`'yi çalıştırdı

## Kuzey'den alınacaklar (27 Kasım'ın listesi; güncel liste ve Drive yerleri README'de)
- `checkpoints/post_best.pth` (3 kanal model) ve `checkpoints/best_model.pth` (6 kanal model)
- `inputs/maxar_2022-07-26_10300100D797E100.tif`, `inputs/maxar_2023-02-11_10300100E19A4400.tif`, `inputs/maxar_2023-02-28_10300100E3154100.tif`, `inputs/maxar_2023-02-07_1040010082698700.tif` (adlar: `docs/arsiv_v3/CANLI_AKIS.md`)
- V3 notuna göre bunların hepsi `sunum_yedek.tar.gz` (367 MB) içindeydi.
- KATE-CD verisi (`data/kate_cd`). Sadece Adım 6'da gerekli.

## Yusuf'un laptopundaki önemli şeyler
- `~/disaster-routing` (eski repo, 9,6 GB): **silinmeyecek.** İçinde `data/emsr648` (AOI04, AOI16, AOI17), `data/zhu_2017_general_model.tif` (Adım 5), `data/maxar/`, takip edilmeyen 4 script ve eski `docs/Kararlar.md` var.
- Disk: 19 GB boş (%87 dolu). Büyük veri indirmeden önce yer açılmalı.
- Git: `user.name` = "Yusuf ...", `user.email` = myusufobak@gmail.com. GitHub, commit'i hesaba e-postaya bakarak bağlar. Bu e-posta GitHub hesabının e-posta ayarlarında kayıtlı değilse commit'ler hesaba bağlanmaz.

## Son yapılanlar
- 2026-11-27 — Adım 1: kurulum testi `tests/test_kurulum.py` eklendi (kütüphaneler, osmnx ≥ 2, EMSR648 verisi); README'ye "Veri hazırlığı" eklendi.
- 2026-11-27 — Adım 0 bitti: V3'ten V4'e temiz başlangıç (K-1). Testler Claude'un bulut ortamında çalıştırıldı: 10 geçti, 1 atlandı (model testi; o ortamda PyTorch yoktu).
- 2026-11-27 — Adım 1 kısmen: laptopta testler geçti (10 geçti, 1 atlandı), `run_emsr AOI17` V3 ile aynı sonucu verdi, v4 dalı GitHub'a gönderildi.
- 2026-11-27 — Yusuf'un laptopu iki kez tarandı (sadece okundu, hiçbir şey değiştirilmedi). Bütün dosyaların yeri: `docs/DOSYA_HARITASI.md`.

## Açık sorunlar
- `run_emsr` yol ağını internetten (Overpass) çekiyor; sunucu dolu olunca 502 hatası veriyor, tekrar denemek gerekiyor.
- Model testi (T6) Kuzey'in bilgisayarında çalışıyor (2026-12-15'ten beri); Yusuf'unkinde eski model dosyası olmadığı için kendini atlar.

## 2026-12-15 — Adım 5: Sıvılaşma — TAMAM
- Veri: USGS Ground Failure us6000jllz, Zhu 2017 → `data/sivilasma/`. `sivilasma_degerleri` (kenar boyunca en büyük), `sivilasma_geciktir` (eşik 0,10, gecikme = 1,0 × uzunluk; kapatmaz). Açıklama: `docs/ACIKLAMA_ADIM_5.md`.
- AOI17 eşik 0,05 / 0,10 / 0,20 → 625 / 433 / 172 kenar (%28,2 / 19,5 / 7,8). Standart A→B rotası değişmedi (4270; EMSR ile 4522), rota riskli kenardan geçmiyor.
- 100 rastgele çift (eşik 0,10): ort. uzama %0,85, rotadaki riskli km 0,246 → 0,188, 21 rota değişti.
- Testler: `36 passed`. AOI17: 4270 m / R=25 4522 m.

## 2026-12-15 — Adım 7: "Emin değilim" — TAMAM
- `dr/belirsiz.py`: belirsiz kenar işareti (maliyeti değiştirmez), en güvenli rota = grafın kopyasında belirsiz kenara κ×uzunluk (κ=3), aynı A*. `scripts/run_belirsiz.py`, `tests/test_belirsiz.py` (8 test). Açıklama: `docs/ACIKLAMA_ADIM_7.md`.
- AOI17 (EMSR "Possibly damaged" = belirsiz, 133 kenar): A→B iki rota aynı (4522 m, 676 m'lik kaçınılmaz belirsiz kenar B'ye giden son yol).
- 100 rastgele çift (κ=3): 26 rota değişti, ort. +64,1 m, belirsiz yol 88,3 → 33,0 m/rota. Örnek: 2650 m (919 m belirsiz) → 3644 m (0 m).
- Model kalibrasyonu (eski 3 kanal, KATE-CD test): olasılık [0,2; 0,5) bandında gerçek hasar oranı 0,276.
- Testler: `44 passed` (model testi CPU'da). AOI17: 4270 m / R=25 4522 m.
- Adım 6 eğitimi arka planda sürüyor (Adım 7 önce bitirildi; Adım 6 sonucu ayrı bölümde).

## 2026-12-15 — Adım 8: Web harita arayüzü — TAMAM
- `web/app.py` (Flask) + `web/static/index.html` (Leaflet), `dr/senaryo.py` (EMSR + fay + sıvılaşma + belirsiz). Başlatma: `bash web/baslat.sh`. Açıklama: `docs/ACIKLAMA_ADIM_8.md`. Flask `disaster` ortamına kuruldu (3.1.3), environment.yml'e eklendi.
- `tests/test_web.py` 8 test. Gerçek sunucu: AOI17 → kapalı 26, gecikmeli 686 (sıvılaşma 433), belirsiz 133; varsayılan A–B iki rota 4522 m. Chrome'da sayfa açılıp örnek rota çizildi.
- Testler: `52 passed` (model testi CPU'da, eğitim GPU'yu kullanıyor). AOI17: 4270 m / R=25 4522 m.

## 2026-12-15 — Adım 3 ek deneme (kullanıcı isteğiyle)
- Eski portal (404), GDACS aynası (Request Rejected), HDX (0 kayıt), backend `?type=vectors` (404) da denendi; EMSR648 hiçbirinde açık değil. Durum: ATLANDI (otomatik indirme), hesaplama etkilenmiyor (AOI17 4270 / 4522 m).
- `fetch_emsr --yerel <zip>` eklendi: hesapla elle indirilen ZIP'leri açar, `run_emsr` doğrulama komutunu yazar. Mevcut veriyle uçtan uca denendi: 4270 m / 4522 m.
- Yapılacak (kullanıcı): rapidmapping.emergency.copernicus.eu'da hesapla EMSR648 AOI17 vektör ZIP'ini indirip `--yerel` ile çalıştırmak.

## 2026-12-15 — Adım 6: Türkiye verisiyle yeniden eğitim — KISMİ (ölçüt tutmadı)
- `scripts/train_ebd.py`: KATE-CD + EBD (sınıf 3–4 pozitif) + EBD/KATE pre + Kilis Maxar pre zor negatifleri, BCE+Dice, artırma; 3 tohum sırayla, `checkpoints/ebd_post_seed{1,2,3}.pth` (eskilerin üzerine yazılmadı). Açıklama: `docs/ACIKLAMA_ADIM_6.md`.
- KATE-CD test Dice (eşik 0,5): eski 0,4898 | seed1 0,2374 | seed2 0,2556 | seed3 0,3802. EBD test Dice: eski 0,0127, yeniler 0,0000.
- Negatif kontrol: eski 2022'de 84 tespit (17 güçlü), 2023-02-11'de 69 (11 güçlü) → KALDI. Yeni modeller iki görüntüde de 0 tespit, en büyük olasılık 0,000 → KALDI (model Maxar'da kör).
- Neden: Maxar yalnız negatif verildi, model "Maxar görünümü = hasarsız" kısayolunu öğrendi; yaklaşık 25. epoch'tan sonra çöküş oldu ve kayıp ortalamasına dayalı seçim kuralı çöküşü seçti.
- Karar: varsayılan model eski `post_best.pth` olarak kaldı (`load_model` değişmedi).
- Testler: `52 passed`. AOI17: 4270 m / R=25 4522 m.

## 2026-12-15 — Ara (kaldığımız yer)
- Otonom görev (Adım 2–8) bitti; özet `RAPOR_OTONOM.md`. Tüm iş `v4-otonom` dalında, origin'e gönderildi.
- Açık işler: Adım 3 için EMSR648 ZIP'ini kullanıcı hesapla indirip `fetch_emsr --yerel` çalıştıracak; Adım 6 için seçim kuralını Dice'a çevirip Maxar'dan pozitif etiket eklemek (isteğe bağlı); `v4-otonom` → v4 birleştirmesi kullanıcıda.
- Not: ara sırasında `nvidia-smi` "Driver/library version mismatch" verdi (sürücü güncellenmiş olabilir); GPU işinden önce bilgisayarı yeniden başlatmak gerekebilir.
- Ayrı depo: çalışma kullanıcının isteğiyle özel depo https://github.com/KKirca/v4-otonom'a da gönderildi (main ve v4-otonom dalı; git remote adı `otonom`). Kopyalar: KKirca/disaster-routing ve Meyusun/disaster-routing'de `v4-otonom` dalı.
- Git dışı yedek (2026-12-15): GitHub özel sürüm https://github.com/KKirca/v4-otonom/releases/tag/yedek-2026-12-15 (5 model .pth, `v4otonom_veri_onbellek.tar.gz` = data/emsr648, fay, sivilasma, cache; SHA256SUMS.txt). Drive klasörü "v4-otonom yedek 2026-12-15": veri arşivi 3 parça + OKU_BENI.txt; modeller Drive bağlantısının 7 MB sınırı yüzünden yüklenemedi.

## 2026-12-23 — Adım 8: Yusuf'un laptopunda deneme ve iki düzeltme
- Dal: `duzeltme-otonom` (`v4-otonom` `4b9d7bc` üzerinden). Fay ve sıvılaşma dosyaları `~/disaster-routing/data` içinden `data/fay/` ve `data/sivilasma/` içine kopyalandı. Flask 3.1.3 `disaster` ortamına kuruldu.
- Düzeltme 1, `web/baslat.sh`: conda sırayla `~/miniforge3`, `~/miniconda3`, `conda info --base` ile aranıyor. Conda ya da `disaster` ortamı yoksa Türkçe hata verip kod 1 ile duruyor. Tarayıcı ortam açıldıktan sonra açılıyor.
- Düzeltme 2, `dr/senaryo.py` ve `web/static/index.html`: özete `eksik_katmanlar` listesi eklendi, sayfa bunu kalıcı uyarı olarak gösteriyor. Rota hesabı değişmedi. Uyarı, fay ve sıvılaşma dosyası olmayan ayrı bir klasörde tarayıcıda denendi: haritaya tıklayınca kaybolmadı.
- Adım 3 denemesi, orijinal ZIP'lerle (AOI04, AOI16, AOI17):
  - `LC_ALL=C python -m scripts.fetch_emsr EMSR648 --yerel ~/Downloads/EMSR648_AOI*_vector.zip --hedef data/emsr648_indirilen` → 8 / 6 / 9 shp açıldı.
  - `LC_ALL=C python -m scripts.run_emsr AOI17 --veri data/emsr648_indirilen` → `Hasarsiz rota: 4270 m`; `25,26,282,ACIK,4522,253,0` (R=25: 26 kapalı kenar, 4522 m).
- Web denemesi: `bash web/baslat.sh`, `/api/senaryo?aoi=AOI17` → kapalı 26, gecikmeli 686, sıvılaşma 433, belirsiz 133, fay 0, `eksik_katmanlar` boş. Yusuf "Örnek A–B" düğmesine bastı: iki rota da 4522 m (676 m belirsiz).
- Testler: `LC_ALL=C python -m pytest -q tests` → `61 passed, 1 skipped` (atlanan: model testi, model dosyası bu laptopta yok). Yeni: `tests/test_senaryo.py`, `tests/test_baslat.py`, `tests/test_web.py` içinde 1 test.
- Not: ROS ayarları yüklü terminalde pytest `No module named 'yaml'` ile başlamadan düşebiliyor. Çözüm: `env -u PYTHONPATH LC_ALL=C python -m pytest -q tests`.
- Boş disk: 19 GB (%87 dolu).

## 2026-12-23 — Adım 6a: BRIGHT + Maxar verisi — sayılar tutuyor, resim onay bekliyor
- Özet ve tablolar: `docs/ADIM6A_OZET.md`. Dış repo `~/dis_repolar/quake-damage-tr` (`e16248b`), ayrı ortam `quakedmg`.
- BRIGHT Türkiye 1114/1114 indi. Maxar sonrası, kullanılan 775 karo için getirildi ve hizalandı: own 463, neighbours 206, neighbours_far 105, rejected 1.
- Kullanılabilir karo / enkazlı: Kahramanmaraş 160/67 (test), İslahiye 125/34 (doğrulama), Antakya 130/80, Osmaniye 179/38, Gaziantep 180/1 (eğitim). Adıyaman/Malatya 339/125 (kullanılmıyor). Hepsi kartla aynı. Ham Gaziantep 181: fazla karo `00000123`, hizalaması reddedildi.
- Piksel boyu: test Maxar 0,3052 m. BRIGHT Antakya/Osmaniye/İslahiye 0,3052, Kahramanmaraş 0,3127 (%2,5), Gaziantep 0,35 (%14,7 → ×1,1469 büyütülüyor).
- KATE-CD ve EBD'de koordinat yok: test sahasıyla çakışma kontrol edilemedi.
- Kontrol resmi `outputs/bright_kontrol.png` (git dışı); Drive "v4-otonom yedek 2026-12-15" klasöründe `bright_kontrol_2026-12-23.png`.

## 2026-12-23 — Adım 6b: Formül — kod ve testler hazır
- `scripts/train_bright.py` (`train_ebd.py` değişmedi): grup Dice + geçerli piksellerde BCE, etiket 2 yok sayılıyor, Maxar nodata pikselleri sayılmıyor. Her 8'lik grupta artırmadan sonra en az 3 enkazlı karo. Havuzlar: BRIGHT-Maxar 0,45, KATE 0,25, EBD 0,10, "önce" toplam 0,20 (BRIGHT/KATE/EBD önce eşit pay). Kilis yok.
- Model seçimi: (İslahiye Dice + KATE val Dice) / 2. Çöküş alarmı: doğrulamada en büyük olasılık 3 epoch üst üste < 0,05 → durur (çıkış 3).
- Testler `tests/test_bright.py` (19a, 19b, geçersiz piksel, ölçek, şehir kuralı). `env -u PYTHONPATH LC_ALL=C python -m pytest -q tests` → `70 passed`.
- Duman testi 20 adım (`logs/train_bright_duman.out`): çalıştı, grup başına ortalama 4,7 enkazlı karo, model kaydedilmedi.

## 2026-12-23 — Eğitim notu (D)
- 2026-12-23: Eğitim, etiket resmi onaylanmadan önce Yusuf ve Kuzey'in kararıyla başladı. Sonuçlar adaydır; etiketler kaymış çıkarsa sıfırdan/post_best seçimi dahil yeniden yapılacak.
- Resim onaylanana kadar: `negatif_kontrol.py` çalıştırılmaz, `inputs/` Maxar görüntülerine model uygulanmaz, Kahramanmaraş ve KATE test ölçülmez, madde 22 yapılmaz, varsayılan model `post_best.pth` kalır.


## 2026-12-23 — Adım 6c madde 20: iki kısa deneme (tohum 1, 10 epoch × 2000 örnek)
| Yol | En yüksek İslahiye Dice (epoch) | O epoch'ta KATE val Dice | En iyi seçim puanı | Çöküş alarmı |
|---|---|---|---|---|
| Sıfırdan, lr 1e-4 | 0,0521 (7) | 0,3386 | 0,2125 (ep 8) | yok |
| `post_best.pth`'den devam, lr 1e-5 | 0,0567 (10) | 0,4532 | 0,2686 (ep 9) | yok |
- Seçilen yol: **`post_best.pth`'den devam, lr 1e-5** (İslahiye Dice daha yüksek). Fark 0,005, tek tohumda; gürültü düzeyinde olabilir.
- İki yolda da İslahiye Dice çok düşük (≤ 0,057), KATE val Dice ise 0,34–0,50. Neden henüz bilinmiyor (olasılıklar: BRIGHT "yıkılmış" etiketi bina tabanı çizer, model enkaz dokusunu arar; hizalama kayması; İslahiye'de enkazlı piksel azlığı). Resim onayıyla birlikte değerlendirilmeli.
- Günlükler: `logs/train_bright_deneme_{sifir,devam}_seed1.csv` ve `.out`. Deneme modelleri `checkpoints/bright_post_deneme_{sifir,devam}_seed1.pth` (git dışı).
- Madde 21 başladı: `post_best`'ten devam, lr 1e-5, 40 epoch, sabır 10, tohum 1→2→3 (`logs/bright_tohumlar.out`).

## 2026-12-23 — Adım 6c madde 21: 3 tohum bitti (sonuçlar aday, resim onayı bekleniyor)
- Ayrıntı: `docs/ACIKLAMA_ADIM_6C.md`. Yol: `post_best.pth`'den devam, lr 1e-5. Hiçbir tohumda çöküş alarmı yok.

| Model | Seçilen / son epoch | İslahiye Dice | İslahiye precision | İslahiye recall | KATE val Dice |
|---|---|---|---|---|---|
| eski `post_best.pth` | – | 0,0679 | 0,0367 | 0,4539 | 0,5428 |
| `bright_post_seed1.pth` | 27 / 37 | 0,1571 | 0,1085 | 0,2845 | 0,4723 |
| `bright_post_seed2.pth` | 12 / 22 | 0,0567 | 0,0318 | 0,2650 | 0,4854 |
| `bright_post_seed3.pth` | 35 / 40 | 0,1191 | 0,0758 | 0,2775 | 0,5078 |

- İslahiye: tohum 1 ve 3 eski modelden iyi (precision yükseldi, recall düştü), tohum 2 kötü. KATE val: üç tohum da eski modelin altında.
- **Adım 6 ölçütü ölçülmedi** (madde 22 ve negatif kontrol resim onayına kadar yasak). Varsayılan model `post_best.pth`.
- Testler: `env -u PYTHONPATH LC_ALL=C python -m pytest -q tests` → `70 passed`. Boş disk 20,7 GB.
- Yapılmayanlar: PR açılmadı ve Yusuf'a sonuç gönderilmedi; kartın "BİTİNCE" bölümü madde 22'den sonraya kalıyor.
- Uyku ayarı gece kapatıldı (kullanıcı isteği); eski değerler `logs/gsettings_eski_2026-12-23.out` içinde (idle-delay 720, pilde suspend).

## 2026-12-23 — Kontrol resmi onaylandı; Adım 6 teşhis (eğitim yok)
- `outputs/bright_kontrol.png` kullanıcı tarafından onaylandı (2026-12-23).
- Madde 22 yine **yapılmadı**: Kahramanmaraş, KATE test, `negatif_kontrol.py` ve `inputs/` görüntüleri son modele kadar kapalı (kullanıcı talimatı). Varsayılan model `post_best.pth`.
- Teşhis yalnız İslahiye + KATE val ile yapıldı. Ayrıntılar: `docs/ADIM6_TESHIS.md`.
- İslahiye Dice @0,5: post_best 0,068, seed1 0,157, seed2 0,057, seed3 0,119. Dış projenin yalnız xBD ile eğitilmiş, önce+sonra görüntü alan modeli d1: 0,382.
- İslahiye'de sahne dışında seçilen eşikle Dice: seed1 0,13–0,15, d1 0,25–0,47.
- Yanlış alarmların %94–98'i bina dışında, çoğu ağaç/kar dokusunda. BRIGHT bina sınırlarıyla maskelenince (üst sınır) piksel Dice 0,38–0,51.
- d1 modeli `~/dis_repolar/quake-damage-tr/models/` altına indirildi (SHA-256 doğru, ~100 MB). d3 indirilmedi.
- Öneri: sıradaki eğitim önce+sonra değişim modeli. Mimari değişikliği olduğu için KARARLAR.md'ye karar gerekir; eğitim başlatılmadı.
- Envanter: xBD 2799 etiketli çift (897'sinde yıkılmış). `xbd_patches` 159.794 üçlü, etiket dosyası yok. Kahramanmaraş BRIGHT önce karolarının künyesinde tarih yok, ızgarası (0,3127 m) 2022-07-26 görüntüsünden (0,3052 m) farklı; aynı sahne olup olmadığı belirlenemedi.

## 2026-12-23 — Adım 6c ek: tohum 2 tam eğitim (`--sabir 40`)
- `checkpoints/bright_post_uzun_seed2.pth` (seçilen 37/40, çöküş yok). İslahiye Dice @0,5 0,136 (eski tohum 2: 0,057), sahne dışı Dice 0,142–0,176, KATE val 0,505. Bina dışı yanlış alarm 1.594.125 px (eski: 3.684.626).
- Sonuç: erken durma sorunu çözüldü, asıl sorun (bina dışı yanlış alarm, düşük precision 0,085) çözülmedi. Ayrıntı: `docs/ACIKLAMA_ADIM_6C.md`.
- Kahramanmaraş, KATE test, `negatif_kontrol.py`, `inputs/` kapalı kaldı. Varsayılan model `post_best.pth`.

## 2026-12-23 — Adım 6 bina maskesi: ARA (yarım)
- Bitti: 4 bina haritası `data/bina_haritalari/` (OSM 2023-02-05: 23 bina, 2023-02-20: 5.210, bugün: 5.116, Microsoft: 4.982), `dr/bina_maske.py` + `tests/test_bina_maske.py`, ölçüt ve seçim kuralı ölçümden önce `docs/ADIM6_BINA_MASKESI.md` bölüm 0'da, İslahiye ölçümü `outputs/bina_maske/{olcum,harita}.npz`, tablolar `logs/bina_maske_rapor.md` (henüz yorumlanmadı). Testler `84 passed`.
- Kalan (ölçüm yok, yalnız yazma): rapordan `docs/ADIM6_BINA_MASKESI.md`'yi tamamla (harita karşılaştırması, @0,5 tablosu, sahne dışı tablo, 0,25 ölçütünün sonucu, en fazla 3 öneri), bu bölümü sonuçla güncelle, testler, commit, push (origin + otonom).
- Yasaklar aynı: Kahramanmaraş, KATE test, `negatif_kontrol.py`, `inputs/` yok; eğitim yok; varsayılan model `post_best.pth`.

## 2026-12-24 — Adım 6 temiz eğitim: hazırlık ve ÖLÇÜT (eğitimden önce yazıldı, sonra değiştirilmez)
- `origin/sizinti-islahiye` birleştirildi (kesif-gece dahil); `yusuf-planlar` birleştirilmedi. Testler: `99 passed`. K-12, K-13, K-14, K-15 yazıldı.
- GPU: RTX 5000 Ada 16 GB, sürücü 580.196.07, çalışıyor. Boş disk 20 GB (`df -h`: 144G, %86 dolu).
- Ortam: ayrı conda ortamı `temiz` (Python 3.11). Paketleri `disaster`'dan salt okunur yol dosyasıyla görür; `disaster`'a paket kurulmadı.
- **ÖLÇÜT:** `docs/ADIM6_BINA_MASKESI.md` bölüm 0'daki yöntem, yalnız Microsoft haritasıyla. Pay (0, 3, 5 m) ve eşik (0,10–0,95, adım 0,05) bir İslahiye sahnesinde seçilir, diğer iki sahnenin birleşiminde ölçülür; üç sahne sırayla seçim sahnesi olur, üç Dice'ın ortalaması o tohumun "sahne dışı Dice"ıdır.
  - **"Yeterli": 3 tohumun ortalaması ≥ 0,334 VE her tohum ≥ 0,25.** Aksi hâlde "yetersiz".
  - 0,334 = `post_best` + Microsoft; İslahiye'yi görmemiş tek eski modelimiz.
- Epoch seçimi: Microsoft maskeli (3 m) İslahiye'nin 3 sahnesindeki ortalama Dice (eşik 0,5), ardışık 3 epoch ortalamasıyla.
- **xBD piksel boyu:** künyedeki `gsd` (1,25–3,15 m) renkli bandın ham çözünürlüğü, resmin piksel boyu DEĞİL. Gerçek piksel boyu etiketlerdeki `lng_lat` ile `xy` köşelerinden ölçüldü: olaya göre 0,447–0,499 m. Ölçekleme buna göre yapılır (hedef 0,305 m, ×1,47–1,64). `gsd` kullanılsaydı görüntü 4–10 kat büyütülürdü.
- Yasaklar: Kahramanmaraş, Adıyaman, KATE test, `negatif_kontrol.py`, `inputs/` üzerinde model yok. Varsayılan model `post_best.pth`.
- **Eğitim başladı (2026-12-24):** `scripts/train_temiz.py`, `dr/temiz_model.py`, `tests/test_train_temiz.py` (17 test geçti). BRIGHT 484 karo (119 enkazlı), xBD 2241 binalı karo (897 enkazlı). Kesilip sürme denendi, çalışıyor.
- **Süre:** ilk 100 adım 11 sn; epoch yaklaşık 28 sn + doğrulama 3 sn; tohum başına yaklaşık 21 dk, üç tohum yaklaşık 1 saat 5 dk. Takip: `logs/temiz_tohumlar.out`, `logs/train_temiz_seed{1,2,3}.out`.
- Seçim ayrıntısı (eğitimden önce sabitlendi): en iyi 3'lü pencerenin **ortadaki** epoch'u kaydedilir; ilk ve son epoch seçilemez. Kırpmalar her zaman bir bina pikseli içerir.
- **Bölüm 3 (2026-12-24) bitti:** `docs/ADIM6_BINA_MASKESI.md` tamamlandı (maske yeterli 0,308; temiz karşılaştırma `post_best` + Microsoft 0,334). EBD'nin 162 İslahiye karosundan **120'si** eski eğitim listesinde, 18'i test listesinde. Microsoft haritasında silinme izi yok (`scripts/ms_silinme.py`). Km toplamları tek sayıma çevrildi (`dr.aoi.yol_km`, `tests/test_yol_km.py`). Yusuf'un `once_mozaik.py` betiği ve testi eklendi, betik çalıştırılmadı. Testler: `127 passed`.
- **Bölüm 4 (HOTOSM) bitti:** yalnız Nurdağı kullanılabilir: 59 karo, 437 tekil yıkık bina (sınır 300). Kırıkhan'ın tek Maxar çekimi 28 Şubat ve 46°; Elbistan'da çekim yok. Kontrol resmi Drive'da (`hotosm_kontrol_2026-12-24.jpg`). Ayrıntı: `docs/HOTOSM_HAZIRLIK.md`.
- **Bölüm 5 bitti:** Adım 7–8 düzeltmeleri `duzeltme-adim78` dalında (`~/disaster-routing-duzeltme`), gönderildi, birleştirilmedi. Testler orada `79 passed, 1 skipped` (atlanan: model testi). AOI17 4270 / 4522 m değişmedi.

## 2026-12-24 — Adım 6d: temiz eğitim bitti, ÖLÇÜT GEÇTİ ("yeterli")
- Üç tohum, tohum başına 20 dk, çöküş yok. Modeller `checkpoints/temiz_seed{1,2,3}.pth` (git dışı); seçilen epoch 16 / 13 / 6.
- **Sahne dışı Dice (Microsoft): 0,427 / 0,399 / 0,398, ortalama 0,408.** Ölçüt: ortalama ≥ 0,334 ve her tohum ≥ 0,25. post_best 0,334, d1 0,429.
- Süzgeçli eşik 0,5: Dice 0,428, P 0,419, R 0,439; 80 enkaz binasından 31–34'ü bulundu, süzgeç 4–7'sini sildi. Süzgeçsiz Dice 0,023: model süzgeçsiz kullanılamaz.
- Sınır: epoch seçimi İslahiye'de yapıldı, yeni modellere küçük avantaj (yaklaşık 0,01).
- İkinci eğitim (HOTOSM) kural gereği yapılmadı; karar taslağı da yazılmadı. Karolar hazır.
- Kahramanmaraş, Adıyaman, KATE test, `negatif_kontrol.py`, `inputs/` ölçülmedi. Varsayılan model `post_best.pth`.
- Belgeler: `docs/ACIKLAMA_ADIM_6D.md`, `docs/GIDISAT_ANALIZI.md`, tablolar `logs/temiz_rapor.md`.
- **Bekleyen onaylar:** son ölçümün kuralı; `duzeltme-adim78` dalının birleştirilmesi; K-16.

## 2026-12-24 — Adım 6: son ölçüm hazırlandı, YAPILMADI

### K-17 taslağı (eski)
**2026-12-24: K-17 onaylandı; Adıyaman maddesi ölçümden önce değişti. Geçerli kural KARARLAR.md'dedir, aşağıdaki taslak değil.**
- Eşik 0,5, Microsoft haritası, 3 m pay. Sayı = ortalama olasılığı > 0,5 olan Microsoft binası. İki tarihte aynı binalar, yalnız ortak kaplanan alan.
- Tohum geçer: Kahramanmaraş N(2022-07-26) ≤ 0,5 × N(2023-02-11) **VE** Adıyaman N(2023-01-18) ≤ 0,5 × N(2023-02-08). Enkazlı görüntüde N < 10 ise tohum kalır.
- Adım 6, 3 tohum da geçerse biter.
- KATE önce mozaiği, 28 Şubat ve Kahramanmaraş BRIGHT Dice/P/R yalnız raporlanır.
- **Taslakta açık olmayan, betikte seçilen ayrıntılar (onayda bakılmalı):** ortalama, poligon + 3 m payın bütün piksellerinden alınır; bina iki görüntüde de tamamen kaplanmışsa sayılır; harita her görüntüye tek bir kaymayla oturtulur; mozaik 11 Şubat ile, 28 Şubat 2022-07-26 ile karşılaştırılır. Bu seçimler provadan önce yapıldı ve sonra değiştirilmedi.

### Kayma (model yok; `scripts/kayma_olc.py`, `dr/kayma.py`, değerler `docs/son_olcum_kayma.json`)
Harita bu kadar kaydırılınca görüntüye oturuyor. Kalan: düzeltmeden sonra 250 m'lik parçalarda yeniden ölçülen medyan.

| Görüntü | Güneye (m) | Doğuya (m) | Önce medyan (m) | Kalan medyan (m) | Güvenilir / toplam parça |
|---|---|---|---|---|---|
| Kahramanmaraş 2022-07-26 | +1,2 | +0,6 | 1,6 | 0,9 | 11/16 |
| Kahramanmaraş 2023-02-11 | +3,4 | −0,6 | 3,6 | 1,1 | 15/16 |
| Kahramanmaraş 2023-02-28 | +4,0 | +0,6 | 4,3 | 0,4 | 16/16 |
| KATE önce mozaiği | +2,7 | +1,8 | 3,3 | 0,4 | 16/16 |
| Adıyaman 2023-01-18 | −0,3 | +1,2 | 2,0 | 0,9 | 16/16 |
| **Adıyaman 2023-02-08** | **+9,4** | **+15,6** | **17,3** | 2,3 | 12/16 |
| BRIGHT Kahramanmaraş …4400 (rapor) | +0,9 | +0,6 | 2,0 | 1,4 | 110/130 |
| BRIGHT Kahramanmaraş …D100 (rapor) | +1,2 | +0,6 | 1,7 | 2,0 | 26/30 |

- Hiçbir görüntüde kalan medyan 3 m'yi geçmiyor. BRIGHT …D100'de düzeltme medyanı iyileştirmedi (1,7 → 2,0).
- Yöntem İslahiye'de sınandı: bilinen kaymadan sapma medyan 0,15 m (55 karo). Üç sahnede BRIGHT etiketinden ölçülen kaymayla fark 0,4 m'den az. Kalan medyan 0,6–0,9 m.
- Adıyaman 8 Şubat ayrıca denetlendi: ±45 m aramada aynı tepe, 18 Ocak görüntüsüyle doğrudan karşılaştırmada 8,8 / 11,9 m, büyütülmüş resimde çizgiler çatılara oturuyor. Görüntü 43° eğik; bazı parçalarda 4 m'den büyük sapma kalıyor.

### Prova: yalnız İslahiye (`logs/son_olcum_prova.md`)
| Model | Sağlam bina yanlış işaretlenen | Yıkık bina bulunan | Piksel Dice / P / R |
|---|---|---|---|
| temiz_seed1 | 12 / 3341 (%0,4) | 37 / 81 (%45,7) | 0,452 / 0,446 / 0,457 |
| temiz_seed2 | 11 / 3341 (%0,3) | 35 / 81 (%43,2) | 0,438 / 0,441 / 0,434 |
| temiz_seed3 | 16 / 3341 (%0,5) | 38 / 81 (%46,9) | 0,430 / 0,402 / 0,462 |

- Payda: tamamı görünen ve BRIGHT binasıyla en az %30 örtüşen Microsoft binaları. Haritada olmayan yıkık binalar bu orana girmiyor. BRIGHT ile eşleşmeyen Microsoft binaları da girmiyor; son ölçümde ise onlar da sayılacak.
- Prova bağımsız test değildir: epoch seçimi İslahiye'de yapıldı.

### Diğer
- Veri: `inputs/kontrol/` 6 kare (maras 4, adiyaman 2), `outputs/kate_once_mozaik.tif` (kapsama %82,9), `ms_maras.geojson` 23.374 ve `ms_adiyaman.geojson` 2.805 bina. Boş disk 19 GB.
- SHA256:
  - `temiz_seed1.pth` `255619f0242daea5a5cf7399ab439a8fffa6075640993b6a2313808ce7fe3331`
  - `temiz_seed2.pth` `99dffad6293ffb558f9e0f30ac1fe41531e5fc242bb1ab0966981921623831aa`
  - `temiz_seed3.pth` `dea3b14e4806dc07180df85f1e384adb2ab08aa044682a62e8c9b68028719044`
- Kahramanmaraş, Adıyaman, KATE mozaiği ve `inputs/` üzerinde model **çalıştırılmadı**. Son ölçümün kod yolu, model yerine rastgele sayı üreten sahte işlevle denendi. Varsayılan model `post_best.pth`.
- Testler: `154 passed` (4 parça hâlinde aynı anda koşuldu: 61 + 36 + 31 + 26).
- **Son ölçüm komutu (K-17 onaylanıp KARARLAR.md'ye yazıldıktan sonra, bir kez):**
  `env -u PYTHONPATH LC_ALL=C PROJ_DATA=$HOME/miniconda3/envs/disaster/share/proj ~/miniconda3/envs/temiz/bin/python -m scripts.son_olcum son --onay K-17`

## 2026-12-24 — Adım 6e: son ölçüm (K-17) yapıldı: GEÇTİ, Adım 6 biter
Kural ölçümden önce gönderildi (`81c824d`). Ölçüm bir kez yapıldı, çökme yok, sonra hiçbir ayar değişmedi. Ham çıktı `logs/son_olcum.md`, açıklama `docs/ACIKLAMA_ADIM_6E.md`.

| Model | Kahramanmaraş N(2022-07-26) / N(2023-02-11) | Adıyaman 2023-01-18 yanlış işaretlenen (sınır %2) | Karar |
|---|---|---|---|
| temiz_seed1 | 8 / 85 | 1 / 1160 (%0,1) | GEÇTİ |
| temiz_seed2 | 11 / 122 | 1 / 1160 (%0,1) | GEÇTİ |
| temiz_seed3 | 29 / 118 | 3 / 1160 (%0,3) | GEÇTİ |

- Yalnız rapor: Adıyaman 8 Şubat 75 / 40 / 64 işaret; KATE önce mozaiği 0 / 0 / 2; 28 Şubat 67 / 86 / 113. Kahramanmaraş BRIGHT Dice 0,526 / 0,518 / 0,507; yıkıkların %64–69'u bulundu, sağlamların %0,9–1,1'i yanlış işaretlendi.
- Sınırlar: işaretli binaların (sağlam ya da yıkık etiketli) yalnız %45–49'u BRIGHT'a göre yıkık; yıkıkların üçte biri kaçıyor; tohum 3 2022'de 29 yanlış işaret verdi (%2,1); iki şehirde birer 1 km² saha.
- Resim: `outputs/son_olcum_maras.png` (git dışı). Testler: `163 passed` (4 parça: 70 + 36 + 31 + 26).
- HEDEFLER.md ve varsayılan model (`post_best.pth`) değişmedi.
- **Sıradaki karar (Yusuf ve Kuzey):** temiz modelin Microsoft süzgeciyle varsayılan olması ve rota programına bağlanması.

## 2026-12-24 — Adım 7–8 düzeltmeleri (dal `duzeltme-adim78`, `origin/v4`'ten; birleştirilmedi)
Kaynak: gece raporu Bölüm 6 (`kesif-gece` dalı). Model çalıştırılmadı.
- `run_belirsiz` yol olmayan rastgele çiftte çökmüyor; çifti atlıyor ve sayısını yazıyor. AOI17, AOI16, AOI04 ve AOI17 `--tarih 2023-02-05` çalıştı (yolu olmayan çift: 0 / 6 / 4 / 9).
- İki rotanın farkını komut satırı da yazıyor. Web ve komut satırı aynı metni kullanıyor (`dr.belirsiz.rota_farki`).
- "-496 m daha uzun" yerine "496 m daha kısa" yazılıyor, nedeni de söyleniyor. "En kısa rota" adı değişmedi.
- Tıklanan nokta ile rotanın başladığı ve bittiği kavşak arasındaki uzaklık gösteriliyor; 50 m'yi geçerse sarı uyarı.
- Bölge ya da tarih değişince eski katman ve rota hemen siliniyor, geç gelen eski cevap yok sayılıyor.
- Sunucu hatasında sayfa hata mesajı gösteriyor, "yükleniyor"da kalmıyor. Bozuk κ mesajı Türkçe.
- Yeni testler: 20 m fay kuralı, sıvılaşma gecikme formülü, web'in κ ve tarih ayarları, sayfa davranışı (`tests/test_web_sayfa.py`, başlıksız Chrome, internetsiz).
- AOI17: 4270 m / R=25 4522 m (değişmedi). 100 çift tablosu da aynı (26 rota, +64,1 m, 88,3 → 33,0 m).
- Yapılmadı: çift tıkla açılma, Leaflet'in internetsiz çalışması, açık rota yokken temizlenecek parçanın ayrı gösterilmesi, panel ve kutudaki farklı "kapalı" sayıları.

## 2026-12-24 — K-18: model katmanı
- `duzeltme-adim78` bu dala birleştirildi (yukarıdaki "birleştirilmedi" notu eskidi). Testler: `181 passed`.
- K-18 KARARLAR.md'ye yazıldı ve gönderildi; T bundan SONRA İslahiye'de ölçülecek.
- **T ölçüldü (yalnız İslahiye, `temiz_seed1`): T = 0,60.** Kural `53c9e59` ile ölçümden önce gönderildi. Bütün tablo (3341 sağlam, 81 yıkık bina; `logs/model_esik.md`, `docs/model_esik.json`):

| T | Yıkık (doğru) | Sağlam (yanlış) | Yıkık oranı | Bulunan yıkık | Kurala uyuyor |
|---|---|---|---|---|---|
| 0,50 | 37 | 12 | %75,5 | 37 / 81 | hayır |
| 0,55 | 34 | 11 | %75,6 | 34 / 81 | hayır |
| **0,60** | **32** | **8** | **%80,0** | **32 / 81** | **evet (en düşük)** |
| 0,65 | 28 | 5 | %84,8 | 28 / 81 | evet |
| 0,70 | 26 | 5 | %83,9 | 26 / 81 | evet |
| 0,75 | 21 | 5 | %80,8 | 21 / 81 | evet |
| 0,80 | 20 | 4 | %83,3 | 20 / 81 | evet |
| 0,85 | 12 | 3 | %80,0 | 12 / 81 | evet |
| 0,90 | 9 | 2 | %81,8 | 9 / 81 | hayır (10'dan az yıkık) |
| 0,95 | 3 | 0 | %100,0 | 3 / 81 | hayır (10'dan az yıkık) |

- T sınırda: 0,60'ta oran tam %80 (32 / 40); bir yanlış işaret daha olsa kural 0,60'ı seçmezdi. İslahiye'de epoch seçimi de yapıldı, yani bu oran biraz iyimser olabilir.
- `scripts/model_isaret.py maras`: Kahramanmaraş'ta tamamı görünen 1365 binadan 69'u "kapat", 16'sı "belirsiz" (toplam 85, son ölçümle aynı). Model yeniden çalıştırılmadı, `outputs/son_olcum/binalar.npz` okundu.
- `dr/model_isaret.py`, `dr/senaryo.py`: model katmanı rota programında (PyTorch gerekmez). Yeni saha `MARAS_MODEL`.

### Modelin rotaya etkisi: YÖNTEM (ölçümden önce yazıldı, 2026-12-24)
- Betik `scripts/model_rota_etkisi.py`, bir kez çalıştırılır; sonuç ne çıkarsa çıksın T, R, κ ve model değişmez.
- Saha: `MARAS_MODEL`, 11 Şubat görüntüsünün 1 km × 1 km'lik karesi. Harita: 2023-02-05 (382 kavşak, 929 yönlü kenar). Karenin dışındaki yollar grafta yok.
- 1000 rastgele kavşak çifti: `random.Random(0).sample(sorted(dugumler), 2)`; üç durumda da aynı çiftler.
- Üç durum: (1) modelsiz en kısa: hiçbir hasar bilgisi yok; (2) modelli en kısa: K-18 kapatmaları ve +50 m gecikmeler; (3) modelli en güvenli: (2) + belirsiz yola κ=3 × uzunluk. EMSR bu sahada yok; fay ve sıvılaşma bu sahada hiçbir yolu etkilemiyor.
- Ölçüler: açık rota oranı (1000 çiftte); gerçek uzunluk (gecikme sayılmaz); rotanın, BRIGHT'ta "yıkılmış" etiketli bir binanın 25 m'lik çevresinde kalan uzunluğu. Uzunluk ve yıkık yakını yalnız üç durumda da açık rotası olan çiftlerde karşılaştırılır.
- Ayrıca: modelin kapattığı yolların (çift yönlü yol bir kez) yüzde kaçının 25 m yakınında BRIGHT'a göre yıkık bina var. Karşılaştırma için aynı oran sahadaki bütün yollarda da verilir.
- BRIGHT sahanın tamamını kaplıyor (16 karo). Etiketler haritaya, önceden ölçülmüş yaklaşık 1 m'lik kaymayla oturtulur (`docs/son_olcum_kayma.json`).

### Modelin rotaya etkisi: SONUÇ (bir kez ölçüldü, yöntem `130331e`; ham çıktı `logs/model_rota_etkisi.md`)
Üç durumda da açık rotası olan çift: 311 / 1000. Uzunluk ve yıkık yakını bu 311 çiftte.

| Durum | Açık rota | Ort. / medyan uzunluk (m) | Yıkık binaya 25 m'den yakın yol, ort. (m) |
|---|---|---|---|
| Modelsiz en kısa | 1000 / 1000 (%100,0) | 552 / 528 | 75,5 |
| Modelli en kısa | 311 / 1000 (%31,1) | 633 / 642 | 43,6 |
| Modelli en güvenli | 311 / 1000 (%31,1) | 646 / 659 | 36,4 |

- Modelin kapattığı 143 yolun 121'inin (**%84,6**) 25 m yakınında gerçekten yıkık bina var; 22'sinin yok. Belirsiz dediklerinde 16 / 32 (%50,0), sahadaki bütün yollarda 188 / 522 (%36,0).
- Yakınında yıkık bina olan 188 yolun 121'ini (%64,4) model kapattı; 67'si açık kaldı.
- **Olumsuz yan:** model 522 yolun 143'ünü kapatınca çiftlerin %68,9'unda açık rota kalmıyor; o zaman temizleme rotası devreye girer.

### Program, web ve internetsiz deneme (2026-12-24)
- `run_pipeline` varsayılanı K-18 modeli; `--isaret` hazır dosyayı okur, `--harita` modeli çalıştırır, `--model eski` eski modeli açar. İslahiye karosu 00000918'de uçtan uca çalıştı (11 çok emin, 1 emin değil, 16 kenar kapandı); Kahramanmaraş'ta yalnız hazır dosyayla denendi.
- Web: "Kahramanmaraş (model)" bölgesi; modelin kapattığı yollar siyah; "Model işareti kesin değildir" uyarısı hep duruyor; dosya yoksa eksik katman uyarısı.
- **İnternetsiz tarayıcı denemesi: GEÇTİ.** Sunucu ve başlıksız Chrome, dış ağı olmayan ayrı bir ağ alanında (`unshare -rn`) çalıştı. AOI17: rota 4522 m. Kahramanmaraş (model), 2023-02-05: 143 siyah yol, 32 belirsiz yol; örnek A–B'de açık rota yok, temizleme rotası 7 parça (350 m). Yol ağı çizildi, harita karosu 0, JavaScript hatası yok. Dışarıya yalnız OSM karosu istendi, yanıt gelmemesi sayfayı bozmadı. İnternetliyken OSM altlığı göründü, yol ağı gizlendi.
- Çift tıkla açma: `web/deprem-rota.desktop` ve README'deki satır. Dosya geçici klasöre kuruldu ve içindeki komut sunucuyu açtı (HTTP 200). Gerçek masaüstünde fareyle çift tıklama **denenmedi**.
- Leaflet 1.9.4 `web/static/leaflet/` içinde (özetleri resmî değerlerle aynı); depodaki 5 küçük PNG bu kütüphanenin simgeleridir.
- Testler: `214 passed` (parçalar hâlinde aynı anda). AOI17: 4270 m / R=25 4522 m (`tests/test_aoi17_sabit.py`).

### Kalan işler
- PR'ı açmak ve incelemek (Yusuf ve Kuzey); metin `docs/PR_ADIM6.md`.
- `data/model_isaret/maras.geojson` dosyasını Yusuf'a vermek (git'te yok).
- Simgeyi gerçek masaüstünde bir kez denemek.
- Karar: modelle çiftlerin %68,9'unda açık rota kalmıyor. R = 25 m'nin dar sokaklarda uygun olup olmadığı, Kahramanmaraş'a göre ayar yapmadan (örneğin İslahiye'de) ayrıca incelenebilir.
- Bir bölgenin yol ağı ilk kez internetten iniyor; internetsiz sunumdan önce bölgeler bir kez açılmalı.
