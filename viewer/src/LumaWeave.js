// LumaWeave 1.2.0 | Three.js WebGLRenderer r180 / r183
export const presets = Object.freeze(['Studio','Cinematic'])
export function applyLumaWeave(root,{preset='Studio', shadows=true, shadowDepth=0.45,hairGloss=100}={}){
 const gloss={value:1}
 function setHairGloss(n){
   if(!Number.isFinite(n))throw new TypeError('Expected finite hair gloss')
   gloss.value=Math.min(200,Math.max(0,n))/100
 }
 setHairGloss(hairGloss)
 const depth={value:0}
 function setShadowDepth(v){
   if(!Number.isFinite(v))throw new TypeError('Expected finite shadow depth')
   depth.value=Math.min(1,Math.max(0,v))
 }
 setShadowDepth(shadowDepth)
 const styleMode={value:0}
 const originals=[], clones=new Map()
 function setPreset(name){
   if(!presets.includes(name)) throw new RangeError('Unknown LumaWeave preset: '+name)
   styleMode.value=presets.indexOf(name)
 }
 setPreset(preset)
 function material(source){
   if(!source?.isMeshStandardMaterial)return source
   if(clones.has(source))return clones.get(source)
   const m=source.clone()
   clones.set(source,m)
   const fibre=m.anisotropy>0 && m.sheen>0
   if(fibre&&m.transparent)m.alphaTest=Math.max(m.alphaTest,.12)
   const key=source.customProgramCacheKey()
   const before=source.onBeforeCompile
   m.customProgramCacheKey=()=> 'LumaWeave-1:'+key+':'+fibre
   m.onBeforeCompile=(shader,renderer)=>{
     before.call(m,shader,renderer)
     if(!shader.fragmentShader.includes('#include <opaque_fragment>'))throw Error('LumaWeave: missing opaque_fragment')
 shader.uniforms.lwGloss=gloss
 shader.uniforms.lwMode=styleMode;shader.uniforms.lwDepth=depth
 shader.fragmentShader='uniform float lwGloss; uniform int lwMode; uniform float lwDepth;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',`
 if(lwMode>0){
   vec3 NLW=normalize(normal);

   float edgeLW=pow(1.0-clamp(abs(NLW.z),0.,1.),3.);
   float sunLW=dot(NLW,normalize(vec3(-.45,.65,.75)));
     outgoingLight*=mix(vec3(.69,.81,1.04),vec3(1.18,1.04,.94),smoothstep(-.25,.8,sunLW));
     outgoingLight+=edgeLW*mix(vec3(.065,.32,.42),vec3(.43,.14,.085),smoothstep(-.2,.2,NLW.x));
   ${fibre?'outgoingLight+=vec3(.105,.16,.17)*pow(max(0.,1.-abs(NLW.y-.32)),16.)*max(NLW.z,0.);':''}
 }
 else {
   float lum=dot(outgoingLight,vec3(.2126,.7152,.0722));
   float low=1.-smoothstep(.008,.082,lum);
   float mid=smoothstep(.02,.14,lum)*(1.-smoothstep(.25,.67,lum));
   outgoingLight=outgoingLight*(vec3(1.,1.,.985)-.12*mid)+low*vec3(.013,.014,.011);
   ${fibre?'outgoingLight*=vec3(.91,.87,.85);':''}
 }
 {
   vec3 weightsLW=vec3(.2126,.7152,.0722);
   float directLW=dot(reflectedLight.directDiffuse,weightsLW);
   float ambientLW=dot(reflectedLight.indirectDiffuse,weightsLW);
   float shadeLW=1.0-smoothstep(.04,.57,directLW/max(.0001,directLW+ambientLW));
   vec3 fillLW=min(max(outgoingLight-totalEmissiveRadiance,vec3(0.)),reflectedLight.indirectDiffuse+reflectedLight.indirectSpecular);
   outgoingLight-=fillLW*lwDepth*shadeLW*vec3(.82,.80,.75);
 }
 #ifdef USE_ANISOTROPY
 {
  vec3 V=isOrthographic?vec3(0.,0.,1.):normalize(vViewPosition);
  vec3 L=normalize(mat3(viewMatrix)*vec3(-.35,1.,.72));
  vec3 H=normalize(V+L);
  float n=max(dot(normal,H),0.);
  float t=dot(material.anisotropyB,H);
  float streak=exp(-32.*t*t)*pow(n,6.);
  float light=smoothstep(.01,.29,dot(reflectedLight.directDiffuse,vec3(.33,.5,.17)));
  vec3 shine=reflectedLight.directSpecular*1.8+vec3(.82,.96,1.)*(.115*streak+.085*pow(n,38.))*light;
  outgoingLight+=lwGloss*shine/(1.+shine*1.65);
 }
 #endif
 #include <opaque_fragment>`)

   }
   return m
 }
 function dispose(){
   for(const entry of originals)Object.assign(entry.mesh,entry.saved)
   originals.length=0
   for(const m of clones.values())m.dispose()
   clones.clear()
 }
 try{
   root.traverse(mesh=>{
     if(!mesh.isMesh)return
     const saved={material:mesh.material}
     if(shadows)Object.assign(saved,{castShadow:mesh.castShadow,receiveShadow:mesh.receiveShadow})
     originals.push({mesh,saved})
     mesh.material=Array.isArray(mesh.material)?mesh.material.map(material):material(mesh.material)
     if(shadows){
       mesh.receiveShadow=true
       mesh.castShadow=[].concat(mesh.material).some(m=>m&&(!m.transparent||m.alphaTest>0))
     }
   })
 }catch(error){dispose();throw error}
 return {gloss,setHairGloss,setPreset,setShadowDepth,get shadowDepth(){return depth.value},dispose,get preset(){return presets[styleMode.value]}}
}

