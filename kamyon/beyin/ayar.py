"""Ikinci turda eklenen ozelliklerin anahtarlari. Hepsi kapaliyken (TUR1) beyin ilk turdaki gibi davranir.

Senaryo uretimi her zaman TUR1 ile yapilir: yeni ozellik, hangi sorunun soruldugunu degistiremez.
"""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Ayar:
    direksiyon_hizi: bool = False     # Asama 10: donuse girerken direksiyonun yetisecegi hizda git; dururken once direksiyonu cevir
    ek_onar: bool = False             # Asama 10: gecis yolu ana yola eklenince ek yerini de denetle ve onar
    kose_incelt: bool = False         # Asama 10: ana yolda govdenin 10 cm'den cok tastigi koseleri kisa pencerede yeniden eniyile
    siki_takip: bool = False          # Asama 10: yavasken daha yakina bakan yol takibi
    engel_kaydir: bool = False        # Asama 9/10: konum duzeltmesi degisince gorulmus engeller de birlikte kayar
    gecis_histerezis: bool = False    # Asama 9/10: gecis basladiktan sonra bosluk 15 cm az olculurse vazgecme
    son_guvenlik: bool = False        # Asama 10: 1 sn sonra govde engele degecekse komut ne olursa olsun fren; engel dibinde geri giderken cok yavas
    yedek_baslangic: bool = False     # Asama 9/10: bulundugu pozdan yol cikmazsa birkac cm yandan baslayan yolu dene
    dongu_kir: bool = False           # Asama 10: engelin dibindeyken geri cikmak uzaklastiriyorsa serbest; ayni yerde 3 kez takilirsa yolu kapali say
    hareketli: bool = False           # Asama 16: insan ve hareketli araci enkazdan ayir, onlarinda dur, 'yol kapali' deme
    alcak: bool = False               # Asama 17: yoldaki 10-30 cm'lik enkazi da engel say
    kose_pay: float = 0.0             # Asama 19, tur 1: konum belirsizken koseleri planda bu kadar (m) daha icerden gec
    kose_yeniden: bool = False        # Asama 19, tur 2: donuste plandan 12 cm'den cok ayrildiysa onundeki 24 m'yi bulundugu pozdan yeniden planla
    kose_ogren: bool = False          # Asama 19, tur 3: kavsak kosesinin yuvarlakligini da kestir (arada kalan noktayi yok sayma)
    manevra: bool = False             # Tur 3 C1: tek hamlede gecilemeyen yerde ileri-geri manevra (beyin/manevra.py; kaynak: Kuzey)
    uzamsal: bool = False             # Tur 3 C2: Kuzey'in yola gore sonen izleme kurali (gecikme ongorulu)
    dar_kavsak: bool = False          # Tur 3 C6 (ek): baska yol kalmadiysa tek hamlede donulemeyen kavsaktan ileri-geri manevrayla don
    kapali_bekle: float = 0.0         # Tur 3 C5 (ek): "yol kapali" demeden once en az bu kadar sn bekle (gecici engel cekilebilir; Kuzey 14 sn bekler)
    zemin_isin: bool = False          # Tur 3 C3: yokusta zemini isin boyunca yuruyerek ayir (3 boyutlu lidar on islemesi; kaynak: Kuzey)
    don_hesap: bool = False           # Tur 3 C4: kapali yoldan geri geri cikmak mi, kavsakta manevrayla donmek mi: ucuz olani sec
    hareketsiz: float = 0.0           # Tur 4 d: bu kadar sn kipirdamayan kamyon durur ve "ilerleyemiyor" diye bildirir (Kuzey: 90)
    alcak_hafif: bool = False         # Tur 5, 1: hafif baglanti (ortak/bizim.py) alcak noktalari da versin; CARLA baglantisi zaten veriyordu
    say8: bool = False                # Tur 5, 2: engel = son 8 taramanin 5'inde gorulen (eskiden art arda 5; tek kacirma sifirliyordu). Dogrulanmamis nokta yoldaysa onceden yavasla
    yatan: bool = False               # Tur 5, 3: insan boyunda alcak cisim "yatan insan olabilir": gercekte en az 0,8 m aralikla ve en cok 1,5 m/s ile gec, sigmazsa bildir
    guvenli_yaya: bool = False        # Tur 5, 4: son guvenlik izlenen yaya ve araclari da gorur; kosan erken taninir
    kapali_gorus: bool = False        # Tur 5, 5: gorusu kapatan yuksek enkazin yanindan yavas gec
    gecikme_tek: bool = False         # Tur 5, 6: virajda 0,2 sn gecikme bir kez sayilir
    acil_fren: bool = False           # Tur 4: insan ya da hareketli arac icin durulurken tam fren (eskiden 2 m/s2 ile sinirliydi; son sinavda E60016 carpmasi)
    iz_duzelt: bool = False           # Tur 4 b: geri giderken gecilen SON iz noktasi da silinir; yoksa yeniden planlanan geri yolu once ileri gider
    gecit: float = 0.0                # Tur 4 e: manevrada bundan (m) dar gecide girilmez (Kuzey: 3,1); tek hamlede 3,3 m zaten istenir
    lidar_kesik: bool = False         # Asama 10: tarama gelmezse yavasla, dur; gelince surdur


TUR1 = Ayar()
TUR2 = Ayar(direksiyon_hizi=True, ek_onar=True, kose_incelt=True, siki_takip=True, engel_kaydir=True, gecis_histerezis=True, son_guvenlik=True, yedek_baslangic=True, dongu_kir=True, lidar_kesik=True)


TUR3 = replace(TUR2, hareketli=True)          # Asama 16 ve sonrasi
TUR4 = replace(TUR3, alcak=True)              # Asama 17
C1 = replace(TUR4, manevra=True)              # Tur 3 denemeleri: her biri tek parca
C2 = replace(TUR4, uzamsal=True)
C3 = replace(TUR4, zemin_isin=True)
C4 = replace(TUR4, don_hesap=True)
C5 = replace(TUR4, kapali_bekle=14.0)
C6 = replace(TUR4, dar_kavsak=True)
BIRLESIK = replace(TUR4, manevra=True, zemin_isin=True, don_hesap=True, kapali_bekle=14.0, dar_kavsak=True)      # Tur 3: gelistirmede kazandiran parcalar (BIRLESIM.md)
SAKIN = replace(BIRLESIK, don_hesap=False)    # birlesik, ama manevra YALNIZ geri cikilamayinca: govde kaldirima daha az sarkar (RAPOR3.md, 4)
T4 = replace(SAKIN, hareketsiz=90.0, gecit=3.1, iz_duzelt=True, acil_fren=True)      # Tur 4: Kuzey'in duzeltmeleri (OLCUTLER4.md, 2)
T5 = replace(T4, alcak_hafif=True, say8=True, yatan=True, guvenli_yaya=True, kapali_gorus=True, gecikme_tek=True)      # Tur 5: yaya guvenligi (OLCUTLER5.md)
VARSAYILAN = T5                               # tur 5: yaya guvenligi kabulu tuttu (OLCUTLER5.md, RAPOR5.md)
D1 = replace(TUR2, kose_pay=0.15)             # Asama 19 denemeleri
D2 = replace(TUR2, kose_yeniden=True)
D3 = replace(TUR2, kose_yeniden=True, kose_ogren=True)


def ayarla(a=TUR2, **k):
    return replace(a, **k)
