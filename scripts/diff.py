"""不足=赤、余分=青、一致=灰。python diff.py コマ..."""
import sys
from score import *
o=[]
for k in map(int,sys.argv[1:]):
    a=cv2.imread(R+f'r/{k:03d}.png',-1)[...,3]>110;t,ok,bg=gt(k);f=np.asarray(frames()[k]).astype(float)*.45+130
    f[t&~a]=(40,40,255);f[a&ok&~t]=(255,90,0);f[a&~ok]=f[a&~ok]*.6+np.array((60,200,60))*.4;o.append(f[:min(HH,BOT+15)])
cv2.imwrite(R+'work/diff.png',np.hstack(o))
