"""Surucu: algila, planla, sur, takilirsan manevra ara, gecilemiyorsa yolu kapali bildir, geri cik ve yeni rota al.

Girdi: uydu konumu, teker hizi, donme hizi, lidar noktalari, yol haritasi (graf + yol alani). Engeller hakkinda baska bilgi almaz.
Cikti: ivme ve direksiyon komutu, `bildirimler`. Simulator bilmez; basit ortam ve CARLA ayni sinifi kullanir."""
import numpy as np

from sim import kontrol, planla, rota
from sim.algi import EngelHaritasi
from sim.arac import KAMYON, aci
from sim.konum import KonumSuzgeci
from sim.planla import YolParcasi
from sim.referans import yumusat

HIZ = 30 / 3.6                # m/s, afet bolgesinde sokak hizi
YANAL_IVME = 1.4
DUR_PAY = 4.0                 # engelin onunde manevra icin birakilan yer
BEKLE_MANEVRA, BEKLE_KAPALI = 4.0, 14.0   # s; gecici engel (insan, arac) bu surede cekilebilir
GERI_PAY = 13.0               # yeni yola donebilmek icin kavsagin bu kadar gerisine cikilir
GERI_HIZ, MANEVRA_HIZ = 2.0, 1.2
BEKLE_EN_COK = 90.0           # s; bu kadar kipirdamadan kalan kamyon pes eder ve bildirir
YAN_UZAKLIK = 2.0             # m; yoldaki engele bundan yakinken yavas_hiz gecerli


