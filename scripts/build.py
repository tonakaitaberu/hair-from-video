"""束 → 先を割る → 輪郭に沿うカード → 細い毛・浮き毛 → GLB"""
import pickle,json,struct,zipfile,os,time
from geo import *
rng=np.random.default_rng(39)
G={k:dict(P=[],N=[],T=[],U=[],C=[],I=[],n=0) for k in ('Base','Locks','Cards','Fine','Wisps')}
def decimate(P,tol=.00035):
    """省いても形が 0.35 mm しか変わらない段を外す"""
    keep=[0,len(P)-1];st=[(0,len(P)-1)]
    while st:
        a,b=st.pop()
        if b-a<2:continue
        s=np.linspace(0,1,b-a+1)[1:-1,None,None];d=np.linalg.norm(P[a+1:b]-(P[a]*(1-s)+P[b]*s),axis=-1).max(1);i=d.argmax()
        if d[i]>tol:keep.append(a+1+i);st+=[(a,a+1+i),(a+1+i,b)]
    return np.array(sorted(keep))
def put(layer,P,N,uv,col):
    r,c=P.shape[:2];tx=np.gradient(P,axis=1);dv=np.gradient(P,axis=0);tx=np.where(np.linalg.norm(tx,axis=-1,keepdims=True)<1e-5,np.cross(dv,N)*np.sign((np.cross(dv,N)*tx).sum((-1,-2),keepdims=True)+1e-20),tx);T=unit(tx-N*(tx*N).sum(-1,keepdims=True))
    i=np.arange(r*c).reshape(r,c);a,b,d,e=i[:-1,:-1].ravel(),i[:-1,1:].ravel(),i[1:,:-1].ravel(),i[1:,1:].ravel()
    f=np.r_[np.stack([a,d,b],1),np.stack([b,d,e],1)]
    q=P.reshape(-1,3);nn=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]]);
    if (nn*N.reshape(-1,3)[f[:,0]]).sum()<0:f=f[:,[0,2,1]]
    h=np.where((np.cross(N,T)*dv).sum(-1)>=0,1.,-1.);g=G[layer]
    for k,v in (('P',P),('N',N),('T',np.concatenate([T,h[...,None]],-1)),('U',uv),('C',col)):g[k].append(v.reshape(-1,v.shape[-1]))
    g['I'].append(f+g['n']);g['n']+=r*c
def write(path):
    z=zipfile.ZipFile(SKILL/'assets/strand-surfaces.zip');pk=json.loads(z.read('surfaces.json'));g=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],materials=[],accessors=[],bufferViews=[],textures=[],images=[],samplers=[dict(magFilter=9729,minFilter=9987)]);B=bytearray()
    def view(b):
        g['bufferViews'].append(dict(buffer=0,byteOffset=len(B),byteLength=len(b)));B.extend(b);B.extend(b'\0'*(-len(B)%4));return len(g['bufferViews'])-1
    ids={}
    for f in pk['images']:ids[f]=len(ids);g['images'].append(dict(name=f[:-4],mimeType='image/png',bufferView=view(z.read(f))));g['textures'].append(dict(source=ids[f],sampler=0))
    M=[dict(name='Hair / Base',doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.9))]
    for m in pk['materials']:
        for ref in (m['pbrMetallicRoughness']['baseColorTexture'],m['pbrMetallicRoughness']['metallicRoughnessTexture'],m['normalTexture']):ref['index']=ids[ref['index']]
        m['extensions']['KHR_materials_sheen']['sheenColorFactor']=CFG['hair']['sheen'];M.append(m)
    g['materials']=M;g['extensionsUsed']=sorted({e for m in M for e in m.get('extensions',{})})
    for i,(k,v) in enumerate(G.items()):
        if not v['P']:continue
        at={}
        for s,n,ty in (('P','POSITION','VEC3'),('N','NORMAL','VEC3'),('T','TANGENT','VEC4'),('U','TEXCOORD_0','VEC2'),('C','COLOR_0','VEC4')):
            x=np.vstack(v[s]).astype('<f4');assert np.isfinite(x).all(),(k,s);a=dict(bufferView=view(x.tobytes()),componentType=5126,count=len(x),type=ty)
            if s=='P':a.update(min=x.min(0).tolist(),max=x.max(0).tolist())
            g['accessors'].append(a);at[n]=len(g['accessors'])-1
        x=np.vstack(v['I']).astype('<u4').ravel();g['accessors'].append(dict(bufferView=view(x.tobytes()),componentType=5125,count=len(x),type='SCALAR'))
        g['meshes'].append(dict(name='New'+k,primitives=[dict(attributes=at,indices=len(g['accessors'])-1,material=i)]));g['nodes'].append(dict(mesh=len(g['meshes'])-1,name='New'+k));g['scenes'][0]['nodes'].append(len(g['nodes'])-1)
    g['buffers']=[dict(byteLength=len(B))];j=json.dumps(g).encode();j+=b' '*(-len(j)%4);open(path,'wb').write(struct.pack('<4sIII4s',b'glTF',2,len(j)+len(B)+28,len(j),b'JSON')+j+struct.pack('<I4s',len(B),b'BIN\0')+B)

