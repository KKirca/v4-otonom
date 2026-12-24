# disaster-routing V4

Deprem sonrası hasarlı yollardan kaçan rota bulma sistemi. V3'ün (github.com/KKirca/disaster_routing_V3) temizlenmiş hâli.

**Ne yapacağımız:** `HEDEFLER.md` (sıralı adımlar ve "bitti" şartları).
**V3'te ne bulduk:** `docs/arsiv_v3/` (V3 durum notları, tez notları, sunum akışı, eğitim günlüğü).

## Klasörler

```
dr/          asıl kod (sistemin parçaları)
  routing.py   yol ağını indir (bugün veya tarihli), yolları kapat/geciktir, A* ile rota bul
  overpass.py  güvenli Overpass istekleri: sunucu listesi, üstel bekleme, önbellek, tarihli OSM
  aoi.py       EMSR648 bölgeleri: kutu, A/B, hasar kuralları
  katmanlar.py fay kırığı (kapatma) ve sıvılaşma (gecikme) katmanları
  belirsiz.py  "emin değilim" katmanı, en kısa ve en güvenli rota
  model_isaret.py  modelin işaretlediği binaları dosyadan yola uygula (K-18, PyTorch gerekmez)
  senaryo.py   tüm katmanları birleştirir (web arayüzü için)
  georef.py    model çıktısını haritaya yerleştir, güçlü/zayıf hasar ayır
  infer.py     büyük görüntüyü parçalara bölüp modele ver
  data.py      KATE-CD veri setini oku
  unet.py      model (U-Net)
web/         yerel harita arayüzü (Flask + Leaflet)
scripts/     çalıştırılan komutlar
  run_pipeline.py  görüntü + A/B noktası -> rota resmi (varsayılan model: temiz_seed1 + Microsoft, K-18)
  model_isaret.py  işaretli binaları data/model_isaret/<saha>.geojson'a yaz; T eşiğini İslahiye'de seç
  model_rota_etkisi.py  modelin rotaya etkisi (Kahramanmaraş, 1000 çift)
  run_emsr.py      uzman hasar haritası (EMSR648) ile rota
  train.py         modeli eğit (--mode post | prepost, --seed)
  evaluate.py      iki modeli test setinde karşılaştır
  maxar_find.py    bir noktayı kapsayan Maxar görüntülerini listele
  maxar_crop.py    Maxar görüntüsünden kare kes
  graf_karsilastir.py  bugünkü ve 2023-02-05 haritasını karşılaştır (Adım 2)
  fetch_emsr.py    Copernicus ürünlerini API'den indir (Adım 3)
  run_fay.py       fay kırığı raporu (Adım 4)
  run_sivilasma.py sıvılaşma eşik duyarlılığı (Adım 5)
  train_ebd.py     EBD + enkazsız Maxar ile yeniden eğitim (Adım 6)
  negatif_kontrol.py  enkazsız/enkazlı Maxar tespit sayısı (Adım 6)
  run_belirsiz.py  en kısa / en güvenli rota (Adım 7)
tests/       otomatik kontroller (internetsiz)
docs/arsiv_v3/   V3 kayıtları
```

## Kurulum

```bash
conda env create -f environment.yml
conda activate disaster
# PyTorch: kendi ekran kartınıza uygun komutu pytorch.org'dan alın.
```

Tüm komutlar proje klasöründen çalıştırılır. V3 notuna göre GDAL Türkçe dil ayarında hata veriyor, bu yüzden komutların başına `LC_ALL=C` eklenir.

## Veri hazırlığı

EMSR648 uzman hasar haritası (AOI04, AOI16, AOI17) `data/emsr648` içinde olmalı. Eski repodan kopyalamak için:

```bash
mkdir -p data && cp -r ~/disaster-routing/data/emsr648 data/
```

(EMSR648 zip'leri Copernicus'tan da indirilebilir; bkz. `docs/DOSYA_HARITASI.md`.)
`tests/test_kurulum.py` bu verinin yerinde olup olmadığını kontrol eder. Veri başka bir klasördeyse: `DR_VERI_KOK=<klasör>` (içinde `emsr648` olmalı).

## Harita arayüzü (komut satırı bilmeyenler için)

Çift tıkla açmak için kurulum (bir kez, proje klasöründe terminalde; masaüstüne "Deprem sonrası rota" simgesi koyar):

