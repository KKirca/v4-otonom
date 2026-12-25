"""Yol kapatma kurallarinin karsilastirilmasi (yontem docs/YOL_KAPATMA.md, olcumden once yazildi). Model CALISMAZ.

  LC_ALL=C python -m scripts.yol_kapatma islahiye   # A1 nedenler + S0-S6 ve birlesimler, etiketle uyum
  LC_ALL=C python -m scripts.yol_kapatma maras      # Kahramanmaras: YALNIZ S0 ve S0+S6
Cikti: logs/yol_kapatma_<saha>.json ve .md. S0 = K-18'deki eski kural (25 m); varsayilan kural artik S7 (K-19).
"""
import argparse
import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import networkx as nx
import numpy as np

from dr import islahiye as I
from dr import yol_kapatma as K
from dr.routing import edge_cost, load_graph
from scripts.model_rota_etkisi import ciftler

ROOT = Path(__file__).resolve().parents[1]
N, TOHUM, PAY_M = 1000, 0, 1000.0
ETIKET_SIRASI = ("kapali", "kismen", "acik")
ILK = [s for s in K.SECENEKLER if s != "S7"]  # ilk olcumun secenekleri; S7 yalniz scripts/yol_taze.py ile olculur


def f(x, n=1):
    return "—" if x is None else "{:.{}f}".format(x, n).replace(".", ",")


def rotalar(G, cift):
    """Her cift icin gercek uzunluk (m); acik rota yoksa None. Maliyet edge_cost (degismez)."""
    out = []
    for s, t in cift:
        try:
            yol = nx.shortest_path(G, s, t, weight=edge_cost)
        except nx.NetworkXNoPath:
            out.append(None)
            continue
        out.append(sum(min((d for d in G[u][v].values() if not d.get("closed")), key=lambda d: d["length"] + d.get("delay", 0.0))["length"]
                       for u, v in zip(yol[:-1], yol[1:])))
    return out


def esle(cift, G, H):
    """Ciftleri baska bir yol agina tasir: ayni OSM dugumu, yoksa en yakin kavsak."""
    import osmnx as ox
    kayit = {}
    for n in {x for c in cift for x in c}:
        kayit[n] = n if n in H else ox.distance.nearest_nodes(H, X=G.nodes[n]["x"], Y=G.nodes[n]["y"])
    return [(kayit[s], kayit[t]) for s, t in cift], sum(k != v for k, v in kayit.items())


def noktalar(G, n=N, tohum=TOHUM):
    """Yol uzerinde uzunlukla orantili rastgele nokta ciftleri: ((yol no, metre), (yol no, metre))."""
    Y, rnd = K.yollar(G), random.Random(tohum)
    L = [y["cizgi"].length for y in Y]
    sec = rnd.choices(range(len(Y)), weights=L, k=2 * n)
    P = [(i, rnd.random() * L[i]) for i in sec]
    return list(zip(P[::2], P[1::2]))


def _uclar(sonuc, nokta, cikis):
    """Noktadan cikilabilen (cikis) ya da noktaya girilebilen kavsaklar; nokta kapali parcadaysa bos."""
    i, o = nokta
    r = sonuc[i]
    if any(a <= o <= b for a, b in r["kapali"]):
        return set()
    geri, ileri = not any(b < o for a, b in r["kapali"]), not any(a > o for a, b in r["kapali"])
    out = set()
    for u, v, k, ters in r["yol"]["kenarlar"]:  # ters: u cizginin sonunda
        hedef, serbest = (v, geri if ters else ileri) if cikis else (u, ileri if ters else geri)
        if serbest:
            out.add(hedef)
    return out


def adres_erisimi(H, sonuc, cift):
    """Nokta ciftlerinin kaci birbirine ulasir (0-1). Ayni yolda, arada kapali yer yoksa ulasir."""
    acik = nx.DiGraph((u, v) for u, v, d in H.edges(data=True) if not d.get("closed"))
    acik.add_nodes_from(H.nodes)
    n = 0
    for p, q in cift:
        A, B = _uclar(sonuc, p, True), _uclar(sonuc, q, False)
        ayni = p[0] == q[0] and not any(a <= max(p[1], q[1]) and b >= min(p[1], q[1]) for a, b in sonuc[p[0]]["kapali"])
        n += ayni or any(nx.has_path(acik, a, b) for a in A for b in B)
    return n / len(cift)