PIG=np.array(CFG['hair']['pigment']);GF=R+'work/gain.pkl';GAIN=pickle.load(open(GF,'rb')) if os.path.exists(GF) else {}
def gain(k,t):
    g=GAIN.get(k.name);return np.ones((len(t),3)) if g is None else np.stack([np.interp(t,(np.arange(len(g))+.5)/len(g),g[:,j]) for j in range(3)],1)
def inset(k,mm):
    """毛束は芯。輪郭はカードに任せ、毛束は内側へ控える"""
    c=k.F.mean(1,keepdims=True) if not k.tube else k.C0[:,None];w=k.w[:,None,None];q=Lock();q.__dict__.update(k.__dict__);e=(.35+.65*ease(k.t/.12))[:,None,None]
    if k.tube:d=np.minimum(mm*.001,.26*np.linalg.norm(k.F-c,axis=-1,keepdims=True))*e;q.F=k.F-k.NF*d
    else:d=np.minimum(mm*.001,.10*w)*e;s=1-2*d*(ease((k.t-.25)/.3)[:,None,None] if k.t[0]==0 and k.F[0,:,1].mean()>TOPY else 1)/np.maximum(w,1e-5) if k.free else 1.;q.F=c+(k.F-c)*s-k.NF*d;q.B=c+(k.B-c)*s-k.NF*d
    return q
def lay(k,F,N,t,u,col,flip=False):
    """面を1枚置く。t,u は束の上の位置"""
    c=PIG*k.tone*gain(k,t)[:,None];uv=np.stack([np.broadcast_to(k.off+u*np.clip(k.w.max()*2,.05,.5),F.shape[:2]),np.broadcast_to(t[:,None]*max(1,k.len/.25),F.shape[:2])],-1);put('Locks',F,-N if flip else N,uv,np.concatenate([np.broadcast_to(np.minimum(c*col,1),F.shape),np.ones((*F.shape[:2],1))],-1))
CUT={} # 名前 -> 割れの深さmm
def split(k):
    """毛束の先を、長さの違う細い先に分ける。深さは人の髪で約2cmに当たる長さ"""
    q=inset(k,3.3);L=k.len*1000;cut=min(56. if k.tube else 46.,.36*L);far=(6,28) if k.tube else (5,27)
    if k.free in FREE:cut,far=min(34.,.3*L),(5,14)
    ts=1-cut/L;n=(int(np.clip(round(np.interp(ts,k.t,k.w)/.017),3,6)) if k.tube else int(np.clip(round(np.interp(ts,k.t,k.w)/.011),2,4)));t=np.r_[k.t[k.t<ts-.002],ts];u=k.u;U=np.broadcast_to(u[None],(len(t),len(u)));V=np.repeat(t[:,None],len(u),1);F,N=samp(q,U,V,np.zeros(U.shape));r=decimate(F,.00025);lay(k,F[r],N[r],t[r],u[None],1.)
    if k.B is not None:
        qb=Lock();qb.__dict__.update(q.__dict__);qb.F=q.B;B,_=samp(qb,U,V,np.zeros(U.shape));lay(k,B[r],N[r],t[r],u[None],.8,True)
    e=np.r_[0,np.cumsum(rng.uniform(.75,1.25,n))];e/=e[-1];ends=np.minimum(np.linspace(*far,n)*rng.uniform(.85,1.15,n),.62*cut);rng.shuffle(ends);CUT[k.name]=cut-ends;ph=rng.uniform() if k.tube else 0.
    for a,b,end in zip(e[:-1],e[1:],ends):
        p=np.linspace(0,1,13);te=1-end/L;v=ts-.0015*1000/L+(te-ts+.0015*1000/L)*p;hu=(b-a)/2;uc=ph+(a+b)/2+rng.uniform(-.22,.22)*hu*p**1.5;x=np.linspace(-1,1,7);uu=uc[:,None]+(hu*1.02*np.maximum(1-p**1.08,.004))[:,None]*x;uu=uu%1 if k.tube else uu.clip(0,1);vv=np.repeat(v[:,None],7,1);F,N=samp(q,uu,vv,np.full(uu.shape,-.0001));wd=np.linalg.norm(np.diff(F,axis=1),axis=2).sum(1)
        F=F-N*(np.minimum(.16*wd,.0016)[:,None]*x**2*ease(p/.35)[:,None])[...,None];Bk=F-N*(np.minimum(.42*wd,.005)[:,None]*np.sqrt(1-x**2))[...,None];Nn=normals(F,N);Nn[0]=N[0];lay(k,F,Nn,v,uu,1.);lay(k,Bk,N,v,uu,.75,True)
