"""360度動画から髪を作る。案件フォルダに途中の結果を残し、版ごとの記録を log/<版>/ に上書きせずに残す。
  hair.py new <案件> <動画> [--front コマ] [--reverse] [--start コマ] [--count コマ]
  hair.py mask|camera|depth|points|lines <案件>
  hair.py zoom <案件> <コマ> <x0> <y0> <x1> <y1> [倍率]
  hair.py range <案件> 髪 <コマ:x0,y0,x1,y1>... 他 <コマ:x0,y0,x1,y1>...
  hair.py build <案件> <版> [--color]   作る・描く・採点。--color は直前の版の色合わせだけ
  hair.py check <案件> <版>            未使用の向き、俯瞰、毛先、細い毛と浮き毛の効き
  hair.py viewer <案件> <版>           スライダーつき比較ビューワを作り、操作して検査
  hair.py doc <案件> <版>              作り方のHTML資料"""
import sys,os,json,subprocess,shutil,time,argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    if len(sys.argv)<3 or sys.argv[1] in ('-h','--help'):raise SystemExit(__doc__)
    cmd,P=sys.argv[1],Path(sys.argv[2]).resolve();rest=sys.argv[3:];env=dict(os.environ,HAIR_PROJECT=P.as_posix(),PYTHONUTF8='1');W=P/'work';t0=time.time()
    def py(n,*a,log=None):
        r=subprocess.run([sys.executable,str(HERE/n),*map(str,a)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8')
        if log:Path(log).write_text(r.stdout,encoding='utf8')
        if r.returncode:raise SystemExit(f'{n} で止まりました\n'+r.stdout[-2500:])
        return r.stdout
    def draw(names,glb,n=2):
        """2つのChromeで分担して描く"""
        spec=W/'_draw.json';o={}
        code="import sys,json\nfrom spec import *\no={}\nfor n in sys.argv[2:]:o.update(SETS[n]())\njson.dump(o,open(sys.argv[1],'w'))"
        subprocess.run([sys.executable,'-c',code,str(spec),*names],env=dict(env,PYTHONPATH=str(HERE)),check=True)
        q=[subprocess.Popen(['node',str(HERE/'render/run.cjs'),str(spec),str(i),str(n)],env=dict(env,HAIR=str(glb)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8') for i in range(n)];r=[x.communicate()[0] for x in q]
        if any(x.returncode for x in q) or any(k in t for t in r for k in ('ERR ','FAIL ')):raise SystemExit('描画で止まりました\n'+'\n'.join(r)[-2500:])
    if cmd=='new':
        a=argparse.ArgumentParser();a.add_argument('video');a.add_argument('--front',type=int,default=0);a.add_argument('--start',type=int,default=0);a.add_argument('--count',type=int,default=0);a.add_argument('--reverse',action='store_true');a=a.parse_args(rest)
        import numpy as np;sys.path.insert(0,str(HERE));import frames as f
        for d in ('work','r','keep','log/資料'):(P/d).mkdir(parents=True,exist_ok=True)
        F=f.turn(f.read(a.video),a.start,a.count,a.front,a.reverse);np.save(W/'frames.npy',F);h,w=F.shape[1:3];im=f.sheet(F);import cv2;cv2.imencode('.png',im)[1].tofile(P/'log/資料/コマ一覧.png');v=dict(file=Path(a.video).name,start=a.start,count=a.count or None,front=a.front,reverse=a.reverse)
        if not (P/'config.json').exists():
            c=json.load(open(HERE/'template.json',encoding='utf8'));c.update(video=v,size=[w,h]);c['camera']['ignoreBelow']=int(h*.94);c['hair']['bottomRow']=int(h*.6);c['head']['bottomRow']=int(h*.21);(P/'config.json').write_text(json.dumps(c,ensure_ascii=False,indent=1),encoding='utf8')
        else:
            c=json.load(open(P/'config.json',encoding='utf8'))
            if c['size']!=[w,h]:raise SystemExit(f'config.json の size {c["size"]} と動画 {[w,h]} が違います')
            s=(P/'config.json').read_text(encoding='utf8');i=s.index('"video"');j=s.index('}',i)+1;(P/'config.json').write_text(s[:i]+'"video": '+json.dumps(v,ensure_ascii=False)+s[j:],encoding='utf8')
        print('192コマ',w,h,'→',P/'log/資料/コマ一覧.png')
    elif cmd=='mask':py('look.py','mask',P/'log/資料/髪の色の範囲.png');print(P/'log/資料/髪の色の範囲.png')
    elif cmd=='camera':print(py('calib.py',log=P/'log/資料/カメラ.txt'))
    elif cmd=='depth':print(py('depth.py',log=P/'log/資料/奥行き.txt'));print(py('field.py',log=P/'log/資料/髪の点.txt'));py('look.py','points',P/'log/資料/奥行きの点.png');print(P/'log/資料/奥行きの点.png')
    elif cmd=='points':print(py('field.py',log=P/'log/資料/髪の点.txt'));py('look.py','points',P/'log/資料/奥行きの点.png')
    elif cmd=='lines':py('look.py','lines',P/'log/資料/読んだ線.png');print(P/'log/資料/読んだ線.png')
    elif cmd=='zoom':k,*b=rest[:5];s=rest[5] if len(rest)>5 else 5;o=P/f'log/資料/拡大_{int(k):03d}_{"_".join(b)}.png';py('look.py','zoom',o,k,*b,s);print(o)
    elif cmd=='range':print(py('range.py',*rest))
    elif cmd=='build':
        v=rest[0];L=P/'log'/v
        if L.exists():raise SystemExit(f'版 {v} は既にあります。別の名前にしてください')
        if '--color' in rest:py('color.py')
        L.mkdir(parents=True)
        try:py('build.py',*(['color'] if '--color' in rest else []),log=L/'作成記録.txt')
        except SystemExit:
            L.rename(P/'log'/f'{v}_失敗_{int(time.time())}');raise
        g=P/'keep'/f'{v}.glb';shutil.copy(W/'hair.glb',g);shutil.copy(W/'strands.bin',P/'keep'/f'{v}_strands.bin')
        for f in (P/'config.json',P/'reading.json',W/'gain.pkl',W/'bezier.json'):
            if f.exists():shutil.copy(f,L)
        draw(['score'],g);s=py('score.py',v,log=L/'点数.txt');py('look.py','compare',L/'動画との比較.png');print(s.strip());print(L/'動画との比較.png')
    elif cmd=='check':
        v=rest[0];g=P/'keep'/f'{v}.glb';L=P/'log'/v;draw(['unseen','top','tip','layer'],g);q=[py('score.py',v,5,log=L/'点数_未使用の向き.txt'),py('tipmetric.py',log=L/'毛先.txt'),py('strand_effect.py',W/'effect','--mm',json.load(open(P/'config.json',encoding='utf8'))['mmPerPixel'],'--glb',g,log=L/'細い毛と浮き毛.txt'),py('layers.py',g.as_posix(),log=L/'層の間隔.txt')];py('look.py','top',L/'俯瞰.png');print('\n'.join(x.strip() for x in q));print(L/'俯瞰.png')
    elif cmd=='viewer':
        v=rest[0];g=P/'keep'/f'{v}.glb';shutil.copy(P/'keep'/f'{v}_strands.bin',W/'strands.bin');(W/'tint.json').unlink(missing_ok=True);py('viewer.py',g.as_posix());print(py('tint.py').strip());print(py('viewer.py',g.as_posix()).strip())
        r=subprocess.run(['node',str(HERE/'render/viewer.cjs'),'check',str(W/'view')],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8');s='\n'.join(l for l in r.stdout.split('\n') if not l.startswith('[Chrome]'));(P/'log'/v/'ビューワの検査.txt').write_text(s,encoding='utf8');print(s)
        if r.returncode:raise SystemExit('ビューワの検査に不合格があります')
    elif cmd=='doc':
        draw(['doc'],P/'keep'/f'{rest[0]}.glb');print(py('doc.py',rest[0]).strip())
        r=subprocess.run(['node',str(HERE/'render/doc.cjs'),str(P/'手順書/作り方.html'),str(W)],env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf8');print(r.stdout.strip())
        if r.returncode:raise SystemExit('資料に直す所があります')
    else:raise SystemExit(__doc__)
    f=P/'log/実行記録.json';J=json.loads(f.read_text(encoding='utf8')) if f.exists() else [];J.append([cmd,rest if cmd!='new' else [Path(rest[0]).name,*rest[1:]],round(time.time()-t0,1)]);f.write_text(json.dumps(J,ensure_ascii=False),encoding='utf8');print('%.0f秒'%(time.time()-t0))
if __name__=='__main__':main()