def iki_yonlu(G):
    H = G.copy()
    for u, v, k, d in list(G.edges(keys=True, data=True)):
        if not any(e["length"] == d["length"] for e in (G.get_edge_data(v, u) or {}).values()):
            H.add_edge(v, u, **{**d, "ters_eklendi": True})
    return H


def etiketler():
    from scripts import yol_etiket as E
    e = {r["no"]: r["etiket"] for r in E.oku("etiket.csv")}
    return [(int(r["no"]), (int(r["u"]), int(r["v"]), int(r["k"])), float(r["bas_m"]), float(r["son_m"]), e[r["no"]])
            for r in E.oku("secim.csv")]


def etiket_karari(sonuc, E):
    """-> {no: kural etiketli parcayi kapatiyor mu}"""
    yer = {(u, v, k): r for r in sonuc for u, v, k, _ in r["yol"]["kenarlar"]}
    out = {}
    for no, a, bas, son, _ in E:
        r = yer[a]
        if r["yol"]["kenarlar"][0][:3] != a:
            raise SystemExit("yol yonu uyusmuyor: {}".format(no))
        out[no] = K.parca_kapali_mi(r, bas, son)
    return out


def uyum(karar, E):
    """-> {etiket: [kuralin kapattigi, toplam]}"""
    return {t: [sum(karar[no] for no, *_, e in E if e == t), sum(e == t for *_, e in E)] for t in ETIKET_SIRASI}


def etiket_olc(G, yikik, kural, engel, E):
    kr = etiket_karari(K.uygula(G, yikik, kural, engel), E)
    return {"uyum": uyum(kr, E), "kapatir": sorted(n for n, x in kr.items() if x)}


def _is(a):
    """Tek kural, tek kaynak: (ad, kural, G, yikik, engel, cift, nokta) -> olculer."""
    ad, kural, G, yikik, engel, cift, nokta = a
    S = K.uygula(G, yikik, kural, engel)
    H = K.grafa_yaz(G, S)
    L = rotalar(H, cift)
    return {"ad": ad, "kapanan": sum(bool(r["kapali"]) for r in S), "gecikmeli": sum(r["gecikme"] for r in S), "yol": len(S),
            "acik": sum(x is not None for x in L) / len(L), "uzunluk": L,
            "adres": None if nokta is None else adres_erisimi(H, S, nokta)}


def _kutuda(P, kutu):
    from shapely.geometry import box
    k = box(*kutu)
    return [p for p in P if p.intersects(k)]


def disari_kullanan(H, cift, kutu):
    """Acik rotalarin kacinda saha disindaki ("bilinmiyor") bir kavsak var."""
    x0, y0, x1, y1 = kutu
    n = 0
    for s, t in cift:
        try:
            yol = nx.shortest_path(H, s, t, weight=edge_cost)
        except nx.NetworkXNoPath:
            continue
        n += any(not (x0 <= H.nodes[a]["x"] <= x1 and y0 <= H.nodes[a]["y"] <= y1) for a in yol)
    return n


