"""Adim 4: Fay kirigi katmani (internetsiz, sahte 6x6 sehir: kavsaklar arasi 100 m)."""
import json

from shapely.geometry import LineString

from dr.katmanlar import fay_cizgileri, fay_kapat, fay_mesafesi
from dr.routing import shortest_route
from tests.conftest import ADIM, CRS, N, X0, Y0, _geri, sahte_sehir

XF = X0 + 2.5 * ADIM  # 2. ve 3. sutun arasi (kavsaklara degmez)


def test_sehri_bolen_fay_rotayi_keser():
    G, A, B = sahte_sehir()
    fay = LineString([(XF, Y0 - 50), (XF, Y0 + N * ADIM + 50)])
    n = fay_kapat(G, [fay], R=20)
    assert n == 2 * N  # her satirda 1 sokak, iki yon
    assert all(d.get("fault") for _, _, d in G.edges(data=True) if d.get("closed"))
    assert shortest_route(G, A, B) == (None, None)


def test_yarim_fay_rotayi_uzatir():
    G, A, B = sahte_sehir()
    _, L0 = shortest_route(G, A, B)
    # Fay sadece alt 3 sirayi kesiyor -> arac ustten dolasir
    fay = LineString([(XF, Y0 - 50), (XF, Y0 + 2.5 * ADIM)])
    assert fay_kapat(G, [fay], R=20) == 2 * 3
    p, L = shortest_route(G, A, B)
    assert p is not None and L >= L0 - 1e-6


def test_zaten_kapali_kenar_fay_sayilmaz():
    G, _, _ = sahte_sehir()
    for _, _, d in G.edges(data=True):
        d["closed"] = True
    assert fay_kapat(G, [LineString([(XF, Y0 - 50), (XF, Y0 + 600)])], R=20) == 0


def test_uzak_fay_hicbir_yolu_kapatmaz_ve_mesafe_dogru():
    G, _, _ = sahte_sehir()
    fay = LineString([(X0 - 900, Y0), (X0 - 900, Y0 + 500)])
    assert fay_kapat(G, [fay], R=50) == 0
    assert abs(fay_mesafesi(G, [fay]) - 900) < 1e-6


def test_geojson_okunur_projeksiyon_ve_kirpma(tmp_path):
    G, _, _ = sahte_sehir()
    yakin = [_geri(XF, Y0 - 50), _geri(XF, Y0 + 600)]           # sehri kesen
    uzak = [_geri(X0 + 50000, Y0), _geri(X0 + 50000, Y0 + 500)]  # 50 km uzakta
    fc = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"earthquake": 7.8},
         "geometry": {"type": "LineString", "coordinates": [list(p) for p in c]}} for c in (yakin, uzak)]}
    f = tmp_path / "fay.geojson"
    f.write_text(json.dumps(fc))
    cizgi = fay_cizgileri(G, dosya=str(f))
    assert len(cizgi) == 1  # uzak cizgi kirpildi
    assert abs(cizgi[0].coords[0][0] - XF) < 0.5  # UTM'e dogru cevrildi (m)
    assert G.graph["crs"] == CRS


def test_20_m_kurali():
    """Bir sokaga paralel kirik: 19 m'de sokagi kapatir, 21 m'de kapatmaz (K-6). Varsayilan R de 20 m olmali."""
    for uzak, kapanan in ((19, 22), (21, 0)):
        G, _, _ = sahte_sehir()
        fay = LineString([(X0, Y0 - uzak), (X0 + 500, Y0 - uzak)])  # en alt sokagin guneyinde:
        # 5 yatay blok + ucu bu sokakta olan 6 dikey blok, ikiser yon = 22
        assert fay_kapat(G, [fay]) == kapanan
