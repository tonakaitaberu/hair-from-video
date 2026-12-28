// Shader hooks and AO compositing for all three hosts. Pass in the
// host classes to keep each WebGL renderer paired with its own Three build.
export function lighting(T,GTAOPass,FullScreenQuad){
const taps=(n,body)=>Array.from({length:n},(_,i)=>{
 const a=i*2.39996323,r=Math.sqrt((i+.4)/n)
 return '{vec2 tap=vec2('+(r*Math.cos(a)).toFixed(6)+','+(r*Math.sin(a)).toFixed(6)+');'+body+'}'
}).join('\n')
const block=`if ( frustumTest ) {
 if(lwPCSS){
   vec2 uv=shadowCoord.xy;
   float z=shadowCoord.z;
   float sum=0.,count=0.;
   vec2 gradX=dFdx(shadowCoord.xy),gradY=dFdy(shadowCoord.xy);
   float det=gradX.x*gradY.y-gradX.y*gradY.x;
   vec2 slope=vec2(0.);
   if(abs(det)>1e-12) slope=clamp((vec2(gradY.y,-gradY.x)*dFdx(z)+vec2(-gradX.y,gradX.x)*dFdy(z))/det,vec2(-.65),vec2(.65));
   ${taps(16,'vec2 off=tap*.008;float b=unpackRGBAToDepth(texture2D(shadowMap,uv+off));float dz=z+dot(slope,off)-b;if(dz>.00022){sum+=dz;count+=1.;}')}
   float radius=clamp(.001+sum/max(count,1.)*.49,.001,.014);
   float visibility=0.;
   ${taps(32,'vec2 off=tap*radius;visibility+=texture2DCompare(shadowMap,uv+off,z+dot(slope,off)-.00004);')}
   return mix(1.,visibility/32.,shadowIntensity);
 }else{
   float hits=0.;
   for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){
     vec2 uv0=shadowCoord.xy+vec2(float(x),float(y))/shadowMapSize;
     hits+=texture2DCompare(shadowMap,uv0,shadowCoord.z);
   }
   return mix(1.,hits/9.,shadowIntensity);
 }
`
const modern=Number(T.REVISION)>=183
const original=T.ShaderChunk.shadowmap_pars_fragment
const basic=original.lastIndexOf('float getShadow(')
const chunk=modern?original.slice(0,basic)+original.slice(basic).replace('if ( frustumTest ) {',block
 .replaceAll('texture2DCompare(shadowMap,uv0,shadowCoord.z)','step(shadowCoord.z,texture2D(shadowMap,uv0).r)')
 .replaceAll('unpackRGBAToDepth(texture2D(shadowMap,uv+off))','texture2D(shadowMap,uv+off).r')
 .replaceAll('texture2DCompare(shadowMap,uv+off,z+dot(slope,off)-.00004)','step(z+dot(slope,off)-.00004,texture2D(shadowMap,uv+off).r)'))
 :original.replace('if ( frustumTest ) {',block)
function installPCSS(scene,flag){
 const seen=new Set()
 scene.traverse(o=>{
  if(!o.isMesh)return
  for(const m of [].concat(o.material)){
   if(!m.isMeshStandardMaterial||seen.has(m))continue
   seen.add(m);m.needsUpdate=true
   const before=m.onBeforeCompile,key=m.customProgramCacheKey()
   m.customProgramCacheKey=()=>key+'-lwpcss'
   m.onBeforeCompile=(shader,r)=>{
    before.call(m,shader,r)
    shader.uniforms.lwPCSS=flag
    shader.fragmentShader=shader.fragmentShader.replace('#include <shadowmap_pars_fragment>', 'uniform bool lwPCSS;\n'+chunk)
   }
  }
 })
}
// ビューアーの高解像度バッファと縮小描画を維持する。
function aoRenderer(r,scene,scale=1){
 let pass,quad,rt,resolve
 const sizes={high:[1440,1920],ultra:[2160,2880],extreme:[2880,3840]}
 const mat=new T.ShaderMaterial({
  uniforms:{image:{value:null},ratio:{value:new T.Vector2()}},
  depthTest:false,depthWrite:false,blending:T.NoBlending,
  vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}',
  fragmentShader:`
  varying vec2 vUv;
  uniform sampler2D image;
  uniform vec2 ratio;
  void main(){
   vec2 size=vec2(textureSize(image,0));
   vec2 footprint=max(ratio,vec2(1.));
   vec2 lo=vUv*size-footprint*.5,hi=lo+footprint;
   ivec2 first=ivec2(floor(lo)),last=ivec2(ceil(hi));
   vec3 sum=vec3(0.);
   for(int j=first.y;j<last.y;j++){
    float wy=min(hi.y,float(j+1))-max(lo.y,float(j));
    for(int i=first.x;i<last.x;i++){
     float wx=min(hi.x,float(i+1))-max(lo.x,float(i));
     sum+=texelFetch(image,clamp(ivec2(i,j),ivec2(0),ivec2(size)-1),0).rgb*wx*wy;
    }
   }
   gl_FragColor=vec4(sum/(footprint.x*footprint.y),1.);
   #include <colorspace_fragment>
  }`
 })
 resolve=new FullScreenQuad(mat)
 function render(cam,x,width,height,enabled,power,radius,quality){
  const dw=Math.max(1,Math.floor(width*r.getPixelRatio())),dh=Math.max(1,Math.floor(height*r.getPixelRatio()))
  const ss=sizes[quality], [w,h]=ss||[dw,dh]
  const screen=()=>{r.setRenderTarget(null);r.setViewport(x,0,width,height);r.setScissor(x,0,width,height);r.setScissorTest(true)}
  if(ss){
   if(!rt)rt=new T.WebGLRenderTarget(w,h,{type:T.HalfFloatType,generateMipmaps:false})
   rt.setSize(w,h)
   r.setRenderTarget(rt)
  }else{
   if(rt){rt.dispose();rt=null;mat.uniforms.image.value=null}
   screen()
  }
  r.render(scene,cam)
  r.domElement.dataset.internal=w+'x'+h
  if(enabled&&power)ao(cam,w,h,power,radius,ss,screen)
  if(ss){
   screen()
   mat.uniforms.image.value=rt.texture
   mat.uniforms.ratio.value.set(w/dw,h/dh)
   const clear=r.autoClear
   try{r.autoClear=false;resolve.render(r)}finally{r.autoClear=clear}
  }
 }
 function ao(cam,w,h,power,radius,ss,screen){
  if(!pass){
   pass=new GTAOPass(scene,cam,w,h,undefined,{radius:radius*.01*scale,thickness:.065*scale,distanceExponent:1.4,scale:1.65,samples:24},{radius:5,samples:12,depthPhi:2,normalPhi:6})
   pass.output=GTAOPass.OUTPUT.Off
   quad=new FullScreenQuad(pass.blendMaterial)
   pass.blendMaterial.depthTest=false;pass.blendMaterial.depthWrite=false
   pass.blendMaterial.uniforms.tDiffuse.value=pass.gtaoMap
  }
  pass.blendMaterial.uniforms.intensity.value=ss?1-Math.pow(1-power*.01,2.2):power*.01
  pass.gtaoMaterial.uniforms.radius.value=radius*.01*scale
  pass.camera=cam
  if(w!==pass.width||h!==pass.height)pass.setSize(w,h)
  const type=cam.isPerspectiveCamera?1:0
  if(pass.gtaoMaterial.defines.PERSPECTIVE_CAMERA!==type){
   pass.gtaoMaterial.defines.PERSPECTIVE_CAMERA=type;pass.gtaoMaterial.needsUpdate=true
  }
  const shadow=r.shadowMap.enabled,clear=r.autoClear
  try{
   r.shadowMap.enabled=false
   pass.render(r,null,null)
   if(ss)r.setRenderTarget(rt);else screen()
   r.autoClear=false;quad.render(r)
  }finally{r.shadowMap.enabled=shadow;r.autoClear=clear}
 }
 return {render,dispose(){rt?.dispose();mat.dispose();resolve.dispose();if(pass){pass.gtaoMaterial.dispose();pass.blendMaterial.dispose();pass.dispose();quad.dispose()}}}
}
return {installPCSS,aoRenderer}
}
