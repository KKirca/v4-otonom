"""Kahramanmaras: gercek yol agi (OSM, 2023-02-05), gercek bina haritasi (Microsoft), gercekten yikilan binalar (BRIGHT etiketi).

Asama 6 ("bilgisiz"): kamyon hasar hakkinda bir sey bilmez, en kisa yoldan gider, kapaliyi kendi bulur.
Asama 7 ("zincir"): model isareti -> dr S7 kurali -> dr en guvenli rota -> surus -> kapali bildirimi -> yeni rota.

Enkazin yola ne kadar yayildigi BILINMIYOR; her yikik bina icin 1,0-9,4 m arasi rastgele secilir (9,4 m: S7'nin enkaz mesafesi).
Hasar modeli calismaz; hazir isaret dosyasi okunur. BRIGHT yalniz dunyanin gercegidir, surucuye verilmez.

python -m sim.maras --tohum 0 8        # gelistirme
python -m sim.maras --sinav"""
import argparse
import copy
import json
import os
import random
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context

import numpy as np
import shapely
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

from sim import kosu, rota
from sim.dunya import Dunya, Engel
from sim.referans import Alan

SURUM = 3                      # _kur() degisince artirilir (sakli dunya yeniden kurulur)
PAY = 250.0                    # sahanin cevresindeki yol agi (m)
ENKAZ_D = (1.0, 9.4)
D = {}                         # surecler arasi paylasilan dunya (fork)


def yukle(kapsam=PAY, enkaz_tohum=0):
    """Dunyayi kurar; ayni gece icinde yeniden kurulmasin diye outputs/sim/ altinda saklar."""
    import pickle
    yer = f"outputs/sim/maras_s{SURUM}_{kapsam:.0f}_{enkaz_tohum}.pkl"
    if os.path.exists(yer):
        with open(yer, "rb") as f:
            return pickle.load(f)
    out = _kur(kapsam, enkaz_tohum)
    os.makedirs("outputs/sim", exist_ok=True)
    with open(yer, "wb") as f:
        pickle.dump(out, f)
    return out


def _kur(kapsam, enkaz_tohum):
    warnings.filterwarnings("ignore")
    import geopandas as gpd

    from dr.senaryo import saha_kutulari, senaryo_kur
    from scripts.model_rota_etkisi import yikik_binalar
    kutu = box(*saha_kutulari("MARAS_MODEL")[1])
    cevre = kutu.buffer(kapsam, join_style=2)
    out = {"kutu": kutu}
    import networkx as nx
    tam, _ = senaryo_kur("MARAS_MODEL", tarih="2023-02-05", kural="S7")
    ic = [n for n, d in tam.nodes(data=True) if cevre.contains(Point(d["x"], d["y"]))]
    ic = max(nx.strongly_connected_components(tam.subgraph(ic)), key=len)
    modelli = tam.subgraph(ic).copy()
    bilgisiz = modelli.copy()
    for *_, d in bilgisiz.edges(data=True):
        for a in ("closed", "delay", "uncertain", "neden"):
            d.pop(a, None)
    yol = unary_union([rota.cizgi(modelli, u, v, d).buffer(rota.yol_genisligi(d) / 2) for u, v, d in modelli.edges(data=True)]).buffer(4, 8).buffer(-4, 8)
    b = gpd.read_file("data/bina_haritalari/ms_maras.geojson").to_crs(modelli.graph["crs"])
    b = [g.buffer(0) for g in b.geometry if g.intersects(cevre)]
    yikik = yikik_binalar(cevre)
    Y = unary_union(yikik)
    disi = yol.buffer(0.4)      # harita ile bina arasindaki kayma yolun ustune bina koymasin
    shapely.prepare(disi); shapely.prepare(Y)

    def yolsuz(g):
        g = g.difference(disi) if g.intersects(disi) else g
        return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon"]
    E = []
    for g in b:
        if g.intersects(Y) and g.intersection(Y).area > 0.3 * g.area:
            continue            # yikildi: yerine enkaz gelir
        E += [Engel(p.simplify(0.1), 8.0, "bina") for p in yolsuz(g) if p.area > 4]
    rng = np.random.default_rng([6, enkaz_tohum])
    for g in yikik:
        if g.area < 15:
            continue
        r = float(rng.uniform(*ENKAZ_D))
        E += [Engel(p.simplify(0.3), 3.0, "enkaz") for p in yolsuz(g) if p.area > 1]
        halka = g.buffer(r).difference(g).intersection(yol)
        E += doldur(rng, halka, g, r)
    out.update(bilgisiz=bilgisiz, modelli=modelli, dunya=Dunya(yol, E), yikik=yikik)
    out["alan"] = Alan(yol)
    enkaz = [e.sekil for e in E if e.tur == "enkaz"]
    out["kapali_kesin"], out["kapali_belki"] = kapali_yollar(bilgisiz, yol, enkaz)
    return out


