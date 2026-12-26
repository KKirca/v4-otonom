# Simülasyon durumu
Başlangıç: 2026-12-26 04:28. Bitiş: 2026-12-26. Sıkıştırmadan sonra önce `sim/PLAN.md`, sonra bu dosya okunur.

| Aşama | Durum | Kanıt |
|---|---|---|
| 0 hazırlık, CARLA indirme | TAMAM | CARLA 0.9.16 `~/carla_0916`, sunucu ve istemci sürümü 0.9.16; arşiv açıldıktan sonra silindi; ortam `carla` |
| K README, tez v4 | TAMAM | dal `readme-duzeltme` (`0416233`) gönderildi; `outputs/tez/tez_metni_v4.md` (git dışı) |
| 1 basit ortam | TAMAM | `tests/test_sim.py` 22 test geçiyor |
| 2 sürüş | TAMAM | son kod 30 / 30 (`SONUCLAR.md` 6); ilk sınav 30 / 30, ikinci 30 / 30 |
| 3 enkazın yanından geçme | TAMAM | son kod 70 / 70; ilk 70 / 70, ikinci 69 / 70 |
| 4 kapalı yol, yeni rota | TAMAM | son kod 50 / 50; ilk 49 / 50, ikinci 50 / 50 |
| 5 CARLA | TAMAM | son kod 10, 10, 9 / 10 (`SONUCLAR.md` 7); video `outputs/sim/carla_*.mp4` |
| 6 Kahramanmaraş | TAMAM (ölçüldü, **eşik tutmadı**) | son kod 15 / 20, eşik 17; ilk ölçüm 11 / 20 (`SONUCLAR.md` 3 ve 5) |
| 7 bütün zincir | TAMAM | son kod 20 / 20, eşik 16; ilk ölçüm 12 / 20 kaldı; kayıt `outputs/sim/maras_2005_zincir.*` |
| 8 kontrol ve rapor | TAMAM | 299 test geçti, FAILED yok; AOI17 4270 / 4522 m; belgeler yazıldı; CARLA kapalı |

"TAMAM" iş yapıldı demektir; ölçütü geçip geçmediği yanında yazar.

## Kuzey'in bakması gerekenler
- `PLAN_KUZEY.md` bulunamadı; plan mesajdan yazıldı (`ENGELLER.md`).
- Son çare kuralı (`TASARIM.md`): hiç yol kalmayınca kamyon modelin kapattığı yolları dener. Uygun mu?
- Kahramanmaraş'ta işaretsiz kip eşiği geçmedi: beş koşuda da 1500 s süre doldu.
- `otonom-kamyon` ve `readme-duzeltme` için PR açılmadı.
- Açık hata: CARLA enkaz 3'te (geliştirme) geçilebilir yol kapalı sanıldı (`SONUCLAR.md`, son paragraf). `outputs/sim/carla_enkaz_3.mp4` bu kalan koşunun videosudur; geçen örnek `carla_kapali_1003.mp4`.
