"""Bu depoda bulunmayan veri isteyen testler, veri yoksa atlanir (neden README.md'de yazar)."""
import os
import pytest
from beyin.haritalar import KOK

CEVIRICI = pytest.mark.skipif(not os.path.exists(os.path.join(KOK, "hazir_kod", "osm_xodr.py")) or not os.path.isdir(os.path.join(KOK, "veri", "afet-rota", "cache")), reason="OSM ham verisi ve cevirici bu depoda yok")
ISARET = pytest.mark.skipif(not os.path.exists(os.path.join(KOK, "veri", "afet-rota", "data", "model_isaret", "maras.geojson")), reason="hasar modelinin isaretleri bu depoda yok")
