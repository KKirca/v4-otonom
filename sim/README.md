# sim: otonom kamyon simülasyonu

Rota programının bulduğu yolda kendi kendine giden bir yardım kamyonu. Engelleri yalnız lidarla görür, sığarsa yanından geçer, sığmazsa yolu kapalı bildirir ve yeni rota alır. Sade anlatım: `docs/ACIKLAMA_KAMYON.md`.

## Çalıştırma
Proje kökünden, `disaster` ortamında:

```bash
LC_ALL=C python -m pytest -q tests/test_sim.py            # testler
LC_ALL=C python -m sim.sinav enkaz 0 14                   # geliştirme tohumları: aile, ilk, son
LC_ALL=C python -m sim.ciz --help                         # resim ve video (outputs/sim/)
LC_ALL=C python -m sim.maras --tohum 0 4                  # Kahramanmaraş; ilk seferde dünyayı kurar (yaklaşık 1 dk)
```

`--sinav` seçeneği ölçüm içindir ve bir kez çalıştırılır (`OLCUTLER.md`).

CARLA (0.9.16, `~/carla_0916`, ayrı `carla` conda ortamı; NVIDIA ekran kartı):

```bash
cd ~/carla_0916 && VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/nvidia_icd.json __NV_PRIME_RENDER_OFFLOAD=1 ./CarlaUE4.sh -RenderOffScreen -nosound -quality-level=Low -prefernvidia
# başka uçbirimde, proje kökünde:
conda activate carla
LC_ALL=C python -m sim.carla_kosu --tur enkaz --tohum 0 --video
```

`VK_ICD_FILENAMES` verilmezse sunucu bu bilgisayarda ekran kartı yerine işlemciyi kullandı.

## Ortak düzen ve kendi senaryonuz
İki ekibin aynı koşullarda ölçmesi için ikinci ayar (`ortak.py`): 25 km/sa, engel yanında 10 km/sa, en çok 35° direksiyon, 0,2 s gecikme, kamyon 8 × 2,5 m, lidar 40 m, geçmek için iki yanda en az 0,3 m. Yukarıdaki eski komutlar eski ayarla çalışır.

**Dışarıdan verilen bir senaryoyu koşturan tek komut** (biçim ve örnek: `senaryolar/OKU.md`):

```bash
LC_ALL=C python -m sim.ortak_kos senaryom.json                    # birden çok dosya da olur; sonuç ekrana yazılır
LC_ALL=C python -m sim.ortak_kos "klasor/*.json" --csv sonucum    # sonucum/<aşama>_basit.csv de yazar
LC_ALL=C python -m sim.ortak_carla senaryom.json                  # harita Town02_Opt ise, CARLA açıkken, carla ortamında
```

`--son-care` hasar modelinin kapattığı yolları da denetir; varsayılan KAPALI, yani açık yol yoksa kamyon durur. Kapalı yol bildirimleri `outputs/sim/bildirimler.jsonl` dosyasına eklenir. Izgara git'teki kodla çalışır; Türkoğlu haritası için `cache/` klasöründeki OSM dosyası gerekir (yoksa ilk seferde indirilir).

Öbür komutlar:

```bash
LC_ALL=C python -m sim.ortak_kos --gelistirme gecme,kapali 0 10   # geliştirme tohumları (0-99)
LC_ALL=C python -m sim.ortak_maras zincir 0 --gelistirme          # Kahramanmaraş: bildirim ve yeni rota açık / kapalı
LC_ALL=C python -m sim.ortak_maras soncare 0 --gelistirme         # son çare kapalı / açık
```

## Dosyalar
| Dosya | İş |
|---|---|
| `arac.py` | Kamyonun ölçüleri ve hareketi |
| `dunya.py`, `sehir.py`, `senaryo.py` | Basit dünya, rastgele şehir, senaryolar |
| `lidar.py` | Lidar benzetimi (etiketsiz nokta) |
| `algi.py` | Noktalardan zemin / engel ayrımı, engel haritası, hareketli izleme |
| `konum.py` | Uydu, teker ve dönme hızından konum kestirimi |
| `referans.py`, `kontrol.py` | Yumuşak çizgi, çizgiyi izleme, hız |
| `planla.py` | Engelden kaçış ve ileri-geri manevra planı |
| `rota.py` | `dr`'nin maliyetiyle kamyon rotası, yol kapatma |
| `surucu.py` | Hepsini birleştiren sürücü; basit ortamda ve CARLA'da aynı |
| `kosu.py`, `sinav.py`, `karsilastir.py`, `ciz.py` | Koşu, sınav, tasarım karşılaştırması, resim ve video |
| `maras.py` | Kahramanmaraş ve bütün zincir |
| `carla_kosu.py` | CARLA bağlantısı |
| `ortak.py`, `ortak_senaryo.py`, `ortak_kos.py` | Ortak düzen: ayar, senaryo üretimi, senaryo dosyası koşturucusu ve hakem |
| `ortak_maras.py`, `ortak_carla.py` | Ortak düzende Kahramanmaraş ve CARLA |
| `bildirim.py` | Kapalı yol bildirimlerini dosyaya yazma |
| `senaryolar/`, `sonuclar/` | Sınav senaryoları (json) ve sonuçları (csv) |

Belgeler: `PLAN.md`, `DURUM_SIM.md`, `OLCUTLER.md` (ölçümden önce yazıldı), `SONUCLAR.md`, `TASARIM.md`, `ENGELLER.md`, `PLAN_FARK.md`, `OLCUTLER_ORTAK.md`.
