"""動画と同じカメラで描いた髪を、動画の髪の範囲と比べる。score.py <版> [開始] 。腕・服・目で隠れた所は数えない"""
import sys,json,os
from field import *
def gt(k,cl=[]):
    f=np.asarray(frames()[k]);t=hairy(f);t=cv2.morphologyEx(t.astype('u1'),3,np.ones((3,3),'u1'))>0
    if not cl:
        z=np.load(R+'work/cloud.npz');P=z['P'][z['e']<.6];m=~hair(P)|boxes(P,CFG['score']['ignore']);cl.append(P[m][::3])
    u,z=proj(cl[0],k);h=(cl[0]-CFG['score']['bodyCenter'])@cam(k)[3];m=np.zeros(t.shape,'u1');q=u[h>-.04].astype(int);q=q[(q[:,0]>0)&(q[:,0]<W-1)&(q[:,1]>0)&(q[:,1]<HH-1)];m[q[:,1],q[:,0]]=1;m=cv2.dilate(m,np.ones((7,7),'u1'))>0;m[BOT+3:]=True
    bg=~cv2.dilate(fg(f).astype('u1'),np.ones((3,3),'u1')).astype(bool);return t&~m,(t|(bg|~fg(f)))&~m,bg
def edge(m):return cv2.morphologyEx(m.astype('u1'),cv2.MORPH_GRADIENT,np.ones((3,3),'u1'))>0
def one(k,d='r'):
    a=cv2.imread(R+f'{d}/{k:03d}.png',-1)[...,3]>110;t,ok,bg=gt(k);p=a&ok;I=(p&t).sum();U=((p|t)&ok).sum();y=np.arange(HH)[:,None];r=[I/U*100]
    for m in (y<ROWH,y>=ROWH):
        r.append(((p&t&m).sum())/max(1,((p|t)&ok&m).sum())*100)
    e=edge(t)&ok&cv2.dilate(bg.astype('u1'),np.ones((5,5),'u1')).astype(bool);dt=cv2.distanceTransform((~edge(a)).astype('u1'),2,5);return r+[dt[e].mean()*SC*1000,np.percentile(dt[e],95)*SC*1000]
if __name__=='__main__':
    s=int(sys.argv[2]) if len(sys.argv)>2 else 0;V=list(range(s,NF,8));T=np.array([one(k) for k in V]);m=T.mean(0);f=R+'work/history.json';H=json.load(open(f,encoding='utf8')) if os.path.exists(f) else []
    H=[h for h in H if (h["版"],h["開始"])!=(sys.argv[1],s)];H.append(dict(版=sys.argv[1],開始=s,髪IoU=round(float(m[0]),2),頭IoU=round(float(m[1]),2),房IoU=round(float(m[2]),2),輪郭ずれmm=round(float(m[3]),2),輪郭ずれ95mm=round(float(m[4]),2)));json.dump(H,open(f,'w',encoding='utf8'),ensure_ascii=False,indent=1);print('　'.join(f'{a} {b}' for a,b in H[-1].items()));print('低い向き',sorted([(round(float(x[0]),1),k) for x,k in zip(T,V)])[:6])
