#!/bin/bash
# Tohumlari sirayla egitir; cokerse ayni komut devam dosyasindan surer (en cok 3 deneme). Cikis 3 = cokus alarmi.
# Kullanim: bash scripts/temiz_tohumlar.sh train_temiz temiz
cd "$(dirname "$0")/.." || exit 1
unset PYTHONPATH; export LC_ALL=C PROJ_DATA=$HOME/miniconda3/envs/disaster/share/proj
for s in 1 2 3; do
  for d in 1 2 3; do
    [ -f checkpoints/$2_seed$s.pth ] && break
    echo "$(date '+%F %T') tohum $s deneme $d"
    $HOME/miniconda3/envs/temiz/bin/python -u -m scripts.$1 --seed $s >> logs/train_$2_seed$s.out 2>&1
    k=$?; echo "$(date '+%F %T') tohum $s cikis $k"
    [ $k -eq 0 ] || [ $k -eq 3 ] && break
    sleep 20
  done
done
