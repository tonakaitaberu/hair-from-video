import * as THREE from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {GTAOPass} from 'three/addons/postprocessing/GTAOPass.js';
import {FullScreenQuad} from 'three/addons/postprocessing/Pass.js';
import {applyLumaWeave,createStudioLights,studioBounds} from './LumaWeave.js';
import {installPCSS} from './lighting.js';
import {build,means,strands,ONE} from '../../scripts/strand.mjs';
import {patch} from '../../scripts/glb.mjs';
const INFO=window.INFO,TURN=INFO.turn; // data/info.js。案件ごとの向き・大きさ・色
const $=q=>document.querySelector(q),cv=$('canvas');
// 表示の言語。?lang=en で英語から始められる。選んだ言語は次に開いたときも使う
let en=false;const tr=(ja,e)=>en?e:ja;
const first=()=>{const q=new URLSearchParams(location.search).get('lang');if(q)return q==='en';try{return localStorage.getItem('hair-viewer-lang')==='en'}catch{return false}};
const R=new THREE.WebGLRenderer({canvas:cv,alpha:true,antialias:false,powerPreference:'high-performance'});
R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFSoftShadowMap;R.shadowMap.autoUpdate=false;R.setClearColor(0,0);
const seed={value:0};
const on={bundle:true,cards:true,fine:true,wisps:true};
const KEY={Bundle:'bundle',NewBase:'bundle',NewLocks:'bundle',Cards:'cards',NewCards:'cards',Fine:'fine',NewFine:'fine',Wisps:'wisps',NewWisps:'wisps'};
const cam=new THREE.PerspectiveCamera(INFO.fov,1,.05,20),ctl=new OrbitControls(cam,cv);ctl.enableDamping=true;ctl.dampingFactor=.12;ctl.minDistance=.5;ctl.maxDistance=12;ctl.zoomToCursor=false;
const E=INFO.elevation,HOME=INFO.home,VIEW={front:[0,E],quarter:[45,E],side:[90,E],back:[180,E],top:[20,68],tips:[INFO.tips.angle,E,.4,INFO.tips.at]};
function look(k){const [x,y,z=1,c=HOME]=VIEW[k],a=x*Math.PI/180,e=y*Math.PI/180,d=fit()*z;ctl.target.set(...c);cam.position.set(c[0]+Math.sin(a)*Math.cos(e)*d,c[1]+Math.sin(e)*d,c[2]+Math.cos(a)*Math.cos(e)*d);ctl.update();dirty()}
const fit=()=>INFO.height/2/Math.tan(cam.fov*Math.PI/360)*Math.max(1,.72/cam.aspect);
const sides=[{s:new THREE.Scene(),parts:[]}];
let count=0,moving=0;const MAX=48;const dirty=()=>{count=0;moving=performance.now()};
const mk=()=>new THREE.WebGLRenderTarget(4,4,{type:THREE.HalfFloatType}),A=mk(),P0=mk(),P1=mk(),B=new THREE.WebGLRenderTarget(4,4,{type:THREE.FloatType,depthBuffer:false});
const vs='varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
const add=new FullScreenQuad(new THREE.ShaderMaterial({uniforms:{t:{value:A.texture}},vertexShader:vs,fragmentShader:'uniform sampler2D t;varying vec2 u;void main(){vec4 c=texture2D(t,u);gl_FragColor=vec4(min(c.rgb,vec3(4.))*c.a,c.a);}',blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,depthTest:false,depthWrite:false,transparent:true}));
const out=new FullScreenQuad(new THREE.ShaderMaterial({uniforms:{t:{value:B.texture},old:{value:null},mixw:{value:0},k:{value:1}},vertexShader:vs,fragmentShader:'uniform sampler2D t,old;uniform float k,mixw;varying vec2 u;vec3 s(vec3 v){v=min(v,1.);return mix(12.92*v,1.055*pow(max(v,1e-5),vec3(1./2.4))-.055,step(.0031308,v));}void main(){vec4 c=texture2D(t,u)*k;if(mixw>0.)c=mix(c,texture2D(old,u),mixw);gl_FragColor=c.a>0.?vec4(s(c.rgb/c.a)*c.a,c.a):vec4(0.);}',blending:THREE.NoBlending,depthTest:false,depthWrite:false,toneMapped:false}));
const LIVE=3;let raw;const load=async name=>{const s=document.createElement('script');s.src=`data/${name}.js`;await new Promise((r,j)=>{s.onload=r;s.onerror=()=>j(new Error(tr(`data/${name}.js が見つかりません`,`data/${name}.js not found`)));document.head.append(s)});const b=await (await fetch('data:application/octet-stream;base64,'+window.GLB[name])).arrayBuffer();delete window.GLB[name];s.remove();raw=b.slice(0);return new GLTFLoader().parseAsync(b,'')};
// LumaWeave 1.2.0 の標準設定（Studio、影45、髪の光沢100、PCSS、GTAO 6%・3.7cm）
const luma={pcss:{value:true},gtao:true,power:6,radius:3.7};let ao,aoq;
function occlusion(){const w=B.width,h=B.height,s=sides[0].s;if(!luma.gtao||mesh)return;
  if(!ao){ao=new GTAOPass(s,cam,w,h,undefined,{radius:luma.radius*.01,thickness:.065,distanceExponent:1.4,scale:1.65,samples:24},{radius:5,samples:12,depthPhi:2,normalPhi:6});ao.output=GTAOPass.OUTPUT.Off;const m=ao.blendMaterial;m.depthTest=m.depthWrite=false;m.uniforms.tDiffuse.value=ao.gtaoMap;m.uniforms.intensity.value=luma.power*.01;aoq=new FullScreenQuad(m)}
  if(ao.width!==w||ao.height!==h)ao.setSize(w,h);R.shadowMap.enabled=false;ao.render(R,null,null);R.shadowMap.enabled=true;R.setRenderTarget(null);R.autoClear=false;aoq.render(R);R.autoClear=true}
