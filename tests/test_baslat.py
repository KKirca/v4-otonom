"""Adim 8: web/baslat.sh dogru ortami bulamazsa durur (gercek conda, sunucu ve tarayici calismaz)."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

BASH = shutil.which("bash")
pytestmark = pytest.mark.skipif(BASH is None, reason="bash yok")
BETIK = Path(__file__).resolve().parent.parent / "web" / "baslat.sh"


def _komut(yol, govde):
    yol.write_text("#!{}\n{}\n".format(BASH, govde))
    yol.chmod(0o755)


@pytest.fixture
def calistir(tmp_path):
    """Betigi bos HOME ve yalniz sahte komutlar iceren PATH ile calistirir. Donus: (sonuc, cagrilanlar)."""
    ev, bin_, iz = tmp_path / "ev", tmp_path / "bin", tmp_path / "iz"
    ev.mkdir()
    bin_.mkdir()
    (bin_ / "dirname").symlink_to(shutil.which("dirname"))
    _komut(bin_ / "sleep", ":")
    _komut(bin_ / "python", 'echo "python $* ortam=$ORTAM" >> "{}"'.format(iz))
    _komut(bin_ / "xdg-open", 'echo "tarayici" >> "{}"'.format(iz))

    def _calistir():
        # Cikti borusu arka plandaki tarayici komutunda da acik: run() o bitene kadar bekler.
        s = subprocess.run([BASH, str(BETIK)], env={"HOME": str(ev), "PATH": str(bin_)},
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", timeout=30)
        return s, iz.read_text() if iz.exists() else ""
    _calistir.ev, _calistir.bin = ev, bin_
    return _calistir


def _sahte_conda(kok, ortam_var):
    d = kok / "etc" / "profile.d"
    d.mkdir(parents=True)
    (d / "conda.sh").write_text(
        'conda() {{ [ "$1 $2" = "activate disaster" ] && {} && export ORTAM={}; }}\n'.format(
            "true" if ortam_var else "false", kok.name))


def test_conda_yoksa_durur(calistir):
    s, cagri = calistir()
    assert s.returncode != 0
    assert "conda bulunamadı" in s.stderr
    assert cagri == ""  # ne sunucu ne tarayici


def test_disaster_ortami_yoksa_durur(calistir):
    _sahte_conda(calistir.ev / "miniforge3", ortam_var=False)
    s, cagri = calistir()
    assert s.returncode != 0
    assert "'disaster' ortamı açılamadı" in s.stderr and "miniforge3" in s.stderr
    assert cagri == ""


@pytest.mark.parametrize("ortamli, beklenen", [
    (("miniforge3", "miniconda3"), "miniforge3"),  # sira: once miniforge3
    (("miniconda3",), "miniconda3"),               # miniforge3 var ama ortam yok -> siradakine bak
])
def test_ortam_bulununca_sunucu_baslar(calistir, ortamli, beklenen):
    for ad in ("miniforge3", "miniconda3"):
        _sahte_conda(calistir.ev / ad, ortam_var=ad in ortamli)
    s, cagri = calistir()
    assert s.returncode == 0, s.stderr
    assert "python -m web.app ortam=" + beklenen in cagri


def test_baska_yerdeki_conda_conda_info_ile_bulunur(calistir, tmp_path):
    _sahte_conda(calistir.ev / "miniforge3", ortam_var=False)
    _sahte_conda(tmp_path / "baska", ortam_var=True)
    _komut(calistir.bin / "conda", '[ "$*" = "info --base" ] && echo "{}"'.format(tmp_path / "baska"))
    s, cagri = calistir()
    assert s.returncode == 0, s.stderr
    assert "python -m web.app ortam=baska" in cagri