def groove(k):
    """束の面に入る浅い筋"""
    if not k.tube:return
    n=int(np.clip(round(k.w.max()/.020),3,8));a=np.sort(rng.uniform(0,1,n));d=np.zeros((len(k.t),len(k.u)))
    for x in a:
        q=x+.05*np.sin(k.t*rng.uniform(2,5)+rng.uniform(0,6));y=np.abs((k.u[None]-q[:,None]+.5)%1-.5)*k.w[:,None];d+=np.exp(-(y/.0032)**2)*rng.uniform(.5,1)
    k.F=k.F-k.NF*(np.minimum(d,1.2)*np.minimum(.0022,.09*np.minimum(k.H[:,0],k.H[:,1]))[:,None])[...,None]
def samp(k,uu,vv,lift):
    ui=uu*(len(k.u)-1);vi=np.interp(vv,k.t,np.arange(len(k.t)));g=lambda X:np.stack([ni.map_coordinates(X[...,j],[vi,ui],order=1,mode='nearest') for j in range(3)],-1);p,n=g(k.F),unit(g(k.NF));return p+n*np.asarray(lift)[...,None],n
def strip(k,layer,uc,wid,a,b,lift,cols,ext=0.,taper=.72,wob=0.,flare=0.,tone=1.,wave=0.):
    """束の表に沿う帯。bが1なら毛先まで通す"""
    n=max(8,int(k.len*(b-a)/.0055));t=np.linspace(0,1,n);v=a+(b-a)*t;w=np.maximum(np.interp(v,k.t,k.w),.0012);half=np.minimum(wid/2,.46*w)*(.62+.38*ease(t/.25))*(1-taper*ease((t-.62)/.38));x=np.linspace(-1,1,cols);c=uc+wob*np.sin(v*7+uc*20);uu=c[:,None]+(half/w)[:,None]*x if np.ndim(c) else uc+(half/w)[:,None]*x
    uu=uu%1 if k.tube else uu.clip(0,1);h=(-.0022+(lift+.0022)*ease(t/.22)*(1+wave*np.sin(v*9+uc*31))*(1-.55*ease((t-.7)/.3))+flare*ease((t-.72)/.28)**1.5)[:,None]-np.minimum(.0011,.12*half)[:,None]*x**2
    if k.tube and (np.abs(np.diff(uu,axis=1))>.5).any(): # 継ぎ目をまたぐ帯は、つなげた面で読む
        kk=Lock();kk.__dict__.update(k.__dict__);m=len(k.u)//2;roll=lambda X:np.concatenate([X[:,m:-1],X[:,:m+1]],1);kk.F,kk.NF=roll(k.F),roll(k.NF);p,nn=samp(kk,(uu+.5)%1,np.repeat(v[:,None],cols,1),np.broadcast_to(h,uu.shape))
    else:p,nn=samp(k,uu,np.repeat(v[:,None],cols,1),np.broadcast_to(h,uu.shape))
    if ext>0:
        m=5;s=np.linspace(0,1,m+1)[1:];ce=p[-1].mean(0);d=unit(ce-p[-4].mean(0));bd=unit(d-unit(p[-5].mean(0)-p[-9 if n>9 else 0].mean(0)))*.15;q=np.stack([ce+(p[-1]-ce)*(1-.7*z)+(d+bd*z)*ext*z for z in s]);p=np.vstack([p,q]);nn=np.vstack([nn,np.repeat(nn[-1:],m,0)])
    n=len(p);tt=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p.mean(1),axis=0),axis=1))];tt/=tt[-1];cell=rng.integers(8);uv=np.stack([np.broadcast_to((cell+.5+.49*x)/8,p.shape[:2]),np.broadcast_to(tt[:,None],p.shape[:2])],-1)
    al=np.interp(tt,[0,.10,.85,1],[0.,1,1,.72]);c=PIG*rng.uniform(.90,1.10)*tone*(1.24 if layer=='Cards' else 1.18);c=np.minimum(c*gain(k,a+(b-a)*tt),1)[:,None];put(layer,p,nn,uv,np.concatenate([np.broadcast_to(c,p.shape),np.broadcast_to(al[:,None,None],(*p.shape[:2],1))],-1))
