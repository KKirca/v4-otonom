"""Tanitim videosu: ham cekimler (sim_carla/film.py) + harita + altyazi -> videolar/tanitim.mp4 (1280x720, 25 kare/sn, ses yok).

  ./py -m araclar.tanitim            ./py -m araclar.tanitim --kareler   (yalniz kontrol kareleri: logs/film/kontrol.png)
"""
import csv
import json
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance
from araclar import maras as M
from araclar.ciz import Cizer, font
from beyin.haritalar import KOK, yukle

F, FPS, EN, BOY = os.path.join(KOK, "logs", "film"), 25, 1280, 720
RENK = {"iyi": (27, 122, 61), "uyari": (168, 91, 0), "kotu": (179, 33, 29), "bilgi": (21, 101, 192)}


def sar(d, s, f, w):
    L, c = [], ""
    for k in s.split():
        if d.textlength((c + " " + k).strip(), font=f) > w:
            L.append(c)
            c = k
        else:
            c = (c + " " + k).strip()
    return L + [c]


class Film:
    def __init__(self, yol, kontrol=False):
        import imageio.v2 as imageio
        self.w = None if kontrol else imageio.get_writer(yol, fps=FPS, codec="libx264", quality=6, macro_block_size=16, pixelformat="yuv420p")
        self.n, self.K, self.okur = 0, [], {}
        self.kontrol = kontrol

    def yaz(self, im, sakla=False):
        if self.w:
            self.w.append_data(np.asarray(im.convert("RGB")))
        if sakla:
            self.K.append(im.convert("RGB").resize((426, 240)))
        self.n += 1

    def kare(self, kam, t):
        """Ham cekimin t (simulasyon sn) anindaki karesi. Sirali okuma hizli."""
        import imageio.v2 as imageio
        o = self.okur.get(kam)
        i = int(t * 20)
        if o is None or i < o[1]:
            o = self.okur[kam] = [imageio.get_reader(os.path.join(F, kam + ".mp4")), -1, None, None]
            o[3] = iter(o[0])
        while o[1] < i:
            try:
                o[2] = next(o[3])
                o[1] += 1
            except StopIteration:
                break
        return Image.fromarray(o[2])


def altyazi(im, ust, alt, renk=(29, 33, 37), etiket=None):
    d = ImageDraw.Draw(im, "RGBA")
    f1, f2 = font(30), font(23)
    L = sar(d, alt, f2, EN - 120) if alt else []
    h = 28 + 38 + 30 * len(L)
    d.rectangle((0, BOY - h, EN, BOY), fill=(12, 16, 20, 205))
    d.rectangle((0, BOY - h, 12, BOY), fill=(*renk, 255))
    d.text((40, BOY - h + 12), ust, fill="white", font=f1)
    for i, s in enumerate(L):
        d.text((40, BOY - h + 54 + 30 * i), s, fill=(226, 230, 233), font=f2)
    if etiket:
        g = d.textlength(etiket, font=font(18))
        d.rectangle((16, 16, 36 + g, 48), fill=(12, 16, 20, 190))
        d.text((26, 21), etiket, fill="white", font=font(18))
    return im


def kart(baslik, satirlar, alt=None):
    im = Image.new("RGB", (EN, BOY), (243, 241, 236))
    d = ImageDraw.Draw(im)
    d.text((60, 46), baslik, fill=(29, 33, 37), font=font(38))
    y = 126
    for s in satirlar:
        if isinstance(s, tuple):
            d.text((60, y), s[0], fill=(29, 33, 37), font=font(25))
            d.text((800, y), s[1], fill=(29, 33, 37), font=font(25))
            d.line((60, y + 42, EN - 60, y + 42), fill=(217, 213, 204))
            y += 54
        else:
            for q in sar(d, s, font(26), EN - 120):
                d.text((60, y), q, fill=(29, 33, 37), font=font(26))
                y += 38
            y += 14
    if alt:
        for i, q in enumerate(sar(d, alt, font(20), EN - 120)):
            d.text((60, BOY - 80 + 26 * i), q, fill=(95, 103, 110), font=font(20))
    return im


def uydu_karesi(genislik=1040.0):
    """Uydu fotografinin saha kismi, harita eksenine oturtulmus (EN x BOY, orta 585 m yukseklik)."""
    import rasterio
    from pyproj import Transformer
    from sim_carla.sahne import FOTO, FOTO_KAYMA
    h = yukle("maras")
    r = rasterio.open(FOTO)
    I = np.moveaxis(r.read(), 0, -1)
    tr = Transformer.from_crs(h.izdusum, 32637, always_xy=True)
    m = genislik / EN
    X, Y = np.meshgrid((np.arange(EN) - EN / 2) * m, -(np.arange(BOY) - BOY / 2) * m)
    a, b = ~r.transform * tr.transform(X + FOTO_KAYMA[0], Y + FOTO_KAYMA[1])
    P = lambda q: [((x) / m + EN / 2, BOY / 2 - (y) / m) for x, y in np.asarray(q)]
    return Image.fromarray(I[np.clip(b.astype(int), 0, I.shape[0] - 1), np.clip(a.astype(int), 0, I.shape[1] - 1)]), P