def nedenler(G, Gg, kutu, yikik, engel, cift, cift_g):
    """A1: S0'da kapanan ciftleri her duzeltme TEK BASINA kac ciftte acar."""
    S0 = K.uygula(G, yikik, K.Kural(), engel)
    H0 = K.grafa_yaz(G, S0)
    kapali = [i for i, x in enumerate(rotalar(H0, cift)) if x is None]

    def acilan(H, c=cift):
        L = rotalar(H, [c[i] for i in kapali])
        return sum(x is not None for x in L)
    S3 = K.uygula(G, yikik, K.Kural(genislik=True), engel)
    genis = [dict(r, kapali=r["kapali"] if t["kapali"] else []) for r, t in zip(S0, S3)]
    iki = K.grafa_yaz(G, S0)
    Hs = {"saha siniri (S6)": (K.grafa_yaz(Gg, K.uygula(Gg, yikik, K.Kural(), engel)), cift_g),
          "kose (S4)": (K.grafa_yaz(G, K.uygula(G, yikik, K.Kural(kose=True), engel)), cift),
          "arka sira + tek yol (S2)": (K.grafa_yaz(G, K.uygula(G, yikik, K.Kural(cephe=True), engel)), cift),
          "yalniz arka sira (ek)": (K.grafa_yaz(G, K.uygula(G, yikik, K.Kural(gorus=True), engel)), cift),
          "genislik (S3)": (K.grafa_yaz(G, genis), cift),
          "tek yon": (iki_yonlu(iki), cift)}
    out = {ad: acilan(H, c) for ad, (H, c) in Hs.items()}
    cik = {n: all(d.get("closed") for *_, d in H0.out_edges(n, data=True)) for n in H0}
    gir = {n: all(d.get("closed") for *_, d in H0.in_edges(n, data=True)) for n in H0}
    uc = [i for i in kapali if cik[cift[i][0]] or gir[cift[i][1]]]
    return {"cift": len(cift), "kapali": len(kapali), "acilan": out, "uc_kavsak": len(uc)}


def olc(ad, G, Gg, kutu, kaynaklar, engel, secenekler, havuz):
    cift = ciftler(G)
    cift_g, tasinan = esle(cift, G, Gg)
    nokta = noktalar(G)
    temiz, temiz_g = rotalar(G, cift), rotalar(Gg, cift_g)
    out = {"saha": ad, "kavsak": len(G), "yol": len(K.yollar(G)), "kavsak_genis": len(Gg), "tasinan_kavsak": tasinan, "kaynak": {}}
    for kay, yikik in kaynaklar.items():
        isler = [(s, K.SECENEKLER[s], Gg if s in K.GENIS_AG else G, yikik, engel, cift_g if s in K.GENIS_AG else cift,
                  None if s in K.GENIS_AG else nokta) for s in secenekler]
        R = list(havuz.map(_is, isler))
        ortak = [i for i, x in enumerate(R[0]["uzunluk"]) if x is not None]
        for r in R:
            L = r.pop("uzunluk")
            T = temiz_g if r["ad"] in K.GENIS_AG else temiz
            o = [i for i in ortak if L[i] is not None and T[i]]
            r["uzama_m"] = float(np.mean([L[i] - T[i] for i in o])) if o else None
            r["uzama_yuzde"] = 100 * sum(L[i] - T[i] for i in o) / sum(T[i] for i in o) if o else None
            r["ortak"] = len(o)
            if r["ad"] in K.GENIS_AG:
                H = K.grafa_yaz(Gg, K.uygula(Gg, yikik, K.SECENEKLER[r["ad"]], engel))
                r["disari"] = disari_kullanan(H, cift_g, kutu)
        out["kaynak"][kay] = {"yikik_bina": len(yikik), "secenek": R}
    return out, cift, cift_g


def graf(kutu, pay=0.0):
    return load_graph(*I.kutu_derece(kutu, pay), tarih=I.TARIH)


def islahiye():
    br, _ = I.bright(3)
    engel, isaret = I.binalar(), I.isaretler()["kapat"]
    sonuc, bekleyen, etiket = {}, {}, {}
    with ProcessPoolExecutor(12) as havuz:
        from pyproj import Transformer
        g = I.genis_kutu()
        genis = Transformer.from_crs("EPSG:4326", I.CRS, always_xy=True).transform_bounds(*g)
        for ad, kutu in (("merkez", I.MERKEZ), ("genis", genis)):
            G = graf(kutu) if ad == "merkez" else load_graph(*g, tarih=I.TARIH)
            Gg = graf(kutu, PAY_M)
            kay = {"model": _kutuda(isaret, kutu), "bright": _kutuda(br, kutu)}
            sonuc[ad], cift, cift_g = olc(ad, G, Gg, kutu, kay, engel, ILK, havuz)
            bekleyen[ad] = {k: havuz.submit(nedenler, G, Gg, kutu, y, engel, cift, cift_g) for k, y in kay.items()}
            if ad == "genis":
                E = etiketler()
                kurallar = {**{s: K.SECENEKLER[s] for s in ILK}, "S3 D=7,8": K.Kural(genislik=True, D=7.8), "S3 D=11,3": K.Kural(genislik=True, D=11.3)}
                etiket = {s: havuz.submit(etiket_olc, G, br, kural, engel, E) for s, kural in kurallar.items()}
        for ad, x in bekleyen.items():
            sonuc[ad]["neden"] = {k: b.result() for k, b in x.items()}
        sonuc["etiket"] = {s: b.result() for s, b in etiket.items()}
    return sonuc