```bash
M="$(xdg-user-dir DESKTOP)/deprem-rota.desktop"; sed "s|@KOK@|$PWD|g" web/deprem-rota.desktop > "$M" && chmod +x "$M" && gio set "$M" metadata::trusted true
```

Simgeye ilk tıklamada soru çıkarsa sağ tıklayıp "Başlatmaya izin ver" deyin. Proje klasörünü taşırsanız satırı yeniden çalıştırın.

1. Masaüstündeki simgeye çift tıklayın (ya da terminalde `bash web/baslat.sh`).
2. Tarayıcı kendiliğinden açılır: http://127.0.0.1:5000 (açılmazsa bu adresi yazın).
3. Sağdan bölgeyi seçin, haritada önce başlangıca (A) sonra varışa (B) tıklayın. Mavi = en kısa, yeşil kesikli = en güvenli rota.
4. Kapatmak için açılan terminal penceresinde Ctrl+C.

İlk kez kurulumda Flask gerekir: `conda activate disaster && pip install flask`. 

**İnternetsiz çalışma:** Sayfa internet istemez. İnternet varsa altta OpenStreetMap görünür, yoksa yol ağı gri çizgilerle çizilir. Bir bölgenin yol ağı ilk açılışta bir kez internetten iner ve `cache/` içinde saklanır; internetsiz kullanacağınız bölgeleri ve tarihleri önceden bir kez açın.

**Yol kapatma kuralı:** Modelin işaretlediği binalarda varsayılan S7'dir (K-19): enkazdan sonra yolda 3,5 m'den az yer kalıyorsa yol kapalı, kalıyorsa ama bina 15 m içindeyse belirsiz. Eski 25 metre kuralı sayfadaki "Yol kapatma kuralı"ndan (ya da `--kural 25m` ile) seçilebilir. EMSR blokları her zaman 25 m'dir. Model bölgeleri: "Kahramanmaraş (model)" ve "İslahiye (model)". Ayrıntı: `docs/YOL_KAPATMA.md`.

