// 細い毛・浮き毛の数式。GLBの作成と比較HTMLの両方がこれを使う。長さの単位は、係数=mm、座標=m
// 1本 = 束に沿う道筋 p(t) + 離す高さ h(t)・法線 + 横のずれ q(t)・横向き
//   h(t) = 高さ × { 先が開く毛: ease((t-0.3)/0.7)^1.3 | 戻る毛: sin(πt)^1.6 } − 根元の沈み 1mm
//   q(t) = うねりの幅 × sin(位相 + 2π・長さ・t / 周期) × ease(t/0.3) + 斜め × (t-0.4)
//   毛先 = 進む向き × 伸び + 曲がり
export const HEAD=20,ROW=10; // 1本の設定の数 / 道筋1点の数(位置3 法線3 束の幅1 色3)
export const ONE={count:1,len:1,wid:1,lift:1,amp:1,per:1,drift:1,tip:1}; // 倍率。全部1が標準
const cl=(x,a,b)=>x<a?a:x>b?b:x,ease=x=>{x=cl(x,0,1);return x*x*(3-2*x)},mix=(a,b,f)=>a+(b-a)*f;
// 記録: [本数, 細い毛の標準本数, 浮き毛の標準本数, 設定×本数, 道筋…]
// 設定: 0層 1先が開く 2点数 3道筋の位置 4,5標準の範囲 6道筋の長さ 7高さ 8うねり幅 9周期 10位相 11斜め 12伸び 13太さ 14ひねり 15,16先の曲がり 17筒か 18絵柄 19濃さ
export function strands(B,layer){const o=[];for(let i=0;i<B[0];i++)if(B[3+i*HEAD]===layer)o.push(3+i*HEAD);return o}
export function means(B,layer){const S=strands(B,layer).slice(0,B[1+layer]),m=f=>S.reduce((a,s)=>a+f(s),0)/S.length,e=S.filter(s=>B[s+12]>0);
  return {count:S.length,len:m(s=>(B[s+5]-B[s+4])*B[s+6]),wid:m(s=>B[s+13]),lift:m(s=>B[s+7]),amp:m(s=>B[s+8]),per:m(s=>B[s+9]),drift:m(s=>Math.abs(B[s+11])),tip:e.reduce((a,s)=>a+B[s+12],0)/e.length}}
