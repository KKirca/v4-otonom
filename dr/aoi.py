"""EMSR648 AOI yardimcilari: sinir kutusu, A/B noktalari, bina hasar bloklari (run_emsr ile ayni tanimlar)."""
import glob
import os

import geopandas as gpd

VARSAYILAN_VERI = "data/emsr648"


def katman(aoi, ad, veri=VARSAYILAN_VERI):
    f = glob.glob("{}/*{}*/*{}*.shp".format(os.path.expanduser(veri), aoi, ad))
    if not f:
        raise FileNotFoundError("{} icin {} bulunamadi ({})".format(aoi, ad, veri))
    return gpd.read_file(f[0]).to_crs("EPSG:4326")


def kutu_ve_noktalar(aoi, veri=VARSAYILAN_VERI):
    """(W, S, E, N), A, B. A/B: kutunun %15 iceriden sol-alt ve sag-ust noktalari (run_emsr ile ayni)."""
    W, S, E, N = katman(aoi, "areaOfInterestA", veri).total_bounds
    A = (S + 0.15 * (N - S), W + 0.15 * (E - W))
    B = (N - 0.15 * (N - S), E - 0.15 * (E - W))
    return (W, S, E, N), A, B


def hasar_bloklari(aoi, crs, veri=VARSAYILAN_VERI):
    return katman(aoi, "builtUpA", veri).to_crs(crs)


def emsr_uygula(G, bloklar, R=25.0):
    """run_emsr.uygula ile ayni kurallar: Destroyed -> kapat, Damaged +100 m, Possibly damaged +50 m."""
    from dr.routing import close_edges_near, delay_edges_near

    def grup(s):
        return list(bloklar[bloklar["damage_gra"] == s].geometry)
    close_edges_near(G, grup("Destroyed"), R=R)
    delay_edges_near(G, grup("Damaged"), R=R, penalty=100.0)
    delay_edges_near(G, grup("Possibly damaged"), R=R, penalty=50.0)
    return G


def gercek_uzunluk(G, path):
    """Rotanin gecikmesiz gercek uzunlugu (m); run_emsr.gercek ile ayni (kapali kenarda en kisa paralel)."""
    top = 0.0
    for u, v in zip(path[:-1], path[1:]):
        acik = [d["length"] for d in G[u][v].values() if not d.get("closed", False)]
        top += min(acik) if acik else min(d["length"] for d in G[u][v].values())
    return top


def rota_ozeti(G, A, B):
    """(durum, gercek_uzunluk_m, path). Acik rota yoksa temizleme rotasi."""
    from dr.routing import clearing_route, shortest_route
    p, _ = shortest_route(G, A, B)
    if p is not None:
        return "ACIK", round(gercek_uzunluk(G, p)), p
    p, temizle = clearing_route(G, A, B)
    return "TEMIZLEME({})".format(len(temizle)), round(gercek_uzunluk(G, p)), p


def yol_km(G, kosul=None):
    """Toplam yol uzunlugu (km), TEK SAYIM (K-15): cift yonlu yol grafta iki kenardir (u->v ve v->u) ama bir kez sayilir.

    Ayni iki kavsak arasindaki ters yonlu iki kenar, OSM kimligi ve uzunlugu (cm) ayniysa ayni yoldur; ayni iki
    kavsagi baglayan farkli yollar ayri sayilir. kosul(d): yalniz bu kosulu saglayan kenarlar."""
    gorulen, top = set(), 0.0
    for u, v, d in G.edges(data=True):
        if kosul is not None and not kosul(d):
            continue
        o = d.get("osmid")
        o = tuple(sorted(o)) if isinstance(o, list) else o
        a = (min(u, v), max(u, v), o, round(d["length"], 2))
        if a not in gorulen:
            gorulen.add(a)
            top += d["length"]
    return top / 1000
