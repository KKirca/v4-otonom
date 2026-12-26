"""Kapalı yol bildirimi: her satırı bir JSON olan dosya (bildirimler.jsonl)."""
import datetime
import json
import os

DOSYA = "outputs/sim/bildirimler.jsonl"      # git dışı


def yazici(dosya=DOSYA, cevir=None, yol_adi=None, **sabit):
    """-> Surucu(bildir=...) işlevi. cevir(x, y) -> (enlem, boylam); hayalî haritada None (enlem ve boylam boş yazılır)."""
    os.makedirs(os.path.dirname(dosya) or ".", exist_ok=True)

    def yaz(b):
        e = cevir(b["x"], b["y"]) if cevir else (None, None)
        satir = {"zaman": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "simulasyon_s": b["t"],
                 "enlem": e[0] and round(e[0], 7), "boylam": e[1] and round(e[1], 7), "x_m": b["x"], "y_m": b["y"],
                 "yol": {"bas_kavsak": str(b["u"]), "son_kavsak": str(b["v"]), "ad": yol_adi(b["u"], b["v"], b["k"]) if yol_adi else None},
                 "kanit": {"en_genis_bosluk_m": b["en_genis_bosluk_m"], "gereken_m": b["gereken_m"], "bekleme_s": b["bekleme_s"],
                           "manevra_denemesi": b["manevra_denemesi"], "engel_hucresi_8m": b["engel_hucresi_8m"], "kaynak": "lidar"}, **sabit}
        with open(dosya, "a", encoding="utf-8") as f:
            f.write(json.dumps(satir, ensure_ascii=False) + "\n")
    return yaz
