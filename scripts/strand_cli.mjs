// strand_cli.mjs <記録.bin> <出力の頭> [倍率JSON] : 数式で細い毛(0)と浮き毛(1)を作る。倍率JSON例 {"0":{"lift":1.5}}
import fs from 'node:fs';import {build,means,ONE} from './strand.mjs';
const b=fs.readFileSync(process.argv[2]),B=new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length)),K=process.argv[4]?JSON.parse(process.argv[4]):{};
for(const l of [0,1]){const g=build(B,l,{...ONE,...K[l]});for(const k of 'PNTUCI')fs.writeFileSync(`${process.argv[3]}${l}${k}.bin`,Buffer.from(g[k].buffer));console.log(l?'浮き毛':'細い毛',g.strands,'本 標準の平均',Object.entries(means(B,l)).map(([k,v])=>k+' '+v.toFixed(1)).join(' '))}
