from field import *
from readings import *
import json
unit=lambda x:x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-9)
ease=lambda t:(lambda x:x*x*(3-2*x))(np.clip(t,0,1))
rd=lambda s:np.array([[float(v) for v in p.split(',')] for p in s.split()])
def resample(p,n):
    p=np.asarray(p,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:3],axis=0),axis=1))];t=np.linspace(0,s[-1],n);return np.stack([np.interp(t,s,p[:,k]) for k in range(p.shape[1])],1)
def curve(p,n):
    """点を通るなめらかな線（単調な3次補間なので行き過ぎない）"""
    from scipy.interpolate import PchipInterpolator as I
    p=np.asarray(p,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:min(3,p.shape[1])],axis=0),axis=1))];return I(s,p)(np.linspace(0,s[-1],n))
_G={};REFD=CFG['camera'].get('referenceDistance') or D # 1mあたりの画素を出す距離
def snap(q,k,r=2.6):
    """OpenCVで出した色の境目へ、読んだ線を吸い寄せる"""
    if k not in _G:
        l=cv2.GaussianBlur(cv2.cvtColor(np.asarray(frames()[k]),cv2.COLOR_BGR2LAB),(0,0),.8).astype('f4');gx,gy=[cv2.Sobel(l,cv2.CV_32F,*d,ksize=3) for d in ((1,0),(0,1))];_G[k]=np.sqrt((gx**2+gy**2).sum(-1))
    t=np.gradient(q,axis=0);n=unit(np.stack([-t[:,1],t[:,0]],1));h=np.arange(-r,r+.1,.4);v=np.stack([ni.map_coordinates(_G[k],[(q+n*x)[:,1],(q+n*x)[:,0]],order=1) for x in h],1)*np.exp(-(h/r)**2);v/=v.max(1,keepdims=True)+1e-6
    v=ni.gaussian_filter1d(v,3,axis=0);o=ni.gaussian_filter1d(h[v.argmax(1)],2.5)*np.minimum(1,np.linspace(0,1,len(q))[::-1]*8);return q+n*o[:,None]
def tri(a,ka,b,kb):
    A=np.zeros((3,3));y=np.zeros(3)
    for q,k in ((a,ka),(b,kb)):c,d=ray(np.array(q,float),k);M=np.eye(3)-np.outer(d,d);A+=M;y+=M@c
    return np.linalg.solve(A,y)