const TINT=INFO.tint;
// 動かしている間は、前のコマをカメラの動きに合わせてずらして引き継ぐ。1コマの描画回数が少なくても、毛の重なりのノイズがちらつかない
A.depthTexture=new THREE.DepthTexture(4,4,THREE.FloatType);
const keep=new FullScreenQuad(new THREE.ShaderMaterial({uniforms:{t:{value:B.texture},k:{value:1},old:{value:null},z:{value:A.depthTexture},go:{value:new THREE.Matrix4()},mid:{value:.9},w:{value:0},px:{value:new THREE.Vector2()}},vertexShader:vs,fragmentShader:`
uniform sampler2D t,old,z;uniform float k,mid,w;uniform mat4 go;uniform vec2 px;varying vec2 u;
vec4 at(vec2 q){ // Catmull-Rom。引き継ぎを重ねてもぼけにくい
 vec2 s=q/px,c=floor(s-.5)+.5,f=s-c,a=f*(-.5+f*(1.-.5*f)),b=1.+f*f*(-2.5+1.5*f),d=f*(.5+f*(2.-1.5*f)),e=f*f*(-.5+.5*f),g=b+d;
 vec2 l=(c-1.)*px,m=(c+d/g)*px,n=(c+2.)*px;
 vec4 o=texture2D(old,vec2(m.x,l.y))*g.x*a.y+texture2D(old,vec2(l.x,m.y))*a.x*g.y+texture2D(old,m)*g.x*g.y+texture2D(old,vec2(n.x,m.y))*e.x*g.y+texture2D(old,vec2(m.x,n.y))*g.x*e.y;
 return o/(g.x*a.y+a.x*g.y+g.x*g.y+e.x*g.y+g.x*e.y);}
void main(){vec4 now=texture2D(t,u)*k;if(w<=0.){gl_FragColor=now;return;}
 float d=1.;vec4 lo=now,hi=now,m1=vec4(0.),m2=vec4(0.);
 for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 q=u+vec2(x,y)*px;d=min(d,texture2D(z,q).r);vec4 c=texture2D(t,q)*k;m1+=c;m2+=c*c;}
 m1/=9.;vec4 sd=sqrt(max(m2/9.-m1*m1,0.));if(d>=1.)d=mid;
 vec4 p=go*vec4(vec3(u,d)*2.-1.,1.);vec2 q=p.xy/p.w*.5+.5;
 if(any(lessThan(q,vec2(0.)))||any(greaterThan(q,vec2(1.)))){gl_FragColor=now;return;}
 bool edge=m1.a<.995;vec4 h=edge?texture2D(old,q):at(q);vec4 far=abs(h-m1),lim=edge?sd*2.+.002:sd*5.+.02,r=lim/max(far,vec4(1e-5));h=m1+(h-m1)*min(1.,min(min(r.x,r.y),min(r.z,r.w)));gl_FragColor=mix(now,h,w);}`,blending:THREE.NoBlending,depthTest:false,depthWrite:false,toneMapped:false}));
