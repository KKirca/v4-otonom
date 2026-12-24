"""Adim 8: senaryo ozeti, dosyasi olmayan katmanlari bildirir (internetsiz, sahte sehir)."""
import json
import os

import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio")

from dr.katmanlar import FAY_DOSYASI, SIVILASMA_DOSYASI
from tests.conftest import ADIM, N, X0, Y0, _geri


def _fay_yaz():
    """Sehri ortadan kesen kirik cizgisi."""
    x = X0 + 2.5 * ADIM
    os.makedirs(os.path.dirname(FAY_DOSYASI))
    with open(FAY_DOSYASI, "w") as f:
        json.dump({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {}, "geometry": {
                "type": "LineString", "coordinates": [_geri(x, Y0 - 50), _geri(x, Y0 + N * ADIM)]}}]}, f)


def _sivilasma_yaz():
    """Butun sehirde 0.3 (esik 0.10'un ustunde)."""
    lon, lat = _geri(X0, Y0)
    os.makedirs(os.path.dirname(SIVILASMA_DOSYASI))
    with rasterio.open(SIVILASMA_DOSYASI, "w", driver="GTiff", height=10, width=10, count=1, dtype="float32",
                       crs="EPSG:4326",
                       transform=rasterio.transform.from_origin(lon - 0.05, lat + 0.05, 0.01, 0.01)) as r:
        r.write(np.full((10, 10), 0.3, dtype="float32"), 1)


def test_dosyalar_yokken_iki_katman_da_eksik(sahte_senaryo):
    _, ozet = sahte_senaryo()
    assert ozet["eksik_katmanlar"] == ["fay", "sivilasma"]
    assert ozet["fay_kapali"] == 0 and ozet["sivilasma_gecikmeli"] == 0
    assert ozet["kapali"] > 0  # EMSR hasari yine uygulanir


def test_dosyalar_varken_liste_bos(sahte_senaryo):
    _fay_yaz()
    _sivilasma_yaz()
    _, ozet = sahte_senaryo()
    assert ozet["eksik_katmanlar"] == []
    assert ozet["fay_kapali"] > 0 and ozet["sivilasma_gecikmeli"] > 0  # katmanlar gercekten uygulandi


def test_yalniz_eksik_olan_yazilir(sahte_senaryo):
    _fay_yaz()
    assert sahte_senaryo()[1]["eksik_katmanlar"] == ["sivilasma"]


def test_istenmeyen_katman_eksik_sayilmaz(sahte_senaryo):
    assert sahte_senaryo(fay=False)[1]["eksik_katmanlar"] == ["sivilasma"]
    assert sahte_senaryo(fay=False, sivilasma=False)[1]["eksik_katmanlar"] == []


def test_varsayilan_sivilasma_carpani_ve_fay_yaricapi(sahte_senaryo):
    """Web'in kullandigi varsayilanlar: gecikme 1,0 x uzunluk, fay 20 m (K-6, K-7)."""
    import inspect
    from dr.senaryo import senaryo_kur
    p = inspect.signature(senaryo_kur).parameters
    assert (p["fay_R"].default, p["sivilasma_esik"].default, p["sivilasma_carpan"].default) == (20.0, 0.10, 1.0)
    _sivilasma_yaz()
    G, _ = sahte_senaryo()
    d = [x for *_, x in G.edges(data=True) if not x.get("closed")]
    assert d and all(x["delay"] == pytest.approx(x["length"]) for x in d)
