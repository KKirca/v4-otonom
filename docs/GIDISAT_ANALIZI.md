# Gidişat analizi (2026-12-24)

> **Bu belge 24 Aralık sabahının durumunu anlatır.** "Kalan işler" listesindeki 1–7 o günden sonra yapıldı (K-17, K-18, K-19; `duzeltme-adim78` birleştirildi; sayfa internetsiz çalışıyor). Tek PR artık `iyilestirme-analiz` → `v4` (`docs/PR_ADIM6.md`). Güncel durum `DURUM.md`'de.

## En verimli yolda mıyız?

**Bugünden sonra evet; bugüne kadar hayır.** En çok kazandıran iki şey yeni eğitim değil, ölçümdü: yanlış alarmların nerede olduğunu bulmak ve veri sızıntısını yakalamak. İlk iki eğitim turu (yaklaşık 8 saat GPU) kullanılmayan modeller üretti.

| Deneme | Eğitim süresi | Ne kazandırdı? |
|---|---|---|
| EBD + zor negatif, 3 tohum | 3 sa 22 dk | Hiç. Modeller Maxar'da kör (K-9). Seçimin kayba göre yapılmaması gerektiği öğrenildi. |
| BRIGHT, post_best'ten devam (denemeler dahil) | 4 sa 53 dk | İslahiye Dice 0,068 → 0,111, ama sızıntı yüzünden geçersiz. |
| Teşhis | yok | Yanlış alarmların %94–98'i bina dışında. **Yönü bu belirledi.** |
| Microsoft bina süzgeci | yok | post_best sahne dışı Dice 0,118 → **0,334**. |
| Sızıntı kontrolü | yok | 135 Kahramanmaraş ve 162 İslahiye karosu bulundu. |
| Temiz eğitim, 3 tohum | 1 sa 1 dk | 0,334 → **0,408**, sızıntısız. |

## Seçenekler

| Seçenek | Fayda | Süre | Risk | Dayanak |
|---|---|---|---|---|
| **1. Şimdiki yol:** temiz model + Microsoft süzgeci, sırada tek seferlik son ölçüm | Asıl soruyu cevaplar: enkazsız görüntüde az tespit var mı? | Eğitim gerekmez | Kontrolü geçemeyebilir | Ölçüt geçti: 0,408 |
| 2. Daha çok veri (HOTOSM Nurdağı) | Belirsiz | Yaklaşık 1 sa eğitim | Tek şehir, bulutlu, gürültülü etiket; İslahiye ile aynı çekim; kısayol öğrenme | 437 bina hazır |
| 3. Önce+sonra modeli eğitmek | Bina dışı yanlış alarmı süzgeçsiz de azaltır | En uzunu: yeni kod, hizalama, eğitim | Her yerde deprem öncesi görüntü ister; Nurdağı ve Türkoğlu'nda açık katalogda yok | d1 süzgeçsiz 0,382 |
| 4. Hazır d1 modeli | Eğitimsiz; sahne dışı 0,429 | Kısa | Önce görüntüsü ister; bina recall 0,14; dış projenin raporunda yanlış alarm %37,7'ye çıkıyor; lisans aynı lisansla paylaşım istiyor; bizim katkımız azalır | `logs/temiz_rapor.md`, dış proje README |
| 5. Yalnız EMSR | Rota bölümü zaten çalışıyor, en güvenlisi | Sıfır | Hasar modeli tezde olumsuz sonuç olarak kalır; uzman haritası saatler, günler sonra gelir | AOI17: 4270 / 4522 m |

## Öneri

**Seçenek 1.** Yeni eğitim yapmadan son ölçüme geçin. Seçenek 5 yedek olarak zaten hazır: rota EMSR ile çalışıyor.

d1'in sahne dışı Dice'ı biraz yüksek (0,429), ama fark 80 binayla ayırt edilemez. d1 süzgeçle 80 enkaz binasından 11'ini, temiz model 31–34'ünü buluyor; kapalı yol bulmak için recall önemli.