let past=0,old=P0,cur=P1;const was=new THREE.Matrix4(),m4=new THREE.Matrix4(),v3=new THREE.Vector3();
function carry(){const u=keep.material.uniforms;cam.updateMatrixWorld();m4.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);
  u.go.value.copy(was).multiply(m4.clone().invert());v3.copy(ctl.target).applyMatrix4(m4);u.mid.value=v3.z*.5+.5;
  // 画面が大きく動くほど引き継ぎを弱める。速い動きではノイズより、ずらした絵の乱れの方が目立つ
  v3.copy(cam.position).sub(ctl.target);const r=v3.length(),m=A.height/2/Math.tan(cam.fov*Math.PI/360)/r;v3.normalize();const px=(v3.angleTo(dir)*.25+wasT.distanceTo(ctl.target)+Math.abs(r-wasR)/r*.4)*m;dir.copy(v3);wasT.copy(ctl.target);wasR=r;
  [old,cur]=[cur,old];u.old.value=old.texture;u.k.value=1/count;u.px.value.set(1/A.width,1/A.height);u.w.value=past?HOLD*Math.max(0,1-px/SLOW):0;R.setRenderTarget(cur);keep.render(R);was.copy(m4);past=1}
let HOLD=.88,wasR=1;const SLOW=40,dir=new THREE.Vector3(0,0,1),wasT=new THREE.Vector3();
// メッシュ表示: 淡い面で奥を隠し、手前の辺だけを見せる
let mesh=false;const fill=new THREE.MeshBasicMaterial({color:0xe3efef,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1}),wire=new THREE.MeshBasicMaterial({color:0x0b4a53,wireframe:true,transparent:true,opacity:.3,depthWrite:false,side:THREE.DoubleSide});
function setMesh(v){mesh=v;for(const s of sides)for(const [,o] of s.parts){o.userData.lit??=o.material;o.material=v?fill:o.userData.lit;if(v&&!o.userData.wire){const w=o.userData.wire=new THREE.Mesh(o.geometry,wire);w.frustumCulled=false;o.add(w)}if(o.userData.wire)o.userData.wire.visible=v}$('#mesh').setAttribute('aria-pressed',v);apply()}
const verts=()=>{let n=0;for(const s of sides)for(const [,o] of s.parts)if(o.visible)n+=o.geometry.attributes.position.count;return n};
let stale=true; // 影は層を切り替えたときだけ描き直す
function prep(g,i,isHair){g.updateMatrixWorld(true);g.traverse(o=>{if(!o.isMesh)return;o.frustumCulled=false;o.castShadow=o.receiveShadow=true;
  const k=isHair?KEY[o.name.split('_')[0]]:'head';if(!k)throw new Error('層が不明: '+o.name);sides[i].parts.push([k,o]);
  if(!isHair){if(o.material.transparent)o.castShadow=false;return}
  if(k!=='bundle'){const m=o.material=o.material.clone();m.transparent=false;m.alphaHash=true;m.depthWrite=true;m.onBeforeCompile=s=>{s.uniforms.uSeed=seed;s.fragmentShader='uniform float uSeed;\n'+s.fragmentShader.replace('#include <alphahash_fragment>','vec3 hq=fract(vec3(gl_FragCoord.xy,gl_FragCoord.z*4096.)*vec3(.1031,.1030,.0973)+uSeed*vec3(.7548,.5698,.3141));hq+=dot(hq,hq.yzx+33.33);if(diffuseColor.a<fract((hq.x+hq.y)*hq.z))discard;diffuseColor.a=1.;')};
    o.customDepthMaterial=new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking,map:m.map,alphaTest:.5,side:THREE.DoubleSide})}});sides[i].s.add(g);
  g.traverse(o=>{if(o.isMesh){const c=o.material.onBeforeCompile;o.material=o.material.clone();o.material.onBeforeCompile=c;o.material.color.setRGB(...TINT)}}); // 地色は動画の髪に合わせる
  luma.look=applyLumaWeave(g);installPCSS(g,luma.pcss);const L=createStudioLights(THREE,studioBounds(THREE,g));sides[i].s.add(L);luma.lights=L}
