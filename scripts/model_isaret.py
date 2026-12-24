"""K-18: varsayilan model (temiz_seed1 + Microsoft, 3 m pay) ile isaretli binalari dosyaya yazar.

  LC_ALL=C python -m scripts.model_isaret esik      # T'yi YALNIZ Islahiye'de secer -> docs/model_esik.json, logs/model_esik.md
  LC_ALL=C python -m scripts.model_isaret maras     # Kahramanmaras: son olcumun kaydindan (model CALISMAZ)
  LC_ALL=C python -m scripts.model_isaret goruntu --image x.tif --harita ms.geojson --saha ad [--kayma dy dx]

Var olan data/model_isaret/<saha>.geojson degistirilmez; bilerek degistirmek icin --uzerine-yaz.

`esik` ve `goruntu` modeli calistirir: segmentation_models_pytorch gerekir (`temiz` ortami). `maras` gerektirmez.
Rota programi ve web yalniz data/model_isaret/<saha>.geojson dosyasini okur (dr/model_isaret.py).
"""
import argparse
import json
from pathlib import Path

import pyproj  # noqa: F401  geopandas'tan once (bkz. scripts/son_olcum.py)
import numpy as np

from dr import model_isaret as M

ROOT = Path(__file__).resolve().parents[1]
MODEL = "temiz_seed1"
ESIK_DOSYASI = ROOT / "docs/model_esik.json"


def T_oku():
    """Islahiye'de secilen T (yoksa None: model yol kapatmaz)."""
    return json.loads(ESIK_DOSYASI.read_text())["T"]


def esik():
    from scripts import son_olcum as S
    kay = {k: v[:2] for k, v in S.kaymalar()["islahiye"].items()}
    L = S.tekille(S.bright_olc(S.model_yukle(MODEL), "Islahiye", S.harita("islahiye"), kay)[1])
    p, sinif = L[:, 3], L[:, 2].astype(int)
    tablo = M.esik_tablosu(p, sinif)
    T = M.esik_sec(tablo)
    yikik = int((sinif == 3).sum())
    yz = lambda x: "{:.1f}".format(100 * x).replace(".", ",")
    out = ["# K-18: T secimi, yalniz Islahiye ({})\n".format(MODEL),
           "Kural: isaretli (saglam ya da yikik etiketli) binalarin en az %80'i yikik VE en az 10 yikik; EN DUSUK T.",
           "Olculen bina: {} saglam, {} yikik.\n".format(int((sinif == 1).sum()), yikik),
           "| T | yikik (dogru) | saglam (yanlis) | yikik orani | bulunan yikik | kurala uyuyor |", "|---|---|---|---|---|---|"]
    out += ["| {} | {} | {} | %{} | {} / {} | {} |".format("{:.2f}".format(t).replace(".", ","), y, g, yz(o) if y + g else "-", y, yikik,
                                                          "evet" if u else "hayir") for t, y, g, o, u in tablo]
    out += ["", "**Secilen T: {}**".format("{:.2f}".format(T).replace(".", ",") if T is not None else "YOK (model yol kapatmaz)")]
    metin = "\n".join(out) + "\n"
    ESIK_DOSYASI.write_text(json.dumps({"karar": "K-18", "model": MODEL, "saha": "Islahiye", "T": T,
                                        "tablo": [dict(zip(("T", "yikik", "saglam", "oran", "uygun"), s)) for s in tablo]}, indent=1) + "\n")
    (ROOT / "logs/model_esik.md").write_text(metin)
    print(metin)


def yaz(saha, harita, ort, tam, bilgi, uzerine_yaz=False):
    """Yalniz goruntude tamami gorunen binalar. Poligonlar haritadaki yerinde (goruntu kaymasi uygulanmadan) yazilir:
    kayma goruntunun hatasidir, yol agi da haritayla ayni koordinattadir."""
    g = harita[tam].to_crs("EPSG:4326")
    yol = ROOT / M.dosya(saha)
    say = M.yaz(yol, list(g.geometry), ort[tam], T_oku(), {"saha": saha, "model": MODEL, "gorunen_bina": int(tam.sum()), **bilgi},
                uzerine_yaz=uzerine_yaz)
    print("{}: gorunen bina {}, kapat {}, belirsiz {} (T={})".format(yol, int(tam.sum()), say["kapat"], say["belirsiz"], T_oku()))
    return say


def denetle(saha, uzerine_yaz):
    """Dosya varsa is baslamadan durur (model bosuna calismasin)."""
    try:
        M.yazilabilir_mi(ROOT / M.dosya(saha), uzerine_yaz)
    except FileExistsError as e:
        raise SystemExit("HATA: {}".format(e))


def maras(uzerine_yaz=False):
    denetle("maras", uzerine_yaz)
    from scripts import son_olcum as S
    z, h = np.load(S.BINALAR), S.harita("maras")
    ad = "maras_2023-02-11"
    ort, tam = (z["{}/{}/{}".format(MODEL, ad, x)] for x in ("p", "tam"))
    if len(ort) != len(h):
        raise SystemExit("HATA: bina haritasi son olcumdekiyle ayni degil ({} / {} bina)".format(len(h), len(ort)))
    return yaz("maras", h, ort, tam, {"goruntu": ad, "kaynak": "son olcum kaydi (K-17)"}, uzerine_yaz)


def goruntu(image, harita, saha, kayma=(0.0, 0.0), uzerine_yaz=False):
    """Yeni goruntu: model + Microsoft suzgeci. Goruntu metre birimli projeksiyonda GeoTIFF olmalidir."""
    denetle(saha, uzerine_yaz)
    from dr import bina_maske as B
    from scripts import son_olcum as S
    x, tr, kap, crs = S.goruntu_oku(image)
    h = B.harita_oku(harita, crs)
    p = S.tahmin_et(S.model_yukle(MODEL), x)
    ort, tam = S.bina_ortalama(p, kap, S.kaydir(h, *kayma), tr)
    yaz(saha, h, ort, tam, {"goruntu": Path(image).name}, uzerine_yaz)
    return p


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("is_", choices=["esik", "maras", "goruntu"])
    ap.add_argument("--image"); ap.add_argument("--harita"); ap.add_argument("--saha")
    ap.add_argument("--kayma", nargs=2, type=float, default=(0.0, 0.0), metavar=("GUNEYE_M", "DOGUYA_M"))
    ap.add_argument("--uzerine-yaz", action="store_true", help="Var olan isaret dosyasini degistir (yoksa hata verir)")
    a = ap.parse_args(argv)
    if a.is_ == "goruntu":
        if not (a.image and a.harita and a.saha):
            ap.error("goruntu icin --image, --harita ve --saha gerekir")
        goruntu(a.image, a.harita, a.saha, a.kayma, a.uzerine_yaz)
    elif a.is_ == "maras":
        maras(a.uzerine_yaz)
    else:
        esik()


if __name__ == "__main__":
    main()