def maras():
    from pyproj import Transformer

    from dr import model_isaret as M
    from dr.senaryo import MODEL_SAHALARI, saha_grafi
    G, k, _, _ = saha_grafi("MARAS_MODEL", I.TARIH)
    kutu = Transformer.from_crs("EPSG:4326", I.CRS, always_xy=True).transform_bounds(*k)
    isaret = M.oku(M.dosya(MODEL_SAHALARI["MARAS_MODEL"]["isaret"]), I.CRS)["kapat"]
    with ProcessPoolExecutor(2) as havuz:
        return {"maras": olc("maras", G, graf(kutu, PAY_M), kutu, {"model": isaret}, [], ["S0", "S6"], havuz)[0]}


def rapor(S):
    out = ["# Yol kapatma kuralları: ölçüm\n", "Yöntem: docs/YOL_KAPATMA.md. Sayılar betikle üretildi (`scripts/yol_kapatma.py`).\n"]
    for ad, s in S.items():
        if ad == "etiket":
            out += ["## Etiketle uyum (BRIGHT yıkık binalarıyla)\n", "| Seçenek | Kapalıyı yakaladı | Kısmeni kapattı | Açığı yanlış kapattı |", "|---|---|---|---|"]
            out += ["| {} | {} |".format(k, " | ".join("{} / {}".format(*v["uyum"][t]) for t in ETIKET_SIRASI)) for k, v in s.items()] + [""]
            continue
        out += ["## Saha: {} ({} kavşak, {} yol; 1 km geniş ağ {} kavşak)\n".format(ad, s["kavsak"], s["yol"], s["kavsak_genis"])]
        for kay, x in s["kaynak"].items():
            out += ["### Yıkık bina kaynağı: {} ({} bina)\n".format(kay, x["yikik_bina"]),
                    "| Seçenek | Kapanan yol | Gecikmeli | Açık rota | Ort. uzama | Adres erişimi | Dışarıdan geçen rota |", "|---|---|---|---|---|---|---|"]
            for r in x["secenek"]:
                out.append("| {} | {} / {} | {} | %{} | {} m (%{}) | {} | {} |".format(
                    r["ad"], r["kapanan"], r["yol"], r["gecikmeli"], f(100 * r["acik"]), f(r["uzama_m"], 0), f(r["uzama_yuzde"]),
                    "—" if r["adres"] is None else "%" + f(100 * r["adres"]), r.get("disari", "—")))
            n = s.get("neden", {}).get(kay)
            if n:
                out += ["", "Nedenler: {} çiftin {} tanesinde açık rota yok (%{}).\n".format(n["cift"], n["kapali"], f(100 * n["kapali"] / n["cift"])),
                        "| Tek başına düzeltilen neden | Açılan çift | Pay |", "|---|---|---|"]
                p = lambda v: f(100 * v / max(n["kapali"], 1))
                out += ["| {} | {} | %{} |".format(a, v, p(v)) for a, v in n["acilan"].items()]
                out += ["| uç kavşağın bütün kolları kapalı (sayım) | {} | %{} |".format(n["uc_kavsak"], p(n["uc_kavsak"]))]
            out.append("")
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("saha", choices=("islahiye", "maras"))
    a = p.parse_args(argv)
    S = islahiye() if a.saha == "islahiye" else maras()
    (ROOT / "logs/yol_kapatma_{}.json".format(a.saha)).write_text(json.dumps(S, ensure_ascii=False, indent=1))
    (ROOT / "logs/yol_kapatma_{}.md".format(a.saha)).write_text(rapor(S))
    print(rapor(S))


if __name__ == "__main__":
    main()
