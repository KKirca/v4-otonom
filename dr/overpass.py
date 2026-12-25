"""Tarihli (gecmis) OSM indirme: Overpass [date:"..."] ayari + sinirli ustel geri cekilme + onbellek.

Neden ayri modul: OSMnx 2.x, 429/504 hatalarinda 55 sn bekleyip SINIRSIZ tekrar dener ve tek bir
sunucuya baglidir. overpass-api.de bu bilgisayarin IP'sini kalici engelledi (2026-12-15), ve gecmis
(attic) veriyi her Overpass sunucusu desteklemiyor. Bu modul OSMnx'in istek fonksiyonunu, sadece
indirme sirasinda, su ozelliklere sahip bir surumle degistirir:
  - sunucu listesi (sirayla denenir),
  - her sunucuda en fazla DENEME kez, bekleme = TABAN * 2**deneme saniye,
  - sunucudan bagimsiz onbellek anahtari (ayni sorgu hangi sunucudan gelirse gelsin bir kez indirilir),
  - "museum file" (gecmis veri yok) uyarisi donen sunucu hatali sayilir.
"""
import json
import threading
import time
from contextlib import contextmanager
from hashlib import sha1
from pathlib import Path

import requests

SUNUCULAR = [
    "https://overpass-api.de/api",
    "https://maps.mail.ru/osm/tools/overpass/api",
    "https://overpass.kumi.systems/api",
    "https://overpass.private.coffee/api",
]
DENEME = 3
TABAN = 5.0  # saniye; bekleme = TABAN * 2**i -> 5, 10, 20
ONBELLEK = Path("cache/tarihli")
_KILIT = threading.RLock()  # OSMnx ayari butun programda ortaktir: ayni anda tek indirme, yoksa haritalarin tarihi karisir


class OverpassHatasi(RuntimeError):
    pass


def internet_var(sunucular):
    """Sunucu adlarindan en az biri cozulebiliyor mu? (Hicbiri cozulemiyorsa internet yok; beklemenin anlami yok.)"""
    import socket
    from urllib.parse import urlparse
    for s in sunucular:
        try:
            socket.getaddrinfo(urlparse(s).hostname, 443)
            return True
        except OSError:
            pass
    return False


def tarih_ayari(tarih):
    """'2023-02-05' veya '2023-02-05T00:00:00Z' -> OSMnx overpass_settings metni."""
    if "T" not in tarih:
        tarih = tarih + "T00:00:00Z"
    return '[out:json][timeout:{timeout}][date:"' + tarih + '"]{maxsize}'


def _anahtar(data):
    # Sunucu adresi anahtara girmez: ayni sorgu her sunucudan ayni cevabi vermeli.
    return sha1(json.dumps(sorted(data.items()), ensure_ascii=False).encode("utf-8")).hexdigest()


def _gecerli_mi(js):
    if not isinstance(js, dict) or "elements" not in js:
        return False, "JSON 'elements' yok"
    remark = js.get("remark", "") or ""
    if "museum" in remark or "runtime error" in remark:
        return False, remark[:160]
    return True, ""


def _osmnx_onbellekte(data):
    """OSMnx'in kendi onbelleginde (varsayilan sunucu adresiyle) bu sorgu var mi? Varsa cevabi doner.

    Boylece Adim 2'den once indirilmis bugunku haritalar aynen kullanilir (AOI17: 4270 m korunur).
    """
    from osmnx import _http
    url = "https://overpass-api.de/api/interpreter"
    hazir = str(requests.Request("GET", url, params=data).prepare().url)
    js = _http._retrieve_from_cache(hazir)
    return js if _gecerli_mi(js)[0] else None


def istek(data, sunucular=None, deneme=DENEME, taban=TABAN, onbellek=ONBELLEK, post=None, uyku=time.sleep,
          osmnx_onbellegi=False):
    """Overpass sorgusunu (data: {'data': sorgu}) sirayla sunuculara gonderir.

    post ve uyku parametreleri testlerde sahte fonksiyon vermek icindir.
    """
    if osmnx_onbellegi:
        js = _osmnx_onbellekte(data)
        if js is not None:
            return js
    sunucular = sunucular or SUNUCULAR
    post = post or (lambda url, data: requests.post(url, data=data, timeout=200,
                                                    headers={"User-Agent": "disaster-routing-tez"}))
    onbellek = Path(onbellek)
    dosya = onbellek / (_anahtar(data) + ".json")
    if dosya.exists():
        return json.loads(dosya.read_text())
    hatalar = []
    for s in sunucular:
        url = s.rstrip("/") + "/interpreter"
        for i in range(deneme):
            try:
                r = post(url, data)
                kod = r.status_code
                if kod == 200:
                    js = r.json()
                    ok, neden = _gecerli_mi(js)
                    if ok:
                        onbellek.mkdir(parents=True, exist_ok=True)
                        dosya.write_text(json.dumps(js))
                        return js
                    hatalar.append("{} {}".format(s, neden))
                    break  # bu sunucuda gecmis veri yok: beklemenin anlami yok, sonrakine gec
                hatalar.append("{} HTTP {}".format(s, kod))
                if kod not in (429, 502, 503, 504):
                    break  # 403 (engel) gibi kalici hatalar: tekrar deneme
            except (requests.RequestException, ValueError) as e:
                if isinstance(e, requests.ConnectionError) and not internet_var(sunucular):
                    raise OverpassHatasi("İnternet yok ve bu bölgenin yol haritası bu bilgisayara daha önce indirilmemiş.")
                hatalar.append("{} {}".format(s, type(e).__name__))
            if i < deneme - 1:
                uyku(taban * 2 ** i)
    raise OverpassHatasi("Hicbir Overpass sunucusu cevap vermedi: " + " | ".join(hatalar))


@contextmanager
def overpass_yonlendir(tarih=None, **istek_kw):
    """Bu blok icinde OSMnx'in Overpass istekleri istek() fonksiyonundan gecer.

    tarih verilirse sorgular o tarihteki OSM veritabanina gider; verilmezse bugunku veri.
    """
    import osmnx as ox
    from osmnx import _overpass
    istek_kw.setdefault("osmnx_onbellegi", True)
    with _KILIT:
        eski_ayar, eski_fn = ox.settings.overpass_settings, _overpass._overpass_request
        try:
            if tarih is not None:
                ox.settings.overpass_settings = tarih_ayari(tarih)
            _overpass._overpass_request = lambda data: istek(dict(data), **istek_kw)
            yield
        finally:
            ox.settings.overpass_settings = eski_ayar
            _overpass._overpass_request = eski_fn
