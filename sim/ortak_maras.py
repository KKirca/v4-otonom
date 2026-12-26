"""Kahramanmaraş zinciri, ortak düzende: uydu işareti → S7 → rota → sürüş → bildirim → yeni rota.

  LC_ALL=C python -m sim.ortak_maras zincir 4100 [--gelistirme]    # 5 yolculuk × bildirim ve yeni rota AÇIK / KAPALI
  LC_ALL=C python -m sim.ortak_maras soncare 4000 [--gelistirme]   # 20 çift × son çare KAPALI / AÇIK
Yola konan ek engel bizimdir. Enkazın yola yayılması (yıkık bina başına 1,0-9,4 m) varsayımdır. Yol ağı ve yıkık binaların yeri gerçektir."""
import argparse
import copy
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context

import numpy as np
from shapely.geometry import box

from sim import kosu, maras, ortak, ortak_kos, ortak_senaryo, rota, sehir
from sim.dunya import Dunya
from sim.maras import D

MERKEZ, YARI, SURE = (37.5800, 36.9300), 500.0, 1500.0
UTM = "EPSG:32637"


def yukle(enkaz_tohum):
    import pyproj
    D.update(maras.yukle(enkaz_tohum=enkaz_tohum))
    x, y = pyproj.Transformer.from_crs(4326, UTM, always_xy=True).transform(*MERKEZ[::-1])
    D["kutu"] = box(x - YARI, y - YARI, x + YARI, y + YARI)


def bilinen():
    from dr.belirsiz import guvenli_graf
    return guvenli_graf(D["modelli"], 3.0)


def baslat(a, ilk, b, G):
    """Kamyon a -> ilk sokağının içinde durur; o sokak ona göre açıktır. -> kavşak listesi ya da None"""
    for d in [*G[a][ilk].values(), *(G[ilk][a].values() if G.has_edge(ilk, a) else ())]:
        d["closed"] = False
    y = rota.kamyon_rotasi(G, ilk, b, gelen=a)[0]
    return y and [a] + y


def engelli_yolculuk(tohum):
    """Uydu rotası (işaretlere göre) + o rotanın üstüne bizim koyduğumuz, yolu tamamen kapatan engel.

    Şart: engel olmasa rota gerçekten geçilebilir; engelden sonra hem haritada hem gerçekte başka yol var."""
    for ek in range(400):
        a, b, poz, ilk = maras.cift_sec(100 * tohum + ek)
        G = bilinen(); yol = baslat(a, ilk, b, G)
        if not yol or len(yol) < 5 or any(frozenset(k) in D["kapali_belki"] for k in zip(yol[:-1], yol[1:])):
            continue
        rng = np.random.default_rng([41, tohum, ek])
        K = [i for i in range(1, len(yol) - 2) if rota.secilen(G, yol[i], yol[i + 1])[1]["length"] >= 45]
        if not K:
            continue
        i = int(rng.choice(K)); u, v = yol[i], yol[i + 1]
        H = G.copy(); rota.yolu_kapat(H, u, v, rota.secilen(H, u, v)[0])
        for p, q, d in H.edges(data=True):
            if frozenset((p, q)) in D["kapali_belki"]:
                d["closed"] = True
        if rota.kamyon_rotasi(H, yol[i], b, gelen=yol[i - 1])[0] is None:
            continue
        c, w = ortak_senaryo._kenar(G, u, v)
        return a, b, poz, yol, (u, v), sehir.tam_kapat(rng, c, c.length / 2, w, 6.0)
    raise RuntimeError("uygun yolculuk bulunamadı")


def bir(is_):
    tur, tohum, kip = is_
    try:
        return _bir(tur, tohum, kip)
    except Exception:
        import traceback
        return {"asama": tur, "tohum": tohum, "kip": kip, "tur": kip, "harita": "maras", "gecti": False, "neden": ["hata: " + traceback.format_exc()[-300:]], "vardi": False, "carpisma": None, "yol_disi": 0.0, "bildirimler": [], "sure": 0, "mesafe": 0.0,
                "en_az_bosluk": 9.0, "manevra": 0, "olaylar": [], "dar_denendi": False, "engel_yani_hiz": 0.0, "durum": "HATA", "duvar_sn": 0, "son_care_kullanildi": False}


