"""案件の設定、カメラ、色の判定。環境変数 HAIR_PROJECT の案件フォルダを読む（hair.py が設定する）"""
import os,json
import numpy as np,cv2
from scipy import ndimage as ni
from pathlib import Path
def _read(p,flag=1):
    try:return cv2.imdecode(np.fromfile(p,'u1'),flag)
    except FileNotFoundError:return None
def _write(p,im,*a):
    ok,b=cv2.imencode(os.path.splitext(str(p))[1],im,*a);b.tofile(str(p));return ok
cv2.imread,cv2.imwrite=_read,_write # 日本語のフォルダでも読み書きできるようにする
HERE=Path(__file__).resolve().parent;SKILL=HERE.parent
R=os.environ['HAIR_PROJECT'].replace('\\','/').rstrip('/')+'/'
CFG=json.load(open(R+'config.json',encoding='utf8'));SC=CFG['mmPerPixel']/1000;NF=192;W,HH=CFG['size'] # 1画素のm、1周のコマ、画像の横と縦
HD=CFG['head'];XC=HD['centerX'];OH=np.array([XC,*HD['centerYZ']],float);TOPY=HD['rootAbove'];ROWH=HD['bottomRow'];BOT=CFG['hair']['bottomRow']
def setcam(c):
    global C,K2,D,FO
    C=c;K2=(len(C)-5)//2;D=1/C[0];FO=D/SC
if os.path.exists(R+'work/cam.npy'):setcam(np.load(R+'work/cam.npy'))
def ang(k):
    k=np.atleast_1d(np.asarray(k,float));t=2*np.pi*k/NF;h=np.arange(1,K2+1);return t+(np.sin(t[:,None]*h)*C[5:5+K2]+(np.cos(t[:,None]*h)-1)*C[5+K2:]).sum(1)
def cam(k):
    """コマkのカメラ: 位置, 右, 上, 手前向き。傾きは右と上に含める"""
    a=ang(k)[0];ry=np.array([[np.cos(a),0,-np.sin(a)],[0,1,0],[np.sin(a),0,np.cos(a)]]);e=C[1];rx=np.array([[1,0,0],[0,np.cos(e),-np.sin(e)],[0,np.sin(e),np.cos(e)]]);M=rx@ry;c,d=np.cos(C[4]),np.sin(C[4])
    r=M[0]*c+M[1]*d;up=-(M[0]*d-M[1]*c);return M[2]*D,r,up,M[2] # u'=u c - v d, v'=u d + v c （vは下向き）
def proj(p,k):
    c,r,u,f=cam(k);d=np.asarray(p)-c;z=-(d@f);return np.stack([C[2]+FO*(d@r)/z,C[3]-FO*(d@u)/z],-1),z
def ray(q,k):
    c,r,u,f=cam(k);q=np.asarray(q,float);d=((q[...,:1]-C[2])*r+(C[3]-q[...,1:2])*u)/FO-f;return c,d/np.linalg.norm(d,axis=-1,keepdims=True)
_F=None
def frames():
    global _F
    if _F is None:_F=np.load(R+'work/frames.npy',mmap_mode='r')
    return _F
def rule(f,rules):
    """[r,g,b,下限] の組をすべて満たす画素。r*赤+g*緑+b*青 > 下限"""
    b=np.asarray(f).astype(int);m=np.ones(b.shape[:2],bool)
    for r,g,l,t in rules:m&=(r*b[...,2]+g*b[...,1]+l*b[...,0])>t
    return m
def fg(f):
    """背景と違う画素"""
    f=np.asarray(f).astype(int);q=CFG['background'];bg=np.median(np.r_[f[:60,:60].reshape(-1,3),f[:60,-60:].reshape(-1,3)],0);m=np.abs(f-bg).max(-1)>q['difference'];return m|rule(f,q['extra']) if q.get('extra') else m
def hairy(f):
    """確実に髪の色"""
    return rule(f,CFG['hair']['strict'])
def loose(f):
    """影や照り返しも含む髪の色"""
    return rule(f,CFG['hair']['loose'])
def boxes(P,L):
    """箱のどれかに入る点。x,y,z=位置m、ax=対称面からの距離、row=正面から見た画素の行。端は null で無限"""
    x,y,z=np.asarray(P).T;v=dict(x=x,y=y,z=z,ax=np.abs(x),dx=np.abs(x-XC),row=HH/2-y/SC);o=np.zeros(len(x),bool)
    for b in L:
        m=np.ones(len(x),bool)
        for a,(lo,hi) in b.items():
            if lo is not None:m&=v[a]>lo
            if hi is not None:m&=v[a]<hi
        o|=m
    return o
