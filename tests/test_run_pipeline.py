"""K-18: run_pipeline varsayilani temiz model + Microsoft; eski model yalniz acikca istenince (internetsiz, modelsiz)."""
import sys

import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio")

from dr import model_isaret as M
from scripts import run_pipeline as P
from tests.conftest import ADIM, CRS, X0, Y0, _geri, sahte_sehir


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    G, A, B = sahte_sehir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(P, "load_graph", lambda *a, **k: G)
    monkeypatch.setitem(sys.modules, "dr.infer", None)  # eski model yolu acilirsa ImportError
    with rasterio.open("g.tif", "w", driver="GTiff", height=60, width=60, count=3, dtype="uint8", crs=CRS,
                       transform=rasterio.transform.from_origin(X0 - 50, Y0 + 550, 10, 10)) as r:
        r.write(np.full((3, 60, 60), 90, "uint8"))
    return G, A, B


def test_varsayilan_isaret_dosyasini_kullanir(ortam):
    from shapely.geometry import Point
    from shapely.ops import transform
    G, A, B = ortam
    bina = [transform(_geri, Point(X0 + 2.5 * ADIM, Y0 + k * ADIM).buffer(12)) for k in (2, 4)]
    M.yaz(M.dosya("s"), bina, [0.9, 0.55], 0.6)
    img, prob, G2, yol, *_ = P.run("g.tif", None, A, B, isaret="s")
    assert G2[14][15][0]["neden"] == "model" and G2[26][27][0]["uncertain"] and not G2[26][27][0].get("closed")
    assert yol and np.unique(prob).tolist() == pytest.approx([0, 0.55, 1])


def test_varsayilan_kural_s7_belirsiz_rotayi_ve_engeli_yazar(ortam, monkeypatch, capsys):
    """Ilk sutundaki yatay sokaklar: bina yola 14 m -> S7'de belirsiz, 25m'de kapali."""
    from shapely.geometry import Point
    from shapely.ops import transform
    G, A, B = ortam
    monkeypatch.setattr(P, "load_graph", lambda *a, **k: G.copy())
    bina = [transform(_geri, Point(X0 + 50, Y0 + k * ADIM + 19).buffer(5)) for k in range(6)]
    M.yaz(M.dosya("s"), bina, [0.9] * 6, 0.6)
    P.run("g.tif", None, A, B, isaret="s")
    c = capsys.readouterr().out
    assert "kurali: S7" in c and "kapanan: 0 | belirsiz: 12" in c and "100 m belirsiz yoldan" in c and "acik sayilmaz" in c
    P.run("g.tif", None, A, B, isaret="s", kural="25m")
    c = capsys.readouterr().out
    assert "kurali: 25m" in c and "kapanan: 12" in c and "ACIK ROTA YOK" in c and "Engel 1: Model: yıkık bina işareti, 100 m" in c


def test_harita_yoksa_eski_modele_dusmez(ortam):
    _, A, B = ortam
    with pytest.raises(SystemExit, match="Microsoft bina haritasi"):
        P.run("g.tif", None, A, B)


def test_isaret_dosyasi_yoksa_acik_hata(ortam):
    _, A, B = ortam
    with pytest.raises(SystemExit, match="isaret dosyasi yok"):
        P.run("g.tif", None, A, B, isaret="yok")


def test_oncesi_goruntu_eski_model_ister(ortam):
    _, A, B = ortam
    with pytest.raises(SystemExit, match="--model eski"):
        P.run("g.tif", None, A, B, pre_path="g.tif", isaret="s")


def test_eski_model_yalniz_istenince(ortam, monkeypatch):
    _, A, B = ortam
    cagri = []
    monkeypatch.setattr(P, "eski_model", lambda G, img, *a, **k: (cagri.append(1), (np.zeros(img.shape[:2]), 0, 0))[1])
    P.run("g.tif", None, A, B, model="eski")
    assert cagri == [1]


# ---- hazir isaret dosyasinin ustune sessizce yazilmaz (docs/DENETIM_K18.md)
@pytest.fixture
def sahte_model(ortam, monkeypatch):
    """Modelin yerine gecen sahte uretim; dosyayi gercek yazma islevi yazar."""
    import types
    from shapely.geometry import Point
    from shapely.ops import transform
    from scripts import model_isaret as U
    M.yaz(M.dosya("g"), [], [], 0.6, {"kaynak": "hazir"})
    cagri = []

    def goruntu(image, harita, saha, kayma=(0.0, 0.0), uzerine_yaz=False):
        cagri.append(saha)
        M.yaz(M.dosya(saha), [transform(_geri, Point(X0 + 50, Y0).buffer(5))], [0.9], 0.6, {"kaynak": "model"}, uzerine_yaz)
    monkeypatch.setattr(U, "goruntu", goruntu)
    monkeypatch.setitem(sys.modules, "segmentation_models_pytorch", types.ModuleType("smp"))
    return cagri


def test_var_olan_isaret_dosyasi_degismez_model_calismaz(ortam, sahte_model):
    _, A, B = ortam
    once = M.dosya("g").read_bytes()
    with pytest.raises(SystemExit, match="zaten var.*--uzerine-yaz.*--isaret g"):
        P.run("g.tif", None, A, B, harita="ms.geojson")
    assert M.dosya("g").read_bytes() == once and sahte_model == []


def test_acik_secenekle_degisir(ortam, sahte_model):
    _, A, B = ortam
    P.run("g.tif", None, A, B, harita="ms.geojson", uzerine_yaz=True)
    assert '"kaynak": "model"' in M.dosya("g").read_text() and sahte_model == ["g"]


def test_dosya_yoksa_secenek_gerekmez(ortam, sahte_model):
    _, A, B = ortam
    M.dosya("g").unlink()
    P.run("g.tif", None, A, B, harita="ms.geojson")
    assert M.dosya("g").exists()
