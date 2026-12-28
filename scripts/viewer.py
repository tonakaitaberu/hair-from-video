"""比較ビューワを案件の viewer/ に作る。viewer.py <glb> : 動画のコマ、作った髪、スライダー用の毛の記録、向き・大きさ・色を渡す"""
import sys,json,base64,struct,shutil
from base import *
def bounds(p):
    b=open(p,'rb').read();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);A=[g['accessors'][m['primitives'][0]['attributes']['POSITION']] for m in g['meshes'] if m['name'] in ('NewLocks','NewCards')];return np.min([a['min'] for a in A],0),np.max([a['max'] for a in A],0)
def js(name,key,path):open(R+f'viewer/data/{name}.js','w').write(key+'="'+base64.b64encode(open(path,'rb').read()).decode()+'"')
def info(glb,tint=(1,1,1)):
    v=CFG.get('viewer') or {};lo,hi=bounds(glb);y=float((lo+hi)[1]/2);home=v.get('home') or [0,round(y,3),0];an=home[1]+.03;T=[]
    for k in range(NF):q,z=proj(np.array([[0,an,0]]),k);T.append([round(float(np.degrees(ang(k)[0])),3),round(float(q[0,0]),2),round(float(q[0,1]),2),round(float(FO/z[0]),2)])
    return dict(turn=T,fov=float(np.degrees(2*np.arctan(HH/2/FO))),elevation=round(float(np.degrees(C[1])),2),home=home,anchor=an,height=v.get('height') or round(float((hi-lo)[1]*1.13),3),tips=v.get('tips') or dict(angle=180,at=[float(hi[0])*.6,float(lo[1])+.14,float((lo+hi)[2]/2)]),tint=list(tint))
def main(glb):
    os.makedirs(R+'viewer/data/f',exist_ok=True);V=SKILL/'viewer';shutil.copy(V/'index.html',R+'viewer/髪の比較.html');shutil.copy(V/'viewer.js',R+'viewer/data/viewer.js')
    for k in range(NF):
        p=R+f'viewer/data/f/{k:03d}.jpg'
        if not os.path.exists(p):cv2.imwrite(p,np.asarray(frames()[k]),[1,90])
    js('made','(window.GLB??={}).made',glb);js('strands','window.STRANDS',R+'work/strands.bin')
    t=R+'work/tint.json';tint=json.load(open(t)) if os.path.exists(t) else [1,1,1];open(R+'viewer/data/info.js','w').write('window.INFO='+json.dumps(info(glb,tint)));print('比較ビューワ',R+'viewer/髪の比較.html')
if __name__=='__main__':main(sys.argv[1])
