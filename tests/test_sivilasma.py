"""Adim 5: Sivilasma katmani (internetsiz; sahte sehrin ustune sentetik GeoTIFF)."""
import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio")

from dr.katmanlar import sivilasma_degerleri, sivilasma_geciktir
from dr.routing import edge_cost, shortest_route
from tests.conftest import ADIM, X0, Y0, _geri, sahte_sehir

SINIR_X = X0 + 1.5 * ADIM  # bu x'in batisi riskli (0.3), dogusu guvenli (0)


@pytest.fixture
def raster(tmp_path):
    lon0, lat0 = _geri(X0 - 300, Y0 - 300)
    lon1, lat1 = _geri(X0 + 800, Y0 + 800)
    ps = 0.0002  # ~18 m piksel
    w, h = int((lon1 - lon0) / ps) + 1, int((lat1 - lat0) / ps) + 1
    tf = rasterio.transform.from_origin(lon0, lat1, ps, ps)
    lon_sinir, _ = _geri(SINIR_X, Y0 + 250)
    lons = lon0 + (np.arange(w) + 0.5) * ps
    x = np.where(lons[None, :] < lon_sinir, 0.3, 0.0).repeat(h, axis=0).astype("float64")
    x[0, 0] = np.nan
    f = tmp_path / "liq.tif"
    with rasterio.open(f, "w", driver="GTiff", width=w, height=h, count=1, dtype="float64",
                       crs="EPSG:4326", transform=tf) as r:
        r.write(x, 1)
    return str(f)


def _kenar(G, x0, y0, x1, y1):
    for u, v, k in G.edges(keys=True):
        a, b = G.nodes[u], G.nodes[v]
        if (a["x"], a["y"], b["x"], b["y"]) == (x0, y0, x1, y1):
            return (u, v, k)
    raise KeyError


def test_degerler_riskli_ve_guvenli_bolge(raster):
    G, _, _ = sahte_sehir()
    deg = sivilasma_degerleri(G, dosya=raster)
    assert len(deg) == len(G.edges)
    assert deg[_kenar(G, X0, Y0, X0 + ADIM, Y0)] == pytest.approx(0.3)            # tamamen batida
    assert deg[_kenar(G, X0 + 4 * ADIM, Y0, X0 + 5 * ADIM, Y0)] == 0.0             # tamamen doguda
    assert deg[_kenar(G, X0 + ADIM, Y0, X0 + 2 * ADIM, Y0)] == pytest.approx(0.3)  # siniri kesiyor: en buyuk


def test_esik_ve_gecikme_kapatmaz(raster):
    G, A, B = sahte_sehir()
    deg = sivilasma_degerleri(G, dosya=raster)
    riskli = sum(1 for p in deg.values() if p > 0.10)
    n = sivilasma_geciktir(G, deg, esik=0.10, carpan=1.0)
    assert n == riskli > 0
    for u, v, k, d in G.edges(keys=True, data=True):
        beklenen = d["length"] if deg[(u, v, k)] > 0.10 else 0.0
        assert d.get("delay", 0.0) == pytest.approx(beklenen)
        assert not d.get("closed", False)
    assert shortest_route(G, A, B)[0] is not None  # gecikme rotayi yok etmez


def test_yuksek_esikte_etki_yok(raster):
    G, _, _ = sahte_sehir()
    assert sivilasma_geciktir(G, sivilasma_degerleri(G, dosya=raster), esik=0.5) == 0


def test_raster_disi_sifir(raster):
    G, _, _ = sahte_sehir()
    for n in G.nodes:
        G.nodes[n]["x"] += 100000  # 100 km doguya kaydir (geometriyi de)
    from shapely.affinity import translate
    for *_, d in G.edges(data=True):
        d["geometry"] = translate(d["geometry"], xoff=100000)
    assert set(sivilasma_degerleri(G, dosya=raster).values()) == {0.0}


def test_rota_riskli_bolgeden_kacar(raster):
    G, A, B = sahte_sehir()
    deg = sivilasma_degerleri(G, dosya=raster)
    sivilasma_geciktir(G, deg, esik=0.10, carpan=5.0)
    p, _ = shortest_route(G, A, B)
    # A sol alt kosede (riskli bolge): en az riskli kenarla doguya cikmali
    riskli = [1 for u, v in zip(p[:-1], p[1:]) if min(deg[(u, v, k)] for k in G[u][v]) > 0.10]
    assert len(riskli) <= 2
    assert all(edge_cost(u, v, G[u][v]) is not None for u, v in zip(p[:-1], p[1:]))


@pytest.mark.parametrize("carpan", [1.0, 0.5])
def test_gecikme_kenar_uzunluguyla_orantili(carpan):
    """gecikme = carpan x uzunluk; sabit bir sayi degil. Var olan gecikmenin ustune eklenir."""
    G, _, _ = sahte_sehir()
    k = list(G.edges(keys=True))[:3]
    for e, L in zip(k, (40.0, 100.0, 730.0)):
        G.edges[e]["length"] = L
    G.edges[k[0]]["delay"] = 50.0
    sivilasma_geciktir(G, {e: 0.3 for e in k}, esik=0.10, carpan=carpan)
    assert [G.edges[e]["delay"] for e in k] == pytest.approx([50 + 40 * carpan, 100 * carpan, 730 * carpan])