export function build(B,layer,k=ONE){
  const all=strands(B,layer),use=all.slice(0,Math.round(cl(B[1+layer]*k.count,0,all.length))),plan=[];let nv=0,ni=0;
  for(const s of use){const free=B[s+1],mid=(B[s+4]+B[s+5])/2,w=(B[s+5]-B[s+4])*k.len;let a=free?B[s+5]-w:mid-w/2,b=free?B[s+5]:mid+w/2;a=Math.max(a,0);b=Math.min(b,1);
    const len=(b-a)*B[s+6],n=cl(Math.round(len/7),10,64),x=B[s+12]*k.tip>0?5:0;plan.push([s,a,b,len,n,x]);nv+=(n+x)*3;ni+=(n+x-1)*12}
  const P=new Float32Array(nv*3),N=new Float32Array(nv*3),T=new Float32Array(nv*4),U=new Float32Array(nv*2),C=new Float32Array(nv*4),I=new Uint32Array(ni);let v0=0,i0=0;
  const p=new Float64Array(210),m=new Float64Array(210),d=new Float64Array(210),wd=new Float64Array(70),cr=new Float64Array(210),tt=new Float64Array(70),tv=new Float64Array(70),r=new Float64Array(ROW),q=new Float64Array(210);
  const nrm=(A,i)=>{const l=Math.hypot(A[i],A[i+1],A[i+2])||1;A[i]/=l;A[i+1]/=l;A[i+2]/=l};
  for(const [s,a,b,len,n,x] of plan){const free=B[s+1],M=B[s+2],O=B[s+3],tube=B[s+17],wis=layer===1,row=(f)=>{f=cl(f,0,1)*(M-1);const i=Math.min(M-2,f|0),g=f-i,o=O+i*ROW;for(let j=0;j<ROW;j++)r[j]=mix(B[o+j],B[o+ROW+j],g)};
    for(let i=0;i<n;i++){const t=i/(n-1);row(a+(b-a)*t);tv[i]=t;wd[i]=r[6];for(let j=0;j<3;j++){p[i*3+j]=r[j];m[i*3+j]=r[3+j];cr[i*3+j]=r[7+j]}nrm(m,i*3)}
    const grad=(c)=>{for(let i=0;i<c;i++){const g=Math.max(0,i-1),h=Math.min(c-1,i+1);for(let j=0;j<3;j++)d[i*3+j]=p[h*3+j]-p[g*3+j];nrm(d,i*3)}};grad(n);
    for(let i=0;i<n;i++){const t=tv[i],w=wd[i],e=i*3,H=(free?Math.min(B[s+7],.30*w+.6)*ease((t-.3)/.7)**1.3:B[s+7]*Math.sin(Math.PI*t)**1.6)*k.lift-(1-ease(t/.12));
      const y=Math.min(B[s+8],.10*w)*k.amp*Math.sin(B[s+10]+2*Math.PI*len*t/(B[s+9]*k.per))*ease(t/.3)+B[s+11]*k.drift*(t-.4),z=(H-(tube?Math.min(y*y*Math.PI/w,Math.abs(y)*.7):0))*.001,Y=y*.001;
      const sx=d[e+1]*m[e+2]-d[e+2]*m[e+1],sy=d[e+2]*m[e]-d[e]*m[e+2],sz=d[e]*m[e+1]-d[e+1]*m[e];q[e]=p[e]+m[e]*z+sx*Y;q[e+1]=p[e+1]+m[e+1]*z+sy*Y;q[e+2]=p[e+2]+m[e+2]*z+sz*Y}
    p.set(q.subarray(0,n*3));let c=n;
    if(x){const e=(n-1)*3,g=(n-4)*3,D=[0,1,2].map(j=>p[e+j]-p[g+j]),l=Math.hypot(...D)||1;for(let j=0;j<3;j++)D[j]/=l;const dt=D[0]*m[e]+D[1]*m[e+1]+D[2]*m[e+2];for(let j=0;j<3;j++)D[j]-=m[e+j]*dt*.5;const l2=Math.hypot(...D)||1;for(let j=0;j<3;j++)D[j]/=l2;
      const S=[D[1]*m[e+2]-D[2]*m[e+1],D[2]*m[e]-D[0]*m[e+2],D[0]*m[e+1]-D[1]*m[e]],ls=Math.hypot(...S)||1,E=B[s+12]*k.tip*.001;
      for(let h=1;h<=5;h++){const z=h/5,i=n-1+h;for(let j=0;j<3;j++){p[i*3+j]=p[e+j]+(D[j]*z+(m[e+j]*B[s+15]+S[j]/ls*B[s+16]+(j===1?-.15:0))*z*z*.6)*E;m[i*3+j]=m[e+j];cr[i*3+j]=cr[e+j]}wd[i]=wd[n-1]}c=n+5}
    q.set(p.subarray(0,c*3));for(let i=1;i<c-1;i++)for(let j=0;j<3;j++)p[i*3+j]=(q[i*3-3+j]+2*q[i*3+j]+q[i*3+3+j])/4;grad(c);
    tt[0]=0;for(let i=1;i<c;i++)tt[i]=tt[i-1]+Math.hypot(p[i*3]-p[i*3-3],p[i*3+1]-p[i*3-2],p[i*3+2]-p[i*3-1]);const tl=tt[c-1]||1;
    for(let i=0;i<c;i++){const e=i*3,t=tt[i]/tl,k0=m[e]*d[e]+m[e+1]*d[e+1]+m[e+2]*d[e+2];for(let j=0;j<3;j++)m[e+j]-=d[e+j]*k0;nrm(m,e);
      const s0=[d[e+1]*m[e+2]-d[e+2]*m[e+1],d[e+2]*m[e]-d[e]*m[e+2],d[e]*m[e+1]-d[e+1]*m[e]],th=(B[s+14]+25*Math.sin(B[s+10]+t*4))*Math.PI/180,co=Math.cos(th),si=Math.sin(th),g=wis?.8:.5;
      const W=[0,1,2].map(j=>s0[j]*co+m[e+j]*si),G=[0,1,2].map(j=>(-s0[j]*si+m[e+j]*co)*g+m[e+j]*(1-g)),lg=Math.hypot(...G)||1;for(let j=0;j<3;j++)G[j]/=lg;
      const wt=W[0]*G[0]+W[1]*G[1]+W[2]*G[2],X=W.map((w,j)=>w-G[j]*wt),lx=Math.hypot(...X)||1,hf=Math.min(B[s+13],.22*wd[i]+.9)*k.wid*.0005*(.55+.45*ease(t/.2))*(1-.75*ease((t-.55)/.45));
      const al=(t<.28?t/.28:t<.8?1:mix(1,free?.6:0,(t-.8)/.2))*B[s+19];
      for(let u=-1;u<=1;u++){const v=v0+i*3+u+1;for(let j=0;j<3;j++){P[v*3+j]=p[e+j]+W[j]*hf*u;N[v*3+j]=G[j];T[v*4+j]=X[j]/lx;C[v*4+j]=cr[e+j]}T[v*4+3]=1;C[v*4+3]=al;U[v*2]=(B[s+18]+.5+.49*u)/8;U[v*2+1]=t}}
    for(let i=0;i<c-1;i++)for(let u=0;u<2;u++){const f=v0+i*3+u;I[i0++]=f;I[i0++]=f+1;I[i0++]=f+3;I[i0++]=f+1;I[i0++]=f+4;I[i0++]=f+3}
    v0+=c*3}
  return {P,N,T,U,C,I,strands:use.length}}
