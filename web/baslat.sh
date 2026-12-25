#!/bin/bash
# Cift tikla veya terminalde: bash web/baslat.sh  -> sunucu acilir, tarayici kendiliginden acilir.
cd "$(dirname "$0")/.." || exit 1

ILK_PATH=$PATH
BULUNAN=""   # conda bulunan ama 'disaster' ortami acilamayan yerler

# $1 altindaki conda'yi yukler ve 'disaster' ortamini acar. Basarisizsa sifirdan farkli doner.
ortami_ac() {
  [ -n "$1" ] && [ -f "$1/etc/profile.d/conda.sh" ] || return 1
  source "$1/etc/profile.d/conda.sh"
  conda activate disaster 2>/dev/null && return 0
  case "$BULUNAN " in *" $1 "*) ;; *) BULUNAN="$BULUNAN $1" ;; esac   # ayni yeri iki kez yazma
  return 1
}

# Yukaridaki denemeler PATH'i ve 'conda' fonksiyonunu degistirmis olabilir; ilk haliyle sor.
# Cift tikla acilinca hata yazisi okunabilsin: pencere, Enter'a basilana kadar kapanmaz (yalniz gercek terminalde).
bekle() { [ -t 0 ] && read -r -p "Kapatmak için Enter'a basın. " _; }

conda_koku() { ( unset -f conda; PATH=$ILK_PATH; conda info --base 2>/dev/null ); }

if ! ortami_ac "$HOME/miniforge3" && ! ortami_ac "$HOME/miniconda3" && ! ortami_ac "$(conda_koku)"; then
  if [ -z "$BULUNAN" ]; then
    echo "HATA: conda bulunamadı. Bakılan yerler: ~/miniforge3, ~/miniconda3, 'conda info --base'." >&2
    echo "Önce Miniforge kurun, sonra README'deki kurulum adımlarını yapın." >&2
  else
    echo "HATA: conda var ama 'disaster' ortamı açılamadı. Bakılan yerler:$BULUNAN" >&2
    echo "Ortamı kurmak için: conda env create -f environment.yml" >&2
  fi
  echo "Sunucu başlatılmadı." >&2
  bekle
  exit 1
fi

# Sunucu cevap verince (en cok 60 sn) tarayiciyi ac.
( for _ in {1..60}; do sleep 1; (: < /dev/tcp/127.0.0.1/5000) 2>/dev/null && break; done
  xdg-open http://127.0.0.1:5000 >/dev/null 2>&1 ) &
ACICI=$!
if ! LC_ALL=C python -m web.app; then
  kill "$ACICI" 2>/dev/null   # calismayan sayfayi acma
  echo "HATA: sunucu çalışmadı ya da kapandı (nedeni yukarıda)." >&2
  bekle
  exit 1
fi