class Lock:pass
def ring(name,F,B,N,t,free=True,**kw):
    """表の面Fと裏の面Bを縁でつないだ、閉じた束"""
    k=Lock();k.name=name;k.F,k.B,k.NF=F,B,N;k.t=t;k.u=np.linspace(0,1,F.shape[1]);k.w=np.linalg.norm(np.diff(F,axis=1),axis=2).sum(1);k.len=np.linalg.norm(np.diff(F[:,F.shape[1]//2],axis=0),axis=1).sum();k.free=free;k.tube=False;k.__dict__.update(kw);return k
def normals(P,ref):
    n=np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1));n*=np.sign((n*ref).sum(-1,keepdims=True)+1e-12);l=np.linalg.norm(n,axis=-1,keepdims=True);return unit(np.where(l>1e-10,n/np.maximum(l,1e-12),ref))
def nansmooth(o,s):
    m=~np.isnan(o);w=ni.gaussian_filter(m.astype(float),s,mode='nearest');return np.where(w>.02,ni.gaussian_filter(np.where(m,o,0.),s,mode='nearest')/np.maximum(w,1e-6),0.),w
def sheet(f,name,rows=60,cols=11):
    k,a,b,sink=SHEET[name];a,b=[snap(curve(rd(s),rows),k) for s in (a,b)];a[-1]=b[-1]=(a[-1]+b[-1])/2;tn=unit(b-a+1e-9);ins=np.minimum(1.2,np.linalg.norm(b-a,axis=1)*.25)[:,None]
    A=f.lift(a+tn*ins,k);ma=f.miss;B=f.lift(b-tn*ins,k);mb=f.miss
    # 画素の位置は縁に戻し、奥行きだけ使う
    def back(P,q):c,d=ray(q,k);fw=cam(k)[3];z=(P-c)@fw;return c+d*(z/(d@fw))[:,None]
    # 奥行きの乱れを、はずれ値に強い低い次数の曲線でならす。先端は別の向きと合わせて固定する
    c0=cam(k)[0];fw=cam(k)[3];za,zb=-(A-c0)@fw,-(B-c0)@fw;kt,q2=TIP[name];zt=-(tri(b[-1],k,rd(q2)[0],kt)-c0)@fw;tt=np.linspace(-1,1,rows);V=np.polynomial.chebyshev.chebvander(tt,5)
    def fitz(z,w0):
        w=w0.copy()
        for _ in range(12):
            H=np.vstack([V*w[:,None],V[-1:]*40,np.diag([0,0,.6,1.2,2,3.])]);y=np.r_[z*w,zt*40,np.zeros(6)];c=np.linalg.lstsq(H,y,rcond=None)[0];w=w0/(1+(np.abs(V@c-z)/.004)**2)
        return V@c
    w0=1-.9*ease((tt-.5)/.4);za,zb=fitz(za,w0),fitz(zb,w0);print(name,'先端の奥行き',round(float(zt),3),end=' ')
    A,B=[c0+ray(q,k)[1]*(z/-(ray(q,k)[1]@fw))[:,None] for z,q in ((za,a),(zb,b))];e=ease((np.linspace(0,1,rows)-.86)/.14)[:,None];m=(A+B)/2;x=np.linspace(-1,1,cols);W=np.linalg.norm(B-A,axis=1);view=cam(k)[3];t=np.linspace(0,1,rows)
    P=A[:,None]*(1-x[None,:,None])/2+B[:,None]*(1+x[None,:,None])/2;flat=P.copy();N=normals(P,np.broadcast_to(unit(view*.8+unit(m-np.array([0,OH[1]-.005,0]))*.6)[:,None],P.shape));N=unit(ni.gaussian_filter(N,(4,2,0),mode='nearest'))
    bul=(np.minimum(.17*W,.012))[:,None]*(1-x**2);P=P+N*bul[...,None]
    o=f.along(P.reshape(-1,3),N.reshape(-1,3),lim=(-.010,.012)).reshape(rows,cols);s,w=nansmooth(o,(5.,1.6));s*=np.clip(w*3,0,1)*(1-x**4)*(1-ease((t-.8)/.2)[:,None]);P=P+N*s[...,None]
    gr=-.0014*np.clip((np.abs(x)-.72)/.28,0,1)**1.5*np.minimum(1,W/.01)[:,None];P=P+N*gr[...,None];P=P-N*(ease(1-t/.35)*sink*.001)[:,None,None]
    th=np.minimum(.30*W,.0075);Bk=flat-N*(ease(1-t/.35)*sink*.001)[:,None,None]-N*(th[:,None]*np.sqrt(1-x**2)*.8)[...,None];N=normals(P,N)
    print(name,'奥行きの欠け %.2f %.2f'%(ma,mb),'幅mm %.0f'%(W.max()*1000),'表面を測れた %.2f'%np.mean(~np.isnan(o)));return ring(name,P,Bk,N,t,sheet=True)

mir=lambda P:np.asarray(P)*[-1,1,1]+[2*XC,0,0]
def surface(x):
    """方向ごとの半径の表から、頭の丸みへ点を落とす関数を作る"""
    O=OH;na=x.shape[1]
    def on(p,lift=0.):
        d=np.asarray(p,float)-O;r=np.linalg.norm(d,axis=-1,keepdims=True);az=np.degrees(np.arctan2(d[...,0],d[...,2]));el=np.degrees(np.arcsin((d/r)[...,1]));X=np.hstack([x,x[:,:1]]);return O+d/r*(ni.map_coordinates(X,[(el+70)/5,(az+180)/4],order=1,mode='nearest')+lift)[...,None]
    on.data=x;return on
def dome(f):
    """頭皮側の丸み。測った点の、中心からの距離を方向ごとに集め、見えない所はなめらかに補う"""
    from scipy import sparse as sp
    from scipy.sparse.linalg import spsolve
    O=OH;P=f.Q;d=P-O;r=np.linalg.norm(d,axis=1);az=np.degrees(np.arctan2(d[:,0],d[:,2]));el=np.degrees(np.arcsin(d[:,1]/r));q=HD['dome'];ok=(r<q['maxRadius'])&boxes(P,q['include'])&~boxes(P,q['exclude'])&((np.abs(az)>q['azimuthOver'])|(el>q['elevationOver']))
    na,ne=90,33;i=((el[ok]+70)/5).round().astype(int).clip(0,ne-1);j=((az[ok]+180)/4).round().astype(int)%na;T=np.zeros((ne,na));W=np.zeros((ne,na))
    for a in range(ne):
        for b in range(na):
            v=r[ok][(i==a)&(j==b)]
            if len(v)>=6:T[a,b]=np.median(v);W[a,b]=1
    n=ne*na;I=np.arange(n).reshape(ne,na);D=sp.eye(n)*0;l,q=np.roll(I,1,1),np.roll(I,-1,1);o=np.ones(n);Hx=sp.csr_matrix((np.r_[-2*o,o,o],(np.r_[I.ravel(),I.ravel(),I.ravel()],np.r_[I.ravel(),l.ravel(),q.ravel()])),(n,n));a=I[1:-1].ravel();o=np.ones(len(a));Hy=sp.csr_matrix((np.r_[-2*o,o,o],(np.r_[a,a,a],np.r_[a,I[:-2].ravel(),I[2:].ravel()])),(n,n))
    x=spsolve((sp.diags(W.ravel())+.25*(Hx.T@Hx+Hy.T@Hy)+1e-4*sp.eye(n)).tocsc(),W.ravel()*T.ravel()+1e-4*HD['dome']['radius']).reshape(ne,na);x=(x+x[:,(na-np.arange(na))%na])/2 if HD['symmetric'] else x;print('頭の丸み 測れた方向 %.2f 半径mm %.0f〜%.0f'%(W.mean(),x.min()*1000,x.max()*1000))
    return surface(x),O
def hit(on,O,q,k):
    c,d=ray(q,k);h=np.arange(*(HD.get('hitRange') or (D-.35,D+.35)),.001);o=[]
    for v in d:
        p=c+v*h[:,None];g=np.linalg.norm(p-O,axis=1)-np.linalg.norm(on(p)-O,axis=1);i=(g<0).argmax() if (g<0).any() else g.argmin();o.append(p[i])
    return np.array(o)
def scalp(f):
    on,O=dome(f)
    if SCALP['type']=='none':return [],None,on
    RIM,TIE=SCALP['rim'],SCALP['tie'];rim=np.vstack([(lambda h:np.where(np.array([i==0 or (i==1 and v[1]<150) for v in q])[:,None]*np.array([[1,0,0]],bool),XC-.0035,h))(hit(on,O,q,k)) for i,(k,s) in enumerate(RIM) for q in [curve(rd(s),24)]]);rim=on(rim);rim[:,0]=np.where((np.abs(rim[:,0]-XC)<.012),XC-.0035,rim[:,0]);rim=on(rim);rim=resample(np.vstack([rim,rim[:1]]),35)[:-1];kt,qt,k2,q2=TIE;tie=tri(qt,kt,q2,k2);tie=on(tie[None])[0];out=[];patch=[];n=len(rim);print('結び目',tie.round(3))
    def line(p,off):
        t=np.linspace(0,1,40)[:,None];v=p-tie;e=tie+off;q=p*(1-t)+e*t;q=q+np.array([0,-1,0])*(np.sin(np.pi*t**.8)*.10*np.linalg.norm(v[[0,2]]));return on(q)
    # 結び目では細い輪に並べる
    ax=unit(tie-O);e1=unit(np.cross(ax,[0,1,0]));e2=np.cross(e1,ax);L=[]
    for i,p in enumerate(rim):
        d=p-tie;d=d-ax*(d@ax);fr=ease((p[2]-.0)/.03);q=line(p,unit(d)*.014);L.append(on(q,0)-unit(q-O)*(fr*.005*(1-np.linspace(0,1,40)**1.5))[:,None])
    for s in (1,-1):
        for i in range(n):
            A,B=L[i],L[(i+1)%n];A,B=(A,B) if s>0 else (mir(A),mir(B));rows=40;cols=9;x=np.linspace(-1,1,cols);t=np.linspace(0,1,rows);W=np.linalg.norm(B-A,axis=1);C=(A+B)/2;P=A[:,None]*(1-x[None,:,None])/2+B[:,None]*(1+x[None,:,None])/2
            oo=O if s>0 else mir(O);N=np.broadcast_to(unit(C-oo)[:,None],P.shape);h=np.minimum(.04*W,.0008)[:,None]*(1-x**2)-.0002*np.clip((np.abs(x)-.6)/.4,0,1)**1.5*np.minimum(1,W/.01)[:,None];F=P+N*h[...,None];Bk=P-N*(.004*np.sqrt(1-x**2))[...,None];out.append(ring(f'頭{"L" if s>0 else "R"}{i+1}',F,Bk,normals(F,N),t,free=False))
    return out,tie,on

def tail(f,tie,side):
    """ツインテール。根元から先端まで通った束を並べ、測った表面に合わせて変形させる"""
    T=np.array(TRUNK,float);out=[];kb,ks=TUBES['frames'];v0,v1=TUBES['body'];vq=np.arange(v0,v1+1,20.);mr=TUBES.get('mirror')
    f3=lambda a,v,b:tri((a,v),kb,(b,v),ks)
    if side=='R':
        if mr and 'side' in mr:mc,mg,my,mh=mr['back'];f3=lambda a,v,b:tri((mc-a+mg*ease((v-my)/mh),v),kb,(mr['side']-b,v),(NF-ks)%NF)
        else:f3=lambda a,v,b:mir(tri((a,v),kb,(b,v),ks))
    I=lambda v,j:np.interp(v,T[:,0],T[:,j]);rows=150;cols=33;ph=np.linspace(0,2*np.pi,cols)
    def widen(v,x):return x
    specs=[]
    for n,((s,w),(ra,rb),tip) in TAIL.items():
        c=[];h=[]
        top=np.array(TUBES['top'],float)
        for a,v,b in top:c.append(f3(a+s*0,v+(3 if s<0 else 0)+4*abs(w),b+w*14));h.append((6*SC,8*SC))
        for v in vq:
            xo,xi,zf,zb=[I(v,j) for j in (1,2,3,4)];ca,ha,cb,hb=(xo+xi)/2,(xi-xo)/2,(zf+zb)/2,(zb-zf)/2;e=ease((v-T[0,0])/60)*.45+.55
            c.append(f3(widen(v,ca-s*ha*1.0),v,cb+w*hb));h.append((ha*ra*SC*e,hb*rb*SC*e))
        for a,v,b,ha,hb in rd(tip):c.append(f3(widen(v,a),v,b));h.append((ha*SC,hb*SC))
        specs.append((n,c,h))
    for n,s in FREE.items():
        q=rd(s);specs.append((n,[f3(widen(v,a),v,b) for a,v,b,_,_ in q],[(x*SC,y*SC) for *_,x,y in q]))
    for n,c,h in specs:
        q=curve(np.hstack([np.array(c),np.array(h)]),rows);C=ni.gaussian_filter1d(q[:,:3],1.5,axis=0,mode='nearest');H=np.maximum(q[:,3:],.0004)
        tg=unit(np.gradient(C,axis=0));bk=np.array([0,0,-1.]);X=unit(np.cross(tg,np.array([0,0,-1.])));X=unit(ni.gaussian_filter1d(X,2,axis=0,mode='nearest'))
        for i in range(1,rows):
            if X[i]@X[i-1]<0:X[i]*=-1
        Y=unit(np.cross(X,tg));e=2.4;ca,sa=np.cos(ph),np.sin(ph);cx,cy=np.sign(ca)*np.abs(ca)**(2/e),np.sign(sa)*np.abs(sa)**(2/e)
        P=C[:,None]+X[:,None]*(H[:,0][:,None]*cx)[...,None]+Y[:,None]*(H[:,1][:,None]*cy)[...,None];t=np.linspace(0,1,rows);k=ring(n+side,P,None,unit(P-C[:,None]),t);k.tube=True;k.C0,k.X,k.Y,k.H=C,X,Y,H;k.u=np.linspace(0,1,cols);k.free=n;k.dirs=lambda j,k=k:(k.X,k.Y)[j];out.append(k)
    return out
def buried(p,k):
    """点pが束kの内側にあるか"""
    from scipy.spatial import cKDTree
    d,i=cKDTree(k.C0).query(p);v=p-k.C0[i];a=(v*k.X[i]).sum(1)/np.maximum(k.H[i,0],1e-5);b=(v*k.Y[i]).sum(1)/np.maximum(k.H[i,1],1e-5);T=unit(np.gradient(k.C0,axis=0));return (np.abs(a)**2.4+np.abs(b)**2.4<.92)&(np.abs((v*T[i]).sum(1))<.006)
_M={}
def masks(k):
    if k not in _M:
        x=np.asarray(frames()[k]);h=(loose(x)&fg(x)).astype('u1');h=cv2.morphologyEx(cv2.morphologyEx(h,cv2.MORPH_CLOSE,np.ones((5,5),'u1')),cv2.MORPH_OPEN,np.ones((2,2),'u1'));F=fg(x).astype('f4')
        if CFG['outline']['back'][0]<=k<=CFG['outline']['back'][1]:F=h.astype('f4');F[:ROWH]=fg(x)[:ROWH] # 後ろ向きでは髪が一番手前。髪と体の色の境目も輪郭になる
        _M[k]=(F,cv2.dilate(h,np.ones((3,3),'u1')).astype('f4'))
    return _M[k]
def paint(m,P,k):
    """面を塗って、いまの形の範囲を出す"""
    u=np.round(proj(P,k)[0]*8).astype(np.int32)
    for i in range(0,len(u)-1,2):
        j=min(i+2,len(u)-1);cv2.fillConvexPoly(m,cv2.convexHull(np.vstack([u[i],u[j]]).reshape(-1,1,2)),1,shift=3)
def outline(K,static,view=range(0,NF,6)):
    """束の縁から、動画の輪郭線までの距離。輪郭を作っている点だけ測る"""
    P=[k.F.reshape(-1,3) for k in K];N=[(unit(k.F-k.C0[:,None]) if k.tube else k.NF).reshape(-1,3) for k in K];n=np.cumsum([0]+[len(p) for p in P]);P=np.vstack(P);N=np.vstack(N);out=np.full((len(view),len(P)),np.nan,'f4');s=np.arange(-16,16.1,.5)
    for a,k in enumerate(view):
        m=np.zeros((HH,W),'u1')
        for q in static:paint(m,q,k)
        for q in K:paint(m,q.F,k)
        F,T=masks(k);_,r,up,fw=cam(k);u,z=proj(P,k);nn=np.stack([N@r,-(N@up)],1);l=np.linalg.norm(nn,axis=1);e=np.where((np.abs(N@fw)<.38))[0];nn=nn/np.maximum(l,1e-6)[:,None];q=u[e]+nn[e]*2.2;g=lambda A,q:A[q[...,1].round().astype(int).clip(0,HH-1),q[...,0].round().astype(int).clip(0,W-1)]
        e=e[g(m,q)==0];Q=u[e][:,None]+nn[e][:,None]*s[None,:,None];f=g(F,Q)>.5;t=g(T,Q)>.5;c=len(s)//2;d=np.full(len(e),np.nan)
        on=f[:,c];fo=~f[:,c:];i=fo.argmax(1);ok=on&fo.any(1);ii=np.arange(len(e));cs=np.cumsum(t[:,c:],1);ok&=(cs[ii,np.maximum(i-1,0)]>=.75*i)&t[ii,(c+i-2).clip(0,len(s)-1)];d[ok]=(s[c+i]-.25)[ok]
        bi=f[:,:c+1][:,::-1];i=bi.argmax(1);ok=~on&bi.any(1)&t[ii,(c-i-2).clip(0)];d[ok]=(s[c-i]+.25)[ok];out[a,e]=d*z[e]/FO/l[e]
    c=(~np.isnan(out)).sum(0)
    import warnings
    with warnings.catch_warnings():warnings.simplefilter('ignore');o=np.nanmedian(out,0)
    o[c<1]=np.nan;return [o[n[i]:n[i+1]] for i in range(len(K))]
def headfit(H,S,T0,tie,on,it=3):
    """前髪と頭皮側を、動画の輪郭線へ寄せる。ずれを滑らかな場にして全部の束へ同じように配る"""
    from scipy.spatial import cKDTree
    K=H+S
    # 前髪の付け根は頭の丸みへ沈めて、頭皮側の束と段差なくつなぐ
    for k in H:
        if k.t[0]==0 and k.F[0,:,1].mean()>TOPY and k.name not in CAP:
            w=(1-ease(k.t/.42))[:,None,None];wd=1+.30*(1-ease(k.t/.6))[:,None,None];ce=k.F.mean(1,keepdims=True);k.F=ce+(k.F-ce)*wd;k.B=ce+(k.B-ce)*wd
            cr=on(np.array([[XC,*HD['crownYZ']]]))[0];sh=lambda X:X+unit(cr-X)*np.minimum(np.linalg.norm(cr-X,axis=-1,keepdims=True)*.8,.024)*(1-ease(k.t/.26))[:,None,None] # 付け根を頭頂側へ延ばして重ねる
            for a,l in (('F',.0012),('B',-.003)):X=getattr(k,a);setattr(k,a,X*(1-w)+on(sh(X),l)*w)
            k.NF=normals(k.F,k.NF)
        elif k.name in CAP:
            c=k.F[0].mean(0);v=on(c[None],-.001)[0]-c;w=(1-ease(k.t/.45))[:,None,None];k.F=k.F+v*w;k.B=k.B+v*w
    for r in range(it):
        d=np.concatenate(outline(K,[k.F for k in T0]));tt=np.concatenate([np.repeat(k.t if k in H else 0*k.t,k.F.shape[1]) for k in K]);P=np.vstack([k.F.reshape(-1,3) for k in K]);N=np.vstack([k.NF.reshape(-1,3) for k in K]);far=np.full(len(P),1.) if tie is None else np.minimum(np.linalg.norm(P-tie,axis=1),np.linalg.norm(P-mir(tie),axis=1));ok=ease((far-.045)/.03)*(1-ease((tt-.45)/.35));m=~np.isnan(d)&(ok>.3);print('頭の輪郭',r+1,'%.1fmm'%(np.abs(d[m]).mean()*1000),m.sum());Pm=P[m];T=cKDTree(Pm);dm=d[m];Nm=N[m]*dm[:,None]*ok[m][:,None];q=np.zeros((len(P),3))
        for i,l in enumerate(T.query_ball_point(P,.06)):
            if l:
                w=np.exp(-((Pm[l]-P[i])**2).sum(1)/(2*.024**2));q[i]=(w@Nm[l])/(w.sum()+1.)
        j=0
        for k in K:
            s=k.F.shape[:2];z=ni.gaussian_filter(q[j:j+s[0]*s[1]].reshape(*s,3),(4,2,0),mode='nearest').clip(-.008,.008)*.8;j+=s[0]*s[1];k.F=k.F+z
            if k.B is not None:k.B=k.B+z
    for k in K:k.NF=normals(k.F,k.NF)
_E={}
def linemap(k):
    """OpenCVで出す2種類の線: 髪と肌・背景の境目(向き付き)と、束どうしの間の暗い谷線"""
    if k not in _E:
        x=np.asarray(frames()[k]);h=(loose(x)&fg(x)).astype('u1');h=cv2.morphologyEx(cv2.morphologyEx(h,cv2.MORPH_CLOSE,np.ones((3,3),'u1')),cv2.MORPH_OPEN,np.ones((3,3),'u1'));m=cv2.GaussianBlur(h.astype('f4'),(0,0),1.1);gx,gy=[-cv2.Sobel(m,cv2.CV_32F,*d,ksize=3)/8 for d in ((1,0),(0,1))]
        L=cv2.GaussianBlur(cv2.cvtColor(x,cv2.COLOR_BGR2LAB)[...,0].astype('f4'),(0,0),.8);v=np.clip((cv2.morphologyEx(L,cv2.MORPH_BLACKHAT,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))-2)/12,0,1)*cv2.erode(h,np.ones((5,5),'u1'));_E[k]=(gx/.33,gy/.33,cv2.GaussianBlur(v,(0,0),.7))
    return _E[k]