def doldur(rng, alan, bina, r):
    """`alan` icine sik bloklar: binaya yakin yuksek, uzakta alcak."""
    out = []
    for p in getattr(alan, "geoms", [alan]):
        if p.geom_type != "Polygon" or p.area < 0.3:
            continue
        x0, y0, x1, y1 = p.bounds
        for x in np.arange(x0, x1 + 0.7, 0.7):
            for y in np.arange(y0, y1 + 0.7, 0.7):
                m = np.array([x, y]) + rng.uniform(-0.25, 0.25, 2)
                if not p.contains(Point(m)) or rng.random() < 0.15:
                    continue
                f = np.sort(rng.uniform(0, 2 * np.pi, 6)); k = m + rng.uniform(0.25, 0.6, (6, 1)) * np.column_stack([np.cos(f), np.sin(f)])
                s = MultiPoint(k).convex_hull
                if s.geom_type == "Polygon" and s.area > 0.02:
                    out.append(Engel(s, float(max(0.3, 2.2 * (1 - bina.distance(Point(m)) / r) * rng.uniform(0.5, 1.2)))))
    return out


def kapali_yollar(G, yol, enkaz):
    """Geometrik gercek: (3,0 m'lik gecit bile olmayan yollar, 3,5 m'lik gecit olmayan yollar). Anahtar: frozenset(u, v)"""
    agac = shapely.STRtree(enkaz)
    kap = {3.0: set(), 3.5: set()}
    for u, v, d in G.edges(data=True):
        c = rota.cizgi(G, u, v, d)
        serit = c.buffer(rota.yol_genisligi(d) / 2 + 1.0)
        yakin = agac.query(serit.buffer(3), predicate="intersects")
        if not len(yakin):
            continue
        e, y = unary_union([enkaz[i] for i in yakin]), yol.intersection(serit)
        a, b = Point(c.coords[0]).buffer(2), Point(c.coords[-1]).buffer(2)
        for gecit in kap:
            bos = y.buffer(-(gecit / 2 - 0.2)).difference(e.buffer(gecit / 2))
            if not any(g.intersects(a) and g.intersects(b) for g in getattr(bos, "geoms", [bos])):
                kap[gecit].add(frozenset((u, v)))
    return kap[3.0], kap[3.5]


def cift_sec(tohum):
    """Saha icinde, aralari 300-900 m, gercekte varilabilir ve basi bos olan cift. -> bas, hedef, poz, yol"""
    G, dn = D["bilgisiz"], D["dunya"]
    gercek = G.copy()
    for u, v, d in gercek.edges(data=True):
        if frozenset((u, v)) in D["kapali_belki"]:
            d["closed"] = True
    ic = sorted(n for n, d in G.nodes(data=True) if D["kutu"].contains(Point(d["x"], d["y"])))
    rnd = random.Random(10_000 + tohum)
    while True:
        a, b = rnd.sample(ic, 2)
        u = np.hypot(G.nodes[a]["x"] - G.nodes[b]["x"], G.nodes[a]["y"] - G.nodes[b]["y"])
        if not 300 < u < 900:
            continue
        g, _ = rota.kamyon_rotasi(gercek, a, b)
        y, _ = rota.kamyon_rotasi(G, a, b)
        if not g or not y or rota.secilen(G, g[0], g[1])[1]["length"] < 15:
            continue
        poz = kosu.bas_poz(G, g)      # kamyon, gercekte cikisi olan sokaga bakarak durur
        if dn.carpisma(*poz, 0) or dn.acik_bosluk(*poz) < 0.4 or dn.yoldan_cikma(*poz) > 0:
            continue
        if any(dn.engeller[i].tur == "enkaz" for i in dn._agac.query(Point(G.nodes[b]["x"], G.nodes[b]["y"]).buffer(9))):
            continue
        return a, b, poz, g[1]


def bir(tohum, kip):
    """Hata olursa kosu KALDI sayilir ve neden yazilir; oteki kosular surer."""
    try:
        return _bir(tohum, kip)
    except Exception as e:
        import traceback
        return {"tohum": tohum, "kip": kip, "durum": "HATA", "gecti": False, "neden": ["hata: " + repr(e)], "vardi": False, "carpisma": None, "yol_disi": 0.0, "bildirimler": [],
                "sure": 0, "mesafe": 0.0, "en_az_bosluk": 9.0, "manevra": 0, "olaylar": [{"iz": traceback.format_exc()[-700:]}]}


