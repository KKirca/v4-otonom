# İyileştirme önerileri (2026-12-24)

**Yapıldı:** 1, 2 ve 4. öneri (K-19, Kahramanmaraş ölçümü, numaralı engeller; `docs/YOL_KAPATMA.md`, Bölüm 12).

## En çok 5 öneri

| # | Öneri | Fayda | Süre | Risk | Kanıt |
|---|---|---|---|---|---|
| 1 | ~~K-19'a karar verin~~ (yapıldı, kural S7) | Yol kapatma kuralı insan kontrolüne dayanır; jüri sorusunun cevabı olur | Kuzey: 1 karar | S7 kapalı 20 yolun 2'sine yalnız "belirsiz" dedi | `docs/YOL_KAPATMA.md` |
| 2 | ~~Onaydan sonra yeni kuralı Kahramanmaraş'ta bir kez ölçün~~ (yapıldı), yol ağını 1 km geniş alın, dışarıyı "bilinmiyor" gösterin | Açık rotasız çiftlerin yaklaşık yarısı saha sınırından geliyor | Ölçüm 1 dakikadan az, sayfada gösterim ayrı iş | Dışarıdaki hasar bilinmiyor, "açık" sanılabilir | S0 %31,1 → S0+S6 %63,8 |
| 3 | **Görüntüyü 8 yönde çevirip ortalayın** (eğitim yok) | İslahiye'de yanlış "kapat" 8 → 3, doğru 32 → 31 | Kod hazır, tahmin 8 kat uzun | Tek ilçede ölçüldü; T yeniden seçilmeli, yeni sahada doğrulanmalı | AP 0,570 → 0,617, fark aralığı 0,004 … 0,088 (`logs/islahiye_hata.md`) |
| 4 | ~~Açık rota yoksa engelleri numaralı gösterin~~ (yapıldı) | Kullanıcı kaç engel, nerede ve neden olduğunu görür | Küçük sayfa değişikliği | "Geçilebilir" sanılabilir | İslahiye'de medyan 2 engel |
| 5 | **HOTOSM Nurdağı'nı yalnız "yıkıkları buluyor mu" testi yapın** | Üçüncü şehirde bağımsız sayı | Karolar hazır, kural yazılmalı | Yanlış işaret ölçülemez (aşağıda) | 59 karo, 437 yıkık bina (`docs/HOTOSM_HAZIRLIK.md`) |

## Yapmaya değmeyenler

- **Yeni eğitim.** İlk iki tur 8 saatten fazla sürdü, kullanılan model vermedi. Kalan sorun kuralda.
- **Eşiği düşürmek.** Kaçan 44 yıkığın 34'ünde olasılık 0,2'nin altında.
- **Üç tohumu ortalamak.** Kazanç gürültüden ayırt edilemiyor (AP farkı −0,016 … 0,049), süre 3 kat.
- **Yalnız açık rota oranı için kural seçmek.** S2 %98,9 açık rota veriyor ama kapalı bir yolu ve kısmen kapalı 4 yolun hepsini kaçırıyor.
- **Arka sıra binaları ayrıca ayıklamak.** Payı %1–3.

## HOTOSM Nurdağı bağımsız test olabilir mi?

**Kısmen.** Şehir eğitimde yok (eğitim: Antakya, Osmaniye, Gaziantep ve xBD) ve model orada çalıştırılmadı. Ama:
- Yalnız yıkık binalar işaretli, işaretsizler "bilinmiyor". Bu yüzden **duyarlılık ölçülür, yanlış işaret oranı ve Dice ölçülemez**.
- İki 7 Şubat çekimi İslahiye'dekiyle aynı. Model ve T İslahiye'ye bakılarak seçildi, sonuç biraz iyimser olabilir.
- Bulut ve gölge var, etiketler gürültülü.

Kural önceden yazılıp bir kez ölçülürse değerlidir. HOTOSM ile eğitim yapılırsa test hakkı kaybolur; öneri: eğitimde kullanmayın.

## Modelin zayıf yanı (İslahiye)

