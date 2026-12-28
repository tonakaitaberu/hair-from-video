"""読み取りと確認の図。zoom=目盛りつき拡大、mask=髪の色の範囲、points=奥行きの点、lines=読んだ線、compare=動画と作った髪"""
import sys
from base import *
FR=(0,24,48,72,96,120,144,168);BG=np.array([232,233,243.])
def zoom(k,x0,y0,x1,y1,s,out,step=20):
    """目盛りは frames.npy の画素。この図で縁と先端の座標を読む"""
    f=np.asarray(frames()[k])[y0:y1,x0:x1];z=cv2.resize(f,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4);b=cv2.GaussianBlur(z,(0,0),12*s/5);z=np.clip(z+(z.astype(float)-b)*1.1,0,255).astype('u1')
    for x in range((x0//step+1)*step,x1,step):
        p=int((x-x0)*s);cv2.line(z,(p,0),(p,z.shape[0]),(150,150,255) if x%100 else (0,0,255),1);cv2.putText(z,str(x),(p+2,12),0,.42,(0,0,200),1,16)
    for y in range((y0//step+1)*step,y1,step):
        p=int((y-y0)*s);cv2.line(z,(0,p),(z.shape[1],p),(150,150,255) if y%100 else (0,0,255),1);cv2.putText(z,str(y),(2,p-3),0,.42,(0,0,200),1,16)
    cv2.imwrite(out,z)
def grid(o,out,n=4,w=1900):
    while len(o)%n:o.append(np.full_like(o[0],255))
    z=np.vstack([np.hstack(o[i:i+n]) for i in range(0,len(o),n)]);s=min(1,w/z.shape[1]);cv2.imwrite(out,cv2.resize(z,None,fx=s,fy=s,interpolation=cv2.INTER_AREA))
def mask(out):
    """赤=確実に髪の色、橙=ゆるい範囲だけに入る色、灰=背景。線は hair.bottomRow"""
    o=[]
    for k in FR:
        f=np.asarray(frames()[k]);g=(f*.5+110).astype('u1');a,b,c=hairy(f),loose(f),fg(f);g[~c]=(215,215,215);g[b&c]=(60,160,250);g[a&c]=(60,50,220);cv2.line(g,(0,BOT),(W,BOT),(90,40,0),2);cv2.putText(g,str(k),(10,36),0,1.1,(60,30,0),3,16);o+=[g]
    grid(o,out,8)
def points(out):
    z=np.load(R+'work/hair.npz');P,c=z['P'],z['c'];o=[]
    for k in FR:
        q,_=proj(P,k);im=np.asarray(frames()[k]).astype(float)*.35+165;im=im.astype('u1');a=np.argsort(P@cam(k)[3]);n=(P@cam(k)[3])[a]>-.03;q=np.int32(q[a][n].round());m=(q[:,0]>=0)&(q[:,0]<W)&(q[:,1]>=0)&(q[:,1]<HH);im[q[m,1],q[m,0]]=c[a][n][m];cv2.putText(im,str(k),(10,36),0,1.1,(60,30,0),3,16);o.append(im)
    grid(o,out,8)
def lines(out,s=3):
    """読んだ縁を、読んだコマの上に重ねる"""
    from readings import SHEET,TIP,SCALP,TUBES,TRUNK,TAIL,FREE;L={}
    pt=lambda t:np.array([[float(v) for v in p.split(',')[:2]] for p in t.split()]);C_=[(40,40,235),(230,60,200),(0,130,255),(200,60,20),(30,150,30)]
    for i,(n,(k,a,b,_)) in enumerate(SHEET.items()):
        for t in (a,b):L.setdefault(k,[]).append((pt(t),C_[i%5]))
        L.setdefault(TIP[n][0],[]).append((pt(TIP[n][1]),C_[i%5]))
    for k,t in SCALP.get('rim',[]):L.setdefault(k,[]).append((pt(t),(0,0,0)))
    if TUBES:
        T=np.array(TRUNK,float);kb,ks=TUBES['frames']
        for k,js in ((kb,(1,2)),(ks,(3,4))):
            for j in js:L.setdefault(k,[]).append((T[:,[j,0]],(0,0,0)))
        for i,t in enumerate([x[2] for x in TAIL.values()]+list(FREE.values())):
            q=np.array([[float(v) for v in p.split(',')[:3]] for p in t.split()]);L.setdefault(kb,[]).append((q[:,[0,1]],C_[i%5]));L.setdefault(ks,[]).append((q[:,[2,1]],C_[i%5]))
    o=[]
    for k in sorted(L):
        g=cv2.resize(np.asarray(frames()[k])[:BOT+15],None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC);g=(g*.75+64).astype('u1')
        for q,c in L[k]:
            u=np.round((q+.5)*s).astype(np.int32)
            if len(u)>1:cv2.polylines(g,[u],False,c,3,16)
            for v in u:cv2.circle(g,[int(x) for x in v],5 if len(u)>1 else 9,c,-1,16)
        cv2.putText(g,str(k),(16,70),0,2.2,(60,30,0),5,16);o.append(g)
    grid(o,out,len(o),2600)
def over(p,bg=BG):
    a=cv2.imread(p,-1).astype(float);l=a[...,3:]/255;return (a[...,:3]*l+bg*(1-l)).astype('u1')
def compare(out):
    a=[np.asarray(frames()[k])[:BOT+15] for k in FR];b=[over(R+f'r/{k:03d}.png')[:BOT+15] for k in FR];grid([np.vstack(x) for x in zip(a,b)],out,8,2600)
def top(out):cv2.imwrite(out,np.hstack([over(R+f'work/top{i}.png',np.array([160,64,255.])) for i in range(4)]))
if __name__=='__main__':
    n=sys.argv[1]
    if n=='zoom':zoom(*map(int,sys.argv[3:8]),float(sys.argv[8]),sys.argv[2])
    else:globals()[n](sys.argv[2])
