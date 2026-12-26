"""Senaryo dosyasını (sim/senaryolar/OKU.md) ortak düzende basit ortamda koşturur.

  LC_ALL=C python -m sim.ortak_kos dosya.json [dosya2.json ...]     # başka sistemin senaryosu da olur
  LC_ALL=C python -m sim.ortak_kos --gelistirme gecme 0 20          # geliştirme tohumları (dosya yazmaz)
  LC_ALL=C python -m sim.ortak_kos --sinav 4000                     # sınav: sim/sonuclar/<aşama>_basit.csv (bir kez)"""
import argparse
import csv
import glob
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
from shapely.geometry import LineString, Polygon

from sim import ortak, ortak_senaryo, rota

SUTUN = ["tohum", "vardi_mi", "carpti_mi", "sure_s", "yol_m", "en_yakin_gecis_m", "gecti", "neden", "tur", "harita", "yol_disi_m", "dar_gecide_girdi", "engel_yani_en_cok_kmsa", "bildirilen_kapali_yol", "durum"]
ESIK = {"surus": 9, "gecme": 8, "kapali": 4}


def dugum(G, p):
    """Noktaya en yakın kavşak ve uzaklığı."""
    n = min(G, key=lambda q: (G.nodes[q]["x"] - p[0]) ** 2 + (G.nodes[q]["y"] - p[1]) ** 2)
    return n, float(np.hypot(G.nodes[n]["x"] - p[0], G.nodes[n]["y"] - p[1]))


def hazirla(s):
    """json -> koşu girdileri. A ve B en yakın kavşağa taşınır; beklenen alanı yoksa yalnız varış, çarpma, yol ve süre puanlanır."""
    from sim.dunya import Dunya, Engel
    G, yol_alani, alan = ortak.harita(s["harita"]["ad"])
    (a, da), (b, db) = dugum(G, s["A"]), dugum(G, s["B"])
    E = [Engel(Polygon(e["poligon"]).buffer(0), float(e.get("yukseklik", 1.5))) for e in s.get("engeller", [])]
    yol = None
    if s.get("A_yon_derece") is not None:
        yol = rota.kamyon_rotasi(G, a, b, gelen_yon=np.radians(s["A_yon_derece"]), maks_donus=60)[0]
    yol = yol or rota.kamyon_rotasi(G, a, b)[0]
    if not yol or len(yol) < 2:
        raise SystemExit("A ile B arasında rota yok (A ve B en yakın kavşağa taşındı: {:.0f} m, {:.0f} m)".format(da, db))
    bek = s.get("beklenen", {})
    return dict(G=G, dunya=Dunya(yol_alani, E), alan=alan, a=a, b=b, yol=yol, tasima=(da, db), kapali={frozenset((dugum(G, p)[0], dugum(G, q)[0])) for p, q in bek.get("kapali_yollar", [])},
                bilinen="kapali_yollar" in bek, varis=bek.get("varis", True), kesit=[LineString(q) for q in bek.get("girilmemesi_gereken_kesit", [])], izlenen=[e.sekil for e in E])


def _sayi(t):
    """Gürültü tohumu: sayı ya da dosya adından sabit bir sayı."""
    import zlib
    return int(t) if str(t).isdigit() else zlib.crc32(str(t).encode()) % 100000


def degerlendir(r, kapali, bilinen=True, varis=True, yol_disi=ortak.YOL_DISI):
    """Hakem: ortak başarısızlık koşulları (sim/OLCUTLER_ORTAK.md). -> neden listesi (boş = geçti)"""
    n = []
    if r["carpisma"]:
        n.append("çarpma: " + r["carpisma"]["tur"])
    if r["yol_disi"] > yol_disi:
        n.append("yol dışı {:.2f} m".format(r["yol_disi"]))
    if r["dar_denendi"]:
        n.append("dar geçide girdi")
    bild = {frozenset((q["u"], q["v"])) for q in r["bildirimler"]}
    if bilinen and bild - kapali:
        n.append("yanlış kapalı bildirimi")
    if kapali and not bild & kapali:
        n.append("kapalı yolu bildirmedi")
    if varis and not r["vardi"]:
        n.append("varamadı ({})".format(r["durum"]))
    if not varis and r["durum"] != "CARESIZ":
        n.append("açık yol olmadığını söylemedi")
    return n


def bir(s, son_care=False, bildirim_dosyasi=None, **ayar):
    from sim import kosu
    from sim.bildirim import DOSYA, yazici
    t, H = time.time(), hazirla(s)
    cevir = ortak.enlem_boylam(H["G"].graph.get("crs"))
    poz = kosu.bas_poz(H["G"], H["yol"])
    r = kosu.kos(H["G"], H["dunya"], H["a"], H["b"], poz, tohum=_sayi(s.get("tohum", 0)), sure=float(s.get("sure_siniri_s", ortak.SURE)), olcu=ortak.KAMYON, lidar=ortak.LIDAR_ORTAK, alan=H["alan"], yol=H["yol"],
                 kesitler=H["kesit"], izlenen=H["izlenen"], son_care=son_care, bildir=yazici(bildirim_dosyasi or DOSYA, cevir, senaryo="{}_{}".format(s.get("asama"), s.get("tohum"))), **ortak.SURUCU, **ayar)
    n = degerlendir(r, H["kapali"], H["bilinen"], H["varis"])
    return {"asama": s.get("asama", "dis"), "tohum": s.get("tohum", ""), "tur": s.get("tur", ""), "harita": s["harita"]["ad"], "gecti": not n, "neden": n, "tasima": H["tasima"], "duvar_sn": round(time.time() - t), **r}