- Küçük binalar: 250 m² altındaki 44 yıkığın 14'ü (%32), üstündeki 37'nin 23'ü (%62) bulundu.
- Sahneye bağlı: 23° eğik 7 Şubat sahnesinde 23 yıkığın 6'sı, 6° sahnede 39'un 22'si bulundu.
- Çizilen 6 "yanlış işaretin" 4'ünde fotoğrafta enkaz görünüyor (`outputs/islahiye_hatalar.png`, yapay zekâ baktı). Bir kısmı etiket ya da harita hatası olabilir. %80'lik kapatma isabeti bu yüzden olduğundan düşük çıkmış olabilir; kanıtlanmadı.

## Projenin bitmesi için kesin gerekenler

1. ~~K-19 kararı~~: kabul edildi ve uygulandı.
2. Tek PR: `iyilestirme-analiz` → `v4` (`docs/PR_ADIM6.md`). İnceleme ve birleştirme Yusuf ve Kuzey'de. Birleştirme provası 2026-12-25'te çakışmasız geçti.
3. İkinci bilgisayarda README ile kurulum denemesi (`DURUM.md`, Adım 1'de açık kalan madde).
4. Tez taslağındaki "KAYNAK YOK" notlarının kapatılması, köşeli parantezlerin silinmesi.
5. Gösterim bilgisayarında internetsiz bir prova (`docs/DEMO_AKISI.md`).

## Jürinin en zor 10 sorusu

1. **Rotanız gerçekten açık mı?** Bilmiyoruz. Gerçek yol kapanma verisi yok, yalnız 241 yol parçasını fotoğraftan etiketledik.
2. **%69'da rota yoksa sistem ne işe yarar?** Çoğu kuraldan: İslahiye'de gerçek yıkıklarla bile %92 kapalı. Kahramanmaraş'ta kapanmaların yaklaşık yarısı saha sınırından. Kural S7 olunca, geniş yol ağında rotasız çift %36'dan %10'a indi; ama rotaların çoğu belirsiz ya da saha dışı yoldan geçiyor, işaretlere göre açık olan yalnız %21. Rota yoksa sistem en az engelli geçişi gösteriyor.
3. **Yol kapatma kuralını nereden buldunuz?** Elbistan enkaz ölçümünden (9,4 m) ve önceden yazılmış seçim kuralından. 181 yeni yolda kapalı 20 yolun 18'ini kapattı, 2'sine yalnız "belirsiz" dedi. K-19 ile varsayılan oldu.
4. **Etiketleri kim verdi?** Yapay zekâ; 241 yolun 63'ünü Kuzey kontrol etti. İkinci turda uyum 28 / 35. Kontrol, eski 15 m önerisinin tek yanlış etikete dayandığını gösterdi.
5. **Model test şehrini gördü mü?** Eski model gördü (135 KATE-CD karosu Kahramanmaraş'ta). Yeni modelin eğitiminde KATE-CD ve EBD yok; Kahramanmaraş dışarıda.
6. **Model ne kadar doğru?** Kahramanmaraş'ta yıkıkların %65'ini buldu; 0,5 eşiğinde işaretlerin yaklaşık yarısı doğru (`docs/ACIKLAMA_ADIM_6E.md`).
7. **Bir yıkığı kaçırırsanız?** Araç kapalı yola gidebilir. Bu yüzden sayfada "kesin değildir" uyarısı var ve EMSR gibi uzman verisi önce gelir.
8. **Neden hazır model kullanmadınız?** Dış model (0,429) deprem öncesi görüntü de istiyor ve 80 yıkığın 11'ini buldu; bizimki 31–34'ünü (`logs/temiz_rapor.md`).
9. **Sonuca bakıp kural seçtiniz mi?** Hayır. Son ölçümün (K-17) ve yol kapatmanın kuralı ölçümden önce commit edildi (`81c824d`, `a94ad02`).
10. **Başka depremde çalışır mı?** Denenmedi. Microsoft bina haritası ve benzer çözünürlükte uydu görüntüsü gerekir; iki şehirde birer 1 km'lik sahada ölçüldü.
