"""細い毛と浮き毛の効きを分けて測る。髪だけの透過PNGを、同じカメラ・光・大きさで方向ごとに3枚用意する。
  base_*.png=毛束とカード  fine_*.png=＋細い毛  all_*.png=＋浮き毛
参考値は人の頭の大きさの長い髪（ドール風、1px=1.25mm、8方向平均）で採用した仕上がりの前後に置いた値。別の髪では資料に合わせて決め直す。"""
from pathlib import Path
import argparse,json,struct
import cv2,numpy as np
REF=[('細い毛　内側の変化 %',15,30),('細い毛　輪郭の外0〜4mmの濃さの増え %',12,24),('細い毛　輪郭の外4〜8mm %',1.5,5),('浮き毛　内側の変化 %',2,8),('浮き毛　輪郭の外4〜8mm %',1,4),('浮き毛　輪郭の外8〜16mm %',.2,2),('全体　輪郭の外16〜32mm %',0,.1),('全体　輪郭の太り mm',0,1),('全体　大きな形の一致 %',98,100)]
def measure(images,mm):
    a=[i[...,3]/255. for i in images];L=[cv2.cvtColor(i[...,:3],cv2.COLOR_BGR2LAB)[...,0].astype(float) for i in images];m=a[0]>.5;n=a[2]>.5;d=cv2.distanceTransform((~m).astype('u1'),2,5)*mm
    inner=cv2.erode(m.astype('u1'),np.ones((5,5),'u1'))>0;band=lambda x,lo,hi:x[(d>lo)&(d<=hi)].mean()*100;change=lambda p,q:(abs(L[p]-L[q])[inner]>5).mean()*100
    k=max(3,int(round(8.75/mm))|1);op=lambda q:cv2.morphologyEx(q.astype('u1'),cv2.MORPH_OPEN,cv2.getStructuringElement(2,(k,k)))>0;X,Y=op(n),op(m);per=sum(cv2.arcLength(q,True) for q in cv2.findContours(m.astype('u1'),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0]);f,w=a[1]-a[0],a[2]-a[1]
    return [change(1,0),band(f,0,4),band(f,4,8),change(2,1),band(w,4,8),band(w,8,16),band(a[2],16,32),(n.sum()-m.sum())/per*mm,(X&Y).sum()/(X|Y).sum()*100]
def bends(path):
    """数式の帯の中心線に残る短い折れ曲がりmm。幅方向3頂点、根元V=0の帯を対象にする"""
    from scipy.ndimage import gaussian_filter1d as gf
    b=Path(path).read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);out={}
    def rd(i,c):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.ndarray((a['count'],c),'<f4',b,28+n+v.get('byteOffset',0)+a.get('byteOffset',0),(v.get('byteStride',4*c),4)).astype(float)
    def one(p):
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];k=max(12,int(s[-1]/.004))
        if k<=24:return 0
        q=np.stack([np.interp(np.linspace(0,s[-1],k),s,p[:,j]) for j in range(3)],1);r=q-gf(q,5,axis=0,mode='nearest');r-=gf(r,5,axis=0,mode='nearest');return np.linalg.norm(r,axis=1)[9:-9].max()*1000
    for m in g['meshes']:
        t=m['name'].lower();k='細い毛' if t.endswith(('fine','filaments')) else '浮き毛' if t.endswith(('wisps','flyaways')) else None
        if not k:continue
        a=m['primitives'][0]['attributes'];p=rd(a['POSITION'],3);v=rd(a['TEXCOORD_0'],2)[:,1]
        if len(p)%3 or not (v[::3]==v[1::3]).all():raise ValueError('数式で作った3頂点幅の帯ではありません　'+m['name'])
        out.setdefault(k,[]).extend(one(x) for x in np.split(p[1::3],np.flatnonzero(v[1::3]==0)[1:]))
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);p.add_argument('folder',type=Path,nargs='?');p.add_argument('--mm',type=float,help='1画素が何mmか');p.add_argument('--glb',type=Path,help='短い折れ曲がりも測るGLB');a=p.parse_args()
    if not a.folder and not a.glb:p.error('画像のフォルダか --glb を指定してください')
    if a.folder:
        if not a.mm or a.mm<=0:p.error('--mm を指定してください')
        rows=[]
        for f in sorted(a.folder.glob('base_*.png')):
            I=[cv2.imdecode(np.fromfile(f.with_name(n+f.name[4:]),'u1'),-1) for n in ('base','fine','all')]
            if any(i is None or i.ndim!=3 or i.shape[2]!=4 or i.shape!=I[0].shape for i in I):p.error('同じ大きさの透過PNGが必要です　'+f.name)
            rows.append(measure(I,a.mm))
        if not rows:p.error('base_*.png がありません')
        print(len(rows),'方向の平均')
        for (n,lo,hi),x in zip(REF,np.mean(rows,0)):print(f'{n}　{x:.1f}　参考 {lo}〜{hi}{"" if lo<=x<=hi else "　範囲外"}')
    if a.glb:
        for k,w in bends(a.glb).items():print(k,len(w),'本　短い折れ曲がりmm　中央 %.1f　90%% %.1f　最大 %.1f'%(np.median(w),np.percentile(w,90),max(w)))
if __name__=='__main__':main()
