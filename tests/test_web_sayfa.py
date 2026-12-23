"""Adim 8: sayfanin JavaScript davranisi, basliksiz Chrome'da (internetsiz; Leaflet ve fetch sahte). Chrome yoksa atlanir."""
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

CHROME = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
pytestmark = pytest.mark.skipif(CHROME is None, reason="Chrome yok")
SAYFA = Path(__file__).resolve().parents[1] / "web/static/index.html"

SAHTE = """
<script>
const katman = () => ({addTo(h) { h.ekli.add(this); return this; }, bindTooltip() { return this; }, getLayers: () => []});
const H = {ekli: new Set(), on() {}, removeLayer(k) { this.ekli.delete(k); }, removeControl(k) { this.ekli.delete(k); }, fitBounds() {}};
window.L = {map: () => H, tileLayer: () => ({addTo() {}}), marker: katman, latLng: (lat, lng) => ({lat, lng}),
  geoJSON: fc => Object.assign(katman(), {fc}), control: {layers: katman}};
const bekleyen = [];
window.fetch = url => new Promise((tamam, hata) => bekleyen.push({url, hata,
  cevap: (durum, js) => tamam({ok: durum < 400, status: durum, json: async () => { if (js === undefined) throw new Error('JSON degil'); return js; }})}));
const son = p => bekleyen.filter(b => b.url.includes(p)).at(-1);
const dur = () => new Promise(r => setTimeout(r, 5));
const SEN = ad => ({kutu: [0, 0, 1, 1], A: [0, 0], B: [1, 1], katmanlar: {features: [{properties: {sinif: 'kapali', ad}}]},
  ozet: {kapali: ad === 'AOI17' ? 17 : 4, fay_kapali: 0, gecikmeli: 0, belirsiz: 0, kenar: 1, eksik_katmanlar: []}});
const ROTA = (a, metin) => ({kavsak_uzakligi_m: {a, b: 3}, fark: {metin}, en_kisa: {geometri: 1, risk: {}}, en_guvenli: {geometri: 1, risk: {}}});
</script>"""


def kostur(tmp_path, senaryo):
    s = SAYFA.read_text(encoding="utf-8")
    s = re.sub(r'<link rel="stylesheet"[^>]*>|<script src=[^>]*></script>', "", s).replace("<body>", "<body>" + SAHTE)
    s = s.replace("</body>", """<pre id="cikti">CALISMADI</pre><script>(async () => { let o;
      try { son('/api/bolgeler').cevap(200, {bolgeler: ['AOI17', 'AOI04']}); await dur(); o = await (async () => { %s })(); }
      catch (e) { o = {js_hatasi: String(e)}; }
      document.getElementById('cikti').textContent = JSON.stringify(o); })();</script></body>""" % senaryo)
    f = tmp_path / "s.html"; f.write_text(s, encoding="utf-8")
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=%s" % (tmp_path / "p"),
                        "--virtual-time-budget=3000", "--dump-dom", f.as_uri()], capture_output=True, text=True, timeout=60)
    return json.loads(html.unescape(re.search(r'<pre id="cikti">(.*?)</pre>', r.stdout, re.S).group(1)))


def test_bolge_degisince_gec_gelen_eski_cevap_yok_sayilir(tmp_path):
    o = kostur(tmp_path, """
      const ilk = son('aoi=AOI17'); $('bolge').value = 'AOI04'; $('bolge').onchange();
      son('aoi=AOI04').cevap(200, SEN('AOI04')); await dur(); ilk.cevap(200, SEN('AOI17')); await dur();
      return {ipucu: $('ipucu').textContent, cizilen: [...H.ekli].filter(k => k.fc).flatMap(k => k.fc.features).map(f => f.properties.ad)};""")
    assert o["cizilen"] == ["AOI04"] and "Kapalı 4 " in o["ipucu"]


def test_bolge_degisirken_eski_katman_ve_rota_silinir(tmp_path):
    o = kostur(tmp_path, """
      son('aoi=AOI17').cevap(200, SEN('AOI17')); await dur(); $('ornek').onclick(); const eski = son('/api/rota');
      $('bolge').value = 'AOI04'; $('bolge').onchange(); eski.cevap(200, ROTA(1, 'eski')); await dur();
      return {ekli: H.ekli.size, sonuc: $('sonuc').textContent};""")
    assert o == {"ekli": 0, "sonuc": ""}


@pytest.mark.parametrize("cevap,beklenen", [("cevap(500, {hata: 'Sunucu hatası: OSError.'})", "Sunucu hatası: OSError."),
                                            ("cevap(500)", "Sunucu hatası (500)."), ("hata(new Error('x'))", "ulaşılamadı")])
def test_sunucu_hatasinda_yukleniyor_yazisi_kalmaz(tmp_path, cevap, beklenen):
    o = kostur(tmp_path, "son('/api/senaryo').%s; await dur(); return {t: $('ipucu').textContent};" % cevap)
    assert beklenen in o["t"] and "yükleniyor" not in o["t"]


def test_rota_hatasi_ve_uzaklik_uyarisi(tmp_path):
    o = kostur(tmp_path, """
      son('aoi=AOI17').cevap(200, SEN('AOI17')); await dur(); $('ornek').onclick(); son('/api/rota').cevap(500); await dur();
      const h = $('ipucu').textContent; $('ornek').onclick();
      son('/api/rota').cevap(200, ROTA(1147, 'Güvenli rota 496 m daha kısa.')); await dur();
      return {h, sinif: $('uzaklik').className, sonuc: $('sonuc').textContent};""")
    assert "Sunucu hatası (500)." in o["h"] and o["sinif"] == "uyari"
    assert "1.147 m" in o["sonuc"] and "496 m daha kısa" in o["sonuc"]
