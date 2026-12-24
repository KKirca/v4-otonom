"""Kahramanmaras S7 olcum betigi YALNIZ sahte veriyle denenir; gercek olcum burada calismaz."""
import json

import pytest

from dr import senaryo
from scripts import maras_s7_olc as O
from tests.conftest import X0, Y0, sahte_sehir
from tests.test_s7 import KUTU, bina


@pytest.fixture
def sahte(monkeypatch, tmp_path):
    (tmp_path / "logs").mkdir()
    (tmp_path / "KARARLAR.md").write_text("K-18 | x\n\nK-19 | sahte karar\n", encoding="utf-8")
    G = sahte_sehir()[0]
    for u, v, d in G.edges(data=True):
        d["osmid"] = (min(u, v), max(u, v))  # gidis ve donus ayni yol (OSM'deki gibi)
    senaryo.saha_disi_isaretle(G, KUTU)
    isaret = {"kapat": [bina(50, 10), bina(150, 119), bina(250, 225)], "belirsiz": []}
    monkeypatch.setattr(O, "yukle", lambda: (sahte_sehir()[0], G, isaret, [bina(50, 12)]))
    return tmp_path


def test_izin(tmp_path, monkeypatch):
    monkeypatch.setattr(O, "yukle", lambda: pytest.fail("izinsiz veri yuklenmemeli"))
    (tmp_path / "KARARLAR.md").write_text("K-18 | x\nTaslakta K-19 | gecer\n", encoding="utf-8")
    for argv in ([], ["--onay", "K-18"], ["--onay", "K-19"]):  # sonuncu: karar henuz yazilmamis
        with pytest.raises(SystemExit, match="REDDEDILDI"):
            O.main(argv, tmp_path)


def test_sahte_veriyle_uctan_uca_ve_bir_kez(sahte, capsys):
    O.main(["--onay", "K-19"], sahte)
    metin = capsys.readouterr().out
    S = json.loads((sahte / "logs/maras_s7_olcum.json").read_text())["kural"]
    assert list(S) == ["25m", "S7"]
    for s in S.values():
        assert s["cift"] == 1000 == s["tam_acik"] + s["belirsizden"] + s["rotasiz"]
        assert 0 < s["tam_acik_disaridan"] <= s["disaridan"] and s["yol"] == 60
    # 25 m: uc bina uc sokagi kapatir. S7: 5 m'deki kapatir, 14 m'deki belirsiz, 20 m'deki dokunmaz
    assert (S["25m"]["kapanan"], S["25m"]["belirsiz_yol"], S["25m"]["belirsizden"]) == (3, 0, 0)
    assert (S["S7"]["kapanan"], S["S7"]["belirsiz_yol"]) == (1, 1) and S["S7"]["kapanan_yikik_yakin"] == S["25m"]["kapanan_yikik_yakin"] == 1
    assert "kuralı değiştirmez" in metin and "Belirsiz yoldan geçen rota" in metin and metin.strip() == (sahte / "logs/maras_s7_olcum.md").read_text().strip()
    with pytest.raises(SystemExit, match="zaten"):
        O.main(["--onay", "K-19"], sahte)


def test_uc_durum_ayri_sayilir():
    """Tek hat: 0-1-2-3. Ortadaki sokak belirsiz, sondaki kapali."""
    import networkx as nx
    from shapely.geometry import LineString
    G = nx.MultiDiGraph(crs="EPSG:32637")
    for i in range(4):
        G.add_node(i, x=X0 + 100 * i, y=Y0)
    for i in range(3):
        for u, v in ((i, i + 1), (i + 1, i)):
            G.add_edge(u, v, key=0, length=100.0, osmid=i, saha_disi=i == 0, geometry=LineString([(X0 + 100 * u, Y0), (X0 + 100 * v, Y0)]))
    S = O.olc(G, {"kapat": [bina(150, 19), bina(250, 10)], "belirsiz": []}, [], [(0, 1), (0, 2), (0, 3)])
    s = S["S7"]
    assert (s["tam_acik"], s["belirsizden"], s["rotasiz"], s["disaridan"], s["tam_acik_disaridan"]) == (1, 1, 1, 2, 1)
    assert s["kapanan_yikik_yakin"] == 0 and S["25m"]["rotasiz"] == 2 and s["ortak"] == 1 and s["uzama_m"] == 0


def test_yukle_dogru_saha_ve_ayni_ciftler(monkeypatch):
    """Yukleyicinin baglantilari, sahte fonksiyonlarla: Kahramanmaras kutusu, 1 km pay, 2023-02-05."""
    from scripts import model_rota_etkisi as R
    G, cagri = sahte_sehir()[0], []
    monkeypatch.setattr(senaryo, "load_graph", lambda *k, tarih=None: cagri.append((k, tarih)) or G.copy())
    monkeypatch.setattr(R, "yikik_binalar", lambda alan: [alan])
    monkeypatch.setattr(O.M, "oku", lambda yol, crs: {"yol": yol.name})
    dar, genis, isaret, (alan,) = O.yukle()
    x0, y0, x1, y1 = senaryo.saha_kutulari("MARAS_MODEL")[1]
    assert cagri[0] == (senaryo.MODEL_SAHALARI["MARAS_MODEL"]["kutu"], "2023-02-05") and cagri[1][1] == "2023-02-05"
    assert cagri[1][0][0] < cagri[0][0][0] and isaret == {"yol": "maras.geojson"} and all(d["saha_disi"] for *_, d in genis.edges(data=True))
    assert alan.bounds == pytest.approx((x0 - 1000, y0 - 1000, x1 + 1000, y1 + 1000))
    assert (R.N, R.TOHUM, O.N, O.TOHUM) == (1000, 0, 1000, 0)
