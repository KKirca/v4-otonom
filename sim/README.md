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

Belgeler: `PLAN.md`, `DURUM_SIM.md`, `OLCUTLER.md` (ölçümden önce yazıldı), `SONUCLAR.md`, `TASARIM.md`, `ENGELLER.md`.
