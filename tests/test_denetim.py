"""K-18 bagimsiz denetimi (2026-12-24): kucuk bozmalarin kactigi yerler ve bulunan iki hata."""
import json
import re
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import LineString, Point
from shapely.ops import transform

from dr import model_isaret as M
from dr import senaryo
from tests.conftest import ADIM, CRS, X0, Y0, _geri, sahte_sehir

KOK = Path(__file__).resolve().parents[1]


def _bina(x, y, r=5):
    return transform(_geri, Point(x, y).buffer(r))


def _yaz(ad, *binalar, p=(0.9,)):
    M.yaz(M.dosya(ad), list(binalar), list(p), 0.6)


# ---- 25 m siniri: yolun 24 m ve 30 m uzagindaki bina (5 m yaricap)
@pytest.mark.parametrize("uzaklik,kapanan", [(24, 2), (26, 0)])
def test_model_yaricapi_25_m(tmp_path, monkeypatch, uzaklik, kapanan):
    monkeypatch.chdir(tmp_path)
    G, A, B = sahte_sehir()
    _yaz("maras", _bina(X0 + 250, Y0 + 200 + 5 + uzaklik))
    g = M.oku(M.dosya("maras"), CRS)
    assert M.uygula(G.copy(), g, kural="25m")[0] == kapanan
    monkeypatch.setattr(senaryo, "saha_grafi", lambda aoi, tarih=None: (G.copy(), (0, 0, 1, 1), A, B))
    assert senaryo.senaryo_kur("MARAS_MODEL", kural="25m")[1]["model_kapali"] == kapanan


def test_maras_kutusu_ornek_noktalari_icerir(monkeypatch):
    """Kutu 1 km'lik goruntu karesi: BRIGHT'taki MARAS sahasi (scripts.son_olcum) ile ayni yer, boyu 0,9-1,1 km."""
    from pyproj import Transformer
    W, S, E, N = senaryo.MODEL_SAHALARI["MARAS_MODEL"]["kutu"]
    x0, y0, x1, y1 = Transformer.from_crs("EPSG:4326", CRS, always_xy=True).transform_bounds(W, S, E, N)
    assert 900 < x1 - x0 < 1100 and 900 < y1 - y0 < 1100
    monkeypatch.setattr(senaryo, "load_graph", lambda *k, **_: k)
    _, kutu, A, B = senaryo.saha_grafi("MARAS_MODEL")
    assert kutu == (W, S, E, N) and S < A[0] < B[0] < N and W < A[1] < B[1] < E


def test_kapali_yol_gecikmeli_sayilmaz(sahte_senaryo, monkeypatch):
    from dr import belirsiz
    eski = senaryo.belirsiz_isaretle

    def isaretle(G, *a, **k):
        for *_, d in G.edges(data=True):
            if d.get("closed"):
                d["delay"] = 50.0
        return eski(G, *a, **k)
    monkeypatch.setattr(senaryo, "belirsiz_isaretle", isaretle)
    _, o = sahte_senaryo()
    assert o["kapali"] > 0 and o["gecikmeli"] == 0
    assert belirsiz.belirsiz_isaretle is eski


def test_nokta_bolgeden_1_km_uzaksa_reddedilir():
    from web.app import create_app
    G, A, B = sahte_sehir()
    c = create_app(lambda aoi, tarih: (G, {})).test_client()
    b = "{},{}".format(*B)
    assert c.get("/api/rota?a={},{}&b={}".format(A[0] - 0.005, A[1], b)).status_code == 200
    r = c.get("/api/rota?a={},{}&b={}".format(A[0] - 0.02, A[1], b))
    assert r.status_code == 400 and "dışında" in r.get_json()["hata"]


# ---- run_pipeline: ust uste binen isaretlerde "kapat" ustte; --R modele ulasir
def test_run_pipeline_R_ve_cizim_sirasi(tmp_path, monkeypatch):
    rasterio = pytest.importorskip("rasterio")
    from scripts import run_pipeline as P
    monkeypatch.chdir(tmp_path)
    G, A, B = sahte_sehir()
    monkeypatch.setattr(P, "load_graph", lambda *a, **k: G.copy())
    with rasterio.open("g.tif", "w", driver="GTiff", height=60, width=60, count=3, dtype="uint8", crs=CRS,
                       transform=rasterio.transform.from_origin(X0 - 50, Y0 + 550, 10, 10)) as r:
        r.write(np.full((3, 60, 60), 90, "uint8"))
    b = _bina(X0 + 250, Y0 + 230, 12)
    _yaz("s", b, b, p=(0.9, 0.55))  # yola 18 m
    _, prob, H, *_ = P.run("g.tif", None, A, B, isaret="s", R=25.0, kural="25m")
    assert H[14][15][0].get("closed") and np.unique(prob).tolist() == [0, 1]
    assert not P.run("g.tif", None, A, B, isaret="s", R=10.0, kural="25m")[2][14][15][0].get("closed")


