// 元のGLBのうち、細い毛と浮き毛の形だけを差し替えて、新しいGLBを作る
export function patch(buf,parts,extras){
  const dv=new DataView(buf),jl=dv.getUint32(12,true),g=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,20,jl))),bin=new Uint8Array(buf,28+jl,dv.getUint32(20+jl,true)),over=new Map();
  for(const m of g.meshes){const q=parts[m.name];if(!q)continue;const p=m.primitives[0],n=q.P.length/3,set=(ai,a,c)=>{const x=g.accessors[ai];x.count=c;over.set(x.bufferView,new Uint8Array(a.buffer,a.byteOffset,a.byteLength));return x};
    const x=set(p.attributes.POSITION,q.P,n),lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];q.P.forEach((v,i)=>{lo[i%3]=Math.min(lo[i%3],v);hi[i%3]=Math.max(hi[i%3],v)});x.min=lo;x.max=hi;
    set(p.attributes.NORMAL,q.N,n);set(p.attributes.TANGENT,q.T,n);set(p.attributes.TEXCOORD_0,q.U,n);set(p.attributes.COLOR_0,q.C,n);set(p.indices,q.I,q.I.length)}
  const out=[];let o=0;g.bufferViews.forEach((v,i)=>{const d=over.get(i)??bin.subarray(v.byteOffset??0,(v.byteOffset??0)+v.byteLength);v.byteOffset=o;v.byteLength=d.length;out.push(d);const pad=-d.length&3;if(pad)out.push(new Uint8Array(pad));o+=d.length+pad});
  g.buffers=[{byteLength:o}];g.asset.extras=extras;let j=new TextEncoder().encode(JSON.stringify(g));const jp=-j.length&3,h=new DataView(new ArrayBuffer(20)),t=new DataView(new ArrayBuffer(8));
  h.setUint32(0,0x46546c67,true);h.setUint32(4,2,true);h.setUint32(8,28+j.length+jp+o,true);h.setUint32(12,j.length+jp,true);h.setUint32(16,0x4e4f534a,true);t.setUint32(0,o,true);t.setUint32(4,0x004e4942,true);
  return [h.buffer,j,new Uint8Array(jp).fill(32),t.buffer,...out]}