def main():
    kontrol = "--kareler" in sys.argv
    d = json.load(open(os.path.join(F, "kayit.json"), encoding="utf-8"))
    T = np.array([k[0] for k in d["kare"]])
    for k in d["kare"]:                                           # cekim sirasinda anlatim, gecis bittikten sonra da 'geciyorum' diyordu: engelden 14 m uzaktaysa duzelt
        if k[5] == "Engelin yanından geçiyorum" and min(np.hypot(*(np.mean(e, 0) - (k[1], k[2]))) for e in d["engel"][:1]) > 14 and k[0] > 20:
            k[5:8] = ["Gidiyorum", "Engeli geçtim, hedefe gidiyorum.", "iyi"]
        elif k[5] == "Engelin yanından geçiyorum" and k[0] <= 20 and np.hypot(*(np.mean(d["engel"][0], 0) - (k[1], k[2]))) > 14:
            k[5:8] = ["Engel gördüm", "Yanından geçecek yer var. Yavaşlıyorum.", "uyari"]
    olay = {}
    for t, o, *_ in d["olay"]:
        olay.setdefault(o, []).append(t)
    h = yukle("maras")
    kap, ceza, sinif, _ = M.uydu_bilgisi()
    os.makedirs(os.path.join(KOK, "videolar"), exist_ok=True)
    V = Film(os.path.join(KOK, "videolar", "tanitim.mp4"), kontrol)
    kare_atla = 40 if kontrol else 1

    def dur(im, sn, sakla=True):
        for i in range(0, int(sn * FPS), kare_atla):
            V.yaz(im, sakla and i == 0)
    foto, P = uydu_karesi()
    # 0 baslik
    im = ImageEnhance.Brightness(foto).enhance(0.38)
    q = ImageDraw.Draw(im)
    q.text((70, 250), "Deprem şehrinde otonom kamyon", fill="white", font=font(54))
    q.text((70, 330), "Uydu hasarı görür, rota çizilir, kamyon simülasyonda sürer.", fill=(226, 230, 233), font=font(28))
    q.text((70, 374), "Kahramanmaraş merkezi, 1 km. Bu bir simülasyondur; gerçek araç değildir.", fill=(226, 230, 233), font=font(24))
    dur(im, 5)
    # 1 uydu isaretleri
    B = M.binalar()
    for n in range(0, int(11 * FPS), kare_atla):
        im = foto.copy()
        q = ImageDraw.Draw(im, "RGBA")
        for p, sev, _ in B[:int(len(B) * min(1.0, n / (5 * FPS)))]:
            q.polygon(P(p.exterior.coords), fill=(214, 40, 40, 120) if sev == "kapat" else (240, 160, 20, 110), outline=(255, 255, 255, 255))
        altyazi(im, "1. Uydu fotoğrafı, 11 Şubat 2023", "Yapay zekâ modeli yıkık olabilecek %d binayı işaretledi. İşaretler kesin değildir: ölçümde yaklaşık yarısı gerçekten yıkıktı." % len(B), RENK["bilgi"], "Uydu fotoğrafı: Maxar Open Data")
        V.yaz(im, n == (int(7 * FPS) // kare_atla) * kare_atla)
    # 2 yollar ve rota
    c = Cizer(h, (0.0, 0.0), 1040.0, (EN, BOY))
    taban = Image.fromarray(c.zemin.copy())
    q = ImageDraw.Draw(taban)
    for p, sev, _ in B:
        q.polygon([tuple(z) for z in c.p(np.array(p.exterior.coords))], fill=(190, 60, 55) if sev == "kapat" else (232, 170, 70))
    for z, s in zip(h.N[~h.Nk], sinif[~h.Nk]):
        r = {"model": (200, 0, 0), "kapali": (200, 0, 0), "fay": (200, 0, 0), "belirsiz": (240, 150, 0)}.get(s)
        if r:
            x, y = c.p(z)[0]
            q.ellipse((x - 2, y - 2, x + 2, y + 2), fill=r)
    ilk = np.array(d["rota"][0])
    for n in range(0, int(9 * FPS), kare_atla):
        im = taban.copy()
        q = ImageDraw.Draw(im)
        k = int(len(ilk) * min(1.0, max(0.0, n / FPS - 2.0) / 4.0))
        if k > 1:
            q.line([tuple(z) for z in c.p(ilk[:k])], fill=(20, 110, 220), width=6)
        for ad, z in (("A", d["A"]), ("B", d["B"])):
            x, y = c.p(np.array(z[:2]))[0]
            q.ellipse((x - 15, y - 15, x + 15, y + 15), fill=(20, 110, 60) if ad == "B" else (30, 30, 30))
            q.text((x - 8, y - 14), ad, fill="white", font=font(22))
        altyazi(im, "2. Kapalı yollar çıkarılır, rota çizilir", "Kırmızı: kapalı sayılan yol. Turuncu: belirsiz. Mavi: 7,9 metrelik kamyonun dönebildiği sokaklardan geçen rota.", RENK["bilgi"])
        V.yaz(im, n == (int(7 * FPS) // kare_atla) * kare_atla)
    # 3-7 surus
    KH = 290
    mini = Cizer(h, (0.0, 0.0), 420.0, (KH, KH))

    def harita(t, i):
        z = d["kare"][i]
        m = Cizer.__new__(Cizer)
        m.__dict__.update(mini.__dict__)
        g = 420.0
        cx, cy = z[1], z[2]
        x0, y0 = c.p(np.array([cx, cy]))[0]
        o = EN / 1040.0
        r = int(g / 2 * o)
        im = Image.new("RGB", (2 * r, 2 * r), (232, 236, 228))
        im.paste(taban, (int(r - x0), int(r - y0)))
        q = ImageDraw.Draw(im)
        W = lambda A: [((x - cx) * o + r, r - (y - cy) * o) for x, y in np.asarray(A)]
        R = d["rota"][d["rota_no"][i]]
        if len(R) > 1:
            q.line(W(R), fill=(20, 110, 220), width=5)
        for e in d["engel"]:
            q.polygon(W(e), fill=(60, 44, 30))
        for tb, bx, by in d["bildirim"]:
            if tb <= t:
                (u, v), = W([(bx, by)])
                q.ellipse((u - 9, v - 9, u + 9, v + 9), fill=(198, 40, 40))
                q.line((u - 4, v - 4, u + 4, v + 4), fill="white", width=3)
                q.line((u - 4, v + 4, u + 4, v - 4), fill="white", width=3)
        a, (L, G, _, ar) = z[3], d["arac"]
        s = 3.2
        q.polygon(W([(cx + (x * np.cos(a) - y * np.sin(a)) * s, cy + (x * np.sin(a) + y * np.cos(a)) * s) for x, y in ((L - ar, 0), (L - ar - 2.5, G / 2), (-ar, G / 2), (-ar, -G / 2), (L - ar - 2.5, -G / 2))]), fill=(11, 61, 145), outline="white")
        return im.resize((KH, KH), Image.LANCZOS)

    def cekim(kam, t0, t1, hiz, ust=None):
        t0, t1 = max(0.0, t0), min(float(T[-1]) - 0.1, t1)
        N = int((t1 - t0) / hiz * FPS)
        for n in range(0, N, kare_atla):
            t = t0 + n * hiz / FPS
            i = int(np.clip(np.searchsorted(T, t), 0, len(T) - 1))
            z = d["kare"][i]
            im = V.kare(kam, t).copy()
            m = harita(t, i)
            im.paste(Image.new("RGB", (KH + 6, KH + 6), "white"), (EN - KH - 22, 16))
            im.paste(m, (EN - KH - 19, 19))
            altyazi(im, ust or z[5], z[6] + ("   %d km/sa" % abs(round(z[4] * 3.6))), RENK[z[7]], "Simülasyon (CARLA), hız %s×" % (("%.1f" % hiz).rstrip("0").rstrip(".").replace(".", ",")))
            V.yaz(im, n == (N // 2 // kare_atla) * kare_atla)
    tg, tk = olay["gecis"][0], olay["kapali_bildirildi"][0]
    tb = [t for t in olay["bak"] if t < tk][-1]
    ty = [t for t in olay["yeni_rota"] if t > tk][0]
    son = float(T[-1])
    cekim("arka", 1.5, tg - 1, max(1.0, (tg - 2.5) / 13))
    cekim("surucu", tg - 1, tg + 6, 1.4)
    cekim("sokak1" if os.path.exists(os.path.join(F, "sokak1.mp4")) else "arka", tg + 6, tg + 20, 1.6)
    cekim("arka", tg + 20, tb - 4, max(1.5, (tb - tg - 24) / 8))
    cekim("surucu", tb - 4, tk + 2, 1.2)
    cekim("sokak2", tk + 2, tk + 2 + (ty - tk) * 0.45, max(1.5, (ty - tk) * 0.45 / 7))
    cekim("kus", tk + 2 + (ty - tk) * 0.45, ty + 3, max(1.5, (ty - tk) * 0.55 / 6))
    cekim("arka", ty + 3, ty + 3 + (son - ty) * 0.45, max(2.0, (son - ty) * 0.45 / 10))
    cekim("kus", ty + 3 + (son - ty) * 0.45, son - 11, max(2.0, (son - ty) * 0.55 / 9))
    cekim("arka", son - 11, son, 1.6)
    im = altyazi(V.kare("arka", son - 0.2).copy(), "Vardım", "Hedefe ulaştım. %.0f metre, %d dakika %02d saniye; iki engel, bir yeni rota, çarpma yok." % (d["sonuc"]["yol_m"], d["sonuc"]["sure_sn"] // 60, d["sonuc"]["sure_sn"] % 60), RENK["iyi"], "Simülasyon (CARLA)")
    dur(im, 4)
    # 8 insan
    y = os.path.join(F, "insan.json")
    if os.path.exists(y):
        z = json.load(open(y))
        t0 = min(float(o.split("@")[1]) for o in z["olaylar"].split() if o.startswith("insan@")) - 6
        for kam, a, b in (("insan_arka", t0, t0 + 8), ("insan_surucu", t0 + 8, t0 + 16)):
            for n in range(0, int((b - a) * FPS / 1.2), kare_atla):
                t = a + n * 1.2 / FPS
                im = altyazi(V.kare(kam, t).copy(), "İnsanı enkazdan ayırır", "Yola çıkan insan için durur, geçince devam eder. İnsan yüzünden \"yol kapalı\" demez.", RENK["uyari"], "Simülasyon (CARLA), hız 1,2×")
                V.yaz(im, n == 0 or n == (int((b - a) * FPS / 2.4) // kare_atla) * kare_atla)
    # 9 sonuc kartlari
    oku = lambda a: list(csv.DictReader(open(os.path.join(KOK, "sonuclar", a + ".csv"), encoding="utf-8")))
    vr = lambda R: "%d / %d" % (sum(int(r["vardi"]) for r in R), len(R))
    sg, bk, ins, mg = oku("saglamlik_hafif"), oku("buyuk_kamyon_carla"), oku("insan_carla"), oku("maras_gercekci")
    al = [r for r in oku("alcak_carla") if r["ne"] == "engel" and r["sinav"] in ("2", "3")]                      # 1. sinav (kaldirimi engel sanan surum) haric
    carp = sum(int(r["carpti"]) for R in (sg, bk, ins, mg) for r in R)
    dur(kart("Simülasyonda ne ölçtük? (varılan / denenen)", [("Hafif simülatör, 3 tür senaryo", vr(sg)), ("CARLA, 7,9 m'lik kamyon, 3 tür senaryo", vr(bk)), ("Kahramanmaraş sahnesi (CARLA)", vr(mg)), ("İnsan ve hareketli araç (CARLA)", vr(ins)),
                                                               ("15–30 cm'lik enkazı görüp üstünden geçmeme", "%d / %d" % (sum(r["goruldu"] == "1" and r["ustunden_gecti"] == "0" for r in al), len(al))), ("Bu ölçümlerde çarpma", "%d" % carp)],
             "Sayılar simülasyondandır. 0 çarpma \"hiç çarpmaz\" demek değildir."), 12)
    g = Image.open(os.path.join(KOK, "sonuclar", "uydu_grafik.png")).convert("RGB")
    im = Image.new("RGB", (EN, BOY), "white")
    g.thumbnail((EN - 40, BOY - 40))
    im.paste(g, ((EN - g.width) // 2, (BOY - g.height) // 2))
    dur(im, 12)
    dur(kart("Neyi göstermiyor?", ["Gerçek araçta denenmedi. Zemin düz, yolların genişliği varsayım.", "Bina yükseklikleri ve görünüşleri temsilidir. Hasar işaretleri model sonucudur.", "Yoldaki iki engeli bu gösteri için biz koyduk.", "Trafik, gece, yağmur ve artçı deprem yok."], "Kaynaklar: Maxar Open Data (CC BY-NC 4.0), OpenStreetMap katkıcıları (ODbL), CARLA 0.9.16"), 9)
    print("%d kare, %.0f sn" % (V.n, V.n * kare_atla / FPS))
    if V.w:
        V.w.close()
    s = Image.new("RGB", (426 * 4, 240 * ((len(V.K) + 3) // 4)))
    for i, k in enumerate(V.K):
        s.paste(k, (426 * (i % 4), 240 * (i // 4)))
    s.save(os.path.join(F, "kontrol.png"))


if __name__ == "__main__":
    main()
