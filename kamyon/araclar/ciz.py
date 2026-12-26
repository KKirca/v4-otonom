"""Kus bakisi cizim (PIL): kare, video ve ozet resim."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RENK = {"SUR": (40, 110, 220), "GEC": (240, 150, 20), "BAK": (220, 60, 60), "GERI": (150, 60, 200), "BITTI": (30, 150, 60)}
YAZI = {"SUR": "sürüyor", "GEC": "engelin yanından geçiyor", "BAK": "durdu, bakıyor", "GERI": "geri geri çıkıyor", "BITTI": "vardı",
        "YOL_YOK": "açık yol yok, durdu", "TAKILDI": "takıldı"}


def font(b):
    for y in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        try:
            return ImageFont.truetype(y, b)
        except OSError:
            pass
    return ImageFont.load_default()


class Cizer:
    def __init__(self, harita, merkez, genislik_m, boy=(960, 720)):
        self.h, self.boy, self.o = harita, boy, boy[0] / genislik_m
        self.x0, self.y1 = merkez[0] - genislik_m / 2, merkez[1] + genislik_m * boy[1] / boy[0] / 2
        w, h_ = boy
        X = self.x0 + (np.arange(w) + 0.5) / self.o
        Y = self.y1 - (np.arange(h_) + 0.5) / self.o
        d = harita.disari(np.stack(np.meshgrid(X, Y), -1))
        im = np.full((h_, w, 3), (232, 236, 228), "uint8")
        im[d < 0] = (176, 180, 186)
        im[np.abs(d) < 0.6 / self.o] = (120, 124, 130)
        self.zemin = im
        self.f, self.fb = font(16), font(22)

    def p(self, xy):
        xy = np.asarray(xy, float).reshape(-1, 2)
        return [((x - self.x0) * self.o, (self.y1 - y) * self.o) for x, y in xy]

    def kare(self, k, arac, engeller=(), A=None, B=None, baslik="", iz=None, hareketli=()):
        im = Image.fromarray(self.zemin.copy())
        d = ImageDraw.Draw(im)
        for e in engeller:
            d.polygon(self.p(e), fill=(150, 98, 60), outline=(90, 55, 30))
        for e in hareketli:
            d.polygon(self.p(e), fill=(80, 80, 80))
        if iz is not None and len(iz) > 1:
            d.line(self.p(iz), fill=(120, 150, 200), width=2)
        if k["yol"] is not None:
            d.line(self.p(k["yol"].xy[::4]), fill=(20, 150, 90), width=3)
        for q in k["engel"]:
            x, y = self.p(q)[0]
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(220, 20, 20))
        for q in k["kapali"]:
            x, y = self.p(q)[0]
            d.ellipse((x - 13, y - 13, x + 13, y + 13), outline=(200, 0, 0), width=4)
            d.line((x - 9, y - 9, x + 9, y + 9), fill=(200, 0, 0), width=4)
        for ad, q in (("A", A), ("B", B)):
            if q is not None:
                x, y = self.p(q[:2])[0]
                d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=(20, 60, 160))
                d.text((x - 6, y - 10), ad, fill="white", font=self.f)
        g = arac.kose(k["x"], k["y"], k["aci"])
        d.polygon(self.p(g), fill=RENK.get(k["durum"], (90, 90, 90)), outline=(0, 0, 0))
        on = np.array([g[0], g[3], (g[0] * 0.75 + g[1] * 0.25), ])
        d.line(self.p([g[0] * 0.8 + g[1] * 0.2, g[3] * 0.8 + g[2] * 0.2]), fill="white", width=2)
        d.rectangle((0, 0, self.boy[0], 62), fill=(255, 255, 255))
        d.text((12, 6), baslik, fill=(20, 20, 20), font=self.fb)
        d.text((12, 36), "%5.1f sn   %4.1f km/sa   %s" % (k["t"], abs(k["hiz"]) * 3.6, YAZI.get(k["durum"], k["durum"])), fill=(60, 60, 60), font=self.f)
        return np.asarray(im)


def pencere(noktalar, boy=(960, 720), pay=25):
    P = np.vstack(noktalar)
    a, b = P.min(0) - pay, P.max(0) + pay
    ic = boy[1] - 62                                         # ustteki 62 piksel baslik seridi
    g = max(b[0] - a[0], (b[1] - a[1]) * boy[0] / ic)
    return (a + b) / 2 + np.array([0, 31 * g / boy[0]]), g


def video(yol, kayit, harita, arac, sn, baslik, en_cok_sn=58, fps=20, kayit_dt=0.1, takip=None):
    """takip: metre verilirse kamera kamyonu izler."""
    import imageio.v2 as imageio
    P = np.array([(k["x"], k["y"]) for k in kayit])
    hiz = max(1, int(math.ceil(len(kayit) * kayit_dt / (en_cok_sn * kayit_dt * fps))))
    m, g = pencere([P, np.array([sn["A"][:2], sn["B"][:2]])])
    c = Cizer(harita, m, g)
    w = imageio.get_writer(yol, fps=fps, codec="libx264", quality=7, macro_block_size=16)
    for i in list(range(0, len(kayit), hiz)) + [len(kayit) - 1] * fps:
        w.append_data(c.kare(kayit[i], arac, sn["engeller"], sn["A"], sn["B"], "%s  (%gx hız)" % (baslik, hiz * fps * kayit_dt), iz=P[:i + 1]))
    w.close()


def ozet(yol, kayit, harita, arac, sn, baslik):
    P = np.array([(k["x"], k["y"]) for k in kayit])
    m, g = pencere([P, np.array([sn["A"][:2], sn["B"][:2]])])
    c = Cizer(harita, m, g)
    Image.fromarray(c.kare(kayit[-1], arac, sn["engeller"], sn["A"], sn["B"], baslik, iz=P)).save(yol)
