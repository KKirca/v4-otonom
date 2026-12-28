# Yusuf için: yaya final sınavı (28 Aralık 2026)

**Ölçüt tuttu: T5 hiç kimseye çarpmadı.** Yalnız simülasyon, bir kez koşuldu, kesinti olmadı.

| T5 | Çarpma / durulabilir koşu | %95 üst sınır |
|---|---|---|
| Hafif simülatör (13 durum, 390 koşu) | **0 / 379** | %0,8 |
| CARLA (12 yatan, 12 koşan) | **0 / 24** | %11,7 |

Karşılaştırma, hafif: T4 72 / 371, Kuzey'in sürücüsü 13 / 384. T5'te cisme çarpma, yol dışı ve kod hatası da 0.
Ölçüt commit'i `2803728` (ölçümden önce gönderildi), sınanan sürücü `b7430ca`. Ayrıntı: `kamyon/yaya_sinavi/FINAL.md`.
Bilmen iyi olur: yatan insanda 89 koşunun 15'inde kamyon geçmedi, yolu kapalı bildirdi ve süre doldu. En çok yaklaştığı yer önde yürüyen insan: 0,43 m.
**Senden gereken:** `v4`'e PR'ı birlikte açmak. Sürücüde düzeltme gerekmiyor.
