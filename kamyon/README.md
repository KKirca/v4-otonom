# Otonom yardım kamyonu (birleşik sürüm)

Deprem sonrası şehirde kendi başına giden bir kamyonun **simülasyonu**. Gerçek araçta denenmedi. İki ayrı sistemin (Yusuf'unki ve bu depodaki `sim/`, Kuzey'inki) iyi parçaları birleştirildi. Hangi parça kimden: [BIRLESIM.md](BIRLESIM.md). Sonuçlar: [RAPOR5.md](RAPOR5.md) (son tur, yaya güvenliği), öncesi [RAPOR4.md](RAPOR4.md) ve [RAPOR3.md](RAPOR3.md).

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

Birkaç dakika sürer. Hasar modelinin işaretleri, OSM ham verisi ve OSM çeviricisi bu depoda olmadığı için birkaç test **atlanır** (skipped). FAILED olmamalı.

## Son sınavı yinelemek
Senaryolar `senaryolar_ortak/` içinde. Her koşu tohumdan kurulur. Temiz kurulumda denediğimiz 6 koşuda bizim beyin kayıtlı sonuçla birebir aynı çıktı. Kuzey'in sürücüsünde aynı koşu bazen birkaç saniye farklı bitebiliyor (6 koşunun 2'si; varış ve çarpma aynıydı). Nedeni büyük olasılıkla son basamak yuvarlama farkı, araştırılmadı.

```bash
./py -m ortak.kos senaryolar_ortak/tur5b_bizim,senaryolar_ortak/tur5b_kuzey --beyin T5,T4 --cikti yeniden_bizim
./py -m ortak.kos senaryolar_ortak/tur5b_bizim,senaryolar_ortak/tur5b_kuzey --beyin kuzey --cikti yeniden_kuzey
./py -m ortak.tablo yeniden_bizim,yeniden_kuzey
```

Yaya denemesi (geliştirme tohumları; Kuzey'in koşucusu):

```bash
./py -m yaya_sinavi.kos --beyin T5 --ilk 0 --adet 10 --cikti deneme
```

Genel sınav 20 çekirdekte yaklaşık yarım saat, yaya denemesi 5 dakika. Birkaç senaryo için: `--yalniz K81003,S3_81001`. İşlem sayısı: `SUREC=4 ./py ...`.

| Sınav | Senaryolar | Bizim koştuğumuz sonuçlar |
|---|---|---|
| **Beşinci (son) turun genel sınavı** | `senaryolar_ortak/tur5b_*` | `sonuclar/tur5/` |
| Beşinci turun ilk genel sınavı (kod sonra değişti) | `senaryolar_ortak/tur5_*` | `sonuclar/tur5/` |
| Beşinci tur: yaya, yanlış alarm, CARLA | `yaya_sinavi/` (Kuzey'in), tohum 0–29 | `sonuclar/tur5/` |
| Dördüncü turun ikinci sınavı | `senaryolar_ortak/tur4b_*` | `sonuclar/tur4b/` |
| Dördüncü turun ilk sınavı (yayaya çarpma burada bulundu) | `senaryolar_ortak/tur4_*` | `sonuclar/tur4/` |
| Üçüncü turun 240 koşusu | `senaryolar_ortak/tur3_*` | `sonuclar/tur3/` |
| Kuzey'in 25 senaryosu, Kuzey'in hakemi | `kamyon-ortak` dalı, `sim/senaryolar/` | `sonuclar/kuzey25.csv` |

| Beyin | Ne |
|---|---|
| `T5` | beşinci turun sürümü: yaya güvenliği (varsayılan) |
| `T4` | dördüncü turun sürümü |
| `SAKIN` | üçüncü turun sürümü |
| `TUR4` | birleşmeden önceki Yusuf beyni |
| `kuzey` | bu depodaki `sim/surucu.py` (`041598a`) |

## Klasörler

| Klasör | İçinde |
|---|---|
| `beyin/` | algı, konum düzeltme, rota, manevra, karar. Simülatörü bilmez |
| `sim_hafif/`, `sim_carla/` | iki simülatör bağlantısı |
| `ortak/` | iki sistemi aynı koşulda yarıştıran hakem ve çevirici |
| `yaya_sinavi/` | Kuzey'in yaya denemesi (aynen; bizden değişiklik yok) |
| `araclar/`, `panel/` | ölçüm betikleri, tarayıcı paneli (`bash goster.sh panel`) |
| `haritalar/`, `senaryolar/`, `senaryolar_ortak/` | haritalar ve senaryolar |
| `sonuclar/` | bütün ölçümler (csv) |

Konum hatası nasıl üretildi, değerleri ne: [KONUM_HATASI.md](KONUM_HATASI.md). Alınan kodların listesi: [KAYNAKLAR.md](KAYNAKLAR.md). Ölçütler ölçümden önce yazıldı: `OLCUTLER2.md`, `OLCUTLER3.md`, `OLCUTLER4.md`, `OLCUTLER5.md`.

## Bu depoda olmayanlar
Uydu fotoğrafı, yıkık bina dosyası, model işaretleri, videolar ve CARLA. Bu yüzden `araclar.gercek_yaris` ve `araclar.maras` burada çalışmaz; sonuçları `sonuclar/` içindedir.

**Harita verisi:** © OpenStreetMap katkıcıları, [ODbL](https://opendatacommons.org/licenses/odbl/). `haritalar/`, `senaryolar/`, `senaryolar_ortak/` ve `panel/kayitlar/` içindeki Türkoğlu ve Kahramanmaraş yolları ile bina izleri OSM'den türetildi.