# 細い毛・浮き毛の寸法(mm)。部位ごとに: 100cm2あたりの組数, 1組の本数, 長さ, 離す高さ, 横のうねり, 毛先の伸び, 毛先を離す割合
FL=dict(
 H=dict(Fine=(15.,(1,3),(60,140),(2.5,6.),(.2,.9),(3,9),.7),Wisps=(2.2,(1,2),(70,130),(5.,10.),(.2,.9),(3,8),.7)),
 S=dict(Fine=(7.,(1,2),(60,120),(2.,4.),(.2,.7),(1,4),.2),Wisps=(2.,(1,1),(60,110),(4.,8.),(.2,.7),(2,5),.3)),
 T=dict(Fine=(4.0,(2,3),(120,280),(3.,7.),(.5,1.8),(3,11),.65),Wisps=(1.0,(1,2),(160,320),(8.,15.),(.6,2.),(5,12),.7)))
DR=dict(H=(1.,4.),S=(.8,2.5),T=(2.,8.)) # 流れに対して斜めに渡す幅mm
WID=dict(Fine=(3.,5.5),Wisps=(3.2,5.5));TW=dict(Fine=(10,60),Wisps=(30,80));INC=dict(Fine=.88,Wisps=.7)
def smooth(x,s):
    """端を縮めずにならす"""
    m=min(len(x)-1,int(3*s)+1);y=np.vstack([2*x[0]-x[m:0:-1],x,2*x[-1]-x[-2:-m-2:-1]]);return ni.gaussian_filter1d(y,s,axis=0,mode='nearest')[m:m+len(x)]
REC=[]
def fly(k,layer,u0,a,b,H,C,ext,free,ph,fr,wid,tw,dr,tone):
    """1本の設定と、束に沿う道筋を記録する。形は strand.mjs の数式が作る。長さを変えられるよう、道筋は標準の1.7倍まで取る"""
    L=k.len*1000;l=b-a;a2,b2=(max(.002,b-1.7*l),b) if free else (max(.002,(a+b)/2-.85*l),min(.999,(a+b)/2+.85*l));M=int(np.clip(round((b2-a2)*L/7),8,64));v=np.linspace(a2,b2,M);w=np.maximum(np.interp(v,k.t,k.w),.006)*1000;sp=(b2-a2)*L/(M-1);big=layer=='Wisps'
    q,m=samp(k,np.full((1,M),u0%1 if k.tube else np.clip(u0,.01,.99)),v[None],np.zeros((1,M)));m=unit(smooth(m[0],(45. if big else 20.)/sp));q=smooth(q[0],(24. if big else 9.)/sp) # 束の細かい凹凸は拾わない
    bn,bs=(rng.uniform(-.35,.1),rng.uniform(-.2,.2)) if ext>0 else (0,0);cell=rng.integers(8);c=np.minimum(PIG*rng.uniform(.96,1.06)*tone*gain(k,v),1)
    REC.append(([float(big),float(free),M,0,(a-a2)/(b2-a2),(b-a2)/(b2-a2),(b2-a2)*L,H,C,fr,ph,dr,ext,wid,tw,bn,bs,float(k.tube),cell,INC[layer]],np.concatenate([q,m,w[:,None],c],1)))
