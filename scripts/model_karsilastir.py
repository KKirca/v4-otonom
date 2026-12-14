"""Adim 6: Modelleri ayni esikte karsilastirir: KATE-CD test (Dice/IoU/P/R, global piksel),
EBD test karolari (sinif 3-4) ve Maxar negatif kontrolu (guclu tespit sayisi).

Kullanim: LC_ALL=C python -m scripts.model_karsilastir checkpoints/post_best.pth checkpoints/ebd_post_seed1.pth ...
Cikti: ekrana tablo + outputs/model_karsilastir.csv
"""
import argparse
import os

import numpy as np
import torch

from dr.infer import load_model, predict_prob
from scripts.negatif_kontrol import GORUNTULER, say


def metrik(tp, fp, fn, e=1e-6):
    return 2 * tp / (2 * tp + fp + fn + e), tp / (tp + fp + fn + e), tp / (tp + fp + e), tp / (tp + fn + e)


def birikim(model, ornekler, thr):
    tp = fp = fn = 0
    for img, y in ornekler:
        p = predict_prob(model, img) > thr
        tp += int((p & y).sum()); fp += int((p & ~y).sum()); fn += int((~p & y).sum())
    return tp, fp, fn


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt", nargs="+")
    ap.add_argument("--thr", type=float, default=0.5)
    a = ap.parse_args(argv)
    from datasets import load_from_disk
    from scripts.train_ebd import ebd_ids, ebd_yukle
    ds = load_from_disk("data/kate_cd")["test"]
    kate = [(np.array(s["post_image"]), np.array(s["label"]) > 127) for s in ds]
    X, Y = ebd_yukle(ebd_ids("ebd_tr_test_karolar.txt"), "post")
    ebd = list(zip(X, Y.astype(bool)))
    satir = ["model,kate_dice,kate_iou,kate_precision,kate_recall,ebd_dice,tespit_2022,guclu_2022,tespit_20230211,guclu_20230211,olcut"]
    for ck in a.ckpt:
        model = load_model(ck, 3)
        d, i, p, r = metrik(*birikim(model, kate, a.thr))
        ed = metrik(*birikim(model, ebd, a.thr))[0]
        n = {ad: say(model, yol, a.thr) for ad, yol in GORUNTULER.items()}
        (s22, s23) = (n[k] for k in GORUNTULER)
        gecti = "GECTI" if s22["guclu"] < 0.5 * s23["guclu"] else "KALDI"
        satir.append("{},{:.4f},{:.4f},{:.4f},{:.4f},{:.4f},{},{},{},{},{}".format(
            ck, d, i, p, r, ed, s22["tespit"], s22["guclu"], s23["tespit"], s23["guclu"], gecti))
        print(satir[-1], flush=True)
        del model
        torch.cuda.empty_cache()
    os.makedirs("outputs", exist_ok=True)
    open("outputs/model_karsilastir.csv", "w").write("\n".join(satir) + "\n")
    print("\n".join(satir))


if __name__ == "__main__":
    main()