// Use the bind-space dimensions for light placement, shadow bias and AO.
export function studioBounds(T,root){
 root.traverse(o=>{if(o.isLight)o.visible=false})
 const box=new T.Box3().setFromObject(root,true)
 const size=box.getSize(new T.Vector3())
 const height=Math.max(size.x,size.y,size.z)
 return {center:box.getCenter(new T.Vector3()).toArray(),height:height>0&&Number.isFinite(height)?height:1.6}
}
export function createStudioLights(T,{center=[0,0,0],height=1.6}={}){
 if(!(height>0&&Number.isFinite(height)))throw RangeError('Invalid height')
 const s=new T.Group(),scale=height/1.6
 s.name='LumaWeave Studio'
 s.position.set(...center)
 const ambient=new T.AmbientLight(0xf5f5fa,1.51)
 s.add(ambient)
 const lamps=[0xfff5eb,0xd2e9ff,0xe5fcff,0xffe4df].map(col=>{
  const l=new T.DirectionalLight(col,1)
  s.add(l,l.target)
  return l
 })
 const key=lamps[0]
 key.castShadow=true
 key.shadow.mapSize.set(2048,2048)
 Object.assign(key.shadow.camera,{left:-scale,right:scale,top:scale,bottom:-scale,near:.1*scale,far:6*scale})
 key.shadow.camera.updateProjectionMatrix()
 key.shadow.normalBias=.003*scale
 key.shadow.bias=-.0002
 let last=-1
 const plans=[
  [1.51,[-.66,1,1.14,1.64],[1.12,.23,.71,.7],[.42,1.15,-1.1,1.56],[0,-.6,.92,.26]],
  [1.03,[6,3,3,2.71],[3,2,4,.45],[3,4,-5,1.52],[0,-.6,.92,.12]],
  [2.36,[1,4,5,1.43],[3,2,4,.83],[3,4,-5,1.13],[0,-.6,.92,.18]],
  [1.45,[-3,5,4,1.6],[3,2,4,.66],[3,4,-5,4.8],[0,-.6,.92,.16]]]
 s.setDirection=mode=>{
  if(!plans[mode])mode=0
  if(last===mode)return
  last=mode
  const [base,...list]=plans[mode]
  ambient.intensity=base
  lamps.forEach((l,i)=>{
   const [x,y,z,p]=list[i]
   l.position.set(x,y,z).normalize().multiplyScalar(3.307685*scale)
   l.intensity=p
  })
 }
 s.setDirection(0)
 s.dispose=()=>{s.removeFromParent();s.children.forEach(o=>o.dispose?.())}
 return s
}