**"Kahramanmaraş (model)" bölgesi:** `data/model_isaret/maras.geojson` dosyasını okur (git'te yok; ekip içinde paylaşın ya da `python -m scripts.model_isaret maras` ile üretin). Siyah yolları model kapattı. **Model işareti kesin değildir.** Ayrıntı: `docs/ACIKLAMA_ADIM_7_MODEL.md`.

## Model

Modeli çalıştırmak için PyTorch'a ek olarak `pip install segmentation-models-pytorch` (0.5.0 ile denendi), `checkpoints/temiz_seed1.pth` ve sahanın Microsoft bina haritası (`scripts/bina_haritalari.py`) gerekir. Rota programı ve web için bunlar gerekmez; hazır işaret dosyası yeter.

## Ek veriler (Adım 4–6)

```bash
# Fay kırığı (USGS, Reitman ve ark. 2023, DOI 10.5066/P985I7U2) -> data/fay/
mkdir -p data/fay && cd data/fay && curl -L -o rupture.zip "https://www.sciencebase.gov/catalog/file/get/644ad9afd34e45f6ddccf736?f=__disk__88%2F12%2F7b%2F88127bb5507bcaa47277b1d87553e0aefa86353a" && unzip rupture.zip && cd ../..
# Sıvılaşma (USGS Ground Failure, Zhu 2017, olay us6000jllz) -> data/sivilasma/
mkdir -p data/sivilasma && curl -L -o data/sivilasma/zhu_2017_general_model.tif "https://earthquake.usgs.gov/product/ground-failure/6000jllz_cloud/us/1681496767701/zhu_2017_general_model.tif"
```

EBD verisi `data/ebd_turkey/EARTHQUAKE-TURKEY/{images,masks}`, Kilis deprem öncesi Maxar karoları `data/maxar_tiles/*_pre_*.png`, bölme listeleri `data/splits/` (Kuzey'in laptopunda).
Overpass notu: overpass-api.de bazı IP'leri engelliyor; `dr/overpass.py` otomatik olarak başka sunuculara geçer (K-4).

## Çalıştırma

```bash
LC_ALL=C python -m pytest -q tests                  # kontroller (internet gerekmez)
DR_CANLI=1 LC_ALL=C python -m pytest -q tests       # aynı kontroller gerçek Kahramanmaraş haritasında (internet gerekir)
LC_ALL=C python -m scripts.run_emsr AOI17 --veri data/emsr648
LC_ALL=C python -m scripts.run_pipeline --image inputs/<goruntu>.tif --isaret maras --a <enlem> <boylam> --b <enlem> <boylam>   # hazır işaret dosyası
LC_ALL=C python -m scripts.run_pipeline --image <goruntu>.tif --harita <ms.geojson> --a ... --b ...   # modeli çalıştırır (K-18)
LC_ALL=C python -m scripts.run_pipeline --image <goruntu>.tif --model eski --a ... --b ...             # eski model, yalnız istenirse
LC_ALL=C python -m scripts.train --mode post --seed 42
LC_ALL=C python -m scripts.evaluate
LC_ALL=C python -m scripts.graf_karsilastir AOI17               # Adım 2
LC_ALL=C python -m scripts.run_emsr AOI17 --tarih 2023-02-05     # deprem günü haritasıyla
LC_ALL=C python -m scripts.fetch_emsr EMSR648                    # Adım 3 (EMSR648 şu an hesap istiyor)
LC_ALL=C python -m scripts.fetch_emsr EMSR648 --yerel ~/Downloads/EMSR648_AOI*_vector.zip   # elle indirilen ZIP
LC_ALL=C python -m scripts.run_fay AOI17 AOI16                   # Adım 4
LC_ALL=C python -m scripts.run_sivilasma AOI17                   # Adım 5
LC_ALL=C python -m scripts.train_ebd --seed 1                    # Adım 6 (GPU, ~1 saat)
LC_ALL=C python -m scripts.negatif_kontrol --ckpt checkpoints/ebd_post_seed1.pth
LC_ALL=C python -m scripts.model_karsilastir checkpoints/post_best.pth checkpoints/ebd_post_seed1.pth   # 15 Aralık karşılaştırması (güncel varsayılan: K-18)
LC_ALL=C python -m scripts.run_belirsiz AOI17 --kalibrasyon      # Adım 7
LC_ALL=C python -m web.app                                       # Adım 8
```

Her adımın ayrıntılı açıklaması (yöntem, neden, matematik, sınırlamalar): `docs/ACIKLAMA_ADIM_<N>.md`. Otonom çalışmanın özeti: `RAPOR_OTONOM.md`.

KATE-CD verisi V3'te `data/kate_cd` klasöründen okunuyordu. Eski kodda verinin adı `CSCRS/kate-cd`. İndirme ve kaydetme için:
`python -c "from datasets import load_dataset; load_dataset('CSCRS/kate-cd').save_to_disk('data/kate_cd')"`
(Bu komut bu sürümü hazırlarken denenemedi.)

## V3'ten ne alındı, ne çıkarıldı

| V3 dosyası | V4'te | Neden |
|---|---|---|
| routing.py, georef.py, infer.py, data.py, models/unet.py | `dr/` | Sistemin çekirdeği. İçerik aynı; sadece klasör yolları düzeltildi. |
| run_pipeline.py | `scripts/run_pipeline.py` | Ana komut. İçerik aynı. |
| demo_emsr.py | `scripts/run_emsr.py` | Koda gömülü `~/disaster-routing/data/emsr648` yolu `--veri` parametresine çevrildi. |
| train_post.py | `scripts/train.py` | `--mode` ile hem 3 hem 6 kanal, `--seed` ile 3 tohum (Adım 6). |
| compare.py | `scripts/evaluate.py` | İki modeli aynı anda ölçüyor. |
| tools/find_maxar.py, crop_maxar.py | `scripts/maxar_*.py` | Saha görüntüsü almak için (Adım 6). |
| test_*.py (T1–T9) | `tests/` | Aynı kontroller, artık internetsiz. T10 eklendi (çizgi şeklindeki engel). |
| DURUM.md, TEZ_NOTLARI.md, sunum/CANLI_AKIS.md, logs/train_post.csv | `docs/arsiv_v3/` | V3 sonuçlarının kaydı. |
| sunum/*.sh | çıkarıldı | V3 sunumuna özel komutlar. |
| legacy_6kanal/ | çıkarıldı | Yerini `train.py --mode prepost` aldı. (Fark: eski eğitimde erken durma ve sabit tohum yoktu.) |
| check_model.py | çıkarıldı | `evaluate.py` aynı ölçümü iki model için yapıyor. |
| tools/inspect_emsr*.py, find_emsr.py | çıkarıldı | AOI04 incelemesi bitti; sonucu `TEZ_NOTLARI.md` içinde. |
| tools/normalize.py, prob_map.py, rank_maxar.py | çıkarıldı | Tek seferlik deneyler; sonuçları `DURUM.md` içinde. |
