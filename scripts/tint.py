"""動画の髪の平均の色に、比較ビューワの地色を合わせる"""
import subprocess,json
from base import *
def target():
    o=[]
    for k in (0,96):
        f=np.asarray(frames()[k]);m=cv2.erode((hairy(f)&fg(f)).astype('u1'),np.ones((3,3),'u1'))>0;m[BOT:]=False
        x=f[m][:,::-1]/255.;o.append(np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4).mean(0))
    return np.mean(o,0).tolist()
if __name__=='__main__':
    r=subprocess.run(['node',str(HERE/'render/viewer.cjs'),'tint',json.dumps(target())],capture_output=True,text=True,encoding='utf8');v=json.loads(r.stdout.strip().split('\n')[-1]);json.dump(v,open(R+'work/tint.json','w'));print('地色の倍率',v)
