// 幻想シアターの「合う武器」で外した武器が、本当に弱いほうかを試す（docs/THEATER_LOOK.md）。使い方：python3 tools/build_pages.py のあとに node tools/check_wpn.mjs（25秒まで）
//   見本の聖遺物を部位ごとに混ぜた装備で、残した武器と外した武器（同じ★）の火力の平均を比べる。武器の固有効果は精錬1で、条件つきも発動した前提（ダメージアップは入っていない）
import { createRequire } from 'node:module'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const {chromium}=createRequire(import.meta.url)('playwright'), page=pathToFileURL(path.join(path.dirname(path.dirname(fileURLToPath(import.meta.url))),'_site/theater/index.html')).href+'#demo';
const b=await chromium.launch(),p=await b.newPage();await p.goto(page);await p.waitForSelector('.mx');
console.log(await p.evaluate(()=>{/* 式のある使い方（いちばん前の型）を選んでおく */ for(const [n,L] of Object.entries(TYPES)){ const u=(RANK.useList(n)||[]).find(u=>u.ty.includes(L[0].name)); if(u) RANK.usePut(n,u.t,DEMO_USE); } USE={}; let R=[],nn=0,near=0,drop=0,tot=0,t0=performance.now();const by={};
 for(let k=0;k<400&&performance.now()-t0<25000;k++){ /* 本物らしい装備：見本の聖遺物を部位ごとに混ぜる */
  for(const [n,L] of Object.entries(TYPES)){const t=L[0];if(t.sup||!LOOK.wpn.by[n])continue;const eq={};SLOTS.forEach((s,i)=>{const P=INV.arts.filter(a=>a.slot===s&&lvOf(a)>=16&&(i<2||t.ok[i-2].includes(a.p.main)));eq[s]=P[Math.floor(Math.random()*P.length)]});if(SLOTS.some(s=>!eq[s]))continue;
   prep(t,ELEMENTS[n]);const sum=SLOTS.reduce((o,s)=>addV(o,put({...K0},eq[s],ELEMENTS[n])),{...K0}),f=spreadOf(t,eq,sum);if(!f)continue;const bo={four:t.set.length===1?t.set[0]:'',two:t.set,on:true},W=wpnOf(n,eq,sum,bo,null);if(!W.fit)continue;nn++;near+=W.near;tot+=W.L.length;drop+=W.L.filter(x=>!x.ok).length;
   const v=W.L.map(x=>[x.st,x.ok,valOf(t,baseW(n,t,x.w,1),sum)]);for(const st of [4,5]){const o=v.filter(x=>x[0]===st&&x[1]),q=v.filter(x=>x[0]===st&&!x[1]);const m=a=>a.reduce((p,x)=>p+x[2],0)/a.length;if(o.length&&q.length)R.push(m(q)/m(o)-1)}}}
 R.sort((a,b)=>a-b);return `組${nn} 外れた割合${(100*drop/tot).toFixed(0)}% ぴったりなし${(100*near/nn).toFixed(0)}% 外した武器の火力（残した武器の平均比。同じ★）中央${(100*R[R.length>>1]).toFixed(1)}% 外したほうが弱い割合${(100*R.filter(x=>x<0).length/R.length).toFixed(0)}% ${R.length}件`}));await b.close()
