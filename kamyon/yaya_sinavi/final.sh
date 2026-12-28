#!/bin/bash
# FINAL yaya sinavi, tohum 70000+, YALNIZ BIR KEZ. Iki bolum:
#   bash yaya_sinavi/final.sh hafif          CARLA kapaliyken
#   bash yaya_sinavi/final.sh carla          CARLA sunucusu 2000 portunda acikken
#   bash yaya_sinavi/final.sh hafif denetle  yalniz on denetim, hicbir sey kosmaz
# Kesilirse ayni komut yalniz yazilmamis kosulari surdurur. Kayit: logs/yaya/final_kayit.txt
BOLUM=$1; SURUCU=b7430ca; DAL=yaya-sinavi
dur() { echo "BASLAMADI: $*"; exit 1; }
case "$BOLUM" in hafif|carla) ;; *) dur "bolum ver: hafif ya da carla" ;; esac
cd "$(dirname "$0")/.." || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LC_ALL=C

HEAD=$(git rev-parse HEAD) || dur "git deposu degil"
[ -z "$(git status --porcelain)" ] || dur "calisma klasoru temiz degil: $(git status --porcelain | head -3)"
(cd .. && git diff --quiet $SURUCU HEAD -- kamyon/beyin kamyon/ortak kamyon/sim_hafif kamyon/sim_carla kamyon/araclar sim dr web) || dur "surucu kodu $SURUCU ile ayni degil"
for depo in origin otonom; do
  U=$(git ls-remote $depo refs/heads/$DAL | cut -f1)
  [ "$U" = "$HEAD" ] || dur "HEAD $depo/$DAL'da degil (orada: ${U:-yok})"
done
sunucu() { timeout 60 ./py -c "import carla; c=carla.Client('127.0.0.1',2000); c.set_timeout(30); c.get_server_version()" 2>/dev/null; }
if [ "$BOLUM" = hafif ]; then
  ! pgrep -u "$USER" -f CarlaUE4-Linux-Shipping > /dev/null || dur "CARLA acik; hafif bolum CARLA kapaliyken kosulur"
else
  sunucu || dur "CARLA sunucusu 2000 portunda acik degil"
fi
[ "$2" = denetle ] && { echo "DENETIM TAMAM: $BOLUM, HEAD $HEAD"; exit 0; }

mkdir -p logs/yaya
KAYIT=logs/yaya/final_kayit.txt
exec 9> logs/yaya/final.lock
flock -n 9 || dur "baska bir final sureci calisiyor"
CSV=logs/yaya/final.csv; [ "$BOLUM" = carla ] && CSV=logs/yaya/carla_final.csv
satir() { [ -f $CSV ] && wc -l < $CSV || echo 0; }
grep -q "HEAD" $KAYIT 2>/dev/null && ! grep -q "HEAD $HEAD" $KAYIT && echo "$(date '+%F %T') | DIKKAT: HEAD onceki calistirmadan farkli" | tee -a $KAYIT
echo "$(date '+%F %T') | $BOLUM | BASLADI | HEAD $HEAD | surucu $SURUCU | csv satiri (baslik dahil) $(satir)" | tee -a $KAYIT
export YAYA_FINAL_HEAD=$HEAD
if [ "$BOLUM" = hafif ]; then ./py -m yaya_sinavi.kos --final; else ./py -m yaya_sinavi.carla_kos --final; fi
KOD=$?
echo "$(date '+%F %T') | $BOLUM | $([ $KOD = 0 ] && echo BITTI || echo KESILDI) | kod $KOD | csv satiri (baslik dahil) $(satir)" | tee -a $KAYIT
exit $KOD
