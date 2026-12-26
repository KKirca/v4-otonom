# Fikir laboratuvarı

Puanlar 1–5: afette işe yarar mı (Y), ölçülebilir mi (Ö), 20 dakikada denenir mi (D). Denenmeden önce puanlandı.

| No | Fikir | Y | Ö | D | Toplam | Durum |
|---|---|---|---|---|---|---|
| 1 | **Yan sokağı görmek:** kavşaktan geçerken lidarın gördüğü yan sokaktaki enkaz da bildirilsin; o sokağa hiç girmeden "kapalı" ya da "açık" öğrenilsin | 5 | 5 | 4 | 14 | DENENDİ |
| 2 | **Varış saatini aralıkla söylemek:** "4–7 dakikada varırım" desin; aralık olasılıklardan benzetimle çıksın | 5 | 5 | 5 | 15 | DENENDİ |
| 3 | **Ekip için sıralama:** "hangi yolu önce açarsanız en çok yolculuk kurtulur?" | 5 | 5 | 5 | 15 | DENENDİ |
| 4 | Dar geçişte kaç cm boşlukla geçeceğini önceden söylesin | 3 | 5 | 4 | 12 | sırada |
| 5 | Hasta için hızlı / yük için güvenli iki sürüş kipi (ortalama yerine en kötü %10'u küçült) | 4 | 5 | 3 | 12 | |
| 6 | Geri çıkmak yerine en yakın geniş yerde dönmek | 4 | 4 | 1 | 9 | büyük iş |
| 7 | Yol kenarında yıkık bina görünce o binanın yıkık olma olasılığını artırmak (yalnız kapanan yoldan değil) | 4 | 4 | 3 | 11 | |
| 8 | Bilgi toplayan rota: ilk sefer biraz uzun ama sonraki seferlere yol açan yolu seçsin | 3 | 5 | 4 | 12 | |
| 9 | Kaldırımı görerek yol genişliğini ölçüp haritaya yazmak | 3 | 4 | 3 | 10 | |
| 10 | Uydu görüntüsü eskidikçe işarete güveni azaltmak (yollar temizlenir, artçı olur) | 4 | 2 | 4 | 10 | gerçek veri yok |
| 11 | Yakıt hesabı: rotayı litreyle de karşılaştırmak | 2 | 4 | 5 | 11 | |
| 12 | Kamyon kararının nedenini tek cümleyle söylesin | 4 | 2 | 5 | 11 | YAPILDI (panel, `beyin/anlat.py`) |
| 13 | Artçı sonrası "bu yolu yeniden kontrol et" listesi: açık bilinen yolların güveni zamanla düşsün | 4 | 2 | 4 | 10 | |
| 14 | Kamyonun sığmadığı sokaklar için "küçük araçla aktarma noktası" önerisi | 5 | 3 | 3 | 11 | dar sokak haritası temel olur |
| 15 | Drone'un önden bakması | 5 | 4 | 1 | 10 | K-2 kararıyla kapsam dışı |

## Denenen üç fikrin sonucu (sınav tohumları 29000+; `sonuclar/fikir_*.csv`)

| Fikir | Hipotez | Ölçüt | Sonuç | Karar |
|---|---|---|---|---|
| 1 Yan sokağı görmek | Yan sokaktaki enkazı önceden görmek yolculuğu kısaltır | süre farkının %95 aralığı 0'ın altında | **GEÇMEDİ (2 sınav).** 1. sınav: +0,2 sn (−4,3…+6,9); benzetimimde bir adım eksikti, bağımsız denetim buldu. Düzeltilip yeni tohumlarla 2. sınav: −2,0 sn (−5,7…+2,0). Çıkmaz 0,73 → 0,62 (−0,10; −0,16…−0,06), 200/200 vardı | Kapalı kalır. Çıkmazı azaltması gerçek, ama kazandırdığı süre 2 sn civarı. Neden: yolculuk başına yalnız 0,10 kez rota değiştirdi |
| 2 Varış saatini aralıkla söylemek | %10–%90 aralığı gerçek sürenin %80'ini içerir | kapsama %73–87 | **GEÇMEDİ.** %90,5 (%85,6–93,8); aralık ortanca 207 sn genişlikte | Kapalı kalır. Fazla temkinli: geniş aralık söylüyor. Yanlış söyleme oranı düşük olduğu için "en geç şu saatte" demek için kullanılabilir, ama ölçütü tutmadı |
| 3 Hangi yolu önce açalım? | Benzetimle seçilen 3 yer rastgele 3 yerden çok kazandırır | rastgeleye göre aralık 0'ın üstünde | **GEÇTİ:** 20 yolculukta +95 sn (+33…+176). Ama **basit kural daha iyi:** "en işlek yol üstündeki 3 şüpheli yer" +242 sn (+131…+387) | Ekip önerisi olarak basit kural kullanılır. Karmaşık yöntem beş örnek dünyayla karar verdiği için gürültülü |

**Ders:** Üç fikirden ikisi ölçütü geçmedi, üçüncüsünü de basit bir kural geçti. Bunları denemeden "akla yatkın" diye eklemek hata olurdu. İkinci ders: olumsuz sonuca da şüpheyle bakmak gerek; fikir 1'in ilk sonucunu bizim hatamız bozmuştu.