def fluff(k,part,vis=lambda u,v:True):
    """1か所から2〜3本がまとまって浮くように、組で置く"""
    L=k.len*1000;area=k.w.mean()*k.len*1e4
    for layer,(den,num,ln,hi,cu,ex,fr) in FL[part].items():
        for _ in range(rng.poisson(den*area/100)):
            l=min(rng.uniform(*ln),.8*L)/L;b=1-rng.uniform(0,.05)*(rng.uniform()<.6) if rng.uniform()<(.32 if layer=='Fine' else .30) else rng.uniform(l+.02,1.);a=b-l;u=rng.uniform() if k.tube else (rng.choice([rng.uniform(.0,.12),rng.uniform(.88,1.)]) if rng.uniform()<.6 else rng.uniform(.1,.9))
            if a<.01 or not(vis(u,(a+b)/2) and vis(u,a+.8*(b-a))):continue
            H,C,ph,f=rng.uniform(*hi),rng.uniform(*cu),rng.uniform(0,6.28),rng.uniform(*((600,1200) if part=='T' else (350,650)));free=b>.95 or rng.uniform()<fr;dr=rng.uniform(*DR[part])*rng.choice([-1,1]);tone=1.45 if layer=='Wisps' else rng.choice([1.72,1.5,.74],p=[.45,.25,.30])
            for j in range(rng.integers(num[0],num[1]+1)):
                m=rng.uniform(.75,1.2);da=rng.uniform(-.06,.06)*l;fly(k,layer,u+rng.uniform(-.004,.004)/k.w.max(),max(a+da,.005),min(b,1),H*m,C*rng.uniform(.7,1.3),rng.uniform(*ex) if free else 0,free,ph+rng.uniform(-.4,.4),f,rng.uniform(*WID[layer]),rng.uniform(*TW[layer])*rng.choice([-1,1]),dr*rng.uniform(.6,1.3),tone)
def fluffall(H,S,T):
    """標準の本数に加えて、スライダーで増やす分を後ろに並べる。細い毛は標準の2.5倍、浮き毛は細い毛の標準と同じ本数まで。本数は先頭から何本使うかで決まる"""
    global rng
    import subprocess;first=[]
    def vis(k):
        mates=[o for o in T if o is not k and o.name[-1]==k.name[-1]]
        def f(u,v):
            p,_=samp(k,np.array([[u%1]]),np.array([[v]]),np.zeros((1,1)));return not any(buried(p[0],o)[0] for o in mates)
        return f
    out=[]
    for seed,times in ((7,(1,1)),(8,(1.5,1.5)),(9,(0,5.))): # 倍率は(細い毛, 浮き毛)
        rng=np.random.default_rng(seed);REC.clear();keep={p:{l:v for l,v in FL[p].items()} for p in FL}
        for p in FL:
            for l in FL[p]:FL[p][l]=(keep[p][l][0]*times[l=="Wisps"],*keep[p][l][1:])
        for k in H:fluff(k,'H')
        for k in S:fluff(k,'S')
        for k in T:fluff(k,'T',vis(k))
        for p in FL:FL[p].update(keep[p])
        x=list(REC);first=first or [sum(h[0]==l for h,_ in x) for l in (0,1)];rng.shuffle(x);out+=x
    w=[i for i,(h,_) in enumerate(out) if h[0]==1][max(first):];w=set(w);out=[x for i,x in enumerate(out) if i not in w]
    o=3+20*len(out)
    for h,d in out:h[3]=o;o+=d.size
    np.concatenate([[len(out),*first],np.array([h for h,_ in out]).ravel(),np.concatenate([d.ravel() for _,d in out])]).astype('<f4').tofile(R+'work/strands.bin')
    print(subprocess.run(['node',str(HERE/'strand_cli.mjs'),R+'work/strands.bin',R+'work/sg'],capture_output=True,text=True,encoding='utf8',check=True).stdout)
    for l,n in enumerate(('Fine','Wisps')):
        g=G[n]
        for a,c in (('P',3),('N',3),('T',4),('U',2),('C',4)):g[a]=[np.fromfile(R+f'work/sg{l}{a}.bin','<f4').reshape(-1,c)]
        g['I']=[np.fromfile(R+f'work/sg{l}I.bin','<u4').reshape(-1,3)];g['n']=len(g['P'][0])
def only():
    """保存した束とカードに、細い毛・浮き毛だけを足し直す"""
    global G
    G,H,S,T,_=pickle.load(open(R+'work/stage.pkl','rb'));fluffall(H,S,T);write(R+'work/hair.glb');print('細い毛のみ',{k:sum(len(i) for i in v['I']) for k,v in G.items()})
