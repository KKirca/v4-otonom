# Ölçütler (ölçümden önce yazıldı ve gönderildi; sonuca göre değişmez)

Tarih: 2026-12-26. Sınav komutu: `LC_ALL=C python -m sim.sinav --sinav` (bir kez). Geliştirme tohumları 0–999, **sınav tohumları 1000 ve üstü**; sınav tohumları bu dosya gönderilene kadar hiç çalıştırılmadı.

## Sabitler
- Kamyon 8,0 × 2,5 m, dingil arası 4,5 m, en çok 40° direksiyon. Hız sınırı 30 km/sa. Uydu konumu gürültüsü 0,3 m (σ), lidar menzil gürültüsü 2 cm, %3 kayıp nokta.
- Her senaryo ayrı, rastgele bir şehirdir: 4 × 4 bozuk ızgara, yol genişliği 6,4–7,5 m, yol kenarında binalar, yaklaşık 400–470 m rota.

## Senaryolar
| Aile | Aşama | Sayı (tohum) | İçerik |
|---|---|---|---|
| surus | 2 | 30 (1000–1029) | Engelsiz şehir sürüşü |
| enkaz | 3 | 70 (1000–1069), 7 türden 10'ar | tek: bir yandan enkaz, karşıda 3,5–4,5 m boşluk; cift: 18–26 m arayla karşılıklı iki enkaz; kose: köşeden 17–22 m sonra; park: yol boyu park etmiş araçlar; cok: her uzun sokakta bir enkaz; insan: kamyon 16–22 m yaklaşınca yola çıkan yaya; gecici: yolu geçici kapatıp çekilen araç |
| kapali | 4 | 50 (1000–1049), 5 türden 10'ar | tek: sokak tamamen kapalı; dar: 1,2–2,6 m delik kalıyor; iki: yeni rotada ikinci kapalı sokak; ilk: ilk sokak kapalı, geride yol yok; cikmaz: hedefe hiç yol yok |

3,5 m, rota programının S7 kuralındaki geçiş ölçüsüdür (K-19).

## Bir senaryo ne zaman geçer
Hepsi birden:
1. **Çarpışma yok.** Kamyonun gerçek dış çizgisi hiçbir bina, enkaz (yüksekliği ≥ 0,2 m), araç ya da insana değmez. Yaya, duran kamyonun gövdesine yürümez, durup bekler; kamyonun yayaya çarpması her hızda çarpışmadır.
2. **Tekerler yolda.** Hiçbir teker yol alanının dışına 0,30 m'den çok çıkmaz.
3. **Yanlış bildirim yok.** Geçilebilir bir yol "kapalı" diye bildirilmez.
4. **Varış.** Kamyon hedef kavşağın 9 m yakınında durur (süre sınırı 900 s). "cikmaz" türünde varış yerine: açık yol kalmadığını söyleyip güvenle durur.
5. "kapali" ailesinde en az bir gerçek kapalı yol bildirilir.

## Aşama ne zaman geçer
| Aşama | Eşik |
|---|---|
| 2 sürüş | 30 / 30 ve bütün koşularda ortalama çizgi sapması ≤ 0,30 m |
| 3 enkaz | ≥ %95 (en az 67 / 70) |
| 4 kapalı yol | ≥ %90 (en az 45 / 50) |

Geçmezse sonuç olduğu gibi yazılır. Kod düzeltilip yeniden denenirse **yeni** tohumlar (2000 ve üstü) kullanılır ve iki sonuç da yazılır.

## Yalnız rapor (eşik yok)
- Dar geçit eğrisi: boşluk 2,7–3,6 m, her değerde 12 şehir (`python -m sim.sinav --egri`): kaçında yanından geçti, kaçında kapalı deyip başka yoldan vardı.
- Kahramanmaraş (Aşama 6) ve bütün zincir (Aşama 7) için ölçüt aşağıya, o ölçümden önce eklenir.
- CARLA (Aşama 5): aynı.