def _bir(tohum, kip):
    from dr.belirsiz import guvenli_graf
    a, b, poz, ilk = cift_sec(tohum)
    G = copy.deepcopy(D["bilgisiz"]) if kip == "bilgisiz" else guvenli_graf(D["modelli"], 3.0)
    yol = rota.kamyon_rotasi(G, ilk, b, gelen=a)[0]      # kamyon ilk sokagin icinde, yonu belli
    if yol is None and rota.isaretleri_ac(G):            # surucunun son caresi (Surucu._isaretleri_yok_say)
        yol = rota.kamyon_rotasi(G, ilk, b, gelen=a)[0]
    yol = yol and [a] + yol
    for d in [*G[a][ilk].values(), *(G[ilk][a].values() if G.has_edge(ilk, a) else ())]:
        d["closed"] = False     # kamyon bu sokagin icinde duruyor
    t = time.time()
    if yol is None:
        return {"tohum": tohum, "kip": kip, "durum": "ROTA_YOK", "gecti": False, "neden": ["model işaretlerine göre açık rota yok"], "vardi": False, "carpisma": None, "yol_disi": 0.0,
                "bildirimler": [], "sure": 0, "mesafe": 0.0, "en_az_bosluk": 9.0, "manevra": 0, "olaylar": [], "bas": a, "hedef": b, "poz": poz}
    r = kosu.kos(G, D["dunya"], a, b, poz, tohum=tohum, yol=yol, sure=1500.0, alan=D["alan"], kayit=D.get("kayit", False))
    n = []
    if r["carpisma"]:
        n.append("çarpışma: " + r["carpisma"]["tur"])
    if r["yol_disi"] > 0.30:
        n.append("teker yol dışında {:.2f} m".format(r["yol_disi"]))
    yanlis = {frozenset((q["u"], q["v"])) for q in r["bildirimler"]} - D["kapali_belki"]
    if yanlis:
        n.append("yanlış kapalı bildirimi")
    if not r["vardi"]:
        n.append("varamadı ({})".format(r["durum"]))
    return {"tohum": tohum, "kip": kip, "gecti": not n, "neden": n, "bas": a, "hedef": b, "poz": poz, "duvar_sn": round(time.time() - t), **r}


def satir(r):
    return "M{} {:8s} {} t={:5.0f} L={:5.0f} boşluk={:.2f} dışı={:.2f} bild={} man={} {} {}".format(r["tohum"], r["kip"], "GEÇTİ" if r["gecti"] else "KALDI", r["sure"], r["mesafe"], r["en_az_bosluk"],
                                                                              r["yol_disi"], len(r["bildirimler"]), r["manevra"], "; ".join(r["neden"]), r["carpisma"] or "")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tohum", type=int, nargs=2, default=(0, 8)); p.add_argument("--sinav", action="store_true"); p.add_argument("--surec", type=int, default=12)
    p.add_argument("--ilk", type=int, default=1000, help="sınavın ilk çifti (ikinci ölçüm: 2000)")
    p.add_argument("--kip", default="bilgisiz,zincir")
    a = p.parse_args()
    tohum = range(a.ilk, a.ilk + 20) if a.sinav else range(*a.tohum)
    if not a.sinav and a.tohum[1] > 1000:
        raise SystemExit("1000 ve üstü tohumlar sınava ayrılmıştır.")
    t = time.time(); D.update(yukle(enkaz_tohum=a.ilk // 1000 if a.sinav else 0))
    print("dünya {:.0f} sn: {} kavşak, {} engel, {} yıkık bina, kapalı yol {} (3,0 m) / {} (3,5 m), modelin kapattığı {}".format(
        time.time() - t, len(D["bilgisiz"]), len(D["dunya"].engeller), len(D["yikik"]), len(D["kapali_kesin"]), len(D["kapali_belki"]),
        len({frozenset((u, v)) for u, v, d in D["modelli"].edges(data=True) if d.get("closed")})), flush=True)
    out = []
    with ProcessPoolExecutor(a.surec, mp_context=get_context("fork")) as ex:
        for f in as_completed([ex.submit(bir, s, k) for s in tohum for k in a.kip.split(",")]):
            r = f.result(); out.append(r); print(satir(r), flush=True)
            if not r["gecti"]:
                print("     ", [tuple(v for q, v in o.items()) for o in r["olaylar"][-6:]], flush=True)
    out.sort(key=lambda r: (r["kip"], r["tohum"]))
    s = ["| Kip | Geçen | Vardı | Çarpışma | Yanlış kapalı | Bildirilen kapalı yol | Ort. süre (s) | Ort. gidilen (m) |", "|---|---|---|---|---|---|---|---|"]
    ortak = [q for q in tohum if all(r["vardi"] for r in out if r["tohum"] == q)]
    for k in a.kip.split(","):
        Q = [r for r in out if r["kip"] == k]; O = [r for r in Q if r["tohum"] in ortak] or Q
        s.append("| {} | {} / {} | {} | {} | {} | {} | {:.0f} | {:.0f} |".format(k, sum(r["gecti"] for r in Q), len(Q), sum(r["vardi"] for r in Q), sum(bool(r["carpisma"]) for r in Q),
                 sum("yanlış kapalı bildirimi" in r["neden"] for r in Q), sum(len(r["bildirimler"]) for r in Q), np.mean([r["sure"] for r in O]), np.mean([r["mesafe"] for r in O])))
    s.append("\nSüre ve yol: yalnız iki kipte de varılan {} çiftte.".format(len(ortak)))
    print("\n".join(s))
    if a.sinav:
        ad = "logs/sim_maras"
        if os.path.exists(ad + ".md"):
            ad += time.strftime("_%H%M%S")
        open(ad + ".md", "w").write("# Kahramanmaraş sınavı\n\n" + "\n".join(s) + "\n\n" + "\n".join(satir(r) for r in out) + "\n")
        json.dump(out, open(ad + ".json", "w"), default=str, ensure_ascii=False)


if __name__ == "__main__":
    main()
