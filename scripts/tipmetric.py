"""毛先の指標: 先端から20mm以内で、見えている髪のうち毛束が受け持つ割合。残りがカードの担当"""
import pickle
from base import *
from readings import SHEET
K=pickle.load(open(R+'work/locks.pkl','rb'));T={}
for k in range(0,NF,24):
    a,l=[cv2.imread(R+f'work/m{n}{k:03d}.png',-1)[...,3]/255. for n in 'AL'];yy,xx=np.mgrid[:HH,:W]
    for n,F,_,_ in K:
        if n[0]=='頭' and n not in SHEET:continue
        u=proj(F[-1].mean(0)[None],k)[0][0];m=np.hypot(xx-u[0],yy-u[1])<.02/SC
        if a[m].mean()<.5 and a[m].sum()>8:T.setdefault(n,[]).append((l[m].sum()/a[m].sum()).clip(0,1)) # 後ろに別の髪がある向きは除く
v=[np.mean(x) for x in T.values()];print('毛先20mm　毛束の受け持ち %.0f%%　カードなど %.0f%%　%d束'%(100*np.mean(v),100-100*np.mean(v),len(v)))
