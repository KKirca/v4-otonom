"""Ortak düzen CARLA 0.9.16'da (Town02_Opt). Sunucu ayrı başlatılır (sim/README.md); `carla` ortamında:

  LC_ALL=C python -m sim.ortak_carla uret 4000                # sınav dosyaları: sim/senaryolar/carla_<aşama>_<tohum>.json
  LC_ALL=C python -m sim.ortak_carla sinav 4000               # sim/sonuclar/<aşama>_carla.csv (bir kez)
  LC_ALL=C python -m sim.ortak_carla gelistirme gecme 0 5
  LC_ALL=C python -m sim.ortak_carla dosya.json ...
  LC_ALL=C python -m sim.ortak_carla dayaniklilik 10          # dakika; kesintisiz sürüşte kare/sn

Kamyon itfaiye aracıdır (8,46 × 2,9 m): geçme sınırı 2,9 + 2 × 0,3 = 3,5 m. Enkaz, CARLA'nın hazır eşyalarıdır."""
import json
import os
import sys
import time
from dataclasses import replace

import carla
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Polygon, box

from sim import carla_kosu as C
from sim import kosu, ortak, ortak_kos, ortak_senaryo, rota

HARITA = "Town02_Opt"
ITFAIYE = replace(C.ITFAIYE, maks_direksiyon=np.radians(35), gecikme=0.2, pay=0.15, gecit=C.ITFAIYE.en + 0.6)
TUR = {"surus": ("bos",), "gecme": ortak_senaryo.GECME, "kapali": ("tek", "dar", "tek", "dar", "tek")}
GECILIR, GECILMEZ = (3.8, 4.8), (1.8, 3.3)       # m; sınır 3,5 m
YOL = 8.0
# Eşyaların yarı boyutu (m; x, y) ve gövde merkezinin kayması: sunucudan bir kez ölçüldü (`olc`)
ESYA = {}


def esya_sekli(ad, x, y, yon):
    a, b, dx, dy = ESYA[ad]
    return affinity.translate(affinity.rotate(box(dx - a, dy - b, dx + a, dy + b), yon, (0, 0), use_radians=True), x, y)


def ust_temiz(d, alan, c, s, yukseklik=3.9):
    """Senaryo üreticisinin denetimi (sürücü kullanmaz): boş yolun üstünde kamyon boyundan alçak dal, tabela var mı? Orada duran bir lidarla bakılır.

    Neden: enkaz 3'te yola 3,6 m yükseklikte dal sarkıyordu, araç 3,83 m; sürücü haklı olarak "sığmıyor" dedi (B4)."""
    p = c.interpolate(min(max(s, 0), c.length)); z = d.get_map().get_waypoint(carla.Location(p.x, -p.y, 0)).transform.location.z
    L = d.get_blueprint_library().find("sensor.lidar.ray_cast")
    for k, v in dict(channels=64, range=30, points_per_second=1300000, rotation_frequency=20, upper_fov=25, lower_fov=-45).items():
        L.set_attribute(k, str(v))
    P, a = [], d.spawn_actor(L, carla.Transform(carla.Location(p.x, -p.y, z + 3.0)))
    try:
        a.listen(lambda m: P.append(np.frombuffer(m.raw_data, np.float32).reshape(-1, 4)[:, :3].copy()))
        for _ in range(6):
            d.tick()
        for _ in range(100):
            if len(P) >= 4:
                break
            time.sleep(0.02)
    finally:
        a.stop(); a.destroy()
    if len(P) < 4:
        raise RuntimeError("lidar verisi gelmedi")
    q = np.vstack(P); q = q[(q[:, 2] + 3.0 > 0.35) & (q[:, 2] + 3.0 < yukseklik) & (np.hypot(q[:, 0], q[:, 1]) < 16)]
    return int(shapely.contains_xy(alan.buffer(-0.1), q[:, 0] + p.x, -q[:, 1] + p.y).sum()) == 0


