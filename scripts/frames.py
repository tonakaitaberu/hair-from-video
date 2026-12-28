"""動画の1周を192コマにそろえる。正面=0、本人の左が見える向き=48、後ろ=96、本人の右=144 の順に並べる"""
import cv2,numpy as np
def read(video):
    c=cv2.VideoCapture(video);F=[]
    while True:
        ok,f=c.read()
        if not ok:break
        F.append(f)
    if not F:raise SystemExit('動画を読めません: '+video)
    return F
def turn(F,start=0,count=0,front=0,reverse=False):
    """count=1周のコマ数。front=正面のコマ（元の動画での番号）。reverse=本人の右が先に見える動画"""
    count=count or len(F)-start
    if count<192:raise SystemExit(f'1周が{count}コマしかありません。192コマ以上の動画が必要です')
    if start+count>len(F):raise SystemExit('start と count が動画の長さを超えています')
    i=np.round(np.arange(192)*count/192).astype(int);i=(-i if reverse else i)+(front-start);return np.array([F[start+j%count] for j in i])
def sheet(F,ks=range(0,192,12),w=300):
    """コマ番号つきの一覧"""
    o=[]
    for k in ks:
        g=cv2.resize(np.asarray(F[k]),(w,int(w*F[k].shape[0]/F[k].shape[1])),interpolation=cv2.INTER_AREA);cv2.rectangle(g,(0,0),(56,28),(40,30,20),-1);cv2.putText(g,str(k),(6,21),0,.7,(255,255,255),2,16);o.append(g)
    n=len(o)//2;return np.vstack([np.hstack(o[:n]),np.hstack(o[n:2*n])])
