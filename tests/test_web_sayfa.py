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
const H = {ekli: new Set(), on() {}, createPane: () => ({style: {}}), removeLayer(k) { this.ekli.delete(k); }, removeControl(k) { this.ekli.delete(k); }, fitBounds() {}};
const ALTLIK = {olay: {}, on(ad, f) { this.olay[ad] = f; }, addTo() {}};
window.L = {map: () => H, canvas: () => ({}), tileLayer: () => ALTLIK, marker: katman, latLng: (lat, lng) => ({lat, lng}),
  geoJSON: (fc, ayar) => Object.assign(katman(), {fc, renk: ayar && ayar.style && ayar.style.color}), divIcon: a => a, control: {layers: katman}};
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


YOLLU = "Object.assign(SEN('AOI17'), {yollar: {tip: 'yol'}})"
YOL_VAR = "[...H.ekli].some(k => k.fc && k.fc.tip === 'yol')"


def test_altlik_gelmezse_yol_agi_cizilir_gelirse_kalkar(tmp_path):
    o = kostur(tmp_path, """
      son('aoi=AOI17').cevap(200, %s); await dur(); const o = {once: %s};
      const e = ALTLIK.olay; e.loading(); e.tileerror(); e.load(); o.hatali = %s; o.yazi = !$('altlik').hidden;
      e.loading(); e.load(); o.internetli = %s; o.yazi2 = !$('altlik').hidden; return o;""" % (YOLLU, YOL_VAR, YOL_VAR, YOL_VAR))
    assert o == {"once": True, "hatali": True, "yazi": True, "internetli": False, "yazi2": False}


def test_model_uyarisi_ve_eksik_dosya_uyarisi(tmp_path):
    o = kostur(tmp_path, """
      const s = SEN('AOI17'); Object.assign(s.ozet, {model: true, model_kapali: 5});
      son('aoi=AOI17').cevap(200, s); await dur(); $('ornek').onclick();
      const var_ = $('uyari').hidden ? '' : $('uyari').textContent;
      $('bolge').value = 'AOI04'; $('bolge').onchange(); const t = SEN('AOI04');
      Object.assign(t.ozet, {model: true, model_kapali: 0, eksik_katmanlar: ['model']});
      son('aoi=AOI04').cevap(200, t); await dur(); return {var_, yok: $('uyari').textContent, gizli: $('uyari').hidden};""")
    assert "Model işareti kesin değildir" in o["var_"]
    assert "Model işareti katmanı yok" in o["yok"] and "data/model_isaret/" in o["yok"] and not o["gizli"]
    assert "kesin değildir" not in o["yok"]


def test_varsayilan_kural_25m_ve_secim_istekle_gider(tmp_path):
    o = kostur(tmp_path, """
      const ilk = son('/api/senaryo').url; $('kural').value = 'S7'; $('kural').onchange();
      son('/api/senaryo').cevap(200, Object.assign(SEN('AOI17'), {istenen_kural: 'S7'})); await dur();
      const o = {ilk, sonra: son('/api/senaryo').url, emsr: $('kural_notu').textContent};
      $('ornek').onclick(); o.rota = son('/api/rota').url; return o;""")
    assert "kural=25m" in o["ilk"] and "kural=S7" in o["sonra"] and "kural=S7" in o["rota"]
    assert "sonuç aynıdır" in o["emsr"]


S7 = "Object.assign(SEN('AOI17'), {istenen_kural: 'S7', saha: [0, 0, 1, 1], bilinmiyor: {tip: 'bilinmiyor'}})"


def test_belirsiz_ve_saha_disi_rota_acik_denmez(tmp_path):
    o = kostur(tmp_path, """
      son('/api/senaryo').cevap(200, %s); await dur(); $('ornek').onclick();
      const r = ROTA(1, 'x'); r.en_kisa.risk = {belirsiz_m: 120, saha_disi_m: 40}; r.en_kisa.saha_disi = {tip: 'disari'};
      son('/api/rota').cevap(200, r); await dur();
      const o = {t: $('durum').textContent, sinif: $('durum').className, not: $('kural_notu').textContent,
        renk: ['bilinmiyor', 'disari'].map(t => [...H.ekli].find(k => k.fc && k.fc.tip === t).renk)};
      $('ornek').onclick(); son('/api/rota').cevap(200, ROTA(1, 'x')); await dur(); o.acik = $('durum').textContent;
      $('bolge').value = 'AOI04'; $('bolge').onchange(); o.kalan = H.ekli.size; return o;""" % S7)
    assert "120 m belirsiz" in o["t"] and "40 m saha dışından" in o["t"] and "Açık sayılmaz" in o["t"] and o["sinif"] == "uyari"
    assert "yeşil) belirsiz ya da bilinmeyen yola girmiyor" in o["t"] and o["acik"].startswith("İşaretlere göre açık rota var")
    assert o["renk"] == ["#00acc1", "#00acc1"] and "varsayılan kural değildir" in o["not"] and o["kalan"] == 0


def test_rota_yoksa_numarali_engeller(tmp_path):
    o = kostur(tmp_path, """
      son('/api/senaryo').cevap(200, %s); await dur(); $('ornek').onclick();
      const E = (no, neden_metni, uzunluk_m) => ({no, neden_metni, uzunluk_m, yer: [0, 0]});
      son('/api/rota').cevap(200, {en_kisa: null, en_guvenli: null, kavsak_uzakligi_m: {a: 1, b: 1}, temizleme: {geometri: 1, kapali_segment: 3,
        temizlenecek_m: 90, risk: {belirsiz_m: 10, saha_disi_m: 0}, engeller: [E(1, 'EMSR: yıkılmış bina', 20), E(2, 'Fay kırığı', 30), E(3, 'Model: yıkık bina işareti', 40)]}});
      await dur(); return {l: [...$('engeller').children].map(x => x.textContent), s: $('sonuc').textContent, n: H.ekli.size};""" % S7)
    assert o["l"] == ["1 EMSR: yıkılmış bina, 20 m", "2 Fay kırığı, 30 m", "3 Model: yıkık bina işareti, 40 m"]
    assert "Açık rota yok" in o["s"] and "10 m belirsiz" in o["s"] and "geçilebilir" not in o["s"].lower()
