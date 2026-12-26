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
  yol_kapatma.py   yıkık bina yolu kapatır mı: S7 ve denenen öbür kurallar (K-19)
  bina_maske.py    Microsoft bina haritasıyla süzgeç (K-18)
  model_isaret.py  modelin işaretlediği binaları dosyadan yola uygula (K-18, PyTorch gerekmez)
  senaryo.py   tüm katmanları birleştirir (web arayüzü için)
  georef.py    model çıktısını haritaya yerleştir, güçlü/zayıf hasar ayır
  infer.py     büyük görüntüyü parçalara bölüp modele ver
  data.py      KATE-CD veri setini oku
  temiz_model.py   bugünkü model (K-12, K-18)
  unet.py      ilk model (U-Net, yalnız `--model eski`)
  bright.py, islahiye.py, kayma.py, teshis.py   eğitim verisi ve ölçüm yardımcıları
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
  train_temiz.py   bugünkü modelin eğitimi (Adım 6, GPU)
  son_olcum.py     son ölçüm (K-17; bir kez yapıldı, yeniden çalıştırılmaz)
  (listede olmayanlar tek seferlik ölçüm, çizim ve veri hazırlama betikleridir)
tests/       otomatik kontroller (internetsiz)
docs/arsiv_v3/   V3 kayıtları
```

## Kurulum

İlk kez mi bakıyorsunuz? Kısa anlatım: `docs/HIZLI_BASLANGIC.md`.

Bütün komutlar **proje klasöründe** açılmış bir terminalde çalışır. Klasörün adı ve yeri önemli değildir; aşağıdaki yollar hep bu klasöre göredir. Bilgisayarda eski depo (V1–V3) da varsa onun klasörüne değil, ayrı bir klasöre kurun.

**1. Kodu indirin** (klasör adı serbest, burada `afet-rota`):

```bash
git clone -b v4 https://github.com/Meyusun/disaster-routing.git afet-rota
cd afet-rota
```

**2. Ortamı kurun.** Önce [Miniforge](https://conda-forge.org/download/) ya da Miniconda kurulu olmalı.

```bash
conda env create -f environment.yml
conda activate disaster
```

"disaster" ortamı zaten varsa önce yedeğini alın, sonra güncelleyin:

```bash
conda env export -n disaster > yedek.yml
conda env update -n disaster -f environment.yml
```

PyTorch **gerekmez**: harita sayfası, rota komutları ve testler onsuz çalışır. Yalnız modeli çalıştırmak için gerekir (aşağıda, "Model").

**3. Git'te olmayan dosyaları koyun** (sonraki bölüm).

**4. Deneyin:**

```bash
env -u PYTHONPATH LC_ALL=C python -m pytest -q tests                # FAILED olmamalı; model ve ölçüm dosyası isteyen testler "skipped" olur
LC_ALL=C python -m scripts.run_emsr AOI17 --veri data/emsr648       # beklenen: Hasarsiz rota: 4270 m, R=25 satırında 4522
bash web/baslat.sh                                                  # harita sayfası
```

`LC_ALL=C` gerekli: GDAL, Türkçe dil ayarında hata veriyor. `env -u PYTHONPATH`, ROS kurulu bilgisayarda pytest'in çökmesini önler. Chrome kurulu değilse web testleri de atlanır. `run_emsr` ve sayfa, bir bölgenin yol ağını ilk seferde internetten indirir ve `cache/` içinde saklar.

## Git'te olmayan dosyalar

Büyük ya da lisanslı oldukları için depoda yoklar. Kuzey'in Drive klasöründe: [**"v4-otonom yedek 2026-12-15"**](https://drive.google.com/drive/folders/1BtGMfiZsfH_kxsMKD06fyXKdKhWfin-c) (açılmazsa Kuzey'in paylaşması gerekir).

| Dosya | Konulacağı klasör | Ne işe yarar | Gerekli mi? | Nereden |
|---|---|---|---|---|
| `v4otonom_veri_onbellek.tar.gz` (3 parça) | proje klasörü; içinden `data/emsr648`, `data/fay`, `data/sivilasma`, `cache` çıkar | Uzman hasar haritası, fay, sıvılaşma, bazı yol ağları | **Evet** | Drive |
| `maras.geojson` | `data/model_isaret/` | "Kahramanmaraş (model)" bölgesinin bina işaretleri | **Evet** (bu bölge için) | Drive |
| `islahiye.geojson` | `data/model_isaret/` | "İslahiye (model)" bölgesinin bina işaretleri | **Evet** (bu bölge için) | Drive |
| `temiz_seed1.pth` (17 parça) | `checkpoints/` | Varsayılan hasar modeli | Yalnız modeli çalıştırmak için | Drive, `modeller` |
| `temiz_seed2.pth`, `temiz_seed3.pth` (17'şer parça) | `checkpoints/` | Son ölçümün öbür iki tohumu | Hayır | Drive, `modeller` |
| `post_best.pth`, `best_model.pth` | `checkpoints/` | Eski modeller (`--model eski`) | Hayır | GitHub `KKirca/v4-otonom`, `yedek-2026-12-15` sürümü |
| `maxar_2023-02-11_10300100E19A4400.tif` | `inputs/` | `run_pipeline` denemesinde arka plan fotoğrafı | Hayır | Kuzey'de; Drive'da yok |

**Web sayfası için model gerekmez.** Sayfa yalnız hazır işaret dosyalarını (`maras.geojson`, `islahiye.geojson`) okur.

**Veriyi yerleştirme.** Drive'dan üç veri parçasını ve iki `.geojson` dosyasını proje klasörüne indirin, sonra:

```bash
cat v4otonom_veri_onbellek.tar.gz.part0* > v4otonom_veri_onbellek.tar.gz
sha256sum v4otonom_veri_onbellek.tar.gz        # aşağıdaki listeyle aynı olmalı
tar xzf v4otonom_veri_onbellek.tar.gz
mkdir -p data/model_isaret && mv maras.geojson islahiye.geojson data/model_isaret/
rm v4otonom_veri_onbellek.tar.gz*
```

**Modeli birleştirme** (isteğe bağlı). Drive bağlantısı 7 MB'tan büyük dosya almadığı için her model 17 parçadır (`part00` – `part16`). 17 parçayı `checkpoints/` klasörüne indirin, sonra:

```bash
mkdir -p checkpoints
cat checkpoints/temiz_seed1.pth.part* > checkpoints/temiz_seed1.pth
sha256sum checkpoints/temiz_seed1.pth && rm checkpoints/temiz_seed1.pth.part*
```

**SHA256 listesi** (dosya bozuk mu, doğru mu):

```
38f779a02c6059899f7f4d2e00e2d821d08e428c2b9f93c71ce063e1374b60ad  v4otonom_veri_onbellek.tar.gz
38539dfabc1d9ae65e94210a7a5b80a5dd852963a4aa0f800b2b8658e83ada44  data/model_isaret/maras.geojson
64deaef2cdcd3a8786b4162c9133c704492d1343c273a2c31e0cca44c671820b  data/model_isaret/islahiye.geojson
20f43d93afeaced6b8f7c5af1f11428eb934f526f73c581cbf82b5c83c0f759b  data/fay/surface_rupture_lines_v1.1_202402.geojson
19ff037953a8368bd5a83eda8a1d5240e4cd342b5d3da5706a10046d71b6cfed  data/sivilasma/zhu_2017_general_model.tif
255619f0242daea5a5cf7399ab439a8fffa6075640993b6a2313808ce7fe3331  checkpoints/temiz_seed1.pth
99dffad6293ffb558f9e0f30ac1fe41531e5fc242bb1ab0966981921623831aa  checkpoints/temiz_seed2.pth
dea3b14e4806dc07180df85f1e384adb2ab08aa044682a62e8c9b68028719044  checkpoints/temiz_seed3.pth
b563b9042e2cd8ef1b0f19a111a49b612fd2e22550682acd75943aaef2c41c80  checkpoints/post_best.pth
8e73eda466415e52a1333ec383c1f870e1bc546da57f803e0820fc102aa82c1f  checkpoints/best_model.pth
8d956c7dcea016d4869401caa59cf5ca9ad8c5c28db12b22eda6ded85b7dc63d  inputs/maxar_2023-02-11_10300100E19A4400.tif
```

**Drive yoksa:** EMSR648 vektör ZIP'leri (AOI04, AOI16, AOI17) Copernicus sayfasından indirilir ve açılır: `LC_ALL=C python -m scripts.fetch_emsr EMSR648 --yerel <ZIP'ler> --hedef data/emsr648` (ayrıntı `docs/ACIKLAMA_ADIM_3.md`). Fay ve sıvılaşma için indirme komutları aşağıda, "Ek veriler" bölümünde. Veri başka klasördeyse testler için `DR_VERI_KOK=<klasör>` (içinde `emsr648` olmalı).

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

