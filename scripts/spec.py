"""動画のコマと同じカメラを、描画用に書き出す"""
import json
from base import *
KEY=dict(keyCam=True,key=[-.35,.6,1]);ALL=[10,11,12,13,14] # 10下地 11毛束 12カード 13細い毛 14浮き毛
LIT=[0,CFG['score']['bodyCenter'][1]+.05,-.08]
def view(k,layers=ALL,s=1,n=10):
    c,r,u,f=cam(k);_,d=ray(np.array([[W/2,HH/2]]),k);return dict(cam=c.tolist(),target=(c+d[0]*6).tolist(),up=u.tolist(),fov=float(np.degrees(2*np.arctan(HH/2/FO))),w=W*s,h=HH*s,n=n,**KEY,lit=LIT,layers=layers)
def tops():
    """俯瞰4枚。頭頂の穴は一周の採点には出ない"""
    o={};c=np.array([XC,*HD['crownYZ']])+[-XC,-.06,.012];q=TOPY-.7
    for i,(p,t,fov) in enumerate((((0,5.916,3.),(0,.72,0),3.),((0,6.699,.105),(0,.70,0),3.6),((0,5.316,-3.877),(0,.72,-.02),3.4),((5.688,2.712,0),(.05,.66,0),3.2))):o[f'work/top{i}']=dict(cam=[p[0],p[1]+q,p[2]],target=[t[0],t[1]+q,t[2]],fov=fov,w=700,h=700,n=16,**KEY,lit=LIT,layers=ALL)
    return o
def write(name,o):json.dump(o,open(R+f'work/{name}.json','w'))
SETS=dict(
 score=lambda:{f'r/{k:03d}':view(k) for k in range(0,NF,8)},
 unseen=lambda:{f'r/{k:03d}':view(k) for k in range(5,NF,8)}, # 合わせ込みにも採点にも使っていない向き
 top=tops,
 tip=lambda:{f'work/m{n}{k:03d}':view(k,l,1,6) for n,l in (('A',ALL),('L',[10,11])) for k in range(0,NF,24)},
 layer=lambda:{f'work/effect/{n}_{k:03d}':view(k,l,1,24) for n,l in (('base',[10,11,12]),('fine',[10,11,12,13]),('all',ALL)) for k in range(0,NF,24)},
 doc=lambda:{f'work/doc/{n}{k:03d}':view(k,l,2,12) for n,l in (('L',[10,11]),('C',[10,11,12]),('F',[10,11,12,13]),('A',ALL)) for k in (0,24,96)})
