"""K-18: model isareti dosyasi -> yol agi (internetsiz, modelsiz; sahte 6x6 sehir)."""
import json

import pytest
from shapely.geometry import Point

from dr import model_isaret as M
from dr.routing import edge_cost, shortest_route
from tests.conftest import ADIM, X0, Y0, _geri, sahte_sehir

T = 0.60
YOL = (X0 + 2.5 * ADIM, Y0 + 2 * ADIM)   # 14-15 kavsaklari arasindaki sokagin ortasi


def _isaret(*olasiliklar, yer=YOL, T=T, yol="x.geojson"):
    """yer'de 5 m yaricapli binalar (EPSG:4326), dosyaya yazilip geri okunur."""
    from shapely.ops import transform
    b = transform(_geri, Point(*yer).buffer(5))
    M.yaz(yol, [b] * len(olasiliklar), olasiliklar, T)
    return M.oku(yol, "EPSG:32637")


@pytest.fixture(autouse=True)
def _bos_klasor(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def _kenar(G):
    return G[14][15][0], G[15][14][0]


def test_cok_emin_isaret_yolu_kapatir():
    G, _, _ = sahte_sehir()
    assert M.uygula(G, _isaret(0.9)) == (2, 0)  # cift yonlu sokagin iki kenari
    for d in _kenar(G):
        assert d["closed"] and d["neden"] == "model" and "uncertain" not in d and "delay" not in d
    assert edge_cost(14, 15, G[14][15]) is None


def test_emin_olmayan_isaret_kapatmaz_belirsiz_yapar():
    G, _, _ = sahte_sehir()
    assert M.uygula(G, _isaret(0.55)) == (0, 2)
    for d in _kenar(G):
        assert not d.get("closed") and d["uncertain"] and d["delay"] == 50.0
    assert edge_cost(14, 15, G[14][15]) == pytest.approx(150)


@pytest.mark.parametrize("p,beklenen", [(0.4999, None), (0.5, "belirsiz"), (0.5999, "belirsiz"), (0.60, "kapat"), (0.61, "kapat")])
def test_T_sinirinin_iki_yani(p, beklenen):
    assert M.seviye(p, T) == beklenen
    G, _, _ = sahte_sehir()
    kap, bel = M.uygula(G, _isaret(p))
    assert (kap > 0, bel > 0) == (beklenen == "kapat", beklenen == "belirsiz")


def test_T_yoksa_model_yol_kapatmaz():
    G, _, _ = sahte_sehir()
    assert M.uygula(G, _isaret(0.99, T=None)) == (0, 2)


def test_gecikme_iki_kez_eklenmez():
    G, _, _ = sahte_sehir()
    M.uygula(G, _isaret(0.55, 0.52, 0.58))  # ayni sokakta uc bina
    assert _kenar(G)[0]["delay"] == 50.0


def test_emsr_gecikmesine_model_gecikmesi_eklenmez():
    G, _, _ = sahte_sehir()
    for d in _kenar(G):
        d["delay"] = 100.0  # EMSR Damaged
    M.uygula(G, _isaret(0.55))
    assert _kenar(G)[0]["delay"] == 100.0 and _kenar(G)[0]["uncertain"]


def test_kapali_belirsizden_once_gelir():
    G, _, _ = sahte_sehir()
    assert M.uygula(G, _isaret(0.9, 0.55)) == (2, 0)
    d = _kenar(G)[0]
    assert d["closed"] and "uncertain" not in d and "delay" not in d


def test_onceden_kapali_yolun_nedeni_degismez():
    G, _, _ = sahte_sehir()
    for d in _kenar(G):
        d["closed"], d["neden"] = True, "hasar"
    assert M.uygula(G, _isaret(0.9)) == (0, 0) and _kenar(G)[0]["neden"] == "hasar"


def test_uzak_bina_etkilemez():
    G, _, _ = sahte_sehir()
    assert M.uygula(G, _isaret(0.9, 0.55, yer=(X0 + 250, Y0 + 250))) == (0, 0)  # blok ortasi, yola 45 m


def test_dosyada_esik_alti_bina_yok_ve_bilgi_var():
    _isaret(0.2, 0.55, 0.9)
    js = json.loads(open("x.geojson", encoding="utf-8").read())
    assert [f["properties"] for f in js["features"]] == [{"olasilik": 0.55, "seviye": "belirsiz"}, {"olasilik": 0.9, "seviye": "kapat"}]
    assert js["bilgi"]["T"] == T


# ---- T secimi (yalniz kural; sayilar uydurma ornek)
def _T(yikik, saglam):
    return M.esik_sec(M.esik_tablosu(yikik + saglam, [3] * len(yikik) + [1] * len(saglam)))


def test_esik_en_dusuk_uygun_T():
    assert _T([0.62] * 16, [0.52] * 9 + [0.62] * 4) == 0.55   # 16/20 = %80, 0,50'de 16/29
    assert _T([0.62] * 15, [0.62] * 4) is None                 # %78,9
    assert _T([0.97] * 9, []) is None                          # 10'dan az yikik
    assert _T([0.97] * 10, []) == 0.50


def test_hasarli_ve_etiketsiz_bina_sayilmaz():
    s = M.esik_tablosu([0.9, 0.9, 0.9], [3, 2, -1])[0]
    assert s[1:3] == (1, 0)


# ---- senaryo
@pytest.fixture
def maras(monkeypatch, sahte_senaryo):
    from dr import senaryo
    G, A, B = sahte_sehir()
    monkeypatch.setattr(senaryo, "saha_grafi", lambda aoi, tarih=None: (G.copy(), (0, 0, 1, 1), A, B))
    for ad in ("kutu_ve_noktalar", "hasar_bloklari"):  # EMSR'siz saha EMSR dosyasi aramaz
        monkeypatch.setattr(senaryo, ad, lambda *a, **k: pytest.fail("EMSR okundu"))
    return lambda **k: senaryo.senaryo_kur("MARAS_MODEL", **k)


def test_emsr_siz_saha_ve_ayri_renk_sinifi(maras):
    from dr.senaryo import katman_geojson
    _isaret(0.9, yol=M.dosya("maras"))
    G, o = maras()
    assert (o["model_kapali"], o["model_belirsiz"], o["kapali"]) == (2, 0, 2) and o["model"] and "model" not in o["eksik_katmanlar"]
    f = katman_geojson(G)["features"]
    assert [x["properties"]["sinif"] for x in f] == ["model"] and f[0]["properties"]["neden"] == "model"


def test_dosya_yoksa_eksik_katman(maras):
    G, o = maras()
    assert "model" in o["eksik_katmanlar"] and o["model_kapali"] == 0
    assert shortest_route(G, G.graph["varsayilan_A"], G.graph["varsayilan_B"])[0]


def test_emsr_sahasinda_model_istenirse_ikisi_birlikte(sahte_senaryo):
    _isaret(0.9, yer=(X0 + 2.5 * ADIM, Y0 + 4 * ADIM), yol=M.dosya("deneme"))
    o0, o1 = sahte_senaryo()[1], sahte_senaryo(model="deneme")[1]
    assert not o0["model"] and o0["model_kapali"] == 0
    assert o1["model_kapali"] == 2 and o1["kapali"] == o0["kapali"] + 2


def test_acik_rota_yoksa_temizleme_rotasi():
    """Model A'nin iki cikisini da kapatirsa var olan temizleme rotasi calisir."""
    from dr.routing import clearing_route
    G, A, B = sahte_sehir()
    M.uygula(G, _isaret(0.9, yer=(X0, Y0)))
    assert shortest_route(G, A, B)[0] is None
    yol, temizle = clearing_route(G, A, B)
    assert yol and len(temizle) == 1


# ---- rota etkisi olcumunun araclari
def test_rota_etkisi_sahte_sehirde():
    from shapely.ops import unary_union
    from scripts import model_rota_etkisi as E
    G, _, _ = sahte_sehir()
    E.yakin_m(G, unary_union([Point(*YOL).buffer(25)]))
    assert G[14][15][0]["yikik_m"] == pytest.approx(50, abs=0.1) and G[0][1][0]["yikik_m"] == 0
    H = G.copy()
    M.uygula(H, _isaret(0.9))
    A = E.karsilastir(G, H, [(14, 15), (0, 1)])
    assert A[0, 0].tolist() == pytest.approx([100, 50], abs=0.1) and A[0, 1].tolist() == [300, 0]
    assert A[1, :, 0].tolist() == [100] * 3
    H[14][15][0]["osmid"] = H[15][14][0]["osmid"] = 7  # OSM'de cift yonlu yolun kimligi ayni
    assert len(E.yollar(H, lambda d: d.get("neden") == "model")) == 1  # cift yonlu yol bir kez
    assert E.ciftler(G) == E.ciftler(G) and len(E.ciftler(G)) == 1000
    assert "%100,0" in E.rapor(A, H)