def main():
    t0=time.time();f=Field();H=[sheet(f,n) for n in SHEET];S,tie,on=scalp(f);T=[]
    for s in (TUBES['sides'] if TUBES else ''):T+=tail(f,tie,s)
    snap_=[k.F.copy() for k in H+S+T];headfit(H,S,T,tie,on)
    pickle.dump([(k.name,k.F,k.NF,k.t) for k in H],open(R+'work/edge0.pkl','wb'));edgefit(H)
    for k in H:
        if k.F[0,:,1].mean()>TOPY:
            z=unit(k.F-OH)*(.0075*(1-ease(k.t/.17)))[:,None,None];k.F=k.F-z;k.B=k.B-z # 付け根の切り口は頭皮側の束の下へ隠す
    pickle.dump([(k.name,k.F,k.NF,k.t) for k in H],open(R+'work/edge1.pkl','wb'))
    if T:fit(f,T,[k.F for k in H+S]);centerbez(T)
    pickle.dump((snap_,[k.F for k in H+S+T]),open(R+'work/fit.pkl','wb'));json.dump(BEZ,open(R+'work/bezier.json','w',encoding='utf8'),ensure_ascii=False)
    for k in T:
        if k.C0[0,1]<TUBES['startsBelow']: # 途中から始まる束
            m=[o.C0[np.abs(o.C0[:,1]-k.C0[0,1]).argmin()] for o in T if o.name[-1]==k.name[-1] and o.C0[0,1]>TUBES['startsBelow'] and o.free not in FREE];d=(np.mean(m,0)-k.C0[0])*1.25;d[1]=0;print('付け根を内側へ',k.name,(d*1000).round(1));z=d*(1-ease(k.t/.30))[:,None];k.C0=k.C0+z;k.F=k.F+z[:,None]
    for k in T:
        k.F=k.C0[:,None]+(k.F-k.C0[:,None])*(.15+.85*ease((k.t+.004)/.045)**.6)[:,None,None]*(1-.97*np.clip((k.t-.94)/.06,0,1)**2.2)[:,None,None] # 先は一点へ絞る。 根元は丸く閉じる
        k.NF=normals(k.F,unit(k.F-k.C0[:,None]));k.NF[:,0]=k.NF[:,-1]=unit(k.NF[:,0]+k.NF[:,-1]);k.w=np.linalg.norm(np.diff(k.F,axis=1),axis=2).sum(1);k.len=np.linalg.norm(np.diff(k.C0,axis=0),axis=1).sum();groove(k);k.NF=normals(k.F,k.NF);k.NF[:,0]=k.NF[:,-1]=unit(k.NF[:,0]+k.NF[:,-1])
    for k in T:k.__dict__.pop('dirs',None)
    pickle.dump((H,S,T,BEZ,on.data,rng.bit_generator.state),open(R+'work/shape.pkl','wb'));layers_(H,S,T,on,t0)
def recolor():
    """保存した形から、色だけ変えて作り直す。乱数も続きから使うので、形は変わらない"""
    t0=time.time();H,S,T,B,x,st=pickle.load(open(R+'work/shape.pkl','rb'));BEZ.update(B);rng.bit_generator.state=st;layers_(H,S,T,surface(x),t0)
