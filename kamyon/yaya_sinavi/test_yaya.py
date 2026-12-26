"""Yaya duzeneginin kendi testleri.   ./py -m pytest -q yaya_sinavi/test_yaya.py"""
import sys
import numpy as np
import pytest
from yaya_sinavi import kos as K, senaryo as Y


@pytest.mark.parametrize("tur", Y.TURLER)
def test_senaryo_tohumdan_ayni_cikar(tur):
    a, b = Y.yap(tur, 91), Y.yap(tur, 91)
    assert a[0]["A"] == b[0]["A"] and [e[0].wkt for e in a[0]["E"]] == [e[0].wkt for e in b[0]["E"]]
    assert len(a[1]["insan"]) == {"art_arda3": 3, "geri_giderken": 0}.get(tur, 0 if tur.startswith("yatan") else 1)
    if tur.startswith("yatan"):
        assert abs(a[1]["yatan"].area - 0.85) < 1e-6 and [e[1] for e in a[0]["E"] if e[2] == "yatan"] == [int(tur[5:]) / 100]


def test_yaya_duran_kamyona_yurumez_giden_kamyona_yurur():
    g = Y.Polygon(Y.C.dik(0, 0, 0))
    for hiz, degdi in ((0.0, False), (3.0, True)):
        q = Y.Insan([(2, 4, 0), (2, -4, 1.4)], 0.35, 1.7, None)
        q.sure = 0.0
        for _ in range(80):
            q.ilerle(g, hiz)
        assert g.intersects(q.sekil()) == degdi or q.bitti == degdi


@pytest.mark.parametrize("tur", ["kosan_yetiskin", "yatan45"])
def test_insani_gormeyen_surucu_carpar(tur):
    """Hakemin denetimi: insan noktalari silinince carpma yakalanmali."""
    r, _ = K.tek((tur, 90, "KOR"))
    assert r["carpti"] and r["temas"] == "ön" and not r["durulamaz"]


def test_final_tohumu_kazara_kosulmaz(monkeypatch):
    for ek in (["--ilk", "70000"], ["--ilk", "95", "--adet", "10"]):
        monkeypatch.setattr(sys, "argv", ["kos", *ek])
        with pytest.raises(SystemExit):
            K.main()
