# Adım 6a özeti: BRIGHT + Maxar verisi (2026-12-23, gece)

Kaynak betikler: dış repo `quake-damage-tr` (MIT, `e16248b`), klonu `~/dis_repolar/quake-damage-tr`, ayrı conda ortamı `quakedmg` (Python 3.11). `disaster` ortamına paket kurulmadı. Proje tarafı: `dr/bright.py`, `scripts/bright_hazirla.py`, `tests/test_bright.py`.

Lisans: görüntüler Maxar Open Data (CC BY-NC 4.0), etiketler BRIGHT (Chen ve ark., 2025; CC BY-NC 4.0). Görüntü, etiket ve model git'e eklenmedi.

## Ne yapıldı (komut sırası)

1. `fetch_bright_turkey.py --list-only`: Türkiye parçası 1114 görüntü (~2.848 MB) + 1114 etiket (~20 MB). Önce `--limit 5`, sonra tamamı. Sonuç 1114/1114 + 1114/1114, hata yok (`logs/bright_indirme.out`).
2. `inspect_bright.py`: 1114 karo, hepsi EPSG:32637. Bina piksellerinin %93,0'ı sağlam, %4,1'i hasarlı, %2,9'u yıkılmış.
3. `find_maxar_post.py --max-days 10`: 10 gün içinde 1065 Maxar sahnesi var; 1114 karonun hepsinde en az bir aday sahne bulundu.
4. `align_post_event.py`: Yalnız kullanılan 775 karo için çalıştırıldı (Adıyaman/Malatya ilk denemede kullanılmadığı için ve disk yüzünden). BRIGHT'ın radar "sonra" görüntüsü kullanılmadı.
   - Dış repoda tek satır değişti: Maxar çıktısı `compress="deflate"` ile yazılıyor (disk). Piksel değerleri aynı.
5. `python -m scripts.bright_hazirla --kontrol`: şehir/rol bölmesi, `data/bright/karolar.csv`, kontrol resmi, piksel boyları.

## Şehir tablosu

Kural: karonun batı boylamı / güney enlemi (görev kartı, madde 8). "Kullanılabilir": Maxar görüntüsü var ve hizalaması reddedilmemiş.

| Şehir | Rol | Ham karo / enkazlı | Kullanılabilir karo / enkazlı | Beklenen |
|---|---|---|---|---|
| Kahramanmaraş | yalnız TEST | 160 / 67 | 160 / 67 | 160 / 67 |
| İslahiye | DOĞRULAMA | 125 / 34 | 125 / 34 | 125 / 34 |
| Antakya | eğitim | 130 / 80 | 130 / 80 | 130 / 80 |
| Osmaniye | eğitim | 179 / 38 | 179 / 38 | 179 / 38 |
| Gaziantep | eğitim | **181** / 1 | 180 / 1 | 180 / 1 |
| Adıyaman, Malatya | ilk denemede yok | 339 / 125 | (Maxar getirilmedi) | 339 / 125 |

- Gaziantep'teki fazladan karo `turkey-earthquake_00000123`. Hizalamada reddedilen tek karo bu (enkazı yok). Dış reponun `results/split/tiles.csv` dosyasında da bu karo yok. Dışlanınca bütün sayılar kartla tutuyor.
- Enkazlı karo = en az bir pikseli `3` (yıkılmış) olan karo.

## Hizalama kaynağı (775 karo)

| Şehir | own | neighbours | neighbours_far | rejected |
|---|---|---|---|---|
| Antakya | 66 | 51 | 13 | 0 |
| Gaziantep | 95 | 45 | 40 | 1 |
| İslahiye | 125 | 0 | 0 | 0 |
| Kahramanmaraş | 49 | 61 | 50 | 0 |
| Osmaniye | 128 | 49 | 2 | 0 |
| **Toplam** | **463** | **206** | **105** | **1** |

`own`: karonun kendi kayma tahmini güvenilir. `neighbours` / `neighbours_far`: aynı sahnede 600 / 1200 m içindeki güvenilir komşuların medyan kayması. Kahramanmaraş karolarının %69'u komşu kaymasıyla hizalandı; bu karolarla yapılacak son ölçümde (madde 22) kaynağa göre ayrı rapor vermek gerekir.

## Piksel boyları

| Görüntü | Piksel boyu (m) | Test görüntüsüne göre fark | Karar |
|---|---|---|---|
| `inputs/maxar_2022-07-26_10300100D797E100.tif` | 0,3052 | – | test |
| `inputs/maxar_2023-02-11_10300100E19A4400.tif` | 0,3052 | – | test |
| BRIGHT Antakya, Osmaniye, İslahiye | 0,3052 | %0,0 | ölçekleme yok |
| BRIGHT Kahramanmaraş | 0,3127 | %2,5 | ölçekleme yok |
| BRIGHT Gaziantep | 0,3500 | %14,7 | **×1,1469 büyütülür** (eğitimde 446 px kırpılıp 512 px yapılır) |
| BRIGHT Adıyaman/Malatya | 0,3052 / 0,3071 | %0,0 / %0,6 | (kullanılmıyor) |

Maxar "sonra" görüntüsü BRIGHT karosunun ızgarasına yeniden örneklendiği için onun da piksel boyu aynı.

## Etiket–görüntü kontrolü

`outputs/bright_kontrol.png`: Antakya, Osmaniye ve İslahiye'den 4'er enkazlı karo (enkaz ≥ 1000 px, tohum 0 ile rastgele). Kırmızı: yıkılmış (3), camgöbeği: sağlam/hasarlı bina sınırı. Drive'a da yüklendi: "v4-otonom yedek 2026-12-15" klasöründe `bright_kontrol_2026-12-23.png`.

Claude'un gözlemi (onay değil): Bina sınırları çoğunlukla binaların üstüne oturuyor. Kırmızı sınırlar birçok karoda çökmüş yapılara denk geliyor (Antakya 1042, İslahiye 919 ve 961). Bazı karolarda birkaç piksellik kayma var, yüksek binalar yandan çekim yüzünden eğik görünüyor (Osmaniye 789, Antakya 1064). Resmi Kuzey 2026-12-23'te onayladı (`DURUM.md`).

## Çakışma kontrolü (madde 12)

KATE-CD (HF `datasets` biçimi, PNG) ve EBD (PNG) karolarında koordinat yok: KATE-CD PNG'lerinin XMP/EXIF alanında yalnız sıkıştırma etiketleri var, GPS veya coğrafi etiket yok (486 örneğin hiçbirinde). EBD ZIP'inde PNG dışında dosya yok. **Test sahasıyla (36.92–36.94 E, 37.575–37.585 N) çakışma kontrol edilemedi.**

## Sorunlar ve notlar

- İlk piksel boyu kontrolü yalnız indirilen ilk 5 karoya (Gaziantep, 0,35 m) bakıyordu ve "hepsi 0,35 m" varsayımıyla eğitim koduna sabit ölçek yazılmıştı. Bütün tablo okununca piksel boyunun şehre göre değiştiği görüldü; ölçek karo başına yapıldı (`karo_olcegi`, test var).
- Disk: işlemlerden sonra 21,3 GB (19,8 GiB) boş. Dış repo verisi: BRIGHT 4,4 GB, Maxar ham 2,0 GB, hizalanmış 2,0 GB.
- EMSR648 notu: Copernicus'un yeni sayfasındaki vektör ZIP'leri açık bir S3 adresinden girişsiz iniyor (ayrıntı DURUM.md, Adım 3).
