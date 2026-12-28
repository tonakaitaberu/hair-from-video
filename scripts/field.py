"""輪郭の体積（背景に出た所を削る）と、測った点群から表面を引く"""
from base import *
from scipy.spatial import cKDTree
_v=CFG['volume'];X0=np.array(_v['min'],float);S=.0025;DM=tuple(int(round((b-a)/S)) for a,b in zip(_v['min'],_v['max']))
def carve(G):
    """箱の中の点が、どのコマでも輪郭の内側にある深さ"""
    cv2.setNumThreads(1);G=np.asarray(G);occ=np.full(len(G),1e3,'f4');F=frames()
    for k in range(0,NF,4):
        a=cv2.morphologyEx(fg(F[k]).astype('u1'),cv2.MORPH_OPEN,np.ones((2,2),'u1'));sd=(cv2.distanceTransform(a,2,5)-cv2.distanceTransform(1-a,2,5)).astype('f4')
        i=np.where(occ>-.02)[0];q,z=proj(G[i],k);v=ni.map_coordinates(sd,[q[:,1].clip(0,HH-1),q[:,0].clip(0,W-1)],order=1);occ[i]=np.minimum(occ[i],v*(z/FO))
    return occ
def hull():
    from multiprocessing import Pool
    ax=[X0[i]+S*np.arange(DM[i]) for i in range(3)];G=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3).astype('f4')
    n=min(8,os.cpu_count() or 4);o=np.empty(len(G),'f4');J=[np.arange(i,len(G),n) for i in range(n)] # 飛び飛びに分けて、担当ごとの量をそろえる
    with Pool(n) as p:
        for j,r in zip(J,p.map(carve,[G[j] for j in J],chunksize=1)):o[j]=r
    np.save(R+'work/hull.npy',o.reshape(DM))
def hair(P):
    """髪がある場所の箱に入り、体を除く箱に入らない点"""
    q=CFG['hair'];return boxes(P,q['include'])&~boxes(P,q['exclude'])
def clean():
    z=np.load(R+'work/cloud.npz');P,k,c,e,q=z['P'],z['k'],z['c'],z['e'],z['q'];V=np.load(R+'work/hull.npy');h=ni.map_coordinates(V,((P-X0)/S).T,order=1,cval=-1)
    m=hair(P)&(h>-.004)&(e<.5);P,k,c,q=P[m],k[m],c[m],q[m]
    # 孤立点を落とす
    vx=np.floor(P/.003).astype(int);_,inv,n=np.unique(vx,axis=0,return_inverse=True,return_counts=True);m=n[inv.ravel()]>=6
    np.savez(R+'work/hair.npz',P=P[m],k=k[m],c=c[m],q=q[m]);print('髪の点',m.sum())
class Field:
    def __init__(s):
        z=np.load(R+'work/hair.npz');s.P,s.k,s.c=z['P'],z['k'],z['c'];s.V=np.load(R+'work/hull.npy');s.cam_=np.stack([cam(i)[3] for i in range(NF)])
        _,i=np.unique(np.floor(s.P/.0012).astype(int),axis=0,return_index=True);s.Q=s.P[i];s.D=s.cam_[s.k[i]];s.tree=cKDTree(s.Q);s.cache={}
    def inside(s,p):return ni.map_coordinates(s.V,np.moveaxis((np.asarray(p)-X0)/S,-1,0),order=1,mode='nearest')
    def lift(s,q,k,near=None,r=3.,sm=2.):
        """コマkの画素の列を立体へ。近くのコマで測った点のうち手前の面の奥行きを使う"""
        if k not in s.cache:
            d=np.abs((s.k-k+NF//2)%NF-NF//2)<=15;P=s.P[d];u,z=proj(P,k);s.cache[k]=(cKDTree(u),z)
        T,z=s.cache[k];q=np.asarray(q,float);o=np.full(len(q),np.nan)
        for i,l in enumerate(T.query_ball_point(q,r)):
            if len(l)<5:continue
            v=np.sort(z[l]);
            if near is not None:v=v[(v>near[0])&(v<near[1])]
            if len(v)<5:continue
            a=v[int(len(v)*.12)];o[i]=np.median(v[v<a+.012])
        ok=~np.isnan(o);i=np.arange(len(q));s.miss=1-ok.mean()
        if ok.sum()<2:raise ValueError('奥行きなし')
        o=np.interp(i,i[ok],ni.median_filter(o[ok],5,mode='nearest'));o=ni.gaussian_filter1d(o,sm,mode='nearest');c,d=ray(q,k);f=cam(k)[3];return c+d*(o/-(d@f))[:,None]
    def along(s,p,n,rad=.0045,lim=(-.018,.014)):
        """点pから法線nの向きに、測った表面までの距離。見えていない所はnan"""
        o=np.full(len(p),np.nan)
        for i,l in enumerate(s.tree.query_ball_point(p,.0225)):
            if len(l)<4:continue
            l=np.array(l);v=s.Q[l]-p[i];t=v@n[i];g=(np.linalg.norm(v-t[:,None]*n[i],axis=1)<rad)&(t>lim[0])&(t<lim[1])&(s.D[l]@n[i]>.2)
            if g.sum()>=4:o[i]=np.median(t[g])
        return o
if __name__=='__main__':
    import time;t=time.time();hull();print('体積 %.0f秒'%(time.time()-t));clean();print('%.0f秒'%(time.time()-t))