class Surucu:
    def __init__(self, G, bas, hedef, alan, poz, olcu=KAMYON, yol=None, izleyici=kontrol.uzamsal, hiz=HIZ, lidar_ileri=4.4, lidar_yukseklik=3.0,
                 gnss=0.3, yavas_hiz=None, son_care=False, yeni_rota=True, bildir=None):
        """G: surucunun kendi yol agi kopyasi. poz: (x, y, yon) baslangic. yol: hazir kavsak listesi (yoksa kamyon_rotasi).
        yavas_hiz: yoldaki engelin yanindan gecerken hiz siniri (m/s). son_care: hic yol kalmayinca MODELIN kapattigi yollari dene (varsayilan KAPALI).
        yeni_rota=False: kapali yolu bildirir ve durur (karsilastirma kosusu). bildir: her kapali yol bildiriminde cagrilan islev (sim/bildirim.py)."""
        self.yavas_hiz, self.son_care, self.yeni_rota_al, self.bildir = yavas_hiz, son_care, yeni_rota, bildir
        self.komutlar, self.durgun = [], 0.0
        self.G, self.hedef, self.alan, self.o, self.izleyici, self.hiz = G, hedef, alan, olcu, izleyici, hiz
        self.konum = KonumSuzgeci(*poz, gnss=gnss)
        self.harita = EngelHaritasi(lidar_ileri=lidar_ileri, lidar_yukseklik=lidar_yukseklik, olcu=olcu)
        self.harita.alan = alan
        self.v = self.direksiyon = 0.0
        self.teker = 0.0                         # on tekerin kestirilen gercek acisi (komut gecikmeli uygulanir)
        self.t = 0.0
        self.iz = [(*poz, 1)]                    # gidilen konumlar: geri cikis bunun uzerinden yapilir
        self.isaretler = [(bas, None, 0)]        # gecilen kavsaklar: (kavsak, nereden gelindi, iz sirasi)
        self.bildirimler, self.olaylar, self.rotalar = [], [], []
        self.parcalar, self.sonra = [], None
        self.takildi = None                      # takilma ani
        self.manevra_denendi = 0
        self.donus = None                        # suren yerinde donus: (kavsak, sonraki yol)
        self.plan, self.sinir = None, None
        self.durum = "SUR"
        yol = yol or rota.kamyon_rotasi(G, bas, hedef, gelen_yon=poz[2])[0] or rota.kamyon_rotasi(G, bas, hedef)[0]
        if yol is None and self._isaretleri_yok_say():
            yol = rota.kamyon_rotasi(G, bas, hedef, gelen_yon=poz[2])[0]
        if yol is None:
            self._caresiz("açık yol yok")
        else:
            self._rota_kur(yol, None, poz)

    # --- rota -------------------------------------------------------------------------------------------------------
    def _olay(self, ad, **b):
        self.olaylar.append({"t": round(self.t, 2), "olay": ad, "x": round(float(self.konum.z[0]), 2), "y": round(float(self.konum.z[1]), 2), **b})

    def _cizgi(self, yol, on_ek, poz):
        xy, kenar = rota.rota_cizgisi(self.G, yol)
        if on_ek is not None and len(on_ek) > 1:
            xy = np.vstack([on_ek, xy[1:]])
        else:
            i = int(np.argmin(np.hypot(*(xy - poz[:2]).T)))   # baslangic ilk kenarin biraz ilerisindeyse
            from shapely.geometry import LineString, Point
            c = LineString(xy); s = c.project(Point(poz[:2]))
            if s > 0.5:
                from shapely.ops import substring
                xy = np.asarray(substring(c, s, c.length).coords)
        return xy, kenar

    def _rota_kur(self, yol, on_ek, poz, hazir=None):
        ref, bilgi = hazir or yumusat(self._cizgi(yol, on_ek, poz)[0], self.alan, bas=poz, olcu=self.o)
        ref.kenar = bilgi["kenar_dizi"]
        self.ref, self.yol, self.s = ref, list(yol), 0.0
        self.kavsak_s, s0 = [0.0], 0.0            # her kavsagin referans uzerindeki yeri
        for n in yol[1:]:                        # ilk kavsak her zaman baslangicta ya da arkadadir: yeri 0 (aranirsa rotanin ileride yakinindan gecen yeri bulunabilir)
            p = self.G.nodes[n]
            u = np.hypot(ref.x - p["x"], ref.y - p["y"]) + np.where(ref.s < s0 - 1e-9, 1e6, 0) + 0.02 * np.maximum(ref.s - s0, 0)
            s0 = float(ref.s[int(np.argmin(u))]); self.kavsak_s.append(s0)
        self.kavsak_s[-1] = ref.boy
        self.gecilen = 0
        self.plan, self.sinir, self.takildi, self.manevra_denendi = None, None, None, 0
        self.durum = "SUR"
        self.rotalar.append({"t": self.t, "yol": list(yol), "ref": np.column_stack([ref.x, ref.y])})
        self._olay("rota", kavsak=len(yol), boy=round(ref.boy, 1), egrilik=round(bilgi["egrilik"], 3), kenar=round(bilgi["kenar"], 2))

    def _caresiz(self, neden):
        self.durum = "CARESIZ"
        self._olay("caresiz", neden=neden)

    # --- dongu ------------------------------------------------------------------------------------------------------
    def adim(self, dt, v, donme, gnss=None, noktalar=None):
        """Bir denetim adimi. noktalar: yeni lidar taramasi varsa (N, 3), arac ekseninde. -> (ivme, direksiyon)"""
        self.dt = dt
        a, d = self._adim(dt, v, donme, gnss, noktalar)
        if self.o.gecikme:
            self.komutlar = (self.komutlar + [d])[-int(round(self.o.gecikme / dt)) - 1:]
        self.durgun = 0.0 if abs(v) > 0.05 or self.durum in ("VARDI", "CARESIZ") else self.durgun + dt
        if self.durgun > BEKLE_EN_COK:            # hicbir durumda sonsuza kadar beklenmez
            self._caresiz("ilerleyemiyor")
        return a, d

    def _etkin_komut(self):
        """Bu adimda araca ulasmis olan direksiyon komutu."""
        n = int(round(self.o.gecikme / self.dt))
        return self.direksiyon if not n else self.komutlar[0] if len(self.komutlar) > n else 0.0

    def _izle(self, p, ps, isaret):
        """Izleyiciyi cagirir. Saf gecikme varsa: yoldaki komutlar islendikten sonraki konum ve teker acisiyla."""
        o = self.o
        if not o.gecikme:
            return self.izleyici((*self.konum.z, self.v), p, ps, self.teker, isaret, o)
        x, y, yon = self.konum.z
        t = self.teker
        for d in self.komutlar[-int(round(o.gecikme / self.dt)):]:
            t += np.clip((d - t) * (1 - np.exp(-self.dt / o.tau_direksiyon)), -o.direksiyon_hizi * self.dt, o.direksiyon_hizi * self.dt)
            w = self.v * np.tan(t) / (o.dingil + o.egim_kayma * self.v ** 2) * self.dt
            x, y, yon = x + self.v * self.dt * np.cos(yon + w / 2), y + self.v * self.dt * np.sin(yon + w / 2), yon + w
        d, _ = self.izleyici((x, y, yon, self.v), p, ps, t, isaret, o, gecikme=min(o.tau_direksiyon, 0.25))
        return d, p.izdusum(*self.konum.z[:2], ps)[0]

    def _adim(self, dt, v, donme, gnss, noktalar):
        self.t += dt
        self.v = v
        o = self.o
        self.teker += np.clip((self._etkin_komut() - self.teker) * (1 - np.exp(-dt / o.tau_direksiyon)), -o.direksiyon_hizi * dt, o.direksiyon_hizi * dt)
        self.konum.ilerle(dt, v, donme)
        if gnss is not None:
            self.konum.duzelt(*gnss)
        x, y, yon = self.konum.z
        if noktalar is not None:
            self.harita.guncelle(noktalar, x, y, yon)
            self.tarama = getattr(self, "tarama", 0) + 1
            if self.durum == "SUR" and (self.tarama % 2 or self._plan_bozuldu()):
                self._planla()
            elif self.durum == "PARCA":
                self._parca_denetle()
        if self.durum == "SUR":
            self._iz_yaz(1)
            return self._sur()
        if self.durum == "PARCA":
            return self._parca_sur()
        return -np.sign(v) * 2.5 if abs(v) > 0.02 else 0.0, self.direksiyon

    def _plan_bozuldu(self):
        """Ara taramada yalniz eldeki plan denetlenir; engel girdiyse hemen yeniden planlanir."""
        p = self.plan
        return p is None or bool((planla.uygunluk(p.x, p.y, p.yon, self.harita, self.alan, self.o)[0] < min(self.o.pay, float(p.bosluk.min())) - 0.05).any())

    def _iz_yaz(self, isaret):
        x, y, yon = self.konum.z
        a = self.iz[-1]
        if np.hypot(x - a[0], y - a[1]) > 0.4:
            self.iz.append((x, y, yon, isaret))
        if self.durum == "SUR":
            while self.gecilen + 1 < len(self.yol) and self.s >= self.kavsak_s[self.gecilen + 1]:
                self.gecilen += 1
                self.isaretler.append((self.yol[self.gecilen], self.yol[self.gecilen - 1], len(self.iz) - 1))

    def _planla(self):
        x, y, yon = self.konum.z
        s, d = self.ref.izdusum(x, y, self.s)
        self.s = s
        if s >= self.ref.boy - 5.0:
            if abs(self.v) < 0.1:
                self.durum = "VARDI"; self._olay("vardi")
            self.sinir = (np.array([max(self.ref.boy - 5.0 - s, 0.0)]), np.array([0.0]))
            if self.plan is not None:
                return
        ryon, k = self.ref.oku(s)[2:]
        th, k0 = float(aci(yon - ryon)), np.tan(self.teker) / self.o.dingil
        onceki = getattr(self.plan, "sd", None)
        if self.plan is not None:                # izleme hatasi kucukse plan, onceki planin uzerinden surdurulur (titremez)
            ps, pe = self.plan.izdusum(x, y)
            px, py, pyon, pk = self.plan.oku(ps)
            if abs(pe) < 0.35 and abs(aci(yon - pyon)) < 0.2 and ps < self.plan.boy - 1:
                s, d = self.ref.izdusum(px, py, s)
                ryon = self.ref.oku(s)[2]
                th, k0 = float(aci(pyon - ryon)), float(pk)
        self.plan, serbest, tam = planla.kafes(self.ref, s, d, th, k0, self.harita, self.alan, onceki, self.o)
        p = self.plan
        ks = np.abs(p.k)
        v = np.minimum(self.hiz, np.sqrt(YANAL_IVME / np.maximum(ks, 1e-3)))
        v = np.minimum(v, 0.8 * self.o.direksiyon_hizi / np.maximum(np.abs(np.gradient(np.arctan(p.k * self.o.dingil), p.s)) if len(ks) > 2 else 1e-3, 1e-3))
        v = np.minimum(v, 1.2 + 4.0 * np.maximum(p.bosluk - self.o.pay, 0))
        if self.yavas_hiz:
            L, r = self.o.daireler()
            yan = self.harita.yoldaki_engel(p.x[:, None] + np.cos(p.yon)[:, None] * L, p.y[:, None] + np.sin(p.yon)[:, None] * L).min(1) - r
            v = np.where(yan < YAN_UZAKLIK, np.minimum(v, 0.94 * self.yavas_hiz), v)
        # Durulacak yerden otesi onemsiz: hedefte yolun sonundaki bina "engel" sayilmaz.
        engelli = serbest < min(tam - 0.5 * planla.ADIM, self.ref.boy - 5.0 - s)
        son = serbest - DUR_PAY if engelli else np.inf
        son = min(son, self.ref.boy - 5.0 - s)
        us = np.append(p.s, max(son, 0.0))
        self.sinir = (us, np.append(np.maximum(np.where(p.s <= max(son, 0), v, 0.0), 0.0), 0.0 if np.isfinite(son) else v[-1]))
        self.kapanma_s = s + serbest + self.o.on
        self._takilma(engelli and son < 0.8, s, serbest)

    def _sur(self):
        if self.v < -0.02:                       # geri kayarken once dur (ters yonde "fren" hizlandirir)
            return 2.0, self.direksiyon
        if self.plan is None or self.sinir is None:
            return (-2.0 if self.v > 0.05 else 0.0), self.direksiyon
        p = self.plan
        ps, _ = p.izdusum(*self.konum.z[:2])
        d, _ = self._izle(p, ps, 1)
        self.direksiyon = float(np.clip(d, -self.o.maks_direksiyon, self.o.maks_direksiyon))
        us, v = self.sinir
        i = us >= ps - 0.3
        if not i.any():
            return -2.0, self.direksiyon
        a = kontrol.hiz_komutu(self.v, np.maximum(us[i] - ps, 0), v[i], tepki=0.25 + self.o.gecikme)
        return a if self.v > 0.02 or a > 0 else 0.0, self.direksiyon

    def _takilma(self, engelli, s, serbest):
        if not engelli:
            self.takildi = None
            return
        if abs(self.v) > 0.15:
            return
        if self.takildi is None:
            self.takildi = self.t
            self.manevra_denendi = 0
            self._olay("takildi", serbest=round(serbest, 1))
        gecen = self.t - self.takildi
        if gecen > BEKLE_MANEVRA + 3.0 * self.manevra_denendi and self.manevra_denendi < 2:
            self.manevra_denendi += 1
            p = self._manevra(s, serbest)
            if p:
                self._olay("manevra", parca=len(p), boy=round(sum(q.boy for q in p), 1))
                self.manevra_sayisi = getattr(self, "manevra_sayisi", 0) + 1
                self._parca_baslat(p, MANEVRA_HIZ, None)
        elif gecen > BEKLE_KAPALI:
            self._kapali(s)

    def _manevra(self, s, serbest):
        q = np.arange(s + max(serbest + 2.0, 7.0), min(s + serbest + 24.0, self.ref.boy), 1.0)
        if not len(q):
            return None
        x, y, yon, _ = self.ref.oku(q)
        H = [(a - np.sin(c) * d, b + np.cos(c) * d, c) for a, b, c in zip(x, y, yon) for d in (0.0, -1.0, 1.0, -1.8, 1.8, -3.0, 3.0, -4.5, 4.5, -6.0, 6.0)]
        H = np.array(H)
        e, k = planla.uygunluk(H[:, 0], H[:, 1], H[:, 2], self.harita, self.alan, self.o)
        H = H[(e > self.o.pay) & (k > 0)]
        return planla.manevra(tuple(self.konum.z), H, self.harita, self.alan, self.o, sinir=15000) if len(H) else None

    # --- parca parca surus: manevra ve geri cikis -------------------------------------------------------------------
    def _parca_baslat(self, parcalar, hiz, sonra):
        self.parcalar, self.parca_hiz, self.sonra, self.durum = list(parcalar), hiz, sonra, "PARCA"
        self.ps, self.parca_engel, self.parca_serbest = 0.0, None, np.inf

    def _parca_denetle(self):
        p = self.parcalar[0]
        i = np.nonzero((p.s >= self.ps - 0.1) & (p.s <= self.ps + 9.0))[0]
        e, _ = planla.uygunluk(p.x[i], p.y[i], p.yon[i], self.harita, self.alan, self.o)
        kotu = e < min(0.02, float(e[0]) - 0.03)
        # Izleme hatasi: parca, kamyonun simdiki yanal kaymasi kadar oteye alinip bir daha denetlenir (planin degil gidisin denetimi).
        x, y, yon = self.konum.z
        kay = float(p.izdusum(x, y, self.ps)[1]) * np.exp(-np.maximum(p.s[i] - self.ps, 0) / 4.0)
        ek, kk = planla.uygunluk(p.x[i] - np.sin(p.yon[i]) * kay, p.y[i] + np.cos(p.yon[i]) * kay, p.yon[i], self.harita, self.alan, self.o)
        simdi, simdi_k = (float(q[0]) for q in planla.uygunluk(np.array([x]), np.array([y]), np.array([yon]), self.harita, self.alan, self.o))
        kotu |= kk < min(-planla.TASMA - 0.05, simdi_k - 0.01)                             # teker yol kenarini daha cok asmaz
        kotu |= ek < (min(-0.02, max(simdi - 0.02, -0.10)) if simdi > -0.10 else simdi)    # mutlak sinir: adim adim yaklasma olmaz
        self.parca_serbest = float(p.s[i[int(kotu.argmax())]] - self.ps) if kotu.any() else np.inf
        self.parca_bosluk = float(e.min())
        # Direksiyon simdiki acisinda kalirsa onumuzdeki 1,8 m: cizgi temiz olsa da kamyon oraya donemiyorsa durulur.
        w = np.arange(0.3, 1.81, 0.3)
        kv = np.tan(self.teker) / self.o.dingil
        ya = yon + p.isaret * w * kv
        yo = yon + p.isaret * w * kv / 2
        ea, ka = planla.uygunluk(x + p.isaret * w * np.cos(yo), y + p.isaret * w * np.sin(yo), ya, self.harita, self.alan, self.o)
        ark = (ea < min(0.0, simdi - 0.05)) | (ka < min(-planla.TASMA - 0.05, simdi_k - 0.05))
        if ark.any():
            self.parca_serbest = min(self.parca_serbest, float(w[int(ark.argmax())]))
        kaydi = abs(float(p.izdusum(x, y, self.ps)[1])) > 0.5     # cizgi kacti: surdurmek yerine yeniden planlanir
        if kaydi:
            self.parca_serbest = 0.0
        if (kotu.any() or ark.any() or kaydi) and abs(self.v) < 0.1 and self.parca_serbest < 1.5:
            self.parca_engel = self.parca_engel or self.t
            if self.t - self.parca_engel > 8.0:                   # yol artik acik degil: bastan planla
                if self.sonra and self._parca_onar():
                    return
                self._olay("parca_birakildi")
                self.durum, self.takildi, self.plan = "SUR", None, None
                if self.sonra:
                    self._yeniden_cik()
        else:
            self.parca_engel = None

    def _yeniden_cik(self):
        """Geri cikis yarida kaldi: iz simdiki yere kadar kirpilir, buradan yeni cikis secilir (kapanma basina en cok 2 kez)."""
        self.yeniden = getattr(self, "yeniden", 0) + 1
        self.sonra, self.onarim = None, 0
        if self.yeniden > 2:
            return self._caresiz("geri çıkış yolu kapandı")
        x, y, yon = self.konum.z
        if self.donus:                           # yerinde donus yarida kaldi: ayni donus, simdiki yerden yeniden planlanir
            (n, yol), self.donus = self.donus, None
            if self._cikis_dene(n, None, 0.0, ("arka", 0), yol, np.array([[x, y, yon]]), np.zeros(1)):
                return
        a = np.array([p[:3] for p in self.iz])
        q = int(np.argmin(np.hypot(a[:, 0] - x, a[:, 1] - y) + 3.0 * np.abs(aci(a[:, 2] - yon))))
        self.iz = self.iz[: q + 1]
        self.isaretler = [m for m in self.isaretler if m[2] <= q] or [self.isaretler[0]]
        self.gecilen = len(self.yol) - 1         # onde kalan kavsak secenegi yok
        self._yeni_rota(self.gecilen - 1)

    def _parca_onar(self):
        """Geri cikista tikaninca: izin 2-24 m ilerisindeki bir noktaya ara manevra planlar, oradan ize devam eder. En cok 3 kez."""
        self.onarim = getattr(self, "onarim", 0) + 1
        if self.onarim > 3:
            return False
        aday, once = [], -self.ps
        for m, p in enumerate(self.parcalar):
            aday += [(p.x[i], p.y[i], p.yon[i], m, i) for i in range(0, len(p.s), max(1, int(1.0 / max(p.s[1] - p.s[0], 0.05)))) if 2.0 < once + p.s[i] < 24.0]
            once += p.boy
        if not aday:
            return False
        A = np.array(aday)
        e, k = planla.uygunluk(A[:, 0], A[:, 1], A[:, 2], self.harita, self.alan, self.o)
        A = A[(e > self.o.pay) & (k > -0.1)]
        yeni = planla.manevra(tuple(self.konum.z), A[:, :3], self.harita, self.alan, self.o, sinir=15000, ileri_bitir=False, yanal_tol=0.25, yon_tol=np.radians(6)) if len(A) else None
        if not yeni:
            return False
        u = yeni[-1]
        m, i = A[int(np.argmin((A[:, 0] - u.x[-1]) ** 2 + (A[:, 1] - u.y[-1]) ** 2 + 4 * aci(A[:, 2] - u.yon[-1]) ** 2)), 3:].astype(int)
        p = self.parcalar[m]
        kalan = [YolParcasi(p.x[i:], p.y[i:], p.yon[i:], p.k[i:], p.isaret)] if len(p.x) - i >= 4 else []
        self._olay("parca_onarildi", parca=len(yeni))
        self._parca_baslat(yeni + kalan + self.parcalar[m + 1:], self.parca_hiz, self.sonra)
        return True

    def _parca_sur(self):
        p = self.parcalar[0]
        d, self.ps = self._izle(p, self.ps, p.isaret)
        kalan = p.boy - p.izdusum(*self.konum.z[:2], self.ps)[0]
        son = min(kalan, self.parca_serbest - 0.8)
        if self.v * p.isaret < -0.02:
            return p.isaret * 2.0, self.direksiyon
        if kalan < 0.25 and abs(self.v) < 0.05:
            self.parcalar.pop(0); self.ps = 0.0
            if not self.parcalar:
                self.durum, self.plan, self.takildi = "SUR", None, None
                if self.sonra:
                    f, self.sonra = self.sonra, None
                    f()
                else:
                    self.s, _ = self.ref.izdusum(*self.konum.z[:2], self.s + 8, 25)
            return 0.0, self.direksiyon
        if self.sonra is None:
            self._iz_yaz(p.isaret)
        self.direksiyon = float(np.clip(d, -self.o.maks_direksiyon, self.o.maks_direksiyon))
        hedef_k = abs(np.arctan(p.oku(self.ps)[3] * self.o.dingil) - self.teker)
        us = np.array([0.0, max(son - 0.05, 0.0)])
        a = kontrol.hiz_komutu(abs(self.v), us, np.array([(GERI_HIZ if self.yavas_hiz and p.boy > 15 else self.parca_hiz) if hedef_k < 0.12 else 0.5 if hedef_k < 0.3 else 0.12, 0.0]), rahat=0.6, tepki=0.25 + self.o.gecikme)
        if kalan > 0.25 and abs(self.v) < 0.05 and son > 0.3 and hedef_k < 0.3:
            a = max(a, 0.3)
        return p.isaret * a, self.direksiyon

    # --- kapali yol -------------------------------------------------------------------------------------------------
    def _kapali(self, s):
        i = int(np.searchsorted(self.kavsak_s, self.kapanma_s, side="right")) - 1
        i = int(np.clip(i, self.gecilen, len(self.yol) - 2))
        u, v = self.yol[i], self.yol[i + 1]
        k, _ = rota.secilen(self.G, u, v)
        x, y, *_ = self.ref.oku(self.kapanma_s)
        self.onarim = self.yeniden = 0
        b = planla.en_genis_bosluk(self.ref, self.kapanma_s, self.harita, self.alan)
        if b >= self.o.gereken and self._geri_al():
            return                               # yer var, kamyon kotu durumda: yol kapali sayilmaz, once geri cekilip yeniden denenir
        rota.yolu_kapat(self.G, u, v, k)
        self.bildirimler.append({"t": round(self.t, 1), "u": u, "v": v, "k": k, "x": round(float(x), 2), "y": round(float(y), 2), "en_genis_bosluk_m": round(b, 1),
                                 "gereken_m": round(self.o.gereken, 2), "metin": "Yol kapalı: kamyon sığmıyor"})
        if self.bildir:
            r = np.hypot(*(np.stack(np.nonzero(self.harita.dolu)) * self.harita.h + 0.5 * self.harita.h + np.array([[self.harita.i0], [self.harita.j0]]) * self.harita.h - [[x], [y]]))
            self.bildir({**self.bildirimler[-1], "bekleme_s": round(self.t - (self.takildi if self.takildi is not None else self.t), 1), "manevra_denemesi": self.manevra_denendi, "engel_hucresi_8m": int((r < 8).sum())})
        self._olay("kapali", u=u, v=v, bosluk=round(b, 1))
        if not self.yeni_rota_al:
            return self._caresiz("yeni rota istenmedi (karşılaştırma koşusu)")
        self._yeni_rota(i)

    def _geri_al(self, m=8.0):
        """Ayni yerde bir kez: gelinen izden `m` metre geri. Yapilamazsa False."""
        x, y = self.konum.z[:2]
        self.geri_alinan = getattr(self, "geri_alinan", [])
        iz = np.array([p[:2] for p in self.iz])
        boy = np.r_[0, np.cumsum(np.hypot(*np.diff(iz, axis=0).T))]
        if boy[-1] < 3.0 or any(np.hypot(x - a, y - b) < 8.0 for a, b in self.geri_alinan):
            return False
        self.geri_alinan.append((float(x), float(y)))
        q = int(np.searchsorted(boy, max(boy[-1] - m, 0.0)))

        def sonra():
            self.iz = self.iz[: q + 1]
            self.s, _ = self.ref.izdusum(*self.konum.z[:2], max(self.s - m, 0.0), 25)
        self._olay("geri_al", m=round(float(boy[-1] - boy[q]), 1))
        self._parca_baslat(self._geri_parcalar(q), GERI_HIZ, sonra)
        return True

    def _yeni_rota(self, i):
        """Gecilen (ve onde kalan, kapali yoldan onceki) kavsaklardan en ucuz yeni rotayi secer; gerekiyorsa once geri cikar."""
        iz = np.array([p[:3] for p in self.iz])
        boy = np.r_[0, np.cumsum(np.hypot(*np.diff(iz[:, :2], axis=0).T))]
        aday = []
        for j in range(self.gecilen + 1, i + 1):                  # henuz varilmamis kavsak: gerekirse biraz geri
            kalan = self.kavsak_s[j] - self.s
            aday.append((self.yol[j], self.yol[j - 1], max(0.0, GERI_PAY - kalan), kalan, ("on", j)))
        for m in range(len(self.isaretler) - 1, -1, -1):
            n, gelen, q = self.isaretler[m]
            q = min(q, len(iz) - 1)
            aday.append((n, gelen, boy[-1] - boy[q] + GERI_PAY, 0.0, ("arka", m)))
        # Secenekler: (a) geri cikip donus (sigmazsa 6 ve 12 m daha geriden), (b) kavsakta ileri-geri manevrayla donus; (b) geldigi yola da donebilir.
        secenek = []

        def ekle(geri, ek_maliyet, n, gelen, tur, yol, kavsakta):
            secenek.append((2.5 * min(geri, boy[-1]) + ek_maliyet, len(secenek), n, gelen, geri, tur, yol, kavsakta))
        for n, gelen, geri, ileri, tur in aday:
            yol, m = rota.kamyon_rotasi(self.G, n, self.hedef, gelen)
            if yol is not None and len(yol) > 1:
                ekle(geri, ileri + m + (60 if gelen is None else 0), n, gelen, tur, yol, None)
                for ek in ((6.0, 12.0) if gelen is not None else ()):
                    if geri + ek <= boy[-1]:
                        ekle(geri + ek, ileri + m + 20, n, gelen, tur, yol, None)
            if gelen is not None and tur[0] == "arka":
                yol, m = rota.kamyon_rotasi(self.G, n, self.hedef)
                if yol is not None and len(yol) > 1:
                    ekle(geri, m + 150, n, None, tur, yol, gelen)
        for _, _, n, gelen, geri, tur, yol, kavsakta in sorted(secenek, key=lambda q: q[:2])[:24]:
            if self._cikis_dene(n, gelen, geri, tur, yol, iz, boy, kavsakta):
                return
        if self._isaretleri_yok_say():
            return self._yeni_rota(i)
        self._caresiz("açık yol yok")

    def _isaretleri_yok_say(self):
        """Ayar `son_care` acikken son care: hic yol kalmadiysa yalniz MODELIN kapattigi (kimsenin gormedigi) yollar pahali ama denenebilir olur. Kamyonun gordugu kapali yollar acilmaz."""
        if not self.son_care:
            return False
        n = rota.isaretleri_ac(self.G)
        if n:
            self._olay("isaret_yok_sayildi", kenar=n)
        return n > 0

    def _cikis_dene(self, n, gelen, geri, tur, yol, iz, boy, kavsakta=None):
        geri = min(geri, boy[-1])
        q = int(np.searchsorted(boy, boy[-1] - geri))
        poz = tuple(iz[q]) if geri > 0.3 else tuple(self.konum.z)
        parca = self._geri_parcalar(q) if geri > 0.3 else []
        if gelen is None:                        # baslangic kavsagi: geride yol yok, yerinde donulmeli
            hazir = yumusat(rota.rota_cizgisi(self.G, yol)[0], self.alan, olcu=self.o)
            r = hazir[0]
            w = np.arange(4.0, min(24.0, r.boy), 1.0)
            x, y, yon, _ = r.oku(w)
            H = np.column_stack([x, y, yon])
            e, k = planla.uygunluk(*H.T, self.harita, self.alan, self.o)
            H = H[(e > self.o.pay) & (k > 0)]
            p = planla.manevra(poz, H, self.harita, self.alan, self.o, sinir=25000, bolge=34.0) if len(H) else None
            if not p:
                return False
            son = (p[-1].x[-1], p[-1].y[-1], p[-1].yon[-1])
            parca = parca + p

            def sonra():
                self.iz, self.isaretler = [(*self.konum.z, 1)], [(n, None, 0)]
                self._rota_kur(yol, None, tuple(self.konum.z))
            self.donus = (n, yol)
            self._olay("yerinde_don", n=n, parca=len(p), geri=round(float(boy[-1] - boy[q]), 1))
            self._parca_baslat(parca, MANEVRA_HIZ, sonra)
            return True
        if tur[0] == "on":
            c = np.column_stack([self.ref.x, self.ref.y])[(self.ref.s > self.s) & (self.ref.s < self.kavsak_s[tur[1]])]
            on_ek = np.vstack([iz[q:, :2], c]) if len(c) else iz[q:, :2]
        else:
            on_ek = iz[q: self.isaretler[tur[1]][2] + 1, :2]
        p0 = self.G.nodes[n]
        on_ek = np.vstack([on_ek[:-3] if len(on_ek) > 6 else on_ek[:1], [p0["x"], p0["y"]]])
        hazir = yumusat(self._cizgi(yol, on_ek, poz)[0], self.alan, bas=poz, olcu=self.o)
        ilk = hazir[0].s < 40
        if np.abs(hazir[0].k[ilk]).max() > 0.98 * self.o.maks_egrilik or hazir[1]["kenar_dizi"][ilk[: len(hazir[1]["kenar_dizi"])]].min() < -planla.TASMA:
            self._olay("cikis_uygun_degil", n=n, k=round(float(np.abs(hazir[0].k[ilk]).max()), 3))
            return False
        tut = [m for m in self.isaretler if m[2] < q] or [(gelen, None, 0)]

        def sonra():
            self.iz, self.isaretler = self.iz[: q + 1], tut
            self._rota_kur([gelen] + yol, None, tuple(self.konum.z), hazir if not parca else yumusat(self._cizgi(yol, on_ek, tuple(self.konum.z))[0], self.alan, bas=tuple(self.konum.z), olcu=self.o))
        self.donus = None
        if parca:
            self._olay("geri_cik", n=n, metre=round(geri, 1))
            self._parca_baslat(parca, GERI_HIZ, sonra)
        else:
            sonra()
        return True

    def _geri_parcalar(self, q):
        """iz[q:] ters yonde: ileri gidilen yer geri, geri gidilen yer ileri gidilir."""
        a = self.iz[q:] + [(*self.konum.z, self.iz[-1][3])]
        a = a[::-1]
        out, i = [], 0
        while i < len(a) - 1:
            j, isr = i + 1, a[i][3]
            while j < len(a) - 1 and a[j][3] == isr:
                j += 1
            b = np.array([p[:3] for p in a[i:j + 1]])
            i = j
            if len(b) < 3:
                continue
            yon = np.unwrap(b[:, 2])
            w = np.hypot(*np.diff(b[:, :2], axis=0).T)
            s = np.r_[0, np.cumsum(w)]
            from scipy.ndimage import gaussian_filter1d
            t = np.arange(0, s[-1] + 0.25, 0.5)
            x, y, yy = (gaussian_filter1d(np.interp(t, s, c), 1.5, mode="nearest") for c in (b[:, 0], b[:, 1], yon))
            k = -isr * np.gradient(yy, 0.5)      # iz ters okunuyor
            out.append(YolParcasi(x, y, yy, k, -isr))
        return out
