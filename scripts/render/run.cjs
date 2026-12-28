// run.cjs <spec.json> <担当> <分担数> : 作った髪を描く。HAIR=GLB、HAIR_PROJECT=案件
const http=require('http'),fs=require('fs'),path=require('path');process.chdir(process.env.HAIR_PROJECT);
const {launchGpuChrome,inspectGpu}=require('./gpu-chrome.cjs');
const files={'/':['text/html',Buffer.from('<!doctype html><body><script src="/b.js"></script>')],'/b.js':['text/javascript',null,path.join(__dirname,'page.js')],'/hair.glb':['model/gltf-binary',null,process.env.HAIR||'work/hair.glb']};
(async()=>{const s=http.createServer((q,r)=>{const f=files[q.url];if(!f){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':f[0]});f[1]?r.end(f[1]):fs.createReadStream(f[2]).pipe(r)});await new Promise(r=>s.listen(0,'127.0.0.1',r));let b;
try{b=await launchGpuChrome();const p=await b.newPage();p.setDefaultTimeout(110000);p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()=='error'&&!/favicon|404/.test(m.text())&&console.log('con',m.text().slice(0,500)));await p.goto(`http://127.0.0.1:${s.address().port}/`);await p.evaluate(()=>addHair());
const S=JSON.parse(fs.readFileSync(process.argv[2])),me=+(process.argv[3]||0),of=+(process.argv[4]||1);for(const [i,[n,o]] of Object.entries(S).entries()){if(i%of!==me)continue;fs.mkdirSync(path.dirname(n),{recursive:true});fs.writeFileSync(n+'.png',Buffer.from(await p.evaluate(o=>shot(o),o),'base64'))}
console.log(JSON.stringify((await inspectGpu(p,'canvas')).renderer))}catch(e){console.log('FAIL',e.message);process.exitCode=1}finally{await b?.close();s.close()}})();
