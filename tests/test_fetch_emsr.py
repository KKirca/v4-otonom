"""Adim 3: Copernicus indirme modulu (internetsiz; HTTP sahte fonksiyonla taklit edilir)."""
import io
import zipfile

import pytest

from scripts import fetch_emsr as fe


class Cevap:
    def __init__(self, kod, js=None, icerik=b"", text=""):
        self.status_code, self._js, self.content, self.text = kod, js, icerik, text

    def json(self):
        return self._js


def test_kimlik_isteyen_aktivasyon_beklemeden_hata_verir():
    cagri = []
    with pytest.raises(fe.ErisimHatasi, match="403"):
        fe.aktivasyon("EMSR648", get=lambda u, **k: cagri.append(u) or Cevap(403, text="Authentication"),
                      uyku=lambda s: pytest.fail("kalici hatada beklenmemeli"))
    assert len(cagri) == 1


def test_sunucu_hatasinda_ustel_bekleme():
    sira = [Cevap(503), Cevap(502), Cevap(200, {"results": [{"code": "X", "aois": []}]})]
    bekle = []
    akt = fe.aktivasyon("X", get=lambda u, **k: sira.pop(0), uyku=bekle.append)
    assert akt["code"] == "X" and bekle == [5.0, 10.0]


def test_urun_suzme():
    akt = {"aois": [
        {"number": 17, "products": [{"type": "GRA", "downloadPath": "http://x/a17.zip"},
                                    {"type": "FEP", "downloadPath": "http://x/f17.zip"},
                                    {"type": "GRA", "downloadPath": ""}]},
        {"number": 4, "products": [{"type": "GRA", "downloadPath": "http://x/a04.zip"}]}]}
    assert fe.urunler(akt) == [("AOI17", "GRA", "http://x/a17.zip"), ("AOI04", "GRA", "http://x/a04.zip")]
    assert fe.urunler(akt, aoi="AOI17") == [("AOI17", "GRA", "http://x/a17.zip")]
    assert len(fe.urunler(akt, tur=None)) == 3


def _zip(dosyalar):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for ad, icerik in dosyalar.items():
            z.writestr(ad, icerik)
    return b.getvalue()


def test_zip_acilir_ve_run_emsr_duzenine_uyar(tmp_path):
    veri = _zip({"EMSR648_AOI17_GRA_PRODUCT_builtUpA_v2.shp": b"x"})
    k = fe.indir_ve_ac("http://x/EMSR648_AOI17_GRA_PRODUCT_r1_RTP01_v2_vector.zip", tmp_path,
                       get=lambda u, **kw: Cevap(200, icerik=veri))
    import glob
    assert glob.glob("{}/*AOI17*/*builtUpA*.shp".format(tmp_path))  # run_emsr'nin arama kalibi
    assert k.name == "EMSR648_AOI17_GRA_PRODUCT_r1_RTP01_v2_vector"


def test_zip_disina_yazma_engellenir(tmp_path):
    veri = _zip({"../kotu.txt": b"x"})
    with pytest.raises(fe.ErisimHatasi):
        fe.indir_ve_ac("http://x/a.zip", tmp_path / "h", get=lambda u, **kw: Cevap(200, icerik=veri))
    assert not (tmp_path / "kotu.txt").exists()
