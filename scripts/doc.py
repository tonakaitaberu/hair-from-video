"""doc.py <版> : この案件で実際に作った順番を、途中の画像・数値・コマンドつきのHTMLにまとめる（手順書/作り方.html）"""
import sys,re,pickle,math,html
from score import *
from readings import SHEET,TIP,SCALP,TUBES,TRUNK,TAIL,FREE
from look import over
V=sys.argv[1];D=R+'手順書/';O=D+'画像/';os.makedirs(O,exist_ok=True);BG=np.array([232,233,243.]);LG=R+'log/'
RUN=json.load(open(LG+'実行記録.json',encoding='utf8'));txt=lambda p:open(LG+p,encoding='utf8').read() if os.path.exists(LG+p) else ''
def sv(n,a,w=None):
    a=np.clip(a,0,255).astype('u1')
    if w and w<a.shape[1]:a=cv2.resize(a,(w,round(a.shape[0]*w/a.shape[1])),interpolation=cv2.INTER_AREA)
    cv2.imwrite(O+n+'.jpg',a,[1,90])
def row(L,g=16):
    h=min(x.shape[0] for x in L);L=[cv2.resize(x.astype('f4'),(round(x.shape[1]*h/x.shape[0]),h),interpolation=cv2.INTER_AREA) if x.shape[0]!=h else x.astype('f4') for x in L];return np.hstack([y for i,x in enumerate(L) for y in ([np.full((h,g,3),255.,'f4')] if i else [])+[x]])
big=lambda k,s=2,f=1.:cv2.resize(np.asarray(frames()[k]),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)*f+255*(1-f)
K=pickle.load(open(R+'work/locks.pkl','rb'));ALLP=np.vstack([k[1].reshape(-1,3) for k in K])
def box(P,k,pad=18):
    u=proj(P,k)[0];a,b=u.min(0)-pad,u.max(0)+pad;return [int(max(0,a[0])),int(max(0,a[1])),int(min(W,b[0])),int(min(HH,b[1]))]
