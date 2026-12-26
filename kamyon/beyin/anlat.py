"""Kamyonun o anki kararini sade Turkce tek cumleyle anlatir (panel ve video icin). Beynin durumunu yalniz okur."""


def _m(x):
    return ("%.1f" % x).replace(".", ",")


def anlat(b, g=None):
    """-> (kisa durum, cumle, renk sinifi)"""
    son = {o["olay"]: o for o in b.olay}
    t = g.t if g is not None else (b.olay[-1]["t"] if b.olay else 0.0)
    if getattr(b, "kor", False):
        return "Sensör kesildi", "Lidardan veri gelmiyor. Kör gitmem, durdum ve bekliyorum.", "kotu"
    if b.durum == "BITTI":
        return "Vardım", "Hedefe ulaştım.", "iyi"
    if b.durum == "YOL_YOK":
        return "Açık yol yok", "Bildiğim bütün yollar kapalı. Durdum, yardım bekliyorum.", "kotu"
    if b.durum == "TAKILDI":
        return "Takıldım", "Yol kapalı ve yeni rota almam kapatılmış. Duruyorum.", "kotu"
    if b.durum == "BASLA" or b.yol is None:
        return "Yerimi buluyorum", "Yola çıkmadan önce kaldırıma bakıp yerimi doğruluyorum.", "bilgi"
    if getattr(b, "bekle_neden", None):
        return b.bekle_neden
    if b.durum == "GERI":
        if b.sonraki is None:
            return "Biraz geri gidiyorum", "Geçecek yer var ama açı dar. Biraz geri çekilip yeniden deneyeceğim.", "uyari"
        return "Geri çıkıyorum", "Yol kapalı. Yerini bildirdim, geri çıkıp başka yoldan gideceğim.", "kotu"
    if b.durum == "BAK":
        return "Durdum, bakıyorum", "Önümde engel var. Yanından geçecek yer var mı, ölçüyorum.", "uyari"
    if b.durum == "GEC" and b.catisma is None and b.surucu.yol is b.yol and b.yol.s[b.surucu.i] > getattr(b, "gec_son", 1e9):
        return "Gidiyorum", "Engeli geçtim, hedefe gidiyorum.", "iyi"
    if b.durum == "GEC":
        o = son.get("gecis")
        return "Engelin yanından geçiyorum", "Boşluk %s m, bana %s m gerek. Yavaşça geçiyorum." % (_m(o["bosluk"]), _m(b.arac.genislik + 0.8)) if o and o.get("bosluk", 99) < 90 else "Engelin yanından yavaşça geçiyorum.", "uyari"
    if b.catisma is not None:
        return "Engel gördüm", "İleride yolda bir şey var. Yavaşlıyorum.", "uyari"
    n = len(b.servis.bildirimler)
    y = son.get("yeni_rota")
    if n and y and t - y["t"] < 12:
        return "Yeni rota", "Kapalı yolu bildirdim, yeni rotayla devam ediyorum.", "bilgi"
    return "Gidiyorum", "Yol açık, hedefe gidiyorum." if not n else "Yeni rotada, hedefe gidiyorum.", "iyi"
