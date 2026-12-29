// 有効OPの下書き（src/eff_draft.csv）で、希少ランクがどう動くかを見積もる。使い方：python3 tools/build_pages.py のあとに node tools/make_eff_days.mjs [人数] → src/eff_days.json
//   秘境90日ぶんの聖遺物から、その型の有効OPの伸びがいちばん多い5個を選んだ人を乱数で作り、「いまの表」と「下書き（組が複数なら珍しいほう）」で日数を出す（真ん中の値）。
//   メインOPは型に合うもの、セットは4セットを決め打ち。実在の誰かの手持ちではない
import { createRequire } from 'node:module'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const {chromium}=createRequire(import.meta.url)('playwright'), ROOT=path.dirname(path.dirname(fileURLToPath(import.meta.url))), N=+process.argv[2]||800, K=4;
const J={'会心率':'CR','会心ダメージ':'CD','攻撃力%':'ATK%','HP%':'HP%','防御力%':'DEF%','元素熟知':'EM','元素チャージ効率':'ER','攻撃力':'ATK'}, key=L=>[...L].sort().join('+');
const [H,...R]=fs.readFileSync(path.join(ROOT,'src/eff_draft.csv'),'utf8').trim().split('\n').map(l=>l.split(',')), c=n=>H.indexOf(n), by={};
for(const r of R){ const e=r[c('有効OPの案')].split('・').map(x=>J[x]); const o=by[r[0]]??={now:r[c('いまの有効OP')].split('・').map(x=>J[x]),T:[],use:[]}; o.T.push(e); if(!r[c('扱い')]) o.use.push(key(e)); } // 扱い＝「外す案」の組は、珍しいほうを選ぶときに数えない
// 同じ有効OPで選ぶ人は、全キャラで同じ人たちを使う（キャラどうしの差が、乱数のぶれにならないように）
const E={}; for(const x of Object.values(by)){ const S=[...new Map([x.now,...x.T].map(e=>[key(e),e])).values()]; for(const t of x.T){ const g=E[key(t)]??={E:t,A:{}}; for(const e of S) g.A[key(e)]=e; } }
const L=Object.values(E), b=await chromium.launch(), out=await Promise.all([...Array(K)].map(async(_,part)=>{ const p=await b.newPage(); await p.goto(pathToFileURL(path.join(ROOT,'_site/theater/index.html')).href+'#demo'); await p.waitForSelector('.st');
  return p.evaluate(({L,part,K,N})=>{ const W={HP:6,ATK:6,DEF:6,'HP%':4,'ATK%':4,'DEF%':4,ER:4,EM:4,CR:3,CD:3}, SK=Object.keys(W), r4=()=>Math.floor(Math.random()*4), pick=L=>{ let s=L.reduce((a,x)=>a+W[x],0)*Math.random(); for(const x of L){ s-=W[x]; if(s<=0) return x; } return L.at(-1); }, res=[];
    const one=(main,E)=>{ const u=[]; while(u.length<4) u.push({s:pick(SK.filter(k=>k!==main&&!u.some(x=>x.s===k))),v:0}); u.forEach(x=>x.v+=RANK.ROLL[x.s][r4()]); for(let i=Math.random()<.2?5:4;i--;){ const x=u[r4()]; x.v+=RANK.ROLL[x.s][r4()]; } return {u,q:u.reduce((a,x)=>a+(E.includes(x.s)?x.v/RANK.ROLL[x.s][3]:0),0)}; };
    const best=(slot,main,E)=>{ const M=RANK.MAINS[slot], m=M.find(x=>x[0]===main)||M.find(x=>/^DMG/.test(x[0])), lam=90*9*1.065*.5*.2*m[1]/M.reduce((a,x)=>a+x[1],0); let n=0, q=Math.random(), z=Math.exp(-lam); while(q>z){ n++; q*=Math.random(); } let B=null; for(let i=Math.max(1,n);i--;){ const x=one(m[0],E); if(!B||x.q>B.q) B=x; } return {main:m[0],subs:B.u.map(x=>({s:x.s,v:['HP','ATK','DEF','EM'].includes(x.s)?String(Math.round(x.v)):(Math.round(x.v*10+1e-6)/10).toFixed(1)}))}; };
    L.forEach((g,i)=>{ if(i%K!==part) return; const E=g.E, st=['HP%','DEF%','ATK%','EM'].find(x=>E.includes(x)), cr=E.includes('CD') /* 会心率だけの組は、西風武器を持つ支える子 */, M={flower:'HP',plume:'ATK',sands:st,goblet:cr?'DMG':st,circlet:cr?'CR':st}, o=Object.fromEntries(Object.keys(g.A).map(k=>[k,[]]));
      for(let k=0;k<N;k++){ const pieces=Object.fromEntries(SLOTS.map(s=>[s,best(s,M[s],E)])); for(const [q,eff] of Object.entries(g.A)) o[q].push(RANK.stats({name:'x',set:'剣闘士のフィナーレ4',pieces,eff}).age); } res.push([i,o]); }); return res; },{L,part,K,N}); })); await b.close();
const O={}; for(const [i,o] of out.flat()) O[key(L[i].E)]=o; const med=a=>Math.round([...a].sort((x,y)=>x-y)[a.length>>1]);
const D=Object.fromEntries(Object.entries(by).map(([n,x])=>[n,x.T.map(t=>{ const o=O[key(t)], S=x.use; return [med(o[key(x.now)]),med(o[key(t)].map((_,k)=>Math.max(...S.map(q=>o[q][k]))))]; })]));
fs.writeFileSync(path.join(ROOT,'src/eff_days.json'),'{\n'+Object.keys(by).map(n=>JSON.stringify(n)+':'+JSON.stringify(D[n])).join(',\n')+'\n}\n');
const F=Object.values(D).map(x=>x[0]), md=k=>F.map(x=>x[k]).sort((x,y)=>x-y)[F.length>>1]; console.log(`${Object.keys(D).length}人（有効OPの組${L.length}通り×${N}人）を書いた。先頭の型の真ん中：いま${md(0)}日 → 案${md(1)}日`);
