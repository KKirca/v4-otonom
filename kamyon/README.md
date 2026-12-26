# Otonom yardım kamyonu (birleşik sürüm)

Deprem sonrası şehirde kendi başına giden bir kamyonun **simülasyonu**. Gerçek araçta denenmedi. İki ayrı sistemin (Yusuf'unki ve bu depodaki `sim/`, Kuzey'inki) iyi parçaları birleştirildi. Hangi parça kimden: [BIRLESIM.md](BIRLESIM.md). Sonuçlar: [RAPOR4.md](RAPOR4.md), öncesi [RAPOR3.md](RAPOR3.md).

`sim/`, `dr/` ve `web/` değişmedi; bu klasör `041598a` üstüne eklendi.

## Kurulum
Linux ve **Python 3.10** gerekir (`carla` paketi yüzünden). CARLA simülatörü gerekmez.

```bash
cd kamyon
python3.10 -m venv ortam
ortam/bin/pip install -r requirements.txt
```

## Test (tek komut)

```bash
./py -m pytest -q
```

Birkaç dakika sürer. Hasar modelinin işaretleri, OSM ham verisi ve OSM çeviricisi bu depoda olmadığı için birkaç test **atlanır** (skipped); bir test de bilinen bir kusuru belgeler (xfailed). FAILED olmamalı.

## Son sınavı yinelemek
Senaryolar `senaryolar_ortak/` içinde. Her koşu tohumdan kurulur. Temiz kurulumda denediğimiz 6 koşuda bizim beyin kayıtlı sonuçla birebir aynı çıktı. Kuzey'in sürücüsünde aynı koşu bazen birkaç saniye farklı bitebiliyor (6 koşunun 2'si; varış ve çarpma aynıydı). Nedeni büyük olasılıkla son basamak yuvarlama farkı, araştırılmadı.

```bash
./py -m ortak.kos senaryolar_ortak/tur4b_bizim,senaryolar_ortak/tur4b_kuzey --beyin T4,SAKIN --cikti yeniden_bizim
./py -m ortak.kos senaryolar_ortak/tur4b_bizim,senaryolar_ortak/tur4b_kuzey --beyin kuzey --cikti yeniden_kuzey
./py -m ortak.tablo yeniden_bizim,yeniden_kuzey
```

20 çekirdekte yaklaşık yarım saat. Birkaç senaryo için: `--yalniz K61003,S3_61001`. İşlem sayısı: `SUREC=4 ./py ...`.

| Sınav | Senaryolar | Bizim koştuğumuz sonuçlar |
|---|---|---|
| Bu turun ikinci (son) sınavı | `senaryolar_ortak/tur4b_*` | `sonuclar/tur4b/` |
| Bu turun ilk sınavı (yayaya çarpma burada bulundu) | `senaryolar_ortak/tur4_*` | `sonuclar/tur4/` |
| Üçüncü turun 240 koşusu | `senaryolar_ortak/tur3_*` | `sonuclar/tur3/` |
| Kuzey'in 25 senaryosu, Kuzey'in hakemi | `kamyon-ortak` dalı, `sim/senaryolar/` | `sonuclar/kuzey25.csv` |

| Beyin | Ne |
|---|---|
| `T4` | bu turun sürümü (varsayılan) |
| `SAKIN` | üçüncü turun sürümü |
| `TUR4` | birleşmeden önceki Yusuf beyni |
| `kuzey` | bu depodaki `sim/surucu.py` (`041598a`) |

## Klasörler

| Klasör | İçinde |
|---|---|
| `beyin/` | algı, konum düzeltme, rota, manevra, karar. Simülatörü bilmez |
| `sim_hafif/`, `sim_carla/` | iki simülatör bağlantısı |
| `ortak/` | iki sistemi aynı koşulda yarıştıran hakem ve çevirici |
| `araclar/`, `panel/` | ölçüm betikleri, tarayıcı paneli (`bash goster.sh panel`) |
| `haritalar/`, `senaryolar/`, `senaryolar_ortak/` | haritalar ve senaryolar |
| `sonuclar/` | bütün ölçümler (csv) |

Konum hatası nasıl üretildi, değerleri ne: [KONUM_HATASI.md](KONUM_HATASI.md). Alınan kodların listesi: [KAYNAKLAR.md](KAYNAKLAR.md). Ölçütler ölçümden önce yazıldı: `OLCUTLER2.md`, `OLCUTLER3.md`, `OLCUTLER4.md`.

## Bu depoda olmayanlar
Uydu fotoğrafı, yıkık bina dosyası, model işaretleri, videolar ve CARLA. Bu yüzden `araclar.gercek_yaris` ve `araclar.maras` burada çalışmaz; sonuçları `sonuclar/` içindedir.

**Harita verisi:** © OpenStreetMap katkıcıları, [ODbL](https://opendatacommons.org/licenses/odbl/). `haritalar/`, `senaryolar/`, `senaryolar_ortak/` ve `panel/kayitlar/` içindeki Türkoğlu ve Kahramanmaraş yolları ile bina izleri OSM'den türetildi.