**İnternetsiz çalışma:** Sayfa internet istemez. İnternet varsa altta OpenStreetMap görünür, yoksa yol ağı gri çizgilerle çizilir. Bir bölgenin yol ağı ilk açılışta bir kez internetten iner ve `cache/` içinde saklanır; internetsiz kullanacağınız bölgeleri ve tarihleri önceden bir kez açın.

**Yol kapatma kuralı:** Modelin işaretlediği binalarda varsayılan S7'dir (K-19): enkazdan sonra yolda 3,5 m'den az yer kalıyorsa yol kapalı, kalıyorsa ama bina 15 m içindeyse belirsiz. Eski 25 metre kuralı sayfadaki "Yol kapatma kuralı"ndan (ya da `--kural 25m` ile) seçilebilir. EMSR blokları her zaman 25 m'dir. Model bölgeleri: "Kahramanmaraş (model)" ve "İslahiye (model)". Ayrıntı: `docs/YOL_KAPATMA.md`.

**"Kahramanmaraş (model)" bölgesi:** `data/model_isaret/maras.geojson` dosyasını okur (git'te yok, bkz. "Git'te olmayan dosyalar"). Siyah yolları model kapattı. **Model işareti kesin değildir.** Ayrıntı: `docs/ACIKLAMA_ADIM_7_MODEL.md`.

## Model

Modeli çalıştırmak için PyTorch'a ek olarak `pip install segmentation-models-pytorch` (0.5.0 ile denendi), `checkpoints/temiz_seed1.pth` ve sahanın Microsoft bina haritası (`scripts/bina_haritalari.py`) gerekir. Rota programı ve web için bunlar gerekmez; hazır işaret dosyası yeter.

## Ek veriler (Drive arşivini kullandıysanız gerekmez)

```bash
# Fay kırığı (USGS, Reitman ve ark. 2023, DOI 10.5066/P985I7U2) -> data/fay/
mkdir -p data/fay && cd data/fay && curl -L -o rupture.zip "https://www.sciencebase.gov/catalog/file/get/644ad9afd34e45f6ddccf736?f=__disk__88%2F12%2F7b%2F88127bb5507bcaa47277b1d87553e0aefa86353a" && unzip rupture.zip && cd ../..
# Sıvılaşma (USGS Ground Failure, Zhu 2017, olay us6000jllz) -> data/sivilasma/
mkdir -p data/sivilasma && curl -L -o data/sivilasma/zhu_2017_general_model.tif "https://earthquake.usgs.gov/product/ground-failure/6000jllz_cloud/us/1681496767701/zhu_2017_general_model.tif"
```

EBD verisi `data/ebd_turkey/EARTHQUAKE-TURKEY/{images,masks}`, Kilis deprem öncesi Maxar karoları `data/maxar_tiles/*_pre_*.png`, bölme listeleri `data/splits/` (Kuzey'in laptopunda). Yalnız eski eğitim betikleri için.
Overpass notu: overpass-api.de bazı IP'leri engelliyor; `dr/overpass.py` otomatik olarak başka sunuculara geçer (K-4).

## Çalıştırma

```bash
env -u PYTHONPATH LC_ALL=C python -m pytest -q tests                  # kontroller (internet gerekmez)
env -u PYTHONPATH DR_CANLI=1 LC_ALL=C python -m pytest -q tests       # aynı kontroller gerçek Kahramanmaraş haritasında (internet gerekir)
LC_ALL=C python -m scripts.run_emsr AOI17 --veri data/emsr648
LC_ALL=C python -m scripts.run_pipeline --image inputs/<goruntu>.tif --isaret maras --a <enlem> <boylam> --b <enlem> <boylam>   # hazır işaret dosyası; model çalışmaz
LC_ALL=C python -m scripts.run_pipeline --image <goruntu>.tif --harita <ms.geojson> --a ... --b ...   # modeli çalıştırır (K-18); aynı adlı işaret dosyası varsa durur, değiştirmek için --uzerine-yaz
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
