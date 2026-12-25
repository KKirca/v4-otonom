"""dr.bina_maske: bina haritasiyla maskeleme (internetsiz, sahte poligonlar)."""
import json

import numpy as np
import pytest
from rasterio.transform import from_origin
from shapely.geometry import box

from dr import bina_maske as B

PX = 0.5
X0, Y0 = 300000.0, 4100000.0
TR = from_origin(X0, Y0, PX, PX)  # 100x100 px = 50 m x 50 m
SHAPE = (100, 100)


def gdf(*geoms):
    import geopandas as gpd
    return gpd.GeoDataFrame(geometry=list(geoms), crs=B.CRS)


def kare(c0, r0, c1, r1):
    """Piksel sutun/satir sinirlarindan UTM kutusu (c1, r1 haric)."""
    return box(X0 + c0 * PX, Y0 - r1 * PX, X0 + c1 * PX, Y0 - r0 * PX)


def test_maske_pay0_poligon_ici():
    m = B.maske(gdf(kare(10, 20, 30, 40)), TR, SHAPE)
    assert m.sum() == 20 * 20 and m[20:40, 10:30].all() and not m[19, 15] and not m[25, 30]


def test_pay_metre_cinsinden_genisletir():
    m0 = B.maske(gdf(kare(40, 40, 60, 60)), TR, SHAPE, 0)
    m3 = B.maske(gdf(kare(40, 40, 60, 60)), TR, SHAPE, 3.0)  # 3 m = 6 px
    assert m3[40:60, 34:66].all() and m3[34:66, 50].all()
    assert not m3[50, 32] and not m3[32, 50]
    assert m3.sum() > m0.sum()


def test_karo_disindaki_poligon_ve_bos_harita():
    uzak = kare(500, 500, 520, 520)
    assert B.maske(gdf(uzak), TR, SHAPE, 5).sum() == 0
    assert B.maske(gdf(), TR, SHAPE).sum() == 0


def test_kimlik_raster_sira_numarasi():
    k = B.kimlik_raster(gdf(kare(0, 0, 10, 10), kare(50, 50, 60, 60)), TR, SHAPE)
    assert k[5, 5] == 1 and k[55, 55] == 2 and k[30, 30] == 0


def test_uygula_harita_disini_sifirlar():
    p = np.full(SHAPE, 0.9, np.float32)
    m = np.zeros(SHAPE, bool); m[:10] = True
    q = B.uygula(p, m)
    assert q.dtype == np.float32 and (q[:10] == 0.9).all() and (q[10:] == 0).all()


def test_bright_maske_disk():
    e = np.zeros(SHAPE, np.uint8); e[50, 50] = 3
    assert B.bright_maske(e, 0).sum() == 1
    m = B.bright_maske(e, 2.0, piksel_m=PX)  # 4 px yaricap
    assert m[50, 46] and m[46, 50] and not m[46, 46] and not m[50, 45]


def test_bina_ortusme_ve_kimlik():
    e = np.zeros(SHAPE, np.uint8)
    e[10:20, 10:20] = 3          # bina 1: tamami haritada
    e[60:70, 60:80] = 1          # bina 2: yarisi haritada
    harita = gdf(kare(10, 10, 20, 20), kare(60, 60, 70, 70))
    k = B.kimlik_raster(harita, TR, SHAPE)
    o = B.bina_ortusme(e, np.ones(SHAPE, bool), k > 0, k)
    assert o.shape == (2, 7)
    assert list(o[:, 0]) == [3, 1] and np.allclose(o[:, 3], [1.0, 0.5])
    assert list(o[:, 6]) == [1, 2] and np.allclose(o[0, 4:6], [14.5, 14.5])


def test_kayma_capraz_korelasyon_yonu():
    e = np.zeros((200, 200), np.uint8)
    e[50:100, 40:90] = 1; e[130:160, 120:180] = 1
    h = np.zeros((200, 200), bool)
    h[55:105, 43:93] = True; h[135:165, 123:183] = True  # harita 5 px guneyde, 3 px doguda
    assert B.kayma(e, h, maks_px=10, en_az_px=100) == (5, 3)
    assert B.kayma(e, np.zeros_like(h), en_az_px=100) is None


def test_harita_oku_projeksiyon(tmp_path):
    fc = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": {
        "type": "Polygon", "coordinates": [[[36.63, 37.02], [36.6301, 37.02], [36.6301, 37.0201], [36.63, 37.0201],
                                            [36.63, 37.02]]]}}]}
    (tmp_path / "h.geojson").write_text(json.dumps(fc))
    g = B.harita_oku(tmp_path / "h.geojson")
    assert str(g.crs) == B.CRS and len(g) == 1
    assert g.geometry.iloc[0].area == pytest.approx(8.9 * 11.1, rel=0.1)  # ~9 m x 11 m


def test_osm_geojson_way_ve_relation():
    from scripts.bina_haritalari import osm_geojson, osm_sorgu, quadkey
    js = {"elements": [
        {"type": "way", "id": 1, "geometry": [{"lon": 0, "lat": 0}, {"lon": 1, "lat": 0}, {"lon": 1, "lat": 1},
                                              {"lon": 0, "lat": 0}]},
        {"type": "way", "id": 2, "geometry": [{"lon": 0, "lat": 0}, {"lon": 1, "lat": 0}]},  # acik: atilir
        {"type": "relation", "id": 3, "members": [{"role": "outer", "geometry": [
            {"lon": 2, "lat": 2}, {"lon": 3, "lat": 2}, {"lon": 3, "lat": 3}, {"lon": 2, "lat": 2}]},
            {"role": "inner", "geometry": [{"lon": 2.1, "lat": 2.1}]}]}]}
    fc = osm_geojson(js)
    assert [f["properties"]["osm"] for f in fc["features"]] == ["w1", "r3"]
    assert '[date:"2023-02-05T00:00:00Z"]' in osm_sorgu((36.6, 37.0, 36.7, 37.1), "2023-02-05T00:00:00Z")
    assert "date" not in osm_sorgu((36.6, 37.0, 36.7, 37.1))
    assert quadkey(37.02, 36.63) == "122110322"  # Islahiye (Microsoft dataset-links.csv'de Turkiye)