def layers_(H,S,T,on,t0):
    K=H+S+T
    for k in K:
        k.off=rng.uniform();k.tone=rng.uniform(.80,.90)
        if k in S:
            q=inset(k,2.0);r=decimate(np.concatenate([q.F,q.B],1),.00025);lay(k,q.F[r],k.NF[r],k.t[r],k.u[None],1.);lay(k,q.B[r],k.NF[r],k.t[r],k.u[None],.8,True)
        else:split(k)
    # カードは3段。下段=輪郭の面をうめる、中段=流れを作る、上段=少し浮かせて影を落とす
    ROW=((-.0010,-.0002,.92),(.0002,.0011,1.02),(.0016,.0030,1.12))
    def near(k,u,row,a,b,wid,ext=0.,taper=.85):
        lo,hi,tone=ROW[row];strip(k,'Cards',u,wid,a,b,rng.uniform(lo,hi),5,ext,taper,wob=rng.uniform(-.012,.012)*(row+1) if k.tube else rng.uniform(-.02,.02)*(row>0),flare=rng.uniform(-.0004,.0012)*(row+.5) if b==1 else 0.,tone=tone,wave=.25*(row>0))
    for k in H:
        W=k.w.max();n=max(3,int(round(W/.0075)));e=np.clip(.004/W,.05,.18)
        for u in (e,1-e):
            for r in (0,1):near(k,u+rng.uniform(-.02,.02),r,rng.uniform(0,.05),1.,.008,.0008,.8)
        for j in range(n):near(k,(j+rng.uniform(.3,.7))/n,0,rng.uniform(0,.08),rng.uniform(.95,1.),rng.uniform(.009,.013),.0006)
        for j in range(n):near(k,(j+rng.uniform(.2,.8))/n,1,rng.uniform(.02,.25),rng.uniform(.90,1.),rng.uniform(.006,.010),.0008)
        for j in range(max(2,n//2)):near(k,rng.uniform(.12,.88),2,rng.uniform(.08,.4),rng.uniform(.78,1.),rng.uniform(.004,.007),.001)
    for k in S:
        n=max(1,int(round(k.w.max()/.011)))
        for j in range(n):near(k,(j+rng.uniform(.35,.65))/n,0,rng.uniform(0,.05),rng.uniform(.92,1.),rng.uniform(.010,.015))
        if rng.uniform()<.8:near(k,rng.uniform(.2,.8),1,rng.uniform(0,.25),rng.uniform(.8,1.),rng.uniform(.006,.009))
    for k in T:
        mates=[o for o in T if o is not k and o.name[-1]==k.name[-1]];W=k.w.max();L=.26/k.len
        def vis(u,v):
            p,_=samp(k,np.array([[u%1]]),np.array([[v]]),np.zeros((1,1)));return not any(buried(p[0],o)[0] for o in mates)
        for row,pitch,wid in ((0,.011,(.010,.016)),(1,.014,(.007,.011)),(2,.026,(.004,.007))):
            n=max(3-row,int(round(W/pitch)));
            for j in range(n):
                u=(j+rng.uniform(.2,.8))/n;a=rng.uniform(0,.03) if row==0 else rng.uniform(0,.5 if row==2 else .15)
                while a<.97:
                    b=min(1.,a+L*rng.uniform(.8,1.25));b=1. if b>.88 else b;last=b==1.
                    if last and rng.uniform()<.45:b=1-rng.uniform(.004,.022)/k.len # 先の長さをそろえない
                    if vis(u,(a+b)/2) or vis(u,b*.98):near(k,u,row,a,b,rng.uniform(*wid),rng.uniform(.0005,.0025) if last else 0,.85 if last else .5)
                    if last:break
                    a=b-L*.25
                    if row==2:a+=L*rng.uniform(.1,.6)
    # 結び目の内側と頭皮側をふさぐ下地
    OO=OH
    for k in S:put('Base',k.F[:,::4]-unit(k.F[:,::4]-OO)*.0076,k.NF[:,::4],np.zeros((len(k.t),3,2)),np.tile(np.r_[PIG*.7,1],(len(k.t),3,1)))
    # 頭頂の下地。前髪の付け根と分け目のすき間から中が透けないようにする
    az=np.radians(np.linspace(-180,180,73));el=np.radians(np.linspace(31,90,18));d=np.stack([np.cos(el)[:,None]*np.sin(az),np.sin(el)[:,None]*np.ones(73),np.cos(el)[:,None]*np.cos(az)],-1);O=OH;q=on(O+d*.1,-.0095);put('Base',q,d,np.zeros((18,73,2)),np.tile(np.r_[PIG*.8,1],(18,73,1)))
    pickle.dump((G,H,S,T,BEZ),open(R+'work/stage.pkl','wb'))
    fluffall(H,S,T);print('割れの深さmm','中央値 %.0f 最小 %.0f 最大 %.0f'%(np.median(np.concatenate(list(CUT.values()))),min(x.min() for x in CUT.values()),max(x.max() for x in CUT.values())))
    pickle.dump([(k.name,k.F,k.NF,k.t) for k in K],open(R+'work/locks.pkl','wb'));write(R+'work/hair.glb');print('束',len(K),{k:sum(len(i) for i in v['I']) for k,v in G.items()},'%.0f秒'%(time.time()-t0))
if __name__=='__main__':
    import sys;only() if 'fluff' in sys.argv else recolor() if 'color' in sys.argv else main()
