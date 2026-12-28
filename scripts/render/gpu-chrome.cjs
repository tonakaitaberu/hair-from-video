'use strict';
// For a temporary headless browser only. No preference changes to desktop Chrome.
const path=require('node:path'), fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const {execFileSync}=require('node:child_process');
const {chromium}=require('./playwright-core');
let GPU=process.env.HAIR_GPU||''; // 描画に使うGPUの名前。なければ専用メモリが一番多いGPU
function config(){
  const [exe,luid,name]=execFileSync('python.exe',['-B','-X','utf8',path.join(__dirname,'adapter.py'),GPU],{encoding:'utf8',windowsHide:true,timeout:12000}).trim().split(/\r?\n/);
  if(!luid||!fs.existsSync(exe))throw Error('Chrome または '+(GPU||'GPU')+' が見つかりません');
  GPU=name;return {exe,luid};
}
function assertGpu(renderer){
  if(!renderer||!renderer.includes(GPU)||/SwiftShader|WARP|software|Microsoft Basic/i.test(renderer))
    throw Error('Stopped before model verification. Expected '+GPU+', got '+renderer);
}
async function inspectGpu(page,canvas=''){
  const info=await page.evaluate(selector=>{
    const c=selector===':offscreen'?window.__compareGLCanvas:selector?document.querySelector(selector):document.createElement('canvas');
    if(!c)throw Error('Missing canvas '+selector);
    const gl=c.getContext('webgl2',{powerPreference:'high-performance',failIfMajorPerformanceCaveat:true});
    if(!gl||gl.isContextLost())throw Error('WebGL 2 hardware context unavailable');
    const e=gl.getExtension('WEBGL_debug_renderer_info');
    if(!e)throw Error('Cannot identify WebGL adapter');
    return {renderer:gl.getParameter(e.UNMASKED_RENDERER_WEBGL),version:gl.getParameter(gl.VERSION),
      drawingBuffer:[gl.drawingBufferWidth,gl.drawingBufferHeight]};
  },canvas);
  assertGpu(info.renderer);
  return info;
}
async function launchGpuChrome(){
  const {exe,luid}=config();
  const b=await chromium.launch({executablePath:exe,headless:true,chromiumSandbox:true,timeout:30000,
    ignoreDefaultArgs:['--disable-gpu','--enable-unsafe-swiftshader','--use-angle=swiftshader'],
    args:['--enable-gpu','--use-angle=d3d11',luid,'--disable-software-rasterizer',
      '--disable-extensions','--disable-background-networking','--no-first-run','--no-default-browser-check']});
  try{
    const p=await b.newPage();
    const proof=await inspectGpu(p);
    const cdp=await b.newBrowserCDPSession();
    const {gpu}=await cdp.send('SystemInfo.getInfo');
    const {processInfo}=await cdp.send('SystemInfo.getProcessInfo');
    const procs=processInfo.filter(v=>/^(browser|gpu)$/i.test(v.type)).map(v=>[v.type,v.id]);
    await cdp.detach();
    await p.close();
    b.adapterProof={chrome:b.version(),luid:luid.split('=')[1],renderer:proof.renderer,
      glRenderer:gpu.auxAttributes?.glRenderer,webgl:gpu.featureStatus?.webgl,webgl2:gpu.featureStatus?.webgl2,procs};
    console.error('[Chrome]',JSON.stringify(b.adapterProof));
    return b;
  }catch(e){await b.close();throw e}
}
module.exports={launchGpuChrome,inspectGpu};