const label=()=>{if(mesh)$('#count').textContent=tr('頂点 ','Vertices ')+verts().toLocaleString('en-US')};
const apply=()=>{for(const s of sides)for(const [k,o] of s.parts)o.visible=on[k];document.querySelectorAll('[data-l]').forEach(b=>b.setAttribute('aria-pressed',on[b.dataset.l]));const c=$('#count');c.hidden=!mesh;label();stale=true;past=0;dirty()};
function size(){const p=Math.min(devicePixelRatio,2),w=Math.max(2,Math.round(innerWidth*p/2)),h=Math.max(1,Math.round(innerHeight*p));R.setSize(w,h,false);for(const t of [A,B,P0,P1])t.setSize(w,h);past=0;cam.aspect=w/h;cam.updateProjectionMatrix();dirty()}
const H=(i,b)=>{let f=1,r=0;while(i){f/=b;r+=f*(i%b);i=i/b|0}return r};
let phase=0;
function sample(){const i=phase=phase%1021+1,w=A.width,h=A.height;seed.value=i;cam.setViewOffset(w,h,H(i,2)-.5,H(i,3)-.5,w,h);
  sides.forEach((q,n)=>{R.shadowMap.needsUpdate=stale;stale=false;R.autoClear=true;R.setRenderTarget(A);R.render(q.s,cam);R.autoClear=false;B.viewport.set(n*w,0,w,h);B.scissorTest=false;R.setRenderTarget(B);if(!count&&!n)R.clear();add.render(R)});
  count++;cam.clearViewOffset()}
// 高リフレッシュレートの画面でも描画は毎秒60回まで
const STEP=1000/60;let last=0,drawn=0;
let ready=false;function frame(now=0){requestAnimationFrame(frame);const d=now-last;if(d<STEP-.5)return;last=d>STEP*4?now:last+STEP;ctl.update();if(todo&&ready)flush();if(!ready||count>=MAX)return;const live=performance.now()-moving<140;for(let k=0,n=live?LIVE:2;k<n&&count<MAX;k++)sample();present();drawn++}
function present(){
  B.viewport.set(0,0,B.width,B.height);const live=count<=LIVE,o=out.material.uniforms;if(live){carry();o.t.value=cur.texture;o.k.value=1;o.mixw.value=0}else{o.t.value=B.texture;o.k.value=1/count;o.old.value=cur.texture;o.mixw.value=past?Math.max(0,1-(count-LIVE)/20):0}R.setRenderTarget(null);R.setViewport(0,0,B.width/R.getPixelRatio(),B.height/R.getPixelRatio());R.autoClear=true;out.render(R);occlusion()}
