"""隣り合うコマの動き（オプティカルフロー）をつなぎ、画素ごとに光線を交わらせて奥行きを測る"""
import os
for v in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[v]='1'
import sys,time
from base import *
from multiprocessing import Pool
N_=9;H=min(HH,BOT+15);FL=R+'work/flow.npy'
def flow(k):
    cv2.setNumThreads(1);F=frames();dis=cv2.DISOpticalFlow_create(2);dis.setFinestScale(0);a,b=[cv2.cvtColor(np.asarray(F[i%NF][:H]),cv2.COLOR_BGR2GRAY) for i in (k,k+1)]
    M=np.load(FL,mmap_mode='r+');M[k,0]=dis.calc(a,b,None);M[k,1]=dis.calc(b,a,None)
def sm(fl,q):
    return np.concatenate([cv2.remap(np.asarray(fl,'f4'),z[None,:,0].astype('f4'),z[None,:,1].astype('f4'),1)[0] for z in np.array_split(q,len(q)//30000+1)])
def one(k):
    cv2.setNumThreads(1);F=frames();M=np.load(FL,mmap_mode='r');m=hairy(F[k]);m[BOT:]=0;ys,xs=np.where(m);p0=np.stack([xs,ys],1).astype('f4');N=len(p0);obs=[(k,p0,np.ones(N))];n=np.ones(N)
    for s in (1,-1):
        p=p0;ok=np.ones(N)
        for j in range(N_):
            i=(k+j)%NF if s>0 else (k-j-1)%NF;f,h=(M[i,0],M[i,1]) if s>0 else (M[i,1],M[i,0])
            d=sm(f,p);q=p+d;ok=ok*(np.linalg.norm(sm(h,q)+d,axis=1)<.6);p=q
            if j%3==2:obs.append(((k+s*(j+1))%NF,p,ok));n=n+ok
    A=np.zeros((N,6));b=np.zeros((N,3));ix=((0,0),(0,1),(0,2),(1,1),(1,2),(2,2))
    for i,q,ok in obs:
        c,d=ray(q,i);dc=d@c
        for a,(u,v) in enumerate(ix):A[:,a]+=ok*((u==v)-d[:,u]*d[:,v])
        b+=ok[:,None]*(c-d*dc[:,None])
    g=n>=4;Q=np.empty((g.sum(),3,3))
    for a,(u,v) in enumerate(ix):Q[:,u,v]=Q[:,v,u]=A[g,a]
    P=np.linalg.solve(Q,b[g][...,None])[...,0];e=np.zeros(len(P))
    for i,q,ok in obs:e+=ok[g]*np.linalg.norm(proj(P,i)[0]-q[g],axis=1)
    e/=n[g];w=e<.7;ii=np.where(g)[0][w];return k,p0[ii].astype('i2'),P[w].astype('f4'),e[w].astype('f4'),np.asarray(F[k])[ys[ii],xs[ii]],N
if __name__=='__main__':
    t=time.time();np.lib.format.open_memmap(FL,'w+','f2',(NF,2,H,W,2)).flush()
    with Pool(min(12,os.cpu_count() or 4)) as p:
        p.map(flow,range(NF),chunksize=4);print('動き %.0f秒'%(time.time()-t),flush=True);r=p.map(one,range(0,NF,3),chunksize=1)
    np.savez(R+'work/cloud.npz',k=np.concatenate([np.full(len(x[1]),x[0]) for x in r]),q=np.concatenate([x[1] for x in r]),P=np.concatenate([x[2] for x in r]),e=np.concatenate([x[3] for x in r]),c=np.concatenate([x[4] for x in r]))
    a=sum(len(x[1]) for x in r);print('点',a,'測れた割合 %.2f'%(a/sum(x[5] for x in r)),'%.0f秒'%(time.time()-t))
