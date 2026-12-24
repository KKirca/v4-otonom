# Adım 6: Hasar modeli yeniden eğitildi, sınandı ve rotaya bağlandı (K-10 – K-18)

PR: `adim6-bright` → `v4` · https://github.com/Meyusun/disaster-routing/compare/v4...adim6-bright

## Özet

- Hasar modeli yeni veriyle (xBD + BRIGHT) baştan eğitildi. Önceden yazılan son ölçüm kuralını (K-17) 3 tohum da geçti; **Adım 6 bitti**.
- Model, Microsoft bina haritası süzgeciyle rota programına ve web'e bağlandı (K-18). Program modelin yazdığı dosyayı okur, PyTorch gerekmez.
- Web sayfası internetsiz çalışıyor ve çift tıkla açılabiliyor.
- **Bilinmesi gereken:** Model çok yol kapatıyor. Kahramanmaraş merkezinde rastgele çiftlerin yalnız %31,1'inde açık rota kalıyor. Model işareti kesin bilgi değildir; sayfada bu uyarı hep durur.

## Neler değişti

- **Model (K-12):** `dr/temiz_model.py`, `scripts/train_temiz.py`. Kahramanmaraş eğitimin dışında tutuldu; KATE-CD ve EBD, sızıntı bulunduğu için kullanılmadı.
- **Varsayılan (K-18):** `temiz_seed1` + Microsoft (3 m pay). `run_pipeline` bunu kullanır; eski model yalnız `--model eski` ile çalışır.
- **İki seviye (K-18):** olasılık ≥ 0,60 ise 25 m içindeki yol kapanır; 0,50–0,60 ise yol belirsiz olur ve +50 m gecikme alır. 0,60 yalnız İslahiye'de, önceden yazılan kuralla seçildi.
- **Rota ve web:** `dr/model_isaret.py`, `dr/senaryo.py`, "Kahramanmaraş (model)" bölgesi.
- **İnternetsiz sayfa:** Leaflet 1.9.4 depoda (`web/static/leaflet`, BSD-2 lisansıyla); internet yoksa yol ağı çizilir. `web/deprem-rota.desktop` ve README'de kurulum satırı.
- **Adım 7–8 düzeltmeleri:** `duzeltme-adim78` dalı birleştirildi.
- **Yol uzunluğu (K-15):** toplamlar çift yönlü yolu bir kez sayar.
- `dr/routing.py` (`edge_cost`, A*, sezgisel) değişmedi. AOI17: 4270 m / R=25 4522 m, aynı.

## Sonuçlar

**Son ölçüm (K-17), bir kez yapıldı:**

| Model | Kahramanmaraş işaretli bina: enkazsız 2022 / enkazlı 2023 | Adıyaman, depremden önce yanlış işaretlenen | Karar |
|---|---|---|---|
| temiz_seed1 | 8 / 85 | 1 / 1160 | geçti |
| temiz_seed2 | 11 / 122 | 1 / 1160 | geçti |
| temiz_seed3 | 29 / 118 | 3 / 1160 | geçti |

**Modelin rotaya etkisi** (Kahramanmaraş 1 km², 2023-02-05 haritası, 1000 çift; uzunluklar üç durumda da açık rotası olan 311 çiftte):

| Durum | Açık rota | Ort. uzunluk | Yıkık binaya 25 m'den yakın yol, ort. |
|---|---|---|---|
| Modelsiz en kısa | %100,0 | 552 m | 75,5 m |
| Modelli en kısa | %31,1 | 633 m | 43,6 m |
| Modelli en güvenli | %31,1 | 646 m | 36,4 m |

Modelin kapattığı 143 yolun 121'inin (%84,6) 25 m yakınında gerçekten yıkık bina var; bütün yollarda bu oran %36,0.

## Sınırlar

- Yakınında yıkık bina olması, yolun kapalı olduğu anlamına gelmez; yol kapanmasını gösteren veri yok.
- Yıkık binaların bir kısmı kaçıyor: yakınında yıkık bina olan 188 yolun 67'si açık kaldı.
- 0,60 eşiği sınırda seçildi (32 / 40, tam %80).
- Karenin dışındaki yollar grafta yok; açık rota oranı gerçekte daha yüksek olabilir.
- Model ve işaretler ticari kullanılamaz (Maxar ve xBD lisansları).

## Nasıl denenir

```bash
env -u PYTHONPATH LC_ALL=C python -m pytest -q tests
bash web/baslat.sh     # bölge: "Kahramanmaraş (model)", harita: 5 Şubat 2023, "Örnek A–B"
```

`data/model_isaret/maras.geojson` git'te yok; ekip içinde paylaşılmalı. Dosya yoksa sayfa eksik katman uyarısı gösterir.

## İnceleyen için

- Kararlar: `KARARLAR.md` K-10 – K-18.
- Açıklamalar: `docs/ACIKLAMA_ADIM_6D.md` (eğitim), `docs/ACIKLAMA_ADIM_6E.md` (son ölçüm), `docs/ACIKLAMA_ADIM_7_MODEL.md` (rotaya etkisi).
- K-17 kuralı (`81c824d`), K-18 kuralı (`53c9e59`) ve rota ölçümünün yöntemi (`130331e`) ölçümlerden önce gönderildi.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