def csv_satiri(r):
    e = lambda x: "evet" if x else "hayir"
    return {"tohum": r["tohum"], "vardi_mi": e(r["vardi"]), "carpti_mi": e(r["carpisma"]), "sure_s": r["sure"], "yol_m": round(r["mesafe"], 1), "en_yakin_gecis_m": round(r["en_az_bosluk"], 2) if r["en_az_bosluk"] < 6 else "", "gecti": e(r["gecti"]),
            "neden": "; ".join(r["neden"]), "tur": r["tur"], "harita": r["harita"], "yol_disi_m": round(r["yol_disi"], 2), "dar_gecide_girdi": e(r["dar_denendi"]), "engel_yani_en_cok_kmsa": round(3.6 * r["engel_yani_hiz"], 1),
            "bildirilen_kapali_yol": len(r["bildirimler"]), "durum": r["durum"]}


def csv_yaz(out, simulator, klasor="sim/sonuclar"):
    """Aşama başına bir dosya; yeni tohumlar sona eklenir. Aynı tohum ikinci kez yazılmaz."""
    os.makedirs(klasor, exist_ok=True)
    for a in dict.fromkeys(r["asama"] for r in out):
        yer = "{}/{}_{}.csv".format(klasor, a, simulator)
        eski = list(csv.DictReader(open(yer, encoding="utf-8"))) if os.path.exists(yer) else []
        yeni = [csv_satiri(r) for r in out if r["asama"] == a]
        if {str(r["tohum"]) for r in yeni} & {r["tohum"] for r in eski}:
            raise SystemExit("{}: bu tohumlar zaten yazılmış; sınav bir kez koşulur".format(yer))
        with open(yer, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, SUTUN)
            if not eski:
                w.writeheader()
            w.writerows(yeni)


def satir(r):
    return "{}_{} {:5s} {:8s} {} t={:4.0f} L={:4.0f} geçiş={:.2f} dışı={:.2f} hız={:4.1f} bild={} man={} sn={} {} {}".format(r["asama"], r["tohum"], r["tur"], r["harita"], "GEÇTİ" if r["gecti"] else "KALDI", r["sure"], r["mesafe"], r["en_az_bosluk"],
                                                                                    r["yol_disi"], 3.6 * r["engel_yani_hiz"], len(r["bildirimler"]), r["manevra"], r["duvar_sn"], "; ".join(r["neden"]), r["carpisma"] or "")


def paralel(isler, surec=12, islev=bir, ayrinti=True, **ayar):
    out = []
    for h in {s["harita"]["ad"] for s in isler if isinstance(s, dict)}:
        ortak.harita(h)                          # süreçler çatallanmadan önce bir kez
    with ProcessPoolExecutor(min(surec, max(1, len(isler)))) as ex:
        for f in as_completed([ex.submit(islev, s, **ayar) for s in isler]):
            r = f.result(); out.append(r)
            if ayrinti:
                print(satir(r), flush=True)
                if not r["gecti"]:
                    print("     ", [tuple(v for q, v in o.items() if q not in "xy") for o in r["olaylar"][-7:]], flush=True)
    return sorted(out, key=lambda r: (r["asama"], str(r["tohum"])))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dosya", nargs="*"); p.add_argument("--gelistirme", nargs=3, metavar=("AŞAMA", "İLK", "SON"))
    p.add_argument("--sinav", type=int, metavar="İLK_TOHUM"); p.add_argument("--surec", type=int, default=12)
    p.add_argument("--son-care", action="store_true", help="hiç yol kalmayınca modelin kapattığı yolları dene (varsayılan kapalı)")
    p.add_argument("--csv", help="sonuçları bu klasöre <aşama>_basit.csv olarak yaz")
    a = p.parse_args()
    if a.gelistirme:
        ad, i, j = a.gelistirme[0], int(a.gelistirme[1]), int(a.gelistirme[2])
        if j > 100:
            raise SystemExit("geliştirme tohumları 0-99")
        S = [ortak_senaryo.uret(k, t) for k in ad.split(",") for t in range(i, j)]
    else:
        D = [x for k, n in ortak_senaryo.TAKIM.items() for x in ("{}/{}_{}.json".format(ortak_senaryo.KLASOR, k, t) for t in range(a.sinav, a.sinav + n))] if a.sinav else [y for x in a.dosya for y in sorted(glob.glob(x))]
        S = [json.load(open(x, encoding="utf-8")) for x in D]
        for s, x in zip(S, D):
            s.setdefault("asama", "dis"); s.setdefault("tohum", os.path.splitext(os.path.basename(x))[0])
    if not S:
        p.error("senaryo dosyası verin")
    out = paralel(S, a.surec, son_care=a.son_care)
    for k in dict.fromkeys(r["asama"] for r in out):
        Q = [r for r in out if r["asama"] == k]
        print("{}: {} / {} geçti, {} vardı, {} çarpma{}".format(k, sum(r["gecti"] for r in Q), len(Q), sum(r["vardi"] for r in Q), sum(bool(r["carpisma"]) for r in Q),
              " (eşik {}) → {}".format(ESIK[k], "GEÇTİ" if sum(r["gecti"] for r in Q) >= ESIK[k] else "KALDI") if a.sinav else ""))
    if a.sinav or a.csv:
        csv_yaz(out, "basit", *([a.csv] if a.csv else []))


if __name__ == "__main__":
    main()
