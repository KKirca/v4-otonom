"""Adim 7: "Emin degilim" katmani ve iki rota (en kisa / en guvenli).

Belirsiz kenar: hasar bilgisinin kesin olmadigi bir bolgeye R metreden yakin kenar. Kaynaklar:
  - Model: olasilik [alt, ust) bandindaki lekeler (esik altinda ama "kesin degil" diyemedigimiz pikseller).
  - EMSR: uzmanin "Possibly damaged" (muhtemelen hasarli) sinifi.
Belirsiz kenar maliyeti DEGISTIRMEZ; sadece 'uncertain'=True ile isaretlenir.

En guvenli rota: grafin KOPYASINDA belirsiz kenarlara kappa * uzunluk ek gecikme yazilir ve
degismeyen shortest_route (ayni edge_cost, ayni A*, ayni sezgisel) cagrilir.
"""
import numpy as np
import osmnx as ox

from dr.routing import shortest_route


def belirsiz_poligonlar(prob, T, src_crs, dst_crs, alt=0.2, ust=0.5, min_area_m2=10.0):
    """Olasiligi [alt, ust) araligindaki bolgelerin poligonlari (dst_crs)."""
    from dr.georef import mask_to_polygons_T
    maske = (prob >= alt) & (prob < ust)
    if not maske.any():
        return []
    return mask_to_polygons_T(maske, T, src_crs, dst_crs, min_area_m2)


def belirsiz_isaretle(G, poligonlar, R=25.0):
    """Poligona R metreden yakin kenarlara 'uncertain'=True yazar. Donus: isaretlenen kenar sayisi."""
    if not poligonlar:
        return 0
    edges = ox.graph_to_gdfs(G, nodes=False)
    secilen = set()
    for poly in poligonlar:
        for i in edges.sindex.query(poly.buffer(R), predicate="intersects"):
            secilen.add(edges.index[i])
    for u, v, k in secilen:
        G[u][v][k]["uncertain"] = True
    return len(secilen)


def _kullanilan(G, u, v, secim=None):
    # edge_cost ile ayni secim: kapali olmayan paralel kenarlarin en ucuzu (hepsi kapaliysa en kisasi).
    # secim: rotanin bulundugu graf (guvenli_graf kopyasi); paralel yollarda hangisinin secildigi ondan okunur.
    D = (secim or G)[u][v]
    acik = [k for k, d in D.items() if not d.get("closed", False)]
    k = min(acik, key=lambda k: D[k]["length"] + D[k].get("delay", 0.0)) if acik else min(D, key=lambda k: D[k]["length"])
    return G[u][v][k]


def rota_riski(G, path, secim=None):
    """Rotanin gercek uzunlugu ve risk olculeri. secim: rota baska bir kopyada (guvenli_graf) bulunduysa o kopya."""
    if not path:
        return None
    L = bel_m = gec_m = dis_m = 0.0
    bel_n = gec_n = kap_n = 0
    for u, v in zip(path[:-1], path[1:]):
        d = _kullanilan(G, u, v, secim)
        L += d["length"]
        if d.get("saha_disi", False):  # hasar bilgisi yok: "bilinmiyor"
            dis_m += d["length"]
        if d.get("closed", False):
            kap_n += 1
        if d.get("uncertain", False):
            bel_n += 1
            bel_m += d["length"]
        if d.get("delay", 0.0) > 0:
            gec_n += 1
            gec_m += d["length"]
    return {"uzunluk_m": L, "belirsiz_kenar": bel_n, "belirsiz_m": bel_m,
            "gecikmeli_kenar": gec_n, "gecikmeli_m": gec_m, "kapali_kenar": kap_n, "saha_disi_m": dis_m}


def guvenli_graf(G, kappa=3.0):
    """Belirsiz kenarlara kappa * uzunluk ek gecikme yazilmis KOPYA (G degismez)."""
    H = G.copy()
    for _, _, d in H.edges(data=True):
        if d.get("uncertain", False):
            d["delay"] = d.get("delay", 0.0) + kappa * d["length"]
    return H


def iki_rota(G, a_latlon, b_latlon, kappa=3.0):
    """{'en_kisa': (path, risk), 'en_guvenli': (path, risk)}. Acik rota yoksa path None."""
    p1, _ = shortest_route(G, a_latlon, b_latlon)
    H = guvenli_graf(G, kappa)
    p2, _ = shortest_route(H, a_latlon, b_latlon)
    return {"en_kisa": (p1, rota_riski(G, p1)), "en_guvenli": (p2, rota_riski(G, p2, H))}


def rota_farki(kisa, guvenli):
    """Iki rotanin (rota_riski ciktilari) farki ve Turkce ozeti. Komut satiri ve web ayni metni kullanir.

    "En kisa" rota gecikmeleri de sayar (uzunluk + gecikme); bu yuzden guvenli rota metre olarak daha kisa cikabilir."""
    if kisa is None or guvenli is None:
        return None
    du = round(guvenli["uzunluk_m"] - kisa["uzunluk_m"])
    db = round(guvenli["belirsiz_m"] - kisa["belirsiz_m"])
    if du == 0 and db == 0:
        ayni = kisa == guvenli
        return {"uzunluk_m": 0, "belirsiz_m": 0,
                "metin": "İki rota aynı." if ayni else "İki rotanın uzunluğu ve belirsiz yolu aynı."}
    u = "aynı uzunlukta" if du == 0 else "{} m daha {}".format(abs(du), "uzun" if du > 0 else "kısa")
    b = "belirsiz yol aynı" if db == 0 else "{} m daha {} belirsiz yol kullanıyor".format(abs(db), "az" if db < 0 else "çok")
    ek = " (Gecikmeler de hesaba katıldığı için güvenli rota daha kısa çıkabilir.)" if du < 0 else ""
    return {"uzunluk_m": du, "belirsiz_m": db, "metin": "Güvenli rota {}, {}.{}".format(u, b, ek)}


def rastgele_ciftler(G, kappa=3.0, n=100, tohum=0):
    """n rastgele dugum cifti icin (s, t, en kisa risk, en guvenli risk) listesi ve acik rotasi olmayan cift sayisi.
    Acik rotasi olmayan ciftler atlanir (listeye girmez), program cokmez."""
    import random

    import networkx as nx

    from dr.routing import edge_cost
    rnd = random.Random(tohum)
    dugum = sorted(G.nodes)
    H = guvenli_graf(G, kappa)
    out, yok = [], 0
    for _ in range(n):
        s, t = rnd.sample(dugum, 2)
        try:
            r0 = rota_riski(G, nx.shortest_path(G, s, t, weight=edge_cost))
            r1 = rota_riski(G, nx.shortest_path(H, s, t, weight=edge_cost), H)
        except nx.NetworkXNoPath:
            yok += 1
            continue
        out.append((s, t, r0, r1))
    return out, yok


def kalibrasyon(prob, y, kutular=(0.0, 0.05, 0.2, 0.5, 0.8, 1.0001)):
    """Olasilik kutusu basina gercek pozitif orani: belirsiz bandin anlamini sayisal gosterir."""
    out = []
    for a, b in zip(kutular[:-1], kutular[1:]):
        m = (prob >= a) & (prob < b)
        out.append((a, min(b, 1.0), int(m.sum()), float(y[m].mean()) if m.any() else float("nan")))
    return out
