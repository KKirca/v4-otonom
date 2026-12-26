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