**Bu öneriyi ne değiştirir?**
- Üç tohumdan biri bile enkazsız görüntüde enkazlıdakinden açıkça az tespit vermezse HEDEFLER.md ölçütü tutmaz. O zaman seçenek 5'e geçin ve modeli olumsuz sonuç olarak yazın.
- Sorun yalnız sağlam binalardaki yanlış alarmsa ve zaman varsa seçenek 3 denenir.

## Kalan işler (sırayla)

1. **Son ölçümün kuralını yazmak** (ölçümden önce, KARARLAR.md): eşik, pay, "açıkça az"ın sayısal tanımı ve bakış açısı farkının nasıl ele alınacağı. Yusuf ve Kuzey onaylar.
2. Kahramanmaraş ve Adıyaman'ın Microsoft haritasını indirmek.
3. Son ölçüm, bir kez: enkazsız Kahramanmaraş 2022-07-26, Adıyaman 2023-01-18 ve KATE mozaiği; enkazlı karşılıkları; Kahramanmaraş BRIGHT Dice, P, R.
4. Varsayılan modele karar vermek. Yeni modelin mimarisi farklı; `dr/infer.load_model` ve süzgeç rota programına bağlanmalı.
5. `duzeltme-adim78` dalını gözden geçirip birleştirmek; sonra `adim6-bright`.
6. Adım 7: modelin düşük olasılıklarını "belirsiz" yola bağlamak (bugün yalnız EMSR bağlı).
7. Sunum: harita altlığı ve Leaflet internetsiz çalışmıyor; yedek plan hazırlamak.
8. Tez düzeltmeleri (aşağıda).

## Tezde düzeltilecek sayılar

| Dosya | Sayı | Düzeltme |
|---|---|---|
| `tez_metni.md` 4.3 | Kahramanmaraş 84 / 69 / 181 tespit, 17 / 11 / 102 güçlü ve bunlara bağlı kenar, segment sayıları | Sayılar kalır; "bağımsız test değil, model bu sahadan karo gördü" eklenir (K-13). 6 kanallı model de KATE-CD ile eğitildi. |
| `tez_metni.md` 4.1, satır 15 (T6) | Dice 0,4897 / 0,4523; 0,5129 / 0,5098 | "Eğitim ve testte aynı şehirler var" notu. Test bölümünün 14 karosu Kahramanmaraş. |
| `konusma_notlari.md` | 0,49 / 0,45; 84, 69 | Aynı notlar. |
| `docs/ACIKLAMA_ADIM_6.md`, `RAPOR_OTONOM.md` | 0,4898; 84 (17), 69 (11) | Aynı notlar (K-13). |
| `docs/ACIKLAMA_ADIM_2.md`, `docs/ACIKLAMA_ADIM_5.md` | 200,06 / 122,63 / 77,42 km; 61,8 / 45,5 / 20,2 km | **Düzeltildi:** 105,57 / 66,44 / 39,14 km; 33,5 / 25,3 / 12,2 km. |
| `RAPOR_OTONOM.md` | 200,06 / 122,63 km | Sayı duruyor, sona not eklendi; tezde yeni değer kullanılmalı. |
| `docs/ACIKLAMA_ADIM_4.md`, `RAPOR_OTONOM.md` | "48 kenar"; 1276 → 3840 m | 48 yönlü kenar, 23 yol. Yalnız bugünkü haritada; 2023 haritasında rota değişmiyor (1420 m). |
| `docs/ACIKLAMA_ADIM_6C.md` | İslahiye 0,157 / 0,057 / 0,119 / 0,136 | **Not eklendi:** bağımsız ölçüm değil. |

`tez_metni.md` ve `konusma_notlari.md` depoda değil, `~/İndirilenler` içinde; değiştirilmedi.