def _bir(tur, tohum, kip):
    from sim.bildirim import DOSYA, yazici
    t, dunya, kapali = time.time(), D["dunya"], set(D["kapali_belki"])
    ayar = dict(ortak.SURUCU)
    if tur == "zincir":
        a, b, poz, yol, kesik, E = engelli_yolculuk(tohum)
        G = bilinen(); baslat(a, yol[1], b, G)
        dunya, kapali = Dunya(dunya.yol, dunya.engeller + E), kapali | {frozenset(kesik)}
        ayar["yeni_rota"] = kip == "acik"
    else:
        a, b, poz, ilk = maras.cift_sec(tohum)
        G = bilinen(); yol = baslat(a, ilk, b, G)
        ayar["son_care"] = kip == "acik"
    sen = {"asama": tur, "tohum": tohum, "kip": kip, "tur": kip, "harita": "maras", "bas": a, "hedef": b}
    # yol None ise surucu ayni aramayi basta yapar: son care kapaliysa "acik yol yok" deyip durur
    r = kosu.kos(G, dunya, a, b, poz, tohum=tohum, yol=yol, sure=SURE, olcu=ortak.KAMYON, lidar=ortak.LIDAR_ORTAK, alan=D["alan"],
                 bildir=yazici(DOSYA, ortak.enlem_boylam(UTM), senaryo="{}_{}_{}".format(tur, tohum, kip)), **ayar)
    n = ortak_kos.degerlendir({**r, "bildirimler": r["bildirimler"]}, set())        # yanlis bildirim asagida
    n = [q for q in n if q != "yanlış kapalı bildirimi"]
    if {frozenset((q["u"], q["v"])) for q in r["bildirimler"]} - kapali:
        n.append("yanlış kapalı bildirimi")
    return {**sen, "gecti": not n, "neden": n, "son_care_kullanildi": any(o["olay"] == "isaret_yok_sayildi" for o in r["olaylar"]), "duvar_sn": round(time.time() - t), **r}


def json_yaz(tohum):
    """5 yolculuğun dosyası: A, B ve YALNIZ bizim koyduğumuz engel (UTM 37K). Şehrin kendi enkazı veri olduğu için dosyada yok."""
    a, b, poz, yol, kesik, E = engelli_yolculuk(tohum)
    G = D["modelli"]; n = lambda q: [round(float(G.nodes[q][e]), 2) for e in "xy"]
    return {"surum": 1, "asama": "zincir", "tohum": tohum, "tur": "ek engel", "harita": {"ad": "maras", "koordinat": UTM, "merkez": MERKEZ, "yari_m": YARI, "osm_tarihi": ortak.TARIH},
            "not": "engeller yalnız bizim koyduğumuz engel; yıkık binaların enkazı git'te yok ve yayılması varsayım (1,0-9,4 m)", "A": n(a), "B": n(b), "A_yon_derece": round(float(np.degrees(poz[2])), 1),
            "engeller": [{"poligon": [[round(x, 2), round(y, 2)] for x, y in e.sekil.exterior.coords[:-1]], "yukseklik": round(e.yukseklik, 2)} for e in E], "sure_siniri_s": SURE,
            "beklenen": {"varis": True, "kapali_yollar": [[n(kesik[0]), n(kesik[1])]]}}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("tur", choices=("zincir", "soncare", "json")); p.add_argument("ilk", type=int); p.add_argument("--gelistirme", action="store_true")
    p.add_argument("--adet", type=int); p.add_argument("--surec", type=int, default=12)
    a = p.parse_args()
    if a.gelistirme != (a.ilk < 100):
        raise SystemExit("geliştirme tohumları 0-99 (--gelistirme), ölçüm 4000 ve üstü")
    yukle(0 if a.gelistirme else a.ilk // 1000)
    T = range(a.ilk, a.ilk + (a.adet or (20 if a.tur == "soncare" else 5)))
    if a.tur == "json":
        for t in T:
            print(ortak_senaryo.yaz(json_yaz(t)))
        return
    out = []
    with ProcessPoolExecutor(a.surec, mp_context=get_context("fork")) as ex:
        for f in as_completed([ex.submit(bir, (a.tur, t, k)) for t in T for k in ("kapali", "acik")]):
            r = f.result(); out.append(r); print(ortak_kos.satir(r), flush=True)
            if not r["gecti"]:
                print("     ", [tuple(v for q, v in o.items() if q not in "xy") for o in r["olaylar"][-6:]], flush=True)
    out.sort(key=lambda r: (r["tohum"], r["kip"] == "acik"))
    print("| {} | Vardı | Çarpma | Güvenle durdu | Süre doldu | Bildirilen kapalı yol | Geçti |\n|---|---|---|---|---|---|---|".format("Bildirim ve yeni rota" if a.tur == "zincir" else "Son çare"))
    for k in ("kapali", "acik"):
        Q = [r for r in out if r["kip"] == k]
        print("| {} | {} / {} | {} | {} | {} | {} | {} |".format(k, sum(r["vardi"] for r in Q), len(Q), sum(bool(r["carpisma"]) for r in Q), sum(r["durum"] == "CARESIZ" and not r["carpisma"] for r in Q),
              sum(r["sure"] >= SURE for r in Q), sum(len(r["bildirimler"]) for r in Q), sum(r["gecti"] for r in Q)))
    if not a.gelistirme:
        yer = "sim/sonuclar/{}_basit.csv".format(a.tur)
        if os.path.exists(yer):
            raise SystemExit(yer + " zaten var; ölçüm bir kez yapılır")
        os.makedirs("sim/sonuclar", exist_ok=True)
        with open(yer, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, ["tohum", "kip", *ortak_kos.SUTUN[1:], "son_care_kullanildi"]); w.writeheader()
            for r in out:
                w.writerow({**ortak_kos.csv_satiri(r), "kip": r["kip"], "son_care_kullanildi": "evet" if r["son_care_kullanildi"] else "hayir"})


if __name__ == "__main__":
    main()
