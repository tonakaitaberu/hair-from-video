"""動画の特徴点を追い、回転台のカメラ（角度・距離・見下ろし角・軸の位置）を解く"""
import cv2,numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from base import R,CFG,SC,W,HH
F=np.load(R+'work/frames.npy');n=len(F);g=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in F]
lk=dict(winSize=(17,17),maxLevel=2,criteria=(3,30,.01));T=[]
for s in range(0,n,12):
    m=(np.abs(F[s].astype(int)-F[s][5,5]).max(-1)>30).astype('u1');m=cv2.erode(m,np.ones((7,7)));m[CFG['camera']['ignoreBelow']:]=0
    p=cv2.goodFeaturesToTrack(g[s],260,.004,9,mask=m*255);tr=[p[:,0]];ok=np.ones(len(p),bool)
    for j in range(1,25):
        a,b=g[(s+j-1)%n],g[(s+j)%n];q,st,_=cv2.calcOpticalFlowPyrLK(a,b,p,None,**lk);r,_,_=cv2.calcOpticalFlowPyrLK(b,a,q,None,**lk);ok&=(st[:,0]==1)&(np.linalg.norm(r-p,axis=-1)[:,0]<.5);p=q;tr.append(q[:,0])
        if j==14:ok14=ok.copy()
    tr=np.array(tr)
    for i in np.where(ok14)[0]:
        L=25 if ok[i] else 15;w=tr[:L,i]
        if np.linalg.norm(w[-1]-w[0])>3:T.append((s,w[::3 if L==25 else 2]*1., 3 if L==25 else 2))
print('追えた点',len(T))
o=[(i,(s+k*st)%n,x,y) for i,(s,w,st) in enumerate(T) for k,(x,y) in enumerate(w)];o=np.array(o);pi=o[:,0].astype(int);fr=o[:,1].astype(int);uv=o[:,2:]
AX=W/2+1;CY=HH/2;K=8 # 角度のゆらぎは周期関数8項
def ang(c,k):
    t=2*np.pi*k/n;h=np.arange(1,K//2+1);return t+(np.sin(t[:,None]*h)*c[:K//2]+(np.cos(t[:,None]*h)-1)*c[K//2:]).sum(1)
def project(x,P,k):
    # x: 1/距離, 見下ろし角, 軸の画素x, 中心y, 傾き, 角度の係数
    a=ang(x[5:],k);X=np.cos(a)*P[:,0]-np.sin(a)*P[:,2];Z=np.sin(a)*P[:,0]+np.cos(a)*P[:,2];Y=P[:,1]
    e=x[1];y=Y*np.cos(e)-Z*np.sin(e);z=Z*np.cos(e)+Y*np.sin(e);s=1/SC/(1-z*x[0]);u,v=X*s,-y*s;c,d=np.cos(x[4]),np.sin(x[4]);return np.stack([x[2]+u*c-v*d,x[3]+u*d+v*c],1)
nc=5+K;N=len(T);x0=np.r_[.12,0,AX,CY,0,np.zeros(K)]
# 初期位置: 平行投影の最小二乗
P0=np.zeros((N,3));
for i in range(N):
    m=pi==i;a=2*np.pi*fr[m]/n;A=np.stack([np.cos(a),-np.sin(a)],1);s=np.linalg.lstsq(A,(uv[m,0]-AX)*SC,rcond=None)[0];P0[i]=[s[0],(CY-uv[m,1].mean())*SC,s[1]]
S=lil_matrix((2*len(o)+K,nc+3*N),dtype=int);r=np.arange(len(o))
for q in range(2):
    S[2*r+q,:nc]=1
    for j in range(3):S[2*r+q,nc+3*pi+j]=1
S[2*len(o):,5:nc]=1
def res(x):
    d=project(x[:nc],x[nc:].reshape(-1,3)[pi],fr)-uv;return np.r_[d.ravel(),x[5:nc]*30]
s=least_squares(res,np.r_[x0,P0.ravel()],jac_sparsity=S,loss='soft_l1',f_scale=.7,x_scale='jac',max_nfev=60)
x=s.x[:nc];e=np.linalg.norm(res(s.x)[:-K].reshape(-1,2),axis=1);print('誤差px 中央',np.median(e),'90%',np.percentile(e,90))
print('距離m %.2f 見下ろし%.2f度 軸x%.1f 中心y%.1f 傾き%.2f度'%(1/x[0],np.degrees(x[1]),x[2],x[3],np.degrees(x[4])))
k=np.arange(0,192,12);print('角度',np.degrees(ang(x[5:],k)).round(1));np.save(R+'work/cam.npy',x);np.save(R+'work/pts.npy',np.c_[s.x[nc:].reshape(-1,3),[np.median(e[pi==i]) for i in range(N)]])