def bez(n,cuts=()):
    """3次ベジェの基底。cuts で区切ると、向きをそろえて(C1)つないだ複数本になる"""
    from scipy.interpolate import BSpline
    kn=np.r_[[0]*4,np.repeat(cuts,2),[1]*4].astype(float);return BSpline.design_matrix(np.linspace(0,1,n).clip(0,1-1e-12),kn,3).toarray()
def handles(c,cuts=()):
    """基底の係数 → 1本ごとの制御点4つ"""
    n=1201;E=bez(n,cuts)@c;t=np.linspace(0,1,n);s=np.array([0,1/3,2/3,1]);B=np.stack([(1-s)**3,3*s*(1-s)**2,3*s*s*(1-s),s**3],1);e=[0,*cuts,1];return [np.linalg.solve(B,np.stack([np.interp(a+(b-a)*s,t,E[:,j]) for j in range(3)],1)).round(5).tolist() for a,b in zip(e[:-1],e[1:])]
BEZ={}
def edgefit(H,span=32,step=4,it=8):
    """各束の両縁を、複数のコマの線に同時に合う1本のなめらかな立体曲線へ直す"""
    log={}
    for k in H:
        k0=SHEET[k.name][0];R_=k.F.shape[0];k.F,k.B=[ni.gaussian_filter1d(X,2.5,axis=0,mode='nearest') for X in (k.F,k.B)];new=[];res=[]
        for col,sg in ((0,-1),(-1,1)):
            E0=k.F[:,col].copy();out=unit(k.F[:,col]-k.F[:,col+(3 if col==0 else -3)]);N=k.NF[:,k.F.shape[1]//2]
            best=None
            top=k.t[0]==0 and E0[0,1]>TOPY and k.name not in CAP
            for cuts in (((.33,),(.33,.72)) if top else ((),(.62,))):
              V=bez(R_,cuts);M_=V.shape[1];D2=np.diff(np.eye(M_),2,axis=0);E=V@np.linalg.lstsq(V,E0,rcond=None)[0]
              for r in range(it):
                  win=6. if r<3 else 3.5;s=np.arange(-win,win+.1,.5);A=np.zeros((M_*3,)*2);y=np.zeros(M_*3);rr=[]
                  for d in range(-span,span+1,step):
                      f=(k0+d)%NF;c,ri,up,fw=cam(f);vis=(N@fw)>.35
                      if vis.sum()<4:continue
                      u,z=proj(E,f);J=FO/z[:,None,None]*np.stack([ri,-up])[None];o=np.einsum('nij,nj->ni',J,out);tg=unit(np.gradient(u,axis=0));n=np.stack([-tg[:,1],tg[:,0]],1);n*=np.sign((n*o).sum(1,keepdims=True)+1e-9);q=u[:,None]+n[:,None]*s[None,:,None];gx,gy,va=linemap(f);rd_=lambda M:ni.map_coordinates(M,[q[...,1],q[...,0]],order=1,mode='nearest')
                      b=np.clip(rd_(gx)*n[:,:1]+rd_(gy)*n[:,1:],0,1);S=np.maximum(b,.45*rd_(va))*np.exp(-(s/(win*.7))**2);i=S.argmax(1);w=S[np.arange(R_),i];w=np.where(vis&(w>.18),w,0)*ease((np.linspace(0,1,R_)-.22)/.15);t=s[i];rr.append((w*np.abs(t)).sum());res.append(0) if 0 else None
                      a=np.einsum('ni,nij->nj',n,J);G=(V[:,:,None]*a[:,None,:]).reshape(R_,-1);A+=(G*w[:,None]).T@G;y+=(G*w[:,None]).T@(t+(a*E).sum(1)-0)
                      log.setdefault((k.name,col,cuts),[]).append((r,(w*np.abs(t)).sum(),w.sum()))
                  # 元の位置から離れすぎない・曲がりすぎない
                  I=np.eye(3);px=FO/REFD;tq=np.linspace(0,1,R_);W0=.5+6*(1-ease((tq-.05)/.25))+5*ease((tq-.86)/.14);A+=np.kron((V*W0[:,None]).T@V,I)*px**2*.25;y+=((V*W0[:,None]).T@E0).ravel()*px**2*.25;reg=D2.T@D2*.25;A+=np.kron(reg,I)*px**2;cf=np.linalg.solve(A,y).reshape(-1,3);E=V@cf
              v=[l for l in log[(k.name,col,cuts)] if l[0]==it-1];er=sum(l[1] for l in v)/max(sum(l[2] for l in v),1e-6)+.25*np.linalg.norm(E-E0,axis=1)[int(R_*.4):].mean()*FO/REFD
              if best is None or er<best[0]*.85-.05:best=(er,E,cuts,cf)
            _,E,cuts,cf=best;BEZ[f'{k.name}{"AB"[col]}']=handles(cf,cuts);log={q:v for q,v in log.items() if q[:2]!=(k.name,col) or q[2]==cuts}
            new.append(E-E0)
        a,b=new;m=(a[-1]+b[-1])/2;e=ease((np.linspace(0,1,R_)-.8)/.2)[:,None];a=a*(1-e)+(a+(m-a[-1]))*e;b=b*(1-e)+(b+(m-b[-1]))*e;c=k.u[None,:,None];D=a[:,None]*(1-c)+b[:,None]*c;k.F=k.F+D;k.B=k.B+D;k.NF=normals(k.F,k.NF);k.w=np.linalg.norm(np.diff(k.F,axis=1),axis=2).sum(1)
    q=lambda f:np.sum([v[1] for l in log.values() for v in l if v[0]==f])/np.sum([v[2] for l in log.values() for v in l if v[0]==f]);print('ベジェ 1本',sum(len(v)==1 for v in BEZ.values()),'2本',sum(len(v)==2 for v in BEZ.values()),'3本',sum(len(v)==3 for v in BEZ.values()));json.dump(BEZ,open(R+'work/bezier.json','w',encoding='utf8'),ensure_ascii=False);print('縁の線とのずれpx 前 %.2f 後 %.2f'%(q(0),q(it-1)))
def centerbez(T):
    """房の中心線を、つないだ3次ベジェでならす"""
    for k in T:
        n=len(k.C0);CU=(.06,.14,.32,.52,.72,.88);V=bez(n,CU);W=np.ones(n);W[[0,-1]]=30;c=np.linalg.lstsq(V*W[:,None],k.C0*W[:,None],rcond=None)[0];d=V@c-k.C0;print(k.name,'%.1f'%(np.linalg.norm(d,axis=1).max()*1000),end=' ');k.F=k.F+d[:,None];k.C0=k.C0+d;BEZ[k.name]=handles(c,CU)
    print('mm 中心線の補正')
def fit(f,K,static=(),it=8):
    """測った表面と、動画の輪郭線へ寄せる。変形は、周りに3波・長さ方向になめらかな成分だけに限る"""
    for r in range(it):
        st=[];SL=outline(K,static) if r else [np.full(k.F.shape[0]*k.F.shape[1],np.nan) for k in K];new=[]
        for k,sl in zip(K,SL):
            P=k.F;s=P.shape;V=P-k.C0[:,None];N=unit(V);p=P.reshape(-1,3);hid=np.zeros(len(p),bool);n=s[1]-1
            for o in K:
                if o is not k and o.name[-1]==k.name[-1]:hid|=buried(p,o)
            d=np.full(len(p),np.nan);v=~hid;d[v]=f.along(p[v],N.reshape(-1,3)[v],rad=.006,lim=(-.022,.020));h=f.inside(p);out=v&(h<-.001);d[out]=np.fmin(np.nan_to_num(d[out],nan=9),np.maximum(h[out],-.02))
            W=np.ones(len(p));z=~np.isnan(sl);d[z]=sl[z];W[z]=4.;d=d.reshape(s[:2]);W=W.reshape(s[:2])[:,:n];st.append((z.sum(),np.nanmean(np.abs(sl))*1000 if z.any() else 0));fr=k.free in FREE
            hm=1 if fr else 3;th=np.linspace(0,2*np.pi,n,endpoint=False);B=np.stack([np.ones(n)*(not fr)]+[g(th*(j+1)) for j in range(hm) for g in (np.cos,np.sin)],1);m=~np.isnan(d[:,:n]);w=W*m/(1+(np.nan_to_num(d[:,:n])/.012)**2)
            A=np.einsum('rc,ci,cj->rij',w,B,B);y=np.einsum('rc,ci->ri',w*np.nan_to_num(d[:,:n]),B);sm=6. if r<2 else 4.;A=ni.gaussian_filter1d(A,sm,axis=0,mode='nearest');y=ni.gaussian_filter1d(y,sm,axis=0,mode='nearest');reg=np.diag([.3]+[.8*(j//2+1) for j in range(2*hm)]);c=np.linalg.solve(A+reg,y[...,None])[...,0];c=ni.gaussian_filter1d(c,4,axis=0,mode='nearest')
            if fr:q=(c[:,1:2]*k.dirs(0)+c[:,2:3]*k.dirs(1))[:,None]*np.ones((1,s[1],1))*.8;q*=1-.7*ease((k.t-.93)/.07)[:,None,None];q*=ease(k.t/.08)[:,None,None];new.append((k,P+q))
            else:
                q=c@B.T;q=np.hstack([q,q[:,:1]]);q=np.maximum(q,-.35*np.linalg.norm(V,axis=-1));q*=(1-ease((k.t-.93)/.07)*.6)[:,None];new.append((k,P+N*(q*.8)[...,None]))
        for k,P in new:
            e=(ease((k.t-.10)/.06)*(1-ease((k.t-.90)/.08)))[:,None,None];Q=ni.gaussian_filter1d(P,3.,axis=0,mode='nearest');P=P*(1-e)+Q*e
            k.F=P;cc=P[:,:-1].mean(1);k.C0=cc;k.H=np.stack([np.abs(((P-cc[:,None])*k.X[:,None]).sum(-1)).max(1),np.abs(((P-cc[:,None])*k.Y[:,None]).sum(-1)).max(1)],1)
        if r in (1,it-1):print('輪郭合わせ',r+1,' '.join(f'{k.name}:{c:.1f}mm' for k,(a,c) in zip(K,st)))