ctl.addEventListener('change',dirty);addEventListener('resize',size);
document.querySelectorAll('[data-l]').forEach(b=>b.onclick=()=>{on[b.dataset.l]=!on[b.dataset.l];apply()});
document.querySelectorAll('[data-v]').forEach(b=>b.onclick=()=>look(b.dataset.v));
$('#mesh').onclick=()=>setMesh(!mesh);
addEventListener('keydown',e=>{const k=['bundle','cards','fine','wisps'][e.key-1];if(k&&!e.repeat&&!e.ctrlKey&&!e.metaKey){on[k]=!on[k];apply()}});
// 数式のスライダー。値は標準の本数での平均。動かすと全部の毛に同じ倍率がかかる
let SB;const MEAN={},K=[{...ONE},{...ONE}],LN=['fine','wisps'],GN=['NewFine','NewWisps'];let tab=0,todo=0;
const DEF=[['count','本数',0,2.5,'本',0,'Count'],['len','長さ',.4,1.7,'mm',0,'Length'],['wid','太さ',.3,2.5,'mm',1,'Width'],['lift','離す高さ',0,4,'mm',1,'Lift'],['amp','うねりの幅',0,12,'mm',1,'Wave size'],['per','うねりの周期',.12,1.6,'mm',0,'Wave period'],['drift','斜めのほぐれ',0,4,'mm',1,'Splay'],['tip','毛先の伸び',0,4,'mm',1,'Tip extension']];
const top=(k,hi)=>k==='count'?strands(SB,tab).length/SB[1+tab]:hi; // 本数の上限は、用意した本数
function rebuild(l){const g=build(SB,l,K[l]),q=sides[0].parts.find(([k])=>k===LN[l])[1].geometry;for(const [n,a,c] of [['position',g.P,3],['normal',g.N,3],['tangent',g.T,4],['uv',g.U,2],['color',g.C,4]]){q.deleteAttribute(n);q.setAttribute(n,new THREE.BufferAttribute(a,c))}
  if(q.userData.used)q.dispose();q.userData.used=true;q.setIndex(new THREE.BufferAttribute(g.I,1));apply()}
const box=$('#sl');DEF.forEach(([k,n,lo,hi,u,f,e])=>{const w=document.createElement('label');w.innerHTML=`<span data-en="${e}">${n}</span><output></output><input type="range" min="0" max="1000" data-k="${k}">`;const i=w.querySelector('input');i.oninput=()=>{const m=MEAN[tab][k],mm=lo+(top(k,hi)-lo)*(i.value/1000)**2;K[tab][k]=Math.abs(mm-1)<.03?1:mm;show(false);todo|=1<<tab};box.append(w)});
function show(move=true){for(const w of box.children){const i=w.querySelector('input'),d=DEF.find(d=>d[0]===i.dataset.k),[k,,lo,hi,u,f]=d,x=K[tab][k];if(move)i.value=Math.round(Math.sqrt((x-lo)/(top(k,hi)-lo))*1000);const t=(MEAN[tab][k]*x).toFixed(f)+(en&&u==='本'?'':u);w.querySelector('output').textContent=t;i.setAttribute('aria-valuetext',t)}
  document.querySelectorAll('[data-t]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.t===tab))}
document.querySelectorAll('[data-t]').forEach(b=>b.onclick=()=>{tab=+b.dataset.t;show()});
$('#tune').onclick=()=>{const p=$('#panel');p.hidden=!p.hidden;$('#tune').setAttribute('aria-pressed',!p.hidden)};
$('#reset').onclick=()=>{K[tab]={...ONE};show();todo|=1<<tab};
const flush=()=>{for(const l of [0,1])if(todo>>l&1)rebuild(l);todo=0};
$('#save').onclick=()=>{flush();const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(patch(raw,{NewFine:build(SB,0,K[0]),NewWisps:build(SB,1,K[1])},{細い毛:K[0],浮き毛:K[1]}),{type:'model/gltf-binary'}));a.download=tr('髪_調整.glb','hair_adjusted.glb');a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)};
async function seeds(){const s=document.createElement('script');s.src='data/strands.js';await new Promise((r,j)=>{s.onload=r;s.onerror=()=>j(new Error(tr('data/strands.js が見つかりません','data/strands.js not found')));document.head.append(s)});SB=new Float32Array(await (await fetch('data:application/octet-stream;base64,'+window.STRANDS)).arrayBuffer());delete window.STRANDS;s.remove();for(const l of [0,1])MEAN[l]=means(SB,l);show()}
function lang(v){en=v;document.documentElement.lang=tr('ja','en');document.title=tr('髪の比較','Hair comparison');for(const e of document.querySelectorAll('[data-en]')){e.dataset.ja??=e.textContent;e.textContent=en?e.dataset.en:e.dataset.ja}
  $('#panel').setAttribute('aria-label',tr('調整','Adjust'));const b=$('#lang');b.textContent=tr('English','日本語');b.lang=tr('en','ja');label();if(SB)show(false)}
