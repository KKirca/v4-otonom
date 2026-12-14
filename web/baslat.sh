#!/bin/bash
# Cift tikla veya terminalde: bash web/baslat.sh  -> sunucu acilir, tarayici kendiliginden acilir.
cd "$(dirname "$0")/.."
source ~/miniconda3/etc/profile.d/conda.sh && conda activate disaster
( sleep 3; xdg-open http://127.0.0.1:5000 >/dev/null 2>&1 ) &
LC_ALL=C python -m web.app
