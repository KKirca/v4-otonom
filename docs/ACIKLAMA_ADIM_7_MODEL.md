# Adım 7 eki: Hasar modeli rotaya bağlandı (K-18)

> **Güncelleme (K-19, 2026-12-24):** "Çok emin" binalar yolu artık 25 m kuralıyla değil S7 ile kapatıyor (`docs/YOL_KAPATMA.md`, Bölüm 12). Aşağıdaki sayılar K-18'deki 25 m kuralıyla ölçüldü. 25 m sayfada ve `--kural 25m` ile seçenek olarak duruyor.

**Kısa sonuç:** Model artık rota programına ve web'e bağlı. Kapattığı yolların %84,6'sının yakınında gerçekten yıkık bina var. Ama o kadar çok yol kapatıyor ki Kahramanmaraş merkezinde rastgele çiftlerin yalnız %31,1'inde açık rota kalıyor. Model işareti kesin bilgi değildir.

## Ne yapıldı

- **Varsayılan model:** `temiz_seed1` + Microsoft bina haritası (3 m pay). Üç tohum arasından İslahiye sonucuna göre seçildi, son ölçüme göre değil.
- **İki seviye:** Modelin bir bina için verdiği ortalama olasılığa bakılır.

| Olasılık | Seviye | 25 m içindeki yol |
|---|---|---|
| ≥ 0,60 (T) | çok emin | **kapanır** (neden: "model") |
| 0,50 – 0,60 | emin değil | **belirsiz** olur, +50 m gecikme alır |
| < 0,50 | işaret yok | değişmez |

- **Dosya:** `scripts/model_isaret.py` işaretli binaları `data/model_isaret/<saha>.geojson` dosyasına yazar. Rota programı ve web yalnız bu dosyayı okur, PyTorch gerekmez. Kahramanmaraş dosyası son ölçümün kaydından üretildi (69 çok emin, 16 emin değil); model orada yeniden çalıştırılmadı.
- **Öncelik:** Kapalı, belirsizden önce gelir. EMSR veya fay yolu zaten kapattıysa neden değişmez. Model gecikmesi bir yola en çok bir kez eklenir; EMSR hasar gecikmesi varsa eklenmez. Sıvılaşma ayrı bir tehlikedir, gecikmesi ayrıca eklenir.
- **Web:** "Kahramanmaraş (model)" bölgesi. Modelin kapattığı yollar siyah. "Model işareti kesin değildir" uyarısı hep durur; dosya yoksa eksik katman uyarısı çıkar.
- **`run_pipeline`:** Varsayılan artık bu model. Eski model yalnız `--model eski` ile çalışır.

## Neden iki seviye ve T = 0,60

0,5 eşiğinde Kahramanmaraş'taki işaretlerin yalnız %45–49'u yıkıktı; bu kadar belirsiz bir işaretle yol kapatmak doğru değil. T'nin kuralı ölçümden önce yazıldı (commit `53c9e59`) ve T yalnız İslahiye'de seçildi: işaretli binaların en az %80'i yıkık ve en az 10 yıkık olan en düşük değer.

| T | Yıkık (doğru) | Sağlam (yanlış) | Yıkık oranı | Kurala uyuyor |
|---|---|---|---|---|
| 0,50 | 37 | 12 | %75,5 | hayır |
| 0,55 | 34 | 11 | %75,6 | hayır |
| **0,60** | **32** | **8** | **%80,0** | **evet** |
| 0,65 | 28 | 5 | %84,8 | evet |
| 0,70 | 26 | 5 | %83,9 | evet |
| 0,75 | 21 | 5 | %80,8 | evet |
| 0,80 | 20 | 4 | %83,3 | evet |
| 0,85 | 12 | 3 | %80,0 | evet |
| 0,90 | 9 | 2 | %81,8 | hayır |
| 0,95 | 3 | 0 | %100,0 | hayır |

## Rotaya etkisi

Kahramanmaraş 1 km × 1 km, 2023-02-05 haritası, 1000 rastgele çift, κ = 3. Yöntem ölçümden önce yazıldı (commit `130331e`), ölçüm bir kez yapıldı. Uzunluk ve yıkık yakını, üç durumda da açık rotası olan 311 çiftte.

| Durum | Açık rota | Ort. / medyan uzunluk (m) | Yıkık binaya 25 m'den yakın yol, ort. (m) |
|---|---|---|---|
| Modelsiz en kısa | %100,0 | 552 / 528 | 75,5 |
| Modelli en kısa | %31,1 | 633 / 642 | 43,6 |
| Modelli en güvenli | %31,1 | 646 / 659 | 36,4 |

- **İyi yan:** Rotanın yıkık bina yakınında geçen kısmı 75,5 m'den 43,6 m'ye (−%42), en güvenli rotada 36,4 m'ye (−%52) düştü. Karşılığında rota ortalama 81 m ve 95 m uzadı.
- **Kapatmaların isabeti:** 143 yolun 121'inin (%84,6) 25 m yakınında gerçek yıkık bina var. Sahadaki bütün yollarda bu oran %36,0.
- **Kötü yan:** Çiftlerin %68,9'unda açık rota kalmıyor. O zaman program en az temizleme gerektiren rotayı gösterir.

## Sınırlar

1. **"25 m yakınında yıkık bina var" demek "yol kapalı" demek değildir.** Yolların gerçekten kapalı olup olmadığını gösteren bir veri yok. %84,6 yol kapanma isabeti olarak sunulmamalı.
2. **R = 25 m dar sokaklarda çok yol kapatıyor.** Bir bina birkaç sokağı birden kapatabiliyor. Açık rota oranının düşmesinde bunun payı ayrıca ölçülmedi.
3. **Yıkık binaların bir kısmı kaçıyor.** Yakınında yıkık bina olan 188 yolun 67'si açık kaldı. "İşaret yok" demek "yol açık" demek değildir.
4. **Karenin dışı grafta yok.** Gerçekte dışarıdan dolaşmak mümkün olabilir; açık rota oranı bu yüzden olduğundan düşük çıkabilir.
5. **311 çift bütün çiftleri temsil etmez.** Uzunluk karşılaştırması yalnız açık rotası kalan çiftlerde yapıldı.
6. **T sınırda seçildi.** 0,60'ta oran tam %80 (32 / 40). İslahiye'de modelin epoch seçimi de yapıldığı için bu oran biraz iyimser olabilir.
7. **Tek saha, tek görüntü** (11 Şubat 2023). Sonuç başka şehre taşınamaz.
8. **Etiket de kusursuz değil.** Gerçek kabul edilen BRIGHT etiketleri uydu görüntüsünden çıkarıldı.
9. **Lisans:** Model ve işaretler ticari amaçla kullanılamaz (Maxar CC BY-NC, xBD CC BY-NC-SA).

## Nasıl çalıştırılır

```bash
LC_ALL=C python -m scripts.model_isaret maras          # Kahramanmaraş dosyası (model gerekmez, son ölçüm kaydı gerekir)
LC_ALL=C python -m scripts.model_isaret goruntu --image <metre birimli.tif> --harita <ms.geojson> --saha <ad>   # yeni görüntü
LC_ALL=C python -m scripts.model_rota_etkisi           # yukarıdaki tablo
```
