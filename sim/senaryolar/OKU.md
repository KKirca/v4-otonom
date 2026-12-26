# Senaryo dosyası biçimi

Her dosya bir yolculuktur: `<aşama>_<tohum>.json`. Kendi senaryonuzu aynı biçimde yazıp şöyle koşturun (proje kökünden):

```bash
LC_ALL=C python -m sim.ortak_kos yol/senaryom.json              # birden çok dosya ya da "klasor/*.json" olur
LC_ALL=C python -m sim.ortak_kos "klasor/*.json" --csv sonucum  # sonucum/<aşama>_basit.csv de yazar
```

| Alan | Gerekli | Anlamı |
|---|---|---|
| `harita.ad` | evet | `izgara` ya da `turkoglu` (basit ortam); `Town02_Opt` (CARLA) |
| `A`, `B` | evet | `[x, y]` metre. En yakın kavşağa taşınır |
| `engeller` | evet (boş olabilir) | `[{"poligon": [[x, y], ...], "yukseklik": 1.5}]`, metre. Yükseklik yoksa 1,5 m; 0,2 m'den alçağın üstünden geçilir |
| `sure_siniri_s` | hayır (600) | Dolunca başarısız |
| `A_yon_derece` | hayır | Kamyonun ilk yönü; 0 = doğu, 90 = kuzey. Yoksa en kısa rotanın yönü |
| `asama`, `tohum`, `tur` | hayır | Yalnız ad; yoksa dosya adı kullanılır |
| `beklenen.kapali_yollar` | hayır | Gerçekten geçilemeyen yollar, `[[[x, y], [x, y]], ...]` (iki uçtaki kavşak). Verilirse yanlış bildirim başarısızlıktır, bildirmemek de |
| `beklenen.girilmemesi_gereken_kesit` | hayır | Dar geçidi enine kesen çizgi; kamyon değerse başarısız |
| `beklenen.varis` | hayır (true) | `false`: hiç yol yok; doğru davranış durup "açık yol yok" demek |

Koordinat: haritanın merkezi (0, 0), x doğu, y kuzey, metre. Türkoğlu merkezi 37.387, 36.848; `+proj=tmerc +lat_0=37.387 +lon_0=36.848 +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m`. CARLA kasabasında y = −(CARLA y).

`beklenen` yalnız puanlama içindir, sürücüye verilmez. Izgaranın kavşak yerleri `sim/ortak.py` içindedir ve başka bir bilgisayarın ızgarasıyla aynı değildir; ızgara senaryosu taşınacaksa koordinatlar bu haritaya göre olmalıdır.