# ---- scripts/model_isaret.py: hangi bina, hangi T, hangi model
@pytest.fixture
def uretim(tmp_path, monkeypatch):
    gpd = pytest.importorskip("geopandas")
    from scripts import model_isaret as U
    from scripts import son_olcum as S
    (tmp_path / "esik.json").write_text('{"T": 0.8}')
    monkeypatch.setattr(U, "ROOT", tmp_path)
    monkeypatch.setattr(U, "ESIK_DOSYASI", tmp_path / "esik.json")
    h = gpd.GeoDataFrame(geometry=[Point(X0 + 100 * i, Y0).buffer(5) for i in range(4)], crs=CRS)
    monkeypatch.setattr(S, "harita", lambda saha: h)
    np.savez(tmp_path / "b.npz", **{"temiz_seed1/maras_2023-02-11/p": np.array([0.95, 0.95, 0.7, 0.1]),
                                    "temiz_seed1/maras_2023-02-11/tam": np.array([False, True, True, True])})
    monkeypatch.setattr(S, "BINALAR", tmp_path / "b.npz")
    return U, S, h, tmp_path


def test_isaret_uretimi_dogru_bina_ve_T(uretim):
    U, _, _, kok = uretim
    assert U.maras() == {"kapat": 1, "belirsiz": 1}
    js = json.loads((kok / M.dosya("maras")).read_text())
    assert js["bilgi"]["T"] == 0.8 and js["bilgi"]["gorunen_bina"] == 3 and js["bilgi"]["model"] == "temiz_seed1"
    g = M.oku(kok / M.dosya("maras"), CRS)
    assert g["kapat"][0].centroid.x == pytest.approx(X0 + 100, abs=0.1)    # tamami gorunmeyen ilk bina atlandi
    assert g["belirsiz"][0].centroid.x == pytest.approx(X0 + 200, abs=0.1)


def test_uretim_var_olan_dosyayi_ancak_secenekle_degistirir(uretim, monkeypatch):
    U, S, _, kok = uretim
    yol = kok / M.dosya("maras")
    yol.parent.mkdir(parents=True)
    yol.write_text("hazir")
    monkeypatch.setattr(S, "model_yukle", lambda *a: pytest.fail("model calisti"))
    for komut in (["maras"], ["goruntu", "--image", "x.tif", "--harita", "h.geojson", "--saha", "maras"]):
        with pytest.raises(SystemExit, match="zaten var"):
            U.main(komut)
        assert yol.read_text() == "hazir"
    with pytest.raises(FileExistsError):
        M.yaz(yol, [], [], 0.6)
    assert yol.read_text() == "hazir"
    U.main(["maras", "--uzerine-yaz"])
    assert json.loads(yol.read_text())["bilgi"]["saha"] == "maras"


def test_bina_haritasi_degisirse_durur(uretim, monkeypatch):
    U, S, h, _ = uretim
    monkeypatch.setattr(S, "harita", lambda saha: h.iloc[:3])
    with pytest.raises(SystemExit, match="bina haritasi"):
        U.maras()


def test_sayfada_her_sinifin_rengi_farkli_ve_gosterimle_ayni():
    s = (KOK / "web/static/index.html").read_text(encoding="utf-8")
    renk = dict(re.findall(r"(\w+): '(#[0-9a-f]{6})'", re.search(r"const RENK = \{(.*?)\}", s).group(1)))
    assert set(renk) == {"kapali", "fay", "model", "gecikmeli", "belirsiz"} and len(set(renk.values())) == 5
    gosterim = {ad: r for r, ad in re.findall(r'border-color:(#[0-9a-f]{6})[^>]*></span>([^<]+)', s)}
    assert gosterim["Kapalı (model işareti, kesin değil)"] == renk["model"] and gosterim["Kapalı (yıkılmış bina)"] == renk["kapali"]


# ---- bulunan hatalar
def _paralel():
    """14-15 arasinda 100 m'lik belirsiz sokagin yaninda 120 m'lik emin sokak."""
    G, _, _ = sahte_sehir()
    a, b = G.nodes[14], G.nodes[15]
    ust = LineString([(a["x"], a["y"]), (a["x"] + 50, a["y"] + 33), (b["x"], b["y"])])
    G.add_edge(14, 15, key=1, length=120.0, geometry=ust, osmid=99)
    G[14][15][0]["uncertain"] = True
    f = lambda n: tuple(reversed(_geri(G.nodes[n]["x"], G.nodes[n]["y"])))
    return G, f(14), f(15)


def test_guvenli_rota_paralel_yolda_sectigi_yolu_bildirir():
    from dr.belirsiz import iki_rota
    from web.app import create_app
    G, a, b = _paralel()
    r = iki_rota(G, a, b)
    assert (r["en_kisa"][1]["uzunluk_m"], r["en_kisa"][1]["belirsiz_m"]) == (100, 100)
    assert (r["en_guvenli"][1]["uzunluk_m"], r["en_guvenli"][1]["belirsiz_m"], r["en_guvenli"][1]["gecikmeli_kenar"]) == (120, 0, 0)
    c = create_app(lambda aoi, tarih: (G, {})).test_client()
    js = c.get("/api/rota?a={},{}&b={},{}".format(*a, *b)).get_json()
    assert [len(js[x]["geometri"]["coordinates"]) for x in ("en_kisa", "en_guvenli")] == [2, 3]


def test_ayni_kavsaklar_arasindaki_ters_yonlu_ayri_yol_da_cizilir():
    G, _, _ = _paralel()
    for d in (G[14][15][1], G[15][14][0]):  # gidis 120 m'lik, donus 100 m'lik ayri yol
        d["closed"] = True
    f = [x["properties"]["uzunluk_m"] for x in senaryo.katman_geojson(G)["features"] if x["properties"]["sinif"] == "kapali"]
    assert sorted(f) == [100, 120]