def uret(G, asama, tohum, denetle=None):
    """Town02 yol ağında senaryo. Boşluk, konan eşyaların gerçek dış çizgisinden ölçülür; istenen aralığa düşmeyen çekiliş atılır."""
    r = np.random.default_rng([{"surus": 51, "gecme": 52, "kapali": 53}[asama], tohum])
    tur, n = TUR[asama][tohum % len(TUR[asama])], sorted(G.nodes)
    for _ in range(20000):
        a, b = (int(q) for q in r.choice(n, 2, replace=False))
        yol, m = rota.kamyon_rotasi(G, a, b)
        if yol is None or not 180 < m < 420 or len(yol) < 3 or rota.secilen(G, yol[0], yol[1])[1]["length"] < 45:
            continue
        poz = kosu.bas_poz(G, yol, 14.0)
        if dosya_rotasi(G, a, b, round(float(np.degrees(poz[2])), 1)) != yol:
            continue
        S = dict(bas=a, hedef=b, yol=yol, poz=poz, moloz=[], kapali=set(), kesit=[], bosluk=[], tur=tur)
        if asama == "surus":
            return S
        xy, kenar = rota.rota_cizgisi(G, yol); c = LineString(xy)
        K = [k for k in kenar[1:] if k[4] - k[3] > 70]
        if not K:
            continue
        k = K[int(r.integers(len(K)))]
        kes = tur == "dar" or asama == "kapali"
        if kes:
            H = G.copy(); rota.yolu_kapat(H, *k[:3])
            if rota.kamyon_rotasi(H, k[0], b, gelen=yol[yol.index(k[0]) - 1])[0] is None:
                continue
        if denetle and not all(denetle(c, x) for x in np.arange(k[3] + 7, k[4] - 6, 7.0)):
            continue
        yan, adet = (1 if r.random() < 0.5 else -1), {"cift": 2, "park": 4, "uzun": 1, "cok": 2}.get(tur, 1)
        ara = {"cift": 24.0, "park": 9.0, "cok": 30.0}.get(tur, 0.0)
        bas = k[3] + (20.0 if tur == "kose" else (k[4] - k[3] - ara * (adet - 1)) / 2 + float(r.uniform(-4, 4)))
        for i in range(adet):
            s = bas + i * ara
            q = 0.0 if asama == "kapali" and tur == "tek" else float(r.uniform(*(GECILMEZ if kes else GECILIR)))
            boy = {"park": 2.0, "uzun": 13.0}.get(tur, float(r.uniform(3, 7)))
            S["moloz"] += _yigin(r, c, s, q, yan, boy); S["bosluk"].append(q)
            if tur == "cift":
                yan = -yan
        if kes:
            S["kapali"].add(frozenset(k[:2]))
            if S["bosluk"][0]:
                p, _, e = ortak_senaryo._kesit(c, bas + 1.0)
                S["kesit"].append([tuple(p - e * (YOL / 2 + 1)), tuple(p + e * (YOL / 2 + 1))])
        return S
    raise SystemExit("senaryo bulunamadı")


def _yigin(r, c, s, bosluk, yan, boy):
    """Yolun `yan` tarafından başlayan eşya yığını; karşı yol kenarında tam `bosluk` metre kalır (0: yol tamamen kapalı)."""
    out, uc = [], -YOL / 2 + bosluk
    for u in np.arange(0, boy, 1.4):
        p, t, n = ortak_senaryo._kesit(c, s + u)
        yon = float(np.arctan2(t[1], t[0]))
        e = uc if bosluk else -YOL / 2 - 0.6
        while e < YOL / 2 + 0.6:
            ad = C.MOLOZ[int(r.integers(len(C.MOLOZ)))]
            a, b, dx, dy = ESYA[ad]
            m = p + n * yan * (e + b) - (n * dy + t * dx)
            out.append((float(m[0]), float(m[1]), yon, ad)); e += 2 * b + float(r.uniform(0.05, 0.35))
    return out


def json_yap(d, G, alan, asama, tohum):
    S = uret(G, asama, tohum, lambda c, s: ust_temiz(d, alan, c, s)); n = lambda q: [round(float(G.nodes[q][e]), 2) for e in "xy"]
    return {"surum": 1, "asama": asama, "tohum": tohum, "tur": S["tur"], "harita": {"ad": HARITA, "koordinat": "CARLA haritası; x = CARLA x, y = -CARLA y, metre"}, "A": n(S["bas"]), "B": n(S["hedef"]),
            "A_yon_derece": round(float(np.degrees(S["poz"][2])), 1), "baslangic": [round(float(q), 3) for q in S["poz"]], "sure_siniri_s": ortak.SURE,
            "engeller": [{"poligon": [[round(x, 3), round(y, 3)] for x, y in esya_sekli(m[3], *m[:3]).exterior.coords[:-1]], "yukseklik": 1.0} for m in S["moloz"]],
            "carla_esya": [[round(m[0], 3), round(m[1], 3), round(m[2], 4), m[3]] for m in S["moloz"]],
            "beklenen": {"varis": True, "bosluk_m": [round(q, 2) for q in S["bosluk"]], "kapali_yollar": [[n(q) for q in k] for k in S["kapali"]], "girilmemesi_gereken_kesit": [[[round(p, 2) for p in q] for q in d] for d in S["kesit"]]}}


