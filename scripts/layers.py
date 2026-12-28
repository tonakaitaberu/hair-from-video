"""層の指標。layers.py <glb> : カード等が毛束の表面からどれだけ離れているか"""
import sys,json,struct,base64
import numpy as np
from scipy.spatial import cKDTree
def load(p):
    b=open(p,'rb').read()
    if p.endswith('.js'):b=base64.b64decode(b[b.index(b'"')+1:b.rindex(b'"')])
    n=struct.unpack('<I',b[12:16])[0];g=json.loads(b[20:20+n]);B=b[28+n:];D={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'};W={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4};o={}
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];s=v.get('byteOffset',0)+a.get('byteOffset',0);t=np.dtype(D[a['componentType']]);w=W[a['type']];st=v.get('byteStride',t.itemsize*w);r=np.frombuffer(B,'u1',count=st*(a['count']-1)+t.itemsize*w,offset=s)
        return np.lib.stride_tricks.as_strided(r,(a['count'],t.itemsize*w),(st,1)).copy().view(t).reshape(a['count'],w)
    for nd in g['nodes']:
        if 'mesh' not in nd:continue
        for q in g['meshes'][nd['mesh']]['primitives']:
            P=acc(q['attributes']['POSITION']).astype(float)*np.array(nd.get('scale',[1,1,1]))+np.array(nd.get('translation',[0,0,0]));I=acc(q['indices']).reshape(-1,3);o.setdefault(nd.get('name') or g['meshes'][nd['mesh']]['name'],[]).append((P,I))
    return o
def sample(P,I,n,rng):
    a,b,c=P[I[:,0]],P[I[:,1]],P[I[:,2]];x=np.cross(b-a,c-a);A=np.linalg.norm(x,axis=1)/2;i=rng.choice(len(I),n,p=A/A.sum());u=np.sqrt(rng.random(n));v=rng.random(n);return a[i]*(1-u)[:,None]+b[i]*(u*(1-v))[:,None]+c[i]*(u*v)[:,None],A.sum()
if __name__=='__main__':
    for p in sys.argv[1:]:
        rng=np.random.default_rng(0);M=load(p);S={k:[sample(P,I,250000 if ('Bundle' in k or 'Locks' in k) else 40000,rng) for P,I in v] for k,v in M.items()};print(p.split('/')[-3:],{k:round(sum(a for _,a in v)*1e4) for k,v in S.items()},'cm2')
        base=np.vstack([q for k,v in S.items() if 'Bundle' in k or 'Locks' in k for q,_ in v]);T=cKDTree(base);print('全高mm',round(np.ptp(base[:,1])*1000))
        for k,v in S.items():
            if any(x in k for x in ('Cards','Fine','Wisps')):d=np.concatenate([T.query(q)[0] for q,_ in v])*1000;print(' ',k,'毛束からの距離mm 中央値 %.1f 75%% %.1f 90%% %.1f / 2mm以上 %.0f%%'%(*np.percentile(d,[50,75,90]),100*np.mean(d>2)))
