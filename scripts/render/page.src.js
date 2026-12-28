import * as THREE from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {FullScreenQuad} from 'three/examples/jsm/postprocessing/Pass.js';
const R=window.R=new THREE.WebGLRenderer({antialias:false,alpha:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});
document.body.append(R.domElement);
R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFShadowMap;R.toneMapping=THREE.NoToneMapping;
const scene=new THREE.Scene(),seed={value:0};
const pm=new THREE.PMREMGenerator(R);scene.environment=pm.fromScene(new RoomEnvironment(),.03).texture;scene.environmentIntensity=.42;
const key=new THREE.DirectionalLight(0xfff6ee,2.3),fill=new THREE.DirectionalLight(0xe4f0ff,.9);
for(const l of [key,fill]){l.castShadow=true;l.shadow.mapSize.set(2048,2048);const c=l.shadow.camera;c.left=c.bottom=-.62;c.right=c.top=.62;c.near=.1;c.far=5;l.shadow.bias=-.0006;l.shadow.normalBias=.0015;scene.add(l,l.target)}
const meshes=[],hair=[];const extra=new THREE.Group();scene.add(extra);
function comps(geo){
  const p=geo.attributes.position,n=p.count,map=new Map(),par=new Int32Array(n);
  const find=x=>{while(par[x]!==x)x=par[x]=par[par[x]];return x};
  for(let i=0;i<n;i++){const k=[p.getX(i),p.getY(i),p.getZ(i)].map(v=>Math.round(v*1e6)).join();if(map.has(k))par[i]=map.get(k);else{map.set(k,i);par[i]=i}}
  const I=geo.index.array;for(let i=0;i<I.length;i+=3){const a=find(I[i]);par[find(I[i+1])]=a;par[find(I[i+2])]=find(a)}
  const id=new Map(),lab=new Int32Array(n);for(let i=0;i<n;i++){const r=find(i);if(!id.has(r))id.set(r,id.size);lab[i]=id.get(r)}return lab}
window.addHair=async()=>{const g=await new GLTFLoader().loadAsync('/hair.glb');scene.add(g.scene);g.scene.updateMatrixWorld(true);g.scene.traverse(o=>{if(!o.isMesh)return;o.frustumCulled=false;o.castShadow=o.receiveShadow=true;
  o.key=g.parser.json.meshes[g.parser.associations.get(o).meshes].name;const l={NewBase:10,NewLocks:11,NewCards:12,NewFine:13,NewWisps:14}[o.key];const m=o.material=o.material.clone();meshes.push(o);o.layer=l;o.lab=comps(o.geometry);o.idx=o.geometry.index.clone();o.col=o.geometry.attributes.color;
  if(l>11){m.transparent=false;m.alphaHash=true;m.depthWrite=true;m.onBeforeCompile=s=>{s.uniforms.uSeed=seed;s.fragmentShader='uniform float uSeed;\n'+s.fragmentShader.replace('#include <alphahash_fragment>','vec3 hq=fract(vec3(gl_FragCoord.xy,gl_FragCoord.z*4096.)*vec3(.1031,.1030,.0973)+uSeed*vec3(.7548,.5698,.3141)+float('+(o.id%97)+')*.0137);hq+=dot(hq,hq.yzx+33.33);if(diffuseColor.a<fract((hq.x+hq.y)*hq.z))discard;diffuseColor.a=1.;')};
   o.customDepthMaterial=new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking,map:m.map,alphaTest:.5,side:THREE.DoubleSide})}
  o.mat=m})};
window.clip=y=>{R.clippingPlanes=[new THREE.Plane(new THREE.Vector3(0,1,0),-y)]};

