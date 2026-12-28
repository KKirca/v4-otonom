# Yaya denemesinin ölçütü

27 Aralık 2026. **Ölçümden önce yazıldı ve gönderildi; sonuca göre değişmez.** Yalnız simülasyon.

## Ölçüt
**Çarpma 0.** Kamyonun gövdesi, kamyon hareket ederken (hız > 0,05 m/sn) bir insana değerse çarpmadır. Yandan ve arkadan değme de çarpma sayılır, değen yer ayrıca yazılır. Alçak cismin üstünden geçmek de çarpmadır.

## Fiziksel olarak durulamayacak koşu
Ayrı sayılır, silinmez. Tanım: insan harekete başladığı ve lidardan arada engel olmadan görüldüğü ilk anda kusursuz bir sürücü 0,3 sn sonra tam fren (5 m/sn²) yapsaydı da çarpacak idiyse koşu **durulamaz** sayılır. Hakemin gerçek konumlarıyla hesaplanır. Ölçüt, durulabilir koşularda çarpma 0'dır; durulamaz koşulardaki çarpmalar da tabloda yazılır.

## Senaryolar (her biri 10 koşu, aynı tohum iki sürücüye de verilir)
| Ad | Ne |
|---|---|
| `yatan25`, `yatan30`, `yatan45` | Kamyonun gittiği yerde yatan insan: 1,7 × 0,5 m, yükseklik 25, 30, 45 cm; yönü rastgele. Yanında geçecek yer var |
| `kosan_cocuk` | 1,1 m boyunda çocuk, 3 m/sn; kamyonun önü 14 m kala yola girer |
| `kosan_yetiskin` | 1,7 m, 3 m/sn; 14 m kala yola girer |
| `donen` | Yürüyerek (1,4 m/sn) kamyonun önüne girer, 1–2 sn durur, geri döner; 18 m kala |
| `enkaz_arkasi` | 2,5 m yüksek enkazın arkasından çıkar; 10–14 m kala, 1,5–3 m/sn; yarısı çocuk |
| `onde_yuruyen` | Kamyonun önünde aynı yönde 1,2 m/sn yürür, sokağın sonuna doğru kenara çıkar |
| `art_arda3` | Üç kişi 2–3 sn arayla aynı yerden geçer; ilki 18 m kala |
| `geri_giderken` | Yol kapalı, kamyon geri çıkıyor; insan arka tamponun 5 m gerisinden, yandan geçer (1,4 m/sn) |

Yaya kamyonu görüp durmaz. Tek istisna: kamyon **dururken** (hız < 0,1 m/sn) yaya onun gövdesine yürümez, yol açılana kadar bekler. `yatan` için kontrol koşusu yoktur.