$('#lang').onclick=()=>{lang(!en);try{localStorage.setItem('hair-viewer-lang',tr('ja','en'))}catch{}};lang(first());
window.viewer={set hold(v){HOLD=v;past=0},still(n){count=0;for(let i=0;i<n;i++)sample();present();const g=R.getContext(),w=g.drawingBufferWidth,h=g.drawingBufferHeight,a=new Uint8Array(w*h*4);g.readPixels(0,0,w,h,g.RGBA,g.UNSIGNED_BYTE,a);return [w,h,a]},on,K,rebuild,luma,sides,cam,ctl,R,get count(){return count},get drawn(){return drawn},get ready(){return ready}};
// 左: 右のカメラと同じ角度のコマを、同じ大きさ・位置に置く
const pic=$('#v'),imgs=TURN.map((_,k)=>{const m=new Image();m.decoding='async';m.src=`data/f/${String(k).padStart(3,'0')}.jpg`;return m}),O=new THREE.Vector3(0,INFO.anchor,0),pv=new THREE.Vector3();let shown=-1;
function video(){const p=cam.position.clone().sub(ctl.target),az=Math.atan2(p.x,p.z)*180/Math.PI,el=Math.atan2(p.y,Math.hypot(p.x,p.z))*180/Math.PI;let b=0,bd=1e9;TURN.forEach(([a],k)=>{const d=Math.abs(((a-az)%360+540)%360-180);if(d<bd){bd=d;b=k}});
  const m=imgs[b];if(b!==shown&&m.complete&&m.naturalWidth){pic.src=m.src;shown=b}const t=TURN[shown<0?b:shown];cam.updateMatrixWorld();pv.copy(O).project(cam);const W=innerWidth/2,H=innerHeight,z=-O.clone().applyMatrix4(cam.matrixWorldInverse).z,s=H/2/Math.tan(cam.fov*Math.PI/360)/z/t[3];
  pic.style.transform=`translate(${(pv.x+1)/2*W-t[1]*s}px,${(1-pv.y)/2*H-t[2]*s}px) scale(${s})`;pic.style.opacity=el>20||el<-15?.3:1}
let spin=false;$('#spin').onclick=e=>{spin=!spin;e.target.setAttribute('aria-pressed',spin)};
let pt=0;(function loop(t=0){requestAnimationFrame(loop);const d=Math.min(50,t-pt);if(d<STEP-.5)return;pt=t;if(spin&&ready){const p=cam.position.clone().sub(ctl.target).applyAxisAngle(new THREE.Vector3(0,1,0),d/1000*Math.PI*2/12);cam.position.copy(ctl.target).add(p);cam.lookAt(ctl.target);dirty()}video()})();
(async()=>{size();look('front');const a=await load('made');prep(a.scene,0,true);await seeds();ready=true;apply();$('#msg').remove()})().catch(e=>{$('#msg').textContent=tr('読み込めませんでした。','Could not load. ')+e.message});
Object.defineProperty(window.viewer,'shown',{get:()=>shown});
frame();