// opt: layers[], body(bool), parts(regex hair), hide(regex), ids{key:[..]}, tint 'id'|'layer'|null, guides[], cam,target,fov,w,h,n,up,key
window.shot=async o=>{
  const show=new Set(o.layers??[]);
  for(const m of meshes){
    if(m.layer===undefined){m.visible=!!o.body&&!(o.hide&&new RegExp(o.hide).test(m.key))&&(!o.only||new RegExp(o.only).test(m.key));continue}
    m.visible=show.has(m.layer)&&(!o.parts||new RegExp(o.parts).test(m.key));
    const ids=o.ids?.[m.key];if(o.ids&&!ids)m.visible=false;
    if(ids){const s=new Set(ids),I=m.idx.array,a=[];for(let i=0;i<I.length;i+=3)if(s.has(m.lab[I[i]]))a.push(I[i],I[i+1],I[i+2]);m.geometry.setIndex(a)}else m.geometry.setIndex(m.idx);
    if(o.tint){const n=m.lab.length,c=new Float32Array(n*3),t=new THREE.Color();for(let i=0;i<n;i++){const k=m.lab[i];if(Array.isArray(o.tint))t.set(o.tint[m.layer]);else o.tint==='clay'?t.set(0xc3cacd):t.setHSL((k*.381966)%1,.55,.55);c.set([t.r,t.g,t.b],i*3)}
      m.geometry.setAttribute('color',new THREE.BufferAttribute(c,3));
      m.material=(m.layer%10>1||m.layer==1)?m.mat.clone():new THREE.MeshStandardMaterial({vertexColors:true,side:2,roughness:.6,normalMap:o.clay?null:m.mat.normalMap,normalScale:m.mat.normalScale});
      if(m.layer%10>1||m.layer==1){m.material.onBeforeCompile=m.mat.onBeforeCompile;m.material.map=whiten(m.mat.map)}
    }else{m.geometry.setAttribute('color',m.col);m.material=m.mat}
  }
  for(const m of meshes){m.own??=m.mat??m.material;if(m.layer===undefined)m.material=m.own;
    if(o.flat)m.material=new THREE.MeshBasicMaterial({color:m.layer===undefined?0xff0000:0x00ff00,side:2,toneMapped:false,map:m.layer?whiten(m.mat.map):null,alphaTest:m.layer?.5:0})}
  extra.clear();
  for(const g of o.guides??[]){if(g.s){const b=new THREE.Mesh(new THREE.SphereGeometry(g.r,24,16),new THREE.MeshStandardMaterial({color:g.c}));b.position.set(...g.s);extra.add(b);continue}const cu=new THREE.CatmullRomCurve3(g.p.map(v=>new THREE.Vector3(...v)));const me=new THREE.Mesh(new THREE.TubeGeometry(cu,60,g.r,8),new THREE.MeshStandardMaterial({color:g.c,roughness:.5}));me.castShadow=true;extra.add(me)}
  const {w,h}=o,N=o.n??64;R.setSize(w,h,false);
  const cam=new THREE.PerspectiveCamera(o.fov??18,w/h,.05,20);if(o.up)cam.up.set(...o.up);cam.position.set(...o.cam);cam.lookAt(...o.target);cam.updateMatrixWorld();
  const T=new THREE.Vector3(...(o.lit??o.target)),kd=new THREE.Vector3(...(o.key??[-.55,.8,.9])).normalize(),fd=new THREE.Vector3(...(o.fill??[.9,.35,.6])).normalize();
  if(o.keyCam){kd.applyQuaternion(cam.quaternion);fd.applyQuaternion(cam.quaternion)}
  const f={type:THREE.FloatType,depthBuffer:true},a=new THREE.WebGLRenderTarget(w,h,{type:THREE.HalfFloatType}),b=new THREE.WebGLRenderTarget(w,h,{type:THREE.FloatType,depthBuffer:false});
  const add=new FullScreenQuad(new THREE.ShaderMaterial({uniforms:{t:{value:a.texture},k:{value:1/N}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'uniform sampler2D t;uniform float k;varying vec2 u;void main(){vec4 c=texture2D(t,u);gl_FragColor=vec4(min(c.rgb,vec3(4.))*c.a,c.a)*k;}',blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,depthTest:false,depthWrite:false,transparent:true}));
  R.setClearColor(0,0);R.setRenderTarget(b);R.clear();
  const H=(i,b)=>{let f=1,r=0;while(i){f/=b;r+=f*(i%b);i=i/b|0}return r};
  R.autoClear=true;
  for(let i=0;i<N;i++){seed.value=i+1;cam.setViewOffset(w,h,H(i+1,2)-.5,H(i+1,3)-.5,w,h);
    const j=s=>new THREE.Vector3(H(i+1,5)-.5,H(i+1,7)-.5,H(i+1,11)-.5).multiplyScalar(s);
    key.position.copy(kd).add(j(.45)).normalize().multiplyScalar(2).add(T);key.target.position.copy(T);
    fill.position.copy(fd).add(j(1.5)).normalize().multiplyScalar(2).add(T);fill.target.position.copy(T);
    R.setRenderTarget(a);R.render(scene,cam);R.autoClear=false;R.setRenderTarget(b);add.render(R);R.autoClear=true}
  const px=new Float32Array(w*h*4);R.readRenderTargetPixels(b,0,0,w,h,px);a.dispose();b.dispose();R.setRenderTarget(null);
  const cv=new OffscreenCanvas(w,h),cx=cv.getContext('2d'),im=cx.createImageData(w,h),e=o.exposure??1;
  const s=v=>{v=v<.75?v:.75+.25*(1-Math.exp(-(v-.75)/.25));return 255*(v<=.0031308?12.92*v:1.055*v**(1/2.4)-.055)};
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){const q=((h-1-y)*w+x)*4,d=(y*w+x)*4,A=px[q+3];if(A>0)for(let c=0;c<3;c++)im.data[d+c]=s(px[q+c]/A*e);im.data[d+3]=A*255}
  cx.putImageData(im,0,0);const bl=await cv.convertToBlob({type:'image/png'});const u=new Uint8Array(await bl.arrayBuffer());let t='';for(let i=0;i<u.length;i+=32768)t+=String.fromCharCode(...u.subarray(i,i+32768));return btoa(t)};
const wh=new Map();function whiten(t){if(wh.has(t))return wh.get(t);const c=document.createElement('canvas');c.width=t.image.width;c.height=t.image.height;const x=c.getContext('2d');x.drawImage(t.image,0,0);const d=x.getImageData(0,0,c.width,c.height);for(let i=0;i<d.data.length;i+=4){d.data[i]=d.data[i+1]=d.data[i+2]=235}x.putImageData(d,0,0);const n=t.clone();n.image=c;n.source=new THREE.Source(c);n.needsUpdate=true;wh.set(t,n);return n}