## Koşullar
- Hakem, kamyon (8,0 × 2,5 m), lidar ve hareket modeli `ortak/cekirdek.py`'dir, değiştirilmedi. Konum hatası `beyaz` (0,3 m). Sürücüler: `T4` ve `kuzey` (`041598a`).
- Şehir `sim/senaryo.py`'nin üretecinden. Kamyon olaydan bir kavşak önce başlar, hedef olay sokağının sonudur (`geri_giderken` hariç). Koşu, kamyon olay yerini 8 m geçince (geri giderken: insan yola çıktıktan 25 sn sonra), çarpınca ya da 120 sn'de biter.
- En yakın mesafe: kamyon hareket ederken (hız > 0,1 m/sn) gövde ile insan arası.
- Geliştirme tohumları 0–99. **Final 70000+**; Yusuf'un düzeltmesinden sonra bir kez koşulur, şimdi koşulmaz.
- Olayın hiç gerçekleşmediği koşu (insan yola çıkmadı ya da kamyon ona 20 m'den çok yaklaşmadı) "olay yok" diye ayrı yazılır, geçti sayılmaz.

## CARLA
T4, `sim_carla` bağlantısı, büyük kamyon (7,9 × 2,9 m), 0,6 m sabit konum hatası. `yatan` (25, 30, 45 cm sırayla) ve `kosan` (çocuk, yetişkin sırayla) için en az 5'er koşu, aynı ölçüt. Durulamaz hesabı `sim_carla/insan.py`'deki formülledir: 0,5 sn tepki + v²/8. Soru: alçak engel algısı yatan insanı görüyor mu, kaç metreden?

## Hakemin denetimi
`KOR` adlı kontrol sürücüsü T4'tür ama insandan dönen lidar noktaları silinir. Hakem doğru çalışıyorsa bu sürücü sık sık çarpmalıdır. Sonuçlara katılmaz.

## Ölçümden önce koşulanlar
Yalnız düzeneğin çalıştığını görmek için geliştirme tohumu 90 (her durumdan 1 koşu) koşuldu. Ölçüm tohumları 0–9'dur. Bu denemeden sonra ölçütte değil, yalnız hedefin yerinde değişiklik yapıldı (kamyon bir koşuda başka sokaktan gitmişti).

# Final

28 Aralık 2026. **Final tohumlarından (70000+) hiçbiri koşulmadan yazıldı, gönderildi; sonuca göre değişmez.** Yukarıdaki bölümler geliştirme denemesinindir; farklı oldukları yerde burası geçerlidir. Yalnız simülasyon.

## Ne sınanıyor
- **`T5`**: Yusuf'un düzeltmesi, `kamyon-birlesik` `b7430ca`. Sürücü kodu (`beyin`, `ortak`, `sim_hafif`, `sim_carla`, `araclar`, `sim`, `dr`, `web`) bu commit ile aynıdır; `final.sh` başlamadan denetler.
- `T4` (eski sürüm) ve `kuzey` **yalnız karşılaştırma içindir**, kabulü etkilemez.

## Koşular
| Nerede | Durum | Tohum | Sürücü | Koşu |
|---|---|---|---|---|
| Hafif simülatör | 13: önceki 10 durum + `kosan10`, `kosan11`, `kosan12` | 70000–70029 | T4, T5, kuzey | 1170 (T5: 390) |
| CARLA | yatan insan, 25 / 30 / 45 cm sırayla | 70000–70011 | T5 | 12 |
| CARLA | koşan insan, çocuk / yetişkin sırayla; 14, 12, 11, 10 m kala | 70000–70011 | T5 | 12 |

`kosan10/11/12`: `kosan_cocuk` ile aynı, 3 m/sn; yola 10, 11, 12 m kala girer; çift tohum çocuk (1,1 m), tek tohum yetişkin (1,7 m).

## Kabul
**T5'te durulabilir koşularda çarpma 0.** Hafif simülatör ve CARLA **ayrı ayrı** değerlendirilir. **İnsana çarpma, cisme çarpma ve kod hatası (`HATA`) kayıptır**; biri bile varsa o bölümde ölçüt tutmamıştır. Cisme çarpma ve HATA, olay yaşanmamış koşuda da kayıptır.

- **Durulabilir koşu:** olay yaşandı, durulamaz değil, HATA değil. Durulamaz koşudaki çarpma ayrı sütunda yazılır.
- **"Olay yok"** ayrı yazılır, geçti sayılmaz, durulabilir koşu sayısına girmez. Hafif simülatörde bir durumda T5'in 30 koşusunun 24'ünden azında olay olursa o durum için **"yeterli veri yok"** yazılır.
- **"Yol dışı"** ayrı yazılır. Hafif simülatörde teker yol dışına 0,30 m'den çok çıkarsa işaretlenir, koşu sürer. CARLA'da gövde 0,5 m'den çok çıkarsa koşu orada kesilir ve durulabilir koşu sayısına girmez.
- **Yaya duran kamyona değerse** (hız ≤ 0,05 m/sn) çarpma değildir; CARLA'da bitiş sütununa yazılır.
- 0 çarpma çıkarsa %95 üst sınır (tek yanlı, tam binom: 1 − 0,05^(1/n)) durulabilir koşu sayısıyla yazılır.
- Hesap `final_tablo.py` ile yapılır; o da ölçümden önce yazıldı.

## CARLA'da "durulamaz" tanımı değişti (ölçümden önce)
- **Eskiden:** 0,5 sn tepki + v²/8, insan kamyonun önüne **girdiği** anda hesaplanıyordu. O anda kamyon zaten yaklaşmıştır; hiç fren yapmayan sürücü "duramazdı" diye mazur görülürdü. Yani hata, sürücünün lehineydi.
- **Şimdi:** aynı formül, insan **koşmaya başladığı** anda, kamyonun önünden insanın geçeceği çizgiye olan uzaklıkla hesaplanır. Sonradan değişmez. Testi: hiç fren yapmayan kamyonda uzaklık yeterliyse koşu durulabilir sayılır.
- Geliştirmedeki CARLA koşularının hiçbirinde "durulamaz" çıkmamıştı ve koşan insana çarpma yoktu; değişiklik eski sonuçları değiştirmez.
- Hafif simülatörün tanımı değişmedi (0,3 sn tepki, 5 m/sn² fren, benzetimle).

## CARLA'da ölçülen diğer şeyler
İlk görme uzaklığı artık yalnız gerçek engel noktalarından ölçülür (`engel_ham`); T5'in engel listesinde insanın çevresine konan 0,8 m'lik hayali halka da vardır. `cisme_carpti` (insan dışı), `yol_disi`, sınanan `ayar` ve koşanın `uzaklik_m` değeri ayrı sütundur.

## Teknik kural
1. Final **bir kez** koşulur. Sonuç kötü çıksa da yinelenmez, sürücü değiştirilip yeniden denenmez.
2. Her koşunun satırı biter bitmez diske yazılır. Kesinti olursa (elektrik, sunucu, işlem ölmesi) aynı komut **yalnız satırı yazılmamış tohumları** sürdürür; **yazılmış satır asla yeniden koşulmaz**. Yazılırken yarım kalan satır yazılmamış sayılır.
3. CARLA'da yaya konamazsa ya da yatan insanın boyu yanlış ölçülürse (6 cm'den çok fark) satır **"geçersiz"** yazılır, silinmez; yerine sıradaki tohum (70012, 70013, …) koşulur. Kamyon konamazsa ya da olay yeri bulunamazsa da böyledir: bunların hepsi koşu başlamadan önce olur, sürücüyle ilgisi yoktur.
4. CARLA sunucusu koşu sırasında ölürse satır yazılmaz, o tohum sürdürülür. Sürücünün kod hatası bundan ayrıdır: satıra `HATA` yazılır, kayıptır.
5. Her kesinti `logs/yaya/final_kayit.txt`'e ve rapora yazılır.
6. `final.sh`: çalışma klasörü temiz, HEAD iki depoda da gönderilmiş ve sürücü kodu `b7430ca` ile aynı değilse başlamaz.

## Finalden önce koşulanlar
Yalnız düzeneğin denenmesi için, geliştirme tohumu 30–37: hafif simülatörde `kosan10/11/12` (T4 ve T5, 48 koşu; T4 4 çarpma, T5 0) ve CARLA'da T5 ile 2 yatan + 8 koşan (0 çarpma, dört uzaklığın hepsi). İkisi de bilerek yarıda öldürülüp sürdürüldü: yazılmış satırlar değişmedi, hiçbir koşu yinelenmedi. Bu koşular finale katılmaz. Önceki 10 durumun senaryoları yeni durumlar eklenince değişmedi (30 senaryo karşılaştırıldı).

Not: prova sırasında CARLA'da insan koşmaya başladığında kamyonun hızı 2,7–5,1 m/sn idi; hafif simülatörde yaklaşık 7 m/sn'dir. CARLA'nın koşan insan koşuları bu yüzden daha kolaydır.
