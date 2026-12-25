"""Taze sinama (scripts/yol_taze.py): sayfa secimi, kor kontrol, Kuzey'in etiketi ve secim kurali."""
import re

import pytest

pytest.importorskip("shapely")
from scripts import yol_etiket as E
from scripts import yol_taze as T


def test_taze_secim_ilk_60_ile_ortusmez():
    a, b = E.oku("secim.csv"), E.oku("taze_secim.csv")
    anahtar = lambda r: (r["u"], r["v"], r["k"])
    assert len(b) == 181 and not {anahtar(r) for r in a} & {anahtar(r) for r in b}
    assert [int(r["no"]) for r in b] == list(range(101, 282))


def test_ikinci_bakis_karisik_ve_donuk():
    S = E.oku("taze_secim.csv")
    L = T.sira(2, S)
    assert sorted(r["no"] for _, r, _ in L) == [r["no"] for r in S] and [r["no"] for _, r, _ in L] != [r["no"] for r in S]
    assert all(d in (1, 2, 3) for *_, d in L)


def test_sayfa_listesi():
    e = T.etiket_oku()
    L = T.liste(e)
    say = lambda t: sum(e.get(n) == t for n in L)
    assert len(L) == len(set(L)) == 40 and L.count(T.ESKI_NO) == 1 and L == T.liste(e)
    assert say("kapali") == sum(x == "kapali" for x in e.values()) and say("acik") == 12 and 0 < say("kismen") + say("kararsiz") <= 12
    cok = {n: "kapali" for n in range(101, 181)}  # sigmayinca rastgele secilir, 48 yine kalir
    assert len(T.liste(cok)) == 40 and T.ESKI_NO in T.liste(cok)


def test_sayfa_kor_ve_internetsiz():
    s = T.sayfa_html(["QUJD"] * 3)
    assert not re.search(r"https?://|parça \d|yapay|S7|kararsiz|taze", s)
    assert "yol_kontrol_2_cevap.csv" in s and 'getItem("yol_kontrol_2")' in s and 'setItem("yol_kontrol_2"' in s
    assert "en kötü noktaya" in s and "enkaz yola taşmış" not in s and "__RESIMLER__" not in s


def test_kuzeyin_cevabi_yerine_gecer_48_karismaz():
    e = T.etiket_oku()
    L = T.liste(e)
    cevap = {i + 1: "gorunmuyor" if i == 0 else "kapali" for i in range(40)}
    if L[0] == T.ESKI_NO:
        cevap = {**cevap, 1: "kapali", 2: "gorunmuyor"}
    yeni, V, eski = T.isle(e, cevap)
    assert eski == "kapali" and T.ESKI_NO not in yeni and T.ESKI_NO not in V and len(yeni) == 181
    assert sorted(V.values()) == ["kapali"] * 38 + ["kararsiz"]
    assert all(yeni[n] == V.get(n, e[n]) for n in e)
    with pytest.raises(SystemExit):
        T.isle(e, {1: "kapali"})


def test_bos_csv_gecici_sonuc_gibi_yazilmaz():
    pytest.importorskip("rasterio")
    with pytest.raises(SystemExit):
        T.hesapla({})


def test_belirsizlik_agirligi():
    """10 acik parcanin 2'si kontrol edildi, biri kapali cikti: 5 kapali tahmin edilir. Kapali sinif tam kontrol edildi."""
    e = {**{i: "acik" for i in range(10)}, 20: "kapali"}
    D = {s: {i: "kapali" if i == 20 or s == "S1-15" else "" for i in e} for s in ("S1-15", "S7")}
    b, pay = T.belirsizlik(e, {0: "acik", 1: "kapali", 20: "kapali"}, D, n=200)
    assert b["S7"]["kapali"][0] == 6 and b["S7"]["kapali"][1:] == (1, 11)
    assert b["S7"]["uyarisiz_kapali"][0] == 5 and b["S1-15"]["kapali_oran"] == (1, 1, 1) and b["S1-15"]["acik_oran"][0] == 1
    assert 0 < pay < 1


def test_ozet_ve_karar():
    e = {1: "kapali", 2: "kapali", 3: "acik", 4: "acik", 5: "kismen", 6: "kararsiz"}
    o = T.ozet({1: "kapali", 2: "", 3: "kapali", 4: "belirsiz", 5: "belirsiz", 6: "kapali"}, e)
    assert (o["kapali_kapatti"], o["kapali_belirsiz"], o["uyarisiz_kapali"], o["acik_kapatti"], o["acik_belirsiz"], o["kismen_belirsiz"]) == (1, 0, 1, 1, 1, 1)
    k = lambda u, a, kk=8: {"uyarisiz_kapali": u, "acik_kapatti": a, "kapali": 10, "kapali_kapatti": kk}
    assert T.karar({"S7": k(0, 0, 7), "S1-15": k(0, 9, 10)}) == "S1-15"  # ek sart: %70 yetmez, %80 yeter
    assert not T.sart80({"kapali": 0, "kapali_kapatti": 0})
    assert T.karar({"S7": k(1, 3), "S1-15": k(1, 4)}) == "S7"
    assert T.karar({"S7": k(1, 4), "S1-15": k(1, 4)}) == "S1-15"   # esitlikte S1
    assert T.karar({"S7": k(2, 0), "S1-15": k(1, 9)}) == "S1-15"   # daha cok uyarisiz kapali