def dosya_rotasi(G, a, b, yon):
    """Sürücünün senaryo dosyasından bulacağı ilk rota (A, B ve kamyonun baktığı yön)."""
    return yon is not None and rota.kamyon_rotasi(G, a, b, gelen_yon=np.radians(yon), maks_donus=60)[0] or rota.kamyon_rotasi(G, a, b)[0]


def hazirla(G, s):
    a, b = ortak_kos.dugum(G, s["A"])[0], ortak_kos.dugum(G, s["B"])[0]
    yol = dosya_rotasi(G, a, b, s.get("A_yon_derece"))
    bek = s.get("beklenen", {})
    moloz = [tuple(m) for m in s["carla_esya"]] if "carla_esya" in s else [m for e in s.get("engeller", []) for m in _doldur(Polygon(e["poligon"]))]
    return dict(bas=a, hedef=b, yol=yol, poz=tuple(s.get("baslangic") or kosu.bas_poz(G, yol, 14.0)), moloz=moloz, kesit=bek.get("girilmemesi_gereken_kesit", []),
                kapali={frozenset(ortak_kos.dugum(G, q)[0] for q in k) for k in bek.get("kapali_yollar", [])})


def _doldur(p, ad="box03"):
    """Başka sistemin poligonu: içi kutularla doldurulur (kutunun merkezi poligonun içinde)."""
    from shapely.geometry import Point
    a, b, dx, dy = ESYA[ad]
    x0, y0, x1, y1 = p.bounds
    g = [(x, y) for x in np.arange(x0 + a, x1 + a, 2 * a) for y in np.arange(y0 + b, y1 + b, 2 * b) if p.contains(Point(x, y))]
    return [(float(x - dx), float(y - dy), 0.0, ad) for x, y in g or [p.centroid.coords[0]]]


def esya_olc(d):
    """Eşyaların gövde kutusu sunucudan okunur."""
    b = d.get_blueprint_library()
    for ad in C.MOLOZ:
        q = d.spawn_actor(b.find("static.prop." + ad), carla.Transform(carla.Location(0, 0, 60)))
        k = q.bounding_box; ESYA[ad] = (k.extent.x, k.extent.y, k.location.x, -k.location.y); q.destroy()
    d.tick()


def baglan(port=2000):
    c = carla.Client("localhost", port); c.set_timeout(90)
    d = c.load_world(HARITA)
    q = d.get_settings(); q.synchronous_mode, q.fixed_delta_seconds, q.substepping, q.max_substep_delta_time, q.max_substeps = True, C.DT, True, 0.01, 10; d.apply_settings(q)
    esya_olc(d)
    return d


def birak(d):
    q = d.get_settings(); q.synchronous_mode, q.fixed_delta_seconds = False, None; d.apply_settings(q)


def bir(d, G, alan, s, video=None, sayac=None, **ayar):
    from sim.bildirim import DOSYA, yazici
    t, S = time.time(), hazirla(G, s)
    r = C.kos(d, G, alan, S, ortak_kos._sayi(s["tohum"]), sure=float(s.get("sure_siniri_s", ortak.SURE)), video=video, olcu=ITFAIYE, menzil=40, gurultu=0.03, hiz_sayaci=sayac,
              bildir=yazici(DOSYA, None, senaryo="carla_{}_{}".format(s["asama"], s["tohum"])), **{**ortak.SURUCU, **ayar})
    n = ortak_kos.degerlendir(r, S["kapali"], "kapali_yollar" in s.get("beklenen", {}), s.get("beklenen", {}).get("varis", True))
    return {**r, "asama": s["asama"], "tohum": s["tohum"], "tur": s.get("tur", ""), "harita": HARITA, "gecti": not n, "neden": n, "manevra": sum(o["olay"] == "manevra" for o in r["olaylar"]), "duvar_sn": round(time.time() - t)}


def kare_ozeti(sayac):
    """Duvar saati listesi -> (ortalama, en düşük 5 s penceresi, en düşük 1 s penceresi) kare/sn"""
    a = np.asarray(sayac)
    def en_az(w):
        k = np.histogram(a, np.arange(a[0], a[-1] + 1e-9, w))[0]
        return float(k.min() / w) if len(k) else float("nan")
    return float((len(a) - 1) / (a[-1] - a[0])), en_az(5.0), en_az(1.0)


