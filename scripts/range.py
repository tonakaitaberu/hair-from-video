"""髪の色の範囲の候補を出す。range.py 髪 <コマ:x0,y0,x1,y1>... 他 <コマ:x0,y0,x1,y1>...  （他=服・肌・背景など、髪と間違えたくない所）"""
import sys,itertools
from base import *
def take(L):
    o=[]
    for t in L:k,b=t.split(':');x0,y0,x1,y1=map(int,b.split(','));o.append(np.asarray(frames()[int(k)])[y0:y1,x0:x1].reshape(-1,3)[:,::-1].astype(float))
    return np.vstack(o)
a=sys.argv[1:];i=a.index('他');H,X=take(a[1:i]),take(a[i+1:]);print('髪の平均RGB',H.mean(0).round().tolist())
C=[c for c in itertools.product((-2,-1.5,-1,0,1),repeat=3) if any(c)]+[tuple(-v for v in c) for c in itertools.product((-2,-1.5,-1,0,1),repeat=3) if any(c)];C=[c for c in dict.fromkeys(C) if max(c)>0>min(c) and -1<=sum(c)<=0] # 明るさだけで決まる条件は使わない
def pick(p):
    keep=np.ones(len(X),bool);R_=[]
    for _ in range(3):
        best=min(((int((keep&(X@np.array(c)>(t:=np.floor(np.percentile(H@np.array(c),p/2))-1))).sum()),sum(map(abs,c)),c,t) for c in C),key=lambda v:v[:2]);n=keep.sum()
        if n and best[0]<n*.98:keep&=X@np.array(best[2])>best[3];R_.append([*best[2],float(best[3])])
        else:break
    h=np.ones(len(H),bool)
    for r in R_:h&=H@np.array(r[:3])>r[3]
    return R_,h.mean()*100,keep.mean()*100
for n,p in (('strict',4),('loose',.7)):r,h,x=pick(p);print(f'"{n}":{json.dumps(r)}  髪の{h:.0f}%が入り、他の{x:.1f}%が混ざる')
m=np.median(H,0)/255;m=np.where(m<=.04045,m/12.92,((m+.055)/1.055)**2.4);print('"pigment":',(m*1.0).round(3).tolist(),' "sheen":',(m*.68).round(3).tolist())
