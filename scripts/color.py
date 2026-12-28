"""束ごとの色を一周画像から採る。奥行き判定で実際に見えている点だけを使い、元画像と描画の比を倍率にする"""
import pickle,os
from base import *
K=pickle.load(open(R+'work/locks.pkl','rb'));f=R+'work/gain.pkl';G=pickle.load(open(f,'rb')) if os.path.exists(f) else {}
def dense(X):return ni.zoom(X,(1,3,1),order=1)
P=np.vstack([dense(k[1]).reshape(-1,3) for k in K]);Nn=np.vstack([dense(k[2]).reshape(-1,3) for k in K]);NB=5
ID=np.concatenate([np.full(k[1].shape[0]*k[1].shape[1]*3,i) for i,k in enumerate(K)]);TB=np.concatenate([np.repeat((k[3]*NB).astype(int).clip(0,NB-1),k[1].shape[1]*3) for k in K])
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4);acc={}
for d in range(0,NF,8):
    a,b=np.asarray(frames()[d]),cv2.imread(R+f'r/{d:03d}.png',-1);ok=cv2.erode((hairy(a)&(b[...,3]>200)).astype('u1'),np.ones((5,5),'u1'))>0;a,b=[lin(cv2.blur(x[...,2::-1].astype('f4')/255,(9,9))) for x in (a,b)]
    q,z=proj(P,d);c=(q/4).astype(int);c[:,0]=c[:,0].clip(0,W//4-1);c[:,1]=c[:,1].clip(0,HH//4-1);Z=np.full((HH//4,W//4),99.);np.minimum.at(Z,(c[:,1],c[:,0]),z);Z=ni.minimum_filter(Z,3)
    v=(z<Z[c[:,1],c[:,0]]+.005)&(Nn@cam(d)[3]>.35);x,y=q[v].astype(int).clip(0,[W-1,HH-1]).T;m=ok[y,x];x,y=x[m],y[m];r=np.clip(a[y,x]/np.maximum(b[y,x],.01),.4,2.2);key=ID[v][m]*NB+TB[v][m]
    o=key.argsort();key,r=key[o],r[o];u,s=np.unique(key,return_index=True)
    for k,g in zip(u,np.split(r,s[1:])):
        if len(g)>12:acc.setdefault(k,[]).append((len(g),np.median(g,0)))
for i,k in enumerate(K):
    g=np.full((NB,3),np.nan)
    for t in range(NB):
        e=acc.get(i*NB+t)
        if e:w=np.array([x[0] for x in e],float);g[t]=np.exp((np.log([x[1] for x in e])*w[:,None]).sum(0)/w.sum())
    if np.isnan(g).all():continue
    h=~np.isnan(g[:,0]);g=np.stack([np.interp(np.arange(NB),np.where(h)[0],g[h,j]) for j in range(3)],1)
    G[k[0]]=np.clip(G.get(k[0],np.ones((NB,3)))*g**.8,.45,2.2)
from readings import SHEET
grp=lambda n:'前' if n in SHEET else '頭' if n[0]=='頭' else '房'
for q in '頭房前':
    n=[k[0] for k in K if grp(k[0])==q];S=[x for x in n if x in G]
    if not S:continue
    M=np.exp(np.mean([np.log(G[x]) for x in S],0));M=ni.gaussian_filter1d(M,1,axis=0,mode='nearest')
    for x in n:G[x]=M*((G[x]/M).mean(1,keepdims=True).clip(.8,1.25)**.35 if x in S and q!='頭' else 1)
    print(q,M.round(2).tolist())
pickle.dump(G,open(f,'wb'))
