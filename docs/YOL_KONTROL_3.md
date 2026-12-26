# Yol kontrolü 3: iki kişilik kör kontrol

**Bu yöntem cevaplardan önce yazıldı (2026-12-26). Cevaplar geldikten sonra değişmez.**

## Soru
S7 kuralı İslahiye'deki 181 taze yol parçasından 81'ini kapattı. Bunların kaçı fotoğrafta gerçekten kapalı?
Kuzey 24 Aralık'ta bu 81 yolun 25'ine bakmıştı. Kalan 56'sına bu kez Kuzey ve Yusuf ayrı ayrı bakar.

## Sayfa
- `outputs/yol_kontrol/yol_kontrol_3.html` (git dışı): 70 resim, karışık sırada. 56 yol + S7'nin kapatmadığı ve Kuzey'in bakmadığı yollardan sabit tohumla seçilen 14 kontrol yolu.
- Sayfada ve kaynağında yol numarası, eski etiket, S7'nin kararı ve hangisinin kontrol yolu olduğu yoktur.
- Tanım ve dört cevap (açık, kısmen, kapalı, görünmüyor) `scripts/yol_taze.py`'deki `TANIM` ile aynıdır.
- Bakmadan önce betiği ve `logs/yol_taze*` dosyalarını açmayın. İki kişi bitirene kadar cevapları birbirine söylemeyin.
- Dosyalar: `yol_kontrol_3_kuzey.csv`, `yol_kontrol_3_yusuf.csv`.

## Hesap
1. **Oran, S7'nin kapattığı 81 yoldan hesaplanır:** 56 yeni yol + Kuzey'in önceden baktığı 25 yol. 25 yolun cevabı yalnız Kuzey'den vardır; Yusuf'un oranında da o cevaplar kullanılır ve bu tabloda yazılır. 56 yeni yolun sayıları ayrıca verilir.
2. **Kontrol yolları orana girmez.** Dört cevabın sayısı ayrı tabloda yazılır.
3. **Üç oran**, her biri %95 Wilson aralığıyla:

| Oran | Pay | Payda |
|---|---|---|
| Kısmen hariç | kapalı | kapalı + açık |
| Kısmen açık sayılınca | kapalı | kapalı + kısmen + açık |
| Kısmen kapalı sayılınca | kapalı + kısmen | kapalı + kısmen + açık |

4. **"Görünmüyor"** hiçbir orana girmez, sayısı yazılır.
5. **İki kişinin sonucu ayrı hesaplanır.** Ortalama alınmaz, ortak karara zorlanmaz; farklı cevaplar listelenir.
6. **Uyum:** aynı cevap yüzdesi ve Cohen kappa, dört cevapla. 70 resmin hepsi, 56 yeni yol ve ikisinin de "görünmüyor" demediği yollar için ayrı ayrı. Herkes hep aynı cevabı verdiyse kappa "hesaplanamaz" yazılır.
7. **İki kişi de 70 resmi bitirmeden oran hesaplanmaz.** Komut iki dosyayı birlikte ister; eksik, geçersiz ya da başkasının adıyla doldurulmuş dosyada hiçbir sonuç yazmadan durur.

```bash
LC_ALL=C python -m scripts.yol_kontrol_3 cevap yol_kontrol_3_kuzey.csv yol_kontrol_3_yusuf.csv   # -> logs/yol_kontrol_3.md
```

## Sınırlar
- Tek ilçe, tek görüntü; aralıklar yalnız örnek sayısının belirsizliğini gösterir, başka şehre genelleme değildir.
- Uydu fotoğrafında ince moloz görünmeyebilir. İnsan cevabı da kesin gerçek değildir; bu yüzden uyum da yazılır.
- Bu kontrol S7 kuralını değiştirmez.
