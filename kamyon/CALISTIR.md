# Nasıl çalıştırılır

**Paneli aç** (tarayıcıda; internet ve CARLA gerekmez, yalnız bu bilgisayarda):

```bash
bash goster.sh panel
```

**Testler + hafif simülatörde 4 video** (CARLA gerekmez, 1–2 dakika):

```bash
bash goster.sh
```

**CARLA'da kapalı yol gösterimi** (CARLA'yı kendisi açar ve kapatır):

```bash
bash goster.sh carla
```

Videolar `videolar/` klasöründe; tanıtım videosu `videolar/tanitim.mp4`.

## Dışarıdan verilen senaryoyu koşmak (ortak sınav)

`senaryolar/` klasöründe 60 senaryo var (S1, S2, S3'ten 20'şer). Biçimi `araclar/dis_senaryo.py` dosyasının başında yazılı: harita dosyası, A, B, engel poligonları (metre), araç ölçüsü, süre sınırı.

```bash
./py -m araclar.dis_senaryo kos senaryolar
```

Tek dosya ya da başka klasör de verilebilir. Sonuç `sonuclar/ortak_sinav_<ad>.csv` dosyasına yazılır.

Not: Bu 60 senaryoyu ikinci tur beyni de, son sürüm de 60/60 bitirdi.

## İki sistemi aynı hakemle yarıştırmak (tur 3)

Kuzey'in kodu `veri/kuzey/`, ortamı `ortam/kuzey/`. `./py` bizim, `./pyk` Kuzey'in ortamıdır.

| Ne | Komut |
|---|---|
| Bizim üreteçten senaryo | `./py -m ortak.yaz bizim 0 6 gel_bizim` |
| Kuzey'in üretecinden senaryo | `./pyk -m ortak.yaz kuzey 0 7 gel_kuzey` |
| Bizim beyin | `./py -m ortak.kos gel_bizim,gel_kuzey --beyin SAKIN --cikti dene_b` |
| Kuzey'in beyni | `./pyk -m ortak.kos gel_bizim,gel_kuzey --beyin kuzey --cikti dene_k` |
| Tablo | `./py -m ortak.tablo dene_b,dene_k` |
| Oran yarışı | `./py -m araclar.oran_yarisi gelistirme 0 30` |

## Ölçümleri yeniden koşmak

Geliştirme tohumları 0–99'dur. 1000 ve üstü sınavdır; `--sinav` ister.

| Ne | Komut |
|---|---|
| S1–S3, ilk tur ve ikinci tur ayarı yan yana | `./py -m araclar.saglamlik gelistirme 0 40` |
| Konum hatasıyla sürüş | `./py -m araclar.konum_sinav 0 20 --ayar TUR2` |
| Bozma deneyleri | `./py -m araclar.saglamlik bozma 0 30 --ayar TUR2` |
| Uydu yarışı (5 yöntem + üst sınır) | `./py -m araclar.uydu_yarisi gelistirme 0 60` |
| Uydu grafiği | `./py -m araclar.uydu_grafik` |
| Bildirimin değeri | `./py -m araclar.bildirim_degeri 0 20` |
| Fikirler | `./py -m araclar.fikir yan 0 60` (ya da `aralik`, `ekip`) |
| CARLA, gerçekçi Maraş | `bash sim_carla/nobetci.sh -m sim_carla.maras2 gercek 0 4` |
| CARLA, büyük kamyon S1–S3 | `bash sim_carla/sinav11.sh gelistirme` |
| CARLA, insan ve araç | `bash sim_carla/nobetci.sh -m sim_carla.insan 0 8` |
| CARLA, alçak enkaz | `bash sim_carla/nobetci.sh -m sim_carla.alcak engel 0 8` |
| CARLA'yı kapatmak | `kill $(cat logs/carla.pid)` |

Özelliklerin anahtarları `beyin/ayar.py` içinde: `TUR1` (ilk tur, hepsi kapalı), `TUR2` (sağlamlık), `TUR3` (+ insan ve araç), `TUR4` (+ alçak enkaz), `BIRLESIK` (tur 3: Kuzey'den alınan parçalarla), `SAKIN` (birleşik, manevra yalnız gerekince; bkz. BIRLESIM.md), `T4` (tur 4: Kuzey'in düzeltmeleri; bkz. RAPOR4.md), `T5` = `VARSAYILAN` (tur 5: yaya güvenliği; bkz. RAPOR5.md).