def dayaniklilik(d, G, alan, dakika):
    """Aynı sunucuda arka arkaya yolculuklar; saat yalnız sürüş adımlarında işler (araç kurma ve silme arası sayılmaz, süresi ayrıca yazılır)."""
    bas, P, i, out = time.time(), [], 0, []
    while sum(p[-1] - p[0] for p in P) < 60 * dakika:
        s, w = json_yap(d, G, alan, "surus", i), []
        r = bir(d, G, alan, s, sayac=w); out.append(r); P.append(w); i += 1
        print(ortak_kos.satir(r), "kare/sn {:.1f}".format(kare_ozeti(w)[0]), flush=True)
    top = sum(p[-1] - p[0] for p in P); K = [kare_ozeti(p) for p in P]
    o = {"surus_suresi_s": round(top), "toplam_duvar_s": round(time.time() - bas), "yolculuk": len(P), "vardi": sum(r["vardi"] for r in out), "carpma": sum(bool(r["carpisma"]) for r in out), "adim": sum(map(len, P)),
         "ortalama_kare_sn": round(sum(len(p) - 1 for p in P) / top, 1), "en_dusuk_5s": round(min(k[1] for k in K), 1), "en_dusuk_1s": round(min(k[2] for k in K), 1)}
    print(json.dumps(o, ensure_ascii=False))
    return o


def main():
    a = [q for q in sys.argv[1:] if q != "--video"]; video = "--video" in sys.argv
    if not a:
        raise SystemExit(__doc__)
    d = baglan()
    try:
        G, alan = C.harita_oku(d.get_map())
        if a[0] == "uret":
            if int(a[1]) < 4000:
                raise SystemExit("sınav tohumları 4000'den başlar")
            for k, n in ortak_senaryo.TAKIM.items():
                for t in range(int(a[1]), int(a[1]) + n):
                    yer = "{}/carla_{}_{}.json".format(ortak_senaryo.KLASOR, k, t)
                    if os.path.exists(yer):
                        raise SystemExit(yer + " zaten var")
                    with open(yer, "w", encoding="utf-8") as f:
                        f.write(json.dumps(json_yap(d, G, alan, k, t), ensure_ascii=False) + "\n")
            return
        if a[0] == "dayaniklilik":
            o = dayaniklilik(d, G, alan, float(a[1]))
            if float(a[1]) >= 10:
                os.makedirs("sim/sonuclar", exist_ok=True); json.dump(o, open("sim/sonuclar/s0_carla.json", "w"), ensure_ascii=False)
            return
        if a[0] == "gelistirme":
            if int(a[3]) > 100:
                raise SystemExit("geliştirme tohumları 0-99")
            S = [json_yap(d, G, alan, k, t) for k in a[1].split(",") for t in range(int(a[2]), int(a[3]))]
        else:
            D = [x for k, n in ortak_senaryo.TAKIM.items() for x in ("{}/carla_{}_{}.json".format(ortak_senaryo.KLASOR, k, t) for t in range(int(a[1]), int(a[1]) + n))] if a[0] == "sinav" else a
            S = [json.load(open(x, encoding="utf-8")) for x in D]
            for s, x in zip(S, D):
                s.setdefault("asama", "dis"); s.setdefault("tohum", os.path.splitext(os.path.basename(x))[0])
        out = []
        for s in S:
            r = bir(d, G, alan, s, video="outputs/sim/ortak_carla_{}_{}.mp4".format(s["asama"], s["tohum"]) if video else None)
            out.append(r); print(ortak_kos.satir(r), flush=True)
            if not r["gecti"]:
                print("     ", [tuple(v for q, v in o.items() if q not in "xy") for o in r["olaylar"][-8:]], flush=True)
            if a[0] == "sinav":
                ortak_kos.csv_yaz([r], "carla")
        for k in dict.fromkeys(r["asama"] for r in out):
            Q = [r for r in out if r["asama"] == k]
            print("{}: {} / {} geçti, {} vardı, {} çarpma".format(k, sum(r["gecti"] for r in Q), len(Q), sum(r["vardi"] for r in Q), sum(bool(r["carpisma"]) for r in Q)))
    finally:
        birak(d)


if __name__ == "__main__":
    main()