crop=lambda a,b,s=2:a[b[1]*s:b[3]*s,b[0]*s:b[2]*s]
def same(*ks):
    """どの向きも同じ大きさに切る"""
    B=[box(ALLP,k) for k in ks];w=max(b[2]-b[0] for b in B);y0=min(b[1] for b in B);y1=max(b[3] for b in B);return [[max(0,min(W-w,(b[0]+b[2]-w)//2)),y0,max(0,min(W-w,(b[0]+b[2]-w)//2))+w,y1] for b in B]
B0,B24,B96=same(0,24,96);dr=lambda n,k:over(R+f'work/doc/{n}{k:03d}.png');rd=lambda p:cv2.imread(LG+p)[...,:3]
sv('00_仕上がり',row([crop(big(0),B0),crop(dr('A',0),B0),crop(big(96),B96),crop(dr('A',96),B96)]),2000)
sv('01_コマ',row([crop(big(k,1),b,1) for k,b in zip(range(0,192,24),same(*range(0,192,24)))]),2200)
def paintmask(k):
    f=np.asarray(frames()[k]);g=(big(k)*.45+140).astype('u1');h=cv2.resize((hairy(f)&fg(f)).astype('u1'),None,fx=2,fy=2,interpolation=0)>0;g[h]=(60,50,220);g[(BOT+1)*2:]=(g[(BOT+1)*2:]*.3+165).astype('u1');return g
sv('02_範囲',row([crop(big(0),B0),crop(paintmask(0),B0),crop(big(96),B96),crop(paintmask(96),B96)]),2000)
p=np.load(R+'work/pts.npy');o=[]
for k in (0,40,152):
    q,z=proj(p[:,:3],k);g=big(k,2,.6).astype('u1').copy()
    for u in q[z<np.median(z)]*2:cv2.circle(g,(int(u[0]),int(u[1])),5,(90,20,220),-1,16)
    o.append(g[:int(HH*1.9)])
sv('03_カメラ',row(o),1700)
# 奥行き
z=np.load(R+'work/hair.npz');FW=np.stack([cam(i)[3] for i in range(NF)]);o=[]
for k,b in ((24,B24),(96,B96)):
    q,w=proj(z['P'],k);m=FW[z['k']]@cam(k)[3]>.2;q,w=q[m],w[m];a=np.argsort(-w);d=np.full((HH*2,W*2,3),BG,'u1');i=(q[a]*2).astype(int);v=np.clip((w[a]-np.percentile(w,2))/np.ptp(np.percentile(w,[2,98])),0,1);c=cv2.applyColorMap((235-v*210).astype('u1')[:,None],cv2.COLORMAP_TURBO)[:,0]
    for x in range(3):
        for y in range(3):d[(i[:,1]+y).clip(0,HH*2-1),(i[:,0]+x).clip(0,W*2-1)]=c
    o+=[crop(big(k),b),crop(d,b)]
sv('04_奥行き',row(o),2000)
# 読んだ線
hue=lambda h:tuple(int(x) for x in cv2.cvtColor(np.uint8([[[h%180,220,190]]]),cv2.COLOR_HSV2BGR)[0,0]);pt=lambda t:np.array([[float(v) for v in p.split(',')] for p in t.split()]);L={}
for i,(n,(k,a,b,_)) in enumerate(SHEET.items()):
    for t in (a,b):L.setdefault(k,[]).append((pt(t)[:,:2],hue(i*37+165)))
if TUBES:
    kb,ks=TUBES['frames'];T_=np.array(TRUNK,float)
    for k,js in ((kb,(1,2)),(ks,(3,4))):
        for j in js:L.setdefault(k,[]).append((T_[:,[j,0]],(90,20,220)))
    for i,t in enumerate([x[2] for x in TAIL.values()]+list(FREE.values())):q=pt(t);L.setdefault(kb,[]).append((q[:,[0,1]],hue(i*40+15)));L.setdefault(ks,[]).append((q[:,[2,1]],hue(i*40+15)))
def lines(k,h):
    A=np.vstack([q for q,_ in L[k]]);a,b=A.min(0)-14,A.max(0)+14;w=max(b[0]-a[0],(b[1]-a[1])*.42);cx=(a[0]+b[0])/2;x0,x1=int(max(0,cx-w/2)),int(min(W,cx+w/2));y0,y1=int(max(0,a[1])),int(min(HH,b[1]));s=h/(y1-y0);g=cv2.resize(np.asarray(frames()[k])[y0:y1,x0:x1],None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC);g=(g*.75+64).astype('u1')
    for q,c in L[k]:
        u=np.round((q-[x0,y0]+.5)*s).astype(np.int32);cv2.polylines(g,[u],False,c,3,16)
        for v in u:cv2.circle(g,(int(v[0]),int(v[1])),6,c,-1,16)
    return g
hk=sorted({v[0] for v in SHEET.values()},key=lambda k:-sum(v[0]==k for v in SHEET.values()))[:3];sv('05_線_束',row([lines(k,900) for k in sorted(hk)]),2000)
if TUBES:sv('05_線_長い束',row([lines(k,1100) for k in TUBES['frames']]),1100)
# 面。流れの線
def flow(k,b):
    g=big(k,2,.5).astype('u1').copy()
    for i,(n,F,N,_) in enumerate(K):
        for j in range(0,F.shape[1],3):
            u=proj(F[:,j],k)[0]*2;v=N[:,j]@cam(k)[3]>.1
            for a in np.flatnonzero(v[:-1]):cv2.line(g,(int(u[a,0]),int(u[a,1])),(int(u[a+1,0]),int(u[a+1,1])),hue(i*67+20),3,16)
    return crop(g,b)
sv('06_面',row([flow(24,B24),flow(96,B96)]),1500)
from geo import paint
A_,B_=pickle.load(open(R+'work/fit.pkl','rb'))
def dif(S,k,b):
    m=np.zeros((HH,W),'u1')
    for q in S:paint(m,q,k)
    m=m>0;t,ok,_=gt(k);f=np.asarray(frames()[k])*.45+130.;f[t&~m]=(40,40,255);f[m&ok&~t]=(255,90,0);return crop(f,b,1),(m&t&ok).sum()/((m|t)&ok).sum()*100
q=[[dif(S,k,b) for k,b in ((0,B0),(96,B96))] for S in (A_,B_)];sv('07_合わせる',row([x[0] for r in q for x in r]),2000);IOU=[np.mean([dif(S,k,B0)[1] for k in range(0,NF,8)]) for S in (A_,B_)]
# 毛先の拡大。一番低い先端
tip=min((k for k in K),key=lambda k:k[1][-1,:,1].mean());u=proj(tip[1][-1].mean(0)[None],96)[0][0];s_=int((B96[3]-B96[1])*.30);x0=int(np.clip(u[0]-s_*.45,0,W-s_));y0=int(np.clip(u[1]-s_*.92,0,HH-s_));BT=[x0,y0,x0+int(s_*.9),y0+s_]
e=cv2.imread(R+'work/doc/A096.png',-1)[...,3]>127;a=dr('L',96).copy();cv2.drawContours(a,[c for c in cv2.findContours(e.astype('u1'),0,1)[0] if len(c)>200],-1,(90,20,220),2,16)
sv('08_毛束',row([crop(a,B96),crop(cv2.resize(a,None,fx=1.6,fy=1.6),[int(v*1.6) for v in BT])]),1400)
sv('09_カード',row([crop(dr('C',96),B96),crop(cv2.resize(dr('C',96),None,fx=1.6,fy=1.6),[int(v*1.6) for v in BT])]),1400)
sv('10_毛',row([crop(cv2.resize(dr(n,96),None,fx=1.6,fy=1.6),[int(v*1.6) for v in BT]) for n in 'CFA']),1800)
# 毛筋の画像。透ける所は暗い地に重ねる
import zipfile
from base import SKILL
Z_=zipfile.ZipFile(SKILL/'assets/strand-surfaces.zip')
def tex(n):
    a=cv2.imdecode(np.frombuffer(Z_.read(n+'.png'),'u1'),-1).astype('f4')
    return a if a.shape[2]==3 else a[...,:3]*a[...,3:]/255+np.array([58,48,30.])*(1-a[...,3:]/255)
sv('11_画像_毛束',row([tex(n) for n in ('Opal','Gloss','Flow')]),1500);sv('11_画像_毛',row([tex(n) for n in ('SilkFans','SilkStrands','SilkWisps','RibbonGloss','RibbonNormal')]),2200)
# 色。最初の版と採用版
vs=[r[1][0] for r in RUN if r[0]=='build'];v0=vs[0];fs=[];n=0
for v in dict.fromkeys([v0,V]):fs.append(rd(f'{v}/動画との比較.png'))
c=fs[0];hh=c.shape[0]//2;w8=c.shape[1]//8;pick=lambda a,r,i:a[r*hh:(r+1)*hh,i*w8:(i+1)*w8];sv('11_色',row([row([pick(c,0,i)]+[pick(f,1,i) for f in fs],4) for i in (1,4)]),2000)
sv('12_俯瞰',rd(f'{V}/俯瞰.png'),1800);sv('12_全方向',rd(f'{V}/動画との比較.png'),2200)
for a,b in (('viewer','13_ビューワ'),('tune','13_調整')):sv(b,cv2.imread(R+f'work/view/{a}.png')[...,:3],1600)
# 文章
E=html.escape;NAME=('手順',)
def img(n,cap=()):
    h,w=cv2.imread(O+n+'.jpg').shape[:2];c=''.join(f'<span>{x}</span>' for x in cap);return f'<figure><a href="画像/{n}.jpg"><img src="画像/{n}.jpg" width="{w}" height="{h}" loading="lazy" alt="{"、".join(cap) or n[3:]}"></a>'+(f'<figcaption style="--n:{len(cap)}">{c}</figcaption>' if cap else '')+'</figure>'
tbl=lambda h,r:'<div class="tw"><table><tr>'+''.join(f'<th>{x}</th>' for x in h)+'</tr>'+''.join('<tr>'+''.join(f'<td>{x}</td>' for x in q)+'</tr>' for q in r)+'</table></div>'
num=lambda pat,t,d='−':(lambda m:m[1] if m else d)(re.search(pat,t))
def did(*names,only=None):
    """実際に実行したコマンドと秒数"""
    r=[x for x in RUN if x[0] in names and (only is None or only(x[1]))];return ''.join(f'<li><code>hair.py {c} 案件 {E(" ".join(map(str,a)))}</code><span>{s:.0f}秒</span></li>' for c,a,s in r),sum(s for *_,s in r)
H_=json.load(open(R+'work/history.json',encoding='utf8'));sc=lambda v,s=0:next((h for h in H_ if h['版']==v and h['開始']==s),{});cal=txt('資料/カメラ.txt');dep=txt('資料/髪の点.txt');bl=txt(f'{v0}/作成記録.txt');fl=txt(f'{V}/細い毛と浮き毛.txt');tp=txt(f'{V}/毛先.txt');vw=txt(f'{V}/ビューワの検査.txt')
ease=lambda x:(lambda x:x*x*(3-2*x))(min(1,max(0,x)));TT=[i/80 for i in range(81)];C1,C2,GR='#0b5f69','#d6245f','#9aa9aa'
cv_=lambda f,x,y,s,c:'<path d="M'+' L'.join(f'{x+380*t:.1f} {y-s*f(t):.1f}' for t in TT)+f'" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round"/>'
ax=lambda x,y,t:f'<text x="{x}" y="34" class="t">{t}</text><path d="M{x} {y}H{x+380}" stroke="{GR}" stroke-width="2"/><text x="{x}" y="258">根元</text><text x="{x+380}" y="258" text-anchor="end">毛先</text>'
MATH='<svg viewBox="0 0 900 275" role="img" aria-label="離す高さと横のずれのグラフ">'+ax(20,190,'離す高さ h(t)')+cv_(lambda t:9*math.sin(math.pi*t)**1.6-(1-ease(t/.12)),20,190,12,C2)+cv_(lambda t:9*ease((t-.3)/.7)**1.3-(1-ease(t/.12)),20,190,12,C1)+f'<text x="210" y="70" text-anchor="middle" style="fill:{C2}">戻る毛</text><text x="400" y="218" text-anchor="end" style="fill:{C1}">先が開く毛</text>'+ax(490,150,'横のずれ q(t)')+cv_(lambda t:.9*math.sin(.6+2*math.pi*178*t/720)*ease(t/.3)+3.3*(t-.4),490,150,30,C1)+'</svg>'
def section():
    s=24;y=250;o=['<svg viewBox="0 0 900 320" role="img" aria-label="毛束の外にカード3段、細い毛、浮き毛が並ぶ断面"><path d="M40 250 H560 V300 H40Z" fill="#4f8d90"/><text x="572" y="282">毛束　輪郭より3.3mm内側へ控える</text>',f'<path d="M40 {y-3.3*s:.0f}H560" stroke="{C2}" stroke-width="2.5" stroke-dasharray="9 7"/>']
    for lo,hi,n,w,c,off,t in ((2.3,3.1,6,78,'#5fa3a5',0,7),(3.5,4.4,5,60,'#76bcbc',20,6),(4.9,6.3,3,40,'#93d3d1',40,5)):
        for i in range(n):x=56+off+i*(480-w-off)/(n-1);h=(lo+hi)/2+((i*7)%3-1)*(hi-lo)/2;o.append(f'<path d="M{x:.0f} {y-h*s:.0f}q{w/2} -8 {w} 0" stroke="{c}" stroke-width="{t}" fill="none" stroke-linecap="round"/>')
    for x,h in ((110,6.9),(235,7.3),(330,6.8),(470,7.4),(180,9.2),(420,9.6)):o.append(f'<circle cx="{x}" cy="{y-h*s:.0f}" r="4.5" fill="{C1}"/>')
    for h,t in ((9.4,'浮き毛　数本だけ離す'),(7.1,'細い毛　縁と毛先に寄せる'),(5.6,'カード上段　＋1.6〜3.0mm　影を落とす'),(4.25,'カード中段　＋0.2〜1.1mm　流れを作る'),(2.85,'カード下段　−1.0〜−0.2mm　輪郭を埋める')):o.append(f'<text x="572" y="{y-h*s+6:.0f}">{t}</text>')
    return ''.join(o)+f'<text x="572" y="{y-1.4*s+6:.0f}" style="fill:{C2}">点線　動画の輪郭</text></svg>'
S=[]
def step(t,who,cmd,*b):S.append((t,who,cmd,''.join(b)))
A,M='自動','見て決める'
cnt=lambda q:sum(n in SHEET for n,*_ in K) if q=='前' else sum(n[0]=='頭' and n not in SHEET for n,*_ in K) if q=='頭' else sum(n[0]!='頭' and n not in SHEET for n,*_ in K)
step('動画の1周を192コマにそろえる',A,did('new'),img('01_コマ'),'<p>正面を0、本人の左が見える向きを48、後ろを96、右を144に並べ替える。以降の工程はこの番号で呼ぶ。</p>')
r_=CFG['hair']['strict'];step('髪の色と、髪のある場所を決める',M,did('mask','range'),img('02_範囲',('動画','髪と判定した所（赤）','動画','髪と判定した所（赤）')),'<p>赤・緑・青の差で髪の色を選ぶ。服や目にも同じ色があるので、髪がない場所を3Dの箱で除く。</p>',tbl(('この動画での条件',),[(' かつ '.join(' '.join(f'{"＋" if c>0 else "−"} {"" if abs(c)==1 else abs(c)}{n}' for c,n in sorted(zip(q[:3],'赤緑青'),reverse=True) if c).lstrip('＋ ')+f' &gt; {q[3]:g}' for q in r_),)]))
step('カメラの位置を逆算する',A,did('camera'),img('03_カメラ'),f'<p>模様を{int(num(r"追えた点 (\d+)",cal,"0")):,}点追い、動き方からカメラの距離、見下ろし角、回転の速さのむらを求める。赤い点は、求めたカメラで3Dの点を画面へ戻した位置。</p>',tbl(('ずれの中央値','カメラまでの距離','見下ろし角'),[(num(r'中央 ([\d.]+)',cal)[:4]+'px',num(r'距離m ([\d.]+)',cal)+'m',num(r'見下ろし([\d.]+)',cal)+'度')]))
step('奥行きを測る',A,did('depth','points'),img('04_奥行き',('動画','奥行き（赤=手前、青=奥）','動画','奥行き（赤=手前、青=奥）')),f'<p>同じ点が隣のコマでどこへ動いたかを追い、複数の視線が交わる位置を3Dの点にする。髪の点は{int(num(r"髪の点 (\d+)",dep,"0")):,}点。点が取れない滑らかな所は、次の線と輪郭で補う。</p>')
step('毛束の縁と先端を読む',M,did('zoom','lines'),img('05_線_束'),('<div class="side">'+img('05_線_長い束',('後ろ','横'))+'<div>' if TUBES else '<div><div>')+f'<p>目盛りつきの拡大図を見て、束ごとに両側の縁の座標を <code>reading.json</code> に書く。先端は別の向きのコマでも読み、2本の視線の交点を奥行きにする。</p><p>長い束は、後ろと横の2方向から幅と中心線を読む。</p><p>この動画では、縁を読んだ束が{len(SHEET)}、長い束が片側{len(TAIL)+len(FREE)}。座標は以前の制作で読んだものを使った。</p></div></div>')
step('束の面を張る',A,did('build',only=lambda a:a[0]==v0),img('06_面'),'<p>6から11までは1回のコマンドで続けて計算する。</p>',tbl(('場所','形','束の数'),[x for x in (('前髪・横髪・はね・襟足','両縁の間に張る面',cnt('前')),('頭皮側','生え際から結び目へ向かう面',cnt('頭')),('長い束','根元から先端まで通る管',cnt('房'))) if x[2]]))
step('面を動画の輪郭へ合わせる',A,None,img('07_合わせる',('合わせる前','合わせる前','合わせた後','合わせた後')),f'<p>赤は足りない所、青ははみ出した所。体の上に残る赤は、髪と同じ色の服を見分けきれなかった所。束の面だけで測った一致率は、{IOU[0]:.1f}%から{IOU[1]:.1f}%になった。前髪の縁は、複数のコマの線に同時に合うベジェ曲線に直す。</p>')
step('毛束を控えて、先を割る',A,None,img('08_毛束'),'<p>赤い線が仕上がりの輪郭。毛束は輪郭より内側に控え、先端の約2〜5cmを長さの違う細い先に割る。残りの輪郭はカードに任せる。</p>',tbl(('輪郭から控える','割る本数','割れの深さ（中央値）','毛先20mmで毛束が受け持つ割合'),[('前髪・長い束3.3mm、頭皮側2.0mm','2〜6本',num(r'割れの深さmm 中央値 (\d+)',bl)+'mm',num(r'毛束の受け持ち (\d+%)',tp))]))
step('カードを3段で通して輪郭を作る',A,None,img('09_カード'),section(),'<p>カードは毛筋の画像を貼った細長い面。先端まで通し、動画の輪郭をここで作る。</p>')
c_=[int(x) for x in re.findall(r'毛 (\d+) 本',bl)[:2]] or [0,0]
step('細い毛と浮き毛を数式で足す',A,None,img('10_毛',('毛束とカード',f'＋細い毛 {c_[0]:,}本',f'＋浮き毛 {c_[1]:,}本')),MATH,'<div class="eq"><p>位置 = 束に沿う道筋 + 表面から離れる向き × h(t) + 横向き × q(t)</p></div><p>細い毛は筋と毛先のほつれ、浮き毛は数本だけ離して硬さをやわらげる役。比較ビューワのスライダーは、この式の値を変えて全部の毛を計算し直す。</p>')
step('毛筋の画像を貼る',A,None,img('11_画像_毛束',('毛束の色','毛束のつや','毛束の凹凸')),img('11_画像_毛',('カードの色と透け','細い毛の色と透け','浮き毛の色と透け','つや（3つ共通）','凹凸（3つ共通）')),'<p>8枚はスキルに入っている共通の画像で、動画から作ったものではない。ほぼ無彩色なので、髪の色は次の工程で面の頂点に付けて掛け合わせる。カードと毛は、画像の透明な所（暗い所）が抜けて毛先になる。どれもGLBの中に入る。</p>')
step('色を動画から採る',A,did('build',only=lambda a:'--color' in a),img('11_色',('動画','色合わせ前','色合わせ後','動画','色合わせ前','色合わせ後') if len(fs)>1 else ()),'<p>動画と描いた髪の明るさの比を、同じ場所どうしで求めて地色に掛ける。前髪・頭皮側・長い束の大きな組で平均し、色ムラを避ける。</p>')
a,b=sc(V),sc(V,5);ef=lambda n:num(re.escape(n)+r'　(-?[\d.]+)',fl)
step('全方向から検査する',A,did('check'),img('12_全方向'),tbl(('項目','結果','目安'),[('動画との一致率（24方向）',f"{a.get('髪IoU','−')}%",'−'),('制作中の採点に使っていない24方向',f"{b.get('髪IoU','−')}%",'上と同じくらい'),('細い毛が変える内側の割合',ef('細い毛　内側の変化 %')+'%','15〜30%'),('浮き毛が変える内側の割合',ef('浮き毛　内側の変化 %')+'%','2〜8%'),('細い毛と浮き毛による輪郭の太り',ef('全体　輪郭の太り mm')+'mm','1mm以下')]),img('12_俯瞰'),'<p>頭頂の穴は一周動画の採点に出ないので、目立つ背景色で上から見る。</p>')
fk=re.search(r'引き継ぎなし ([\d.]+) あり ([\d.]+)',vw)
step('比較ビューワで見比べて調整する',M,did('viewer'),'<p><a class="b" href="../viewer/髪の比較.html">髪の比較.html を開く</a></p>',img('13_ビューワ'),img('13_調整'),'<p>層の切り替え、メッシュ表示、8本のスライダー、GLBの保存ができる。'+(f'動かしたときの毛の影のちらつきは、前のコマを引き継ぐ描き方で{fk[1]}から{fk[2]}へ下げた（隣り合うコマの明るさのぶれ、0〜255）。' if fk else '')+'</p>')
TH=['01_コマ','02_範囲','03_カメラ','04_奥行き','05_線_束','06_面','07_合わせる','08_毛束','09_カード','10_毛','11_色','12_俯瞰','13_ビューワ']
total=sum(x[-1] for x in RUN if x[0]!='doc');nav=''.join(f'<li><a href="#s{i}">{t}</a></li>' for i,(t,*_) in enumerate(S,1))
body=''.join(f'<section id="s{i}"><h2><b>{i}</b><span>{t}</span><em class="{"m" if w==M else ""}">{w}</em></h2>{b}'+(f'<ul class="c">{c[0]}</ul>' if c and c[0] else '')+'</section>' for i,(t,w,c,b) in enumerate(S,1))
css='''*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:24px}body{margin:0;background:#fff;color:#14272a;font:17px/1.85 "BIZ UDPGothic","Yu Gothic UI",sans-serif}
main{max-width:1240px;margin:auto;padding:40px 28px 100px;display:grid;grid-template-columns:230px minmax(0,1fr);gap:0 52px}header{grid-column:1/-1;margin-bottom:36px}h1{font-size:34px;line-height:1.4;margin:0 0 8px}
nav{position:sticky;top:24px;align-self:start;font-size:14px;line-height:1.5;max-height:calc(100vh - 48px);overflow:auto}nav ol{margin:0;padding-left:2.2em}nav li{padding:4px 0}a{color:#0b5f69}nav a{text-decoration:none}nav a:hover{text-decoration:underline}
section{padding:0 0 76px}h2{font-size:25px;line-height:1.45;margin:0;display:flex;gap:14px;align-items:baseline}h2 b{color:#0b5f69;font-variant-numeric:tabular-nums}h2 span{flex:1}h2 em{font:400 14px/1 inherit;font-style:normal;font-size:14px;color:#546668;white-space:nowrap}h2 em.m{color:#b3124a;font-weight:700}
p{max-width:44em;margin:14px 0}figure{margin:18px 0}img{display:block;width:100%;height:auto;background:#f3e9e8}figcaption{display:grid;grid-template-columns:repeat(var(--n),1fr);gap:12px;text-align:center;font-size:15px;line-height:1.5;padding-top:8px}
svg{display:block;width:100%;height:auto;margin:20px 0;background:#f3e9e8;padding:12px}svg text{font:16px "BIZ UDPGothic","Yu Gothic UI",sans-serif;fill:#14272a}svg .t{font-weight:700;font-size:18px}
.side{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:32px;align-items:start}.side figure{margin:0}.tw{overflow-x:auto;margin:18px 0}table{border-collapse:collapse;font-size:15px;line-height:1.6}th,td{text-align:left;padding:8px 24px 8px 0;border-bottom:1px solid #cfd9d9;vertical-align:top}th{color:#546668;font-weight:400}
.c{list-style:none;margin:22px 0 0;padding:14px 20px;background:#14272a;color:#eef4f4;overflow-x:auto;font-size:14px}.c li{display:flex;justify-content:space-between;gap:24px;white-space:nowrap}code{font-family:Consolas,"BIZ UDGothic",monospace}.eq{background:#eef4f4;padding:12px 20px}.eq p{margin:0;max-width:none}.b{display:inline-block;background:#0b5f69;color:#fff;padding:10px 18px;text-decoration:none}
@media(max-width:860px){main{display:block;padding:24px 16px 60px}nav{position:static;max-height:none;margin-bottom:40px}h1{font-size:26px}h2{font-size:21px}.side{grid-template-columns:1fr}}@media print{nav{display:none}main{display:block}}'''
open(D+'作り方.html','w',encoding='utf8',newline='\n').write(f'<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>360度動画から髪を作る手順</title><style>{css}</style><main><header><h1>360度動画から髪を作る手順</h1><p>「{E(CFG["video"].get("file") or "動画")}」から実際に作ったときの記録。計算と検査は合わせて{int(total//60)}分{int(total%60)}秒。線を読む時間は含まない。</p>{img("00_仕上がり",("動画","作った髪","動画","作った髪"))}</header><nav><ol>{nav}</ol></nav><div>{body}</div></main></html>')
print('資料',D+'作り方.html')
