"""Adim 6 teshis: dis projenin YALNIZ xBD ile egitilmis modeli (d1_xbd_zero_shot.onnx) Islahiye'de.

d3 modeli KULLANILMAZ (Turkiye karolariyla egitildi). Ayri ortamda calisir (onnxruntime, torch yok):
  conda activate quakedmg; LC_ALL=C python -m scripts.teshis_d1
Girdi dis projenin demosundaki gibi: once (BRIGHT optik) + sonra (hizali Maxar), ImageNet normlu, tam karo.
Enkaz olasiligi = 4 sinifli softmax'ta "destroyed" sinifi. Cikti: outputs/teshis/d1_xbd_zero_shot.npz
"""
from pathlib import Path

import numpy as np

from dr import teshis as T

ROOT = Path(__file__).resolve().parents[1]
DIS = Path.home() / "dis_repolar" / "quake-damage-tr"
MODEL = DIS / "models" / "d1_xbd_zero_shot.onnx"
MEAN = np.array([0.485, 0.456, 0.406], np.float32) * 255
STD = np.array([0.229, 0.224, 0.225], np.float32) * 255


def main():
    import onnxruntime as ort
    oturum = ort.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"])
    norm = lambda im: ((im.astype(np.float32) - MEAN) / STD).transpose(2, 0, 1)[None].copy()
    satirlar = T.islahiye_satirlari(ROOT / "data/bright/karolar.csv")
    sayim, toplam, bina, bina_karo = [], [], [], []
    for i, r in enumerate(satirlar):
        post, pre, etiket, kap = T.karo_yukle(r, DIS)
        logit = oturum.run(None, {"pre": norm(pre), "post": norm(post)})[0][0]
        e = np.exp(logit - logit.max(0, keepdims=True))
        p = (e[3] / e.sum(0)).astype(np.float32)
        s, t = T.karo_sayimlari(p, etiket, kap)
        sayim.append(s); toplam.append(t)
        b = T.binalar(p, etiket, kap); bina.append(b); bina_karo.append(np.full(len(b), i))
        if i % 25 == 0:
            print(i, r["tile"], flush=True)
    sayim, toplam = np.stack(sayim), np.stack(toplam)
    T.kaydet(ROOT / "outputs/teshis/d1_xbd_zero_shot.npz", [r["tile"] for r in satirlar], sayim, toplam,
             np.concatenate(bina), np.concatenate(bina_karo))
    d, _, _ = T.piksel_puan(sayim.sum(0), toplam.sum(0))
    print("d1_xbd_zero_shot: Islahiye Dice@0.5 {:.4f}".format(d[np.flatnonzero(np.isclose(T.ESIKLER, 0.5))[0]]))


if __name__ == "__main__":
    main()
