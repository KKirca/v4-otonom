"""CARLA'da yatan insanin yanindan gecis: beynin bildigi engel noktalarina ve gercek govdeye kalan bosluk (yalniz inceleme, gelistirme tohumu).   ./py -m yaya_sinavi.carla_neden 3 2 7"""
import sys
import numpy as np
from shapely.geometry import Point
from yaya_sinavi import carla_kos as K
from sim_carla import sim as S
from beyin.haritalar import yukle
G={}
class B2(K.Beyin):
    def __init__(s,*a,**k):
        super().__init__(*a,**k); G['b']=s
P0=K.Polygon; 
def pol(*a):
    q=P0(*a); G.setdefault('insan',q) if abs(q.area-0.85)<1e-3 else None
    return q
K.Beyin=B2; K.Polygon=pol
c=S.baglan(2000); ad=None
for t in map(int,sys.argv[1:]):
    kas=K.KASABA[(t//3)%2]
    if kas!=ad:
        w,h,ad=S.kasaba(c,kas),yukle(kas),kas; S.senkron(w); S.temizle(w)
        p=next(p for p in h.parcalar if not p.kavsak and p.uz>30); s=S.CarlaSim(w,*p.xy[10],p.aci[10],lidar=False,kamyon=S.BUYUK); arac=s.arac; s.kapat()
    G.clear(); r=K.tek(w,h,arac,'yatan',t); b,ins=G['b'],G['insan']
    E=np.vstack([b.algi._engel,getattr(b.algi,'_alcak_e',None) if getattr(b.algi,'_alcak_e',None) is not None else np.zeros((0,2))])
    m=np.array([Point(q).distance(ins)<1.0 for q in E]); N=E[m]
    kose=np.array(ins.exterior.coords)[:4]
    print(t,r['tepe_cm'],'çarptı',r['carpti'],'en yakın',r['en_yakin_m'],'| nokta',len(N),'| insanın köşeleri en yakın noktadan (m):',[round(float(np.hypot(*(N-k).T).min()),2) for k in kose] if len(N) else None,
          '| noktaların insandan uzaklığı:',[round(Point(q).distance(ins),2) for q in N], flush=True)
    from beyin import yol as Y
    d=Y.denetle(b.yol,b.h,b.arac,N) if len(N) else {}
    print('   plan: bilinen noktalara boşluk %.2f m, gerçek gövdeye boşluk %.2f m'%(d.get('engel',9),Y.denetle(b.yol,b.h,b.arac,np.array([ins.exterior.interpolate(q).coords[0] for q in np.arange(0,ins.length,0.1)]))['engel']),flush=True)
S.senkron(w,False)
