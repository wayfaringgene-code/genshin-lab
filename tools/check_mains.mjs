// 合うメインOPの本命（tools/build_mains.py）と、画面の計算（src/calc.js の baseW・score）が同じ答えかを試す。使い方：python3 tools/build_pages.py のあとに node tools/check_mains.mjs（3秒ほど）
//   画面の計算は、どの武器でも当てられる。ここが一致していれば、武器を読み込めるようになったとき、画面の中だけで「この武器なら」を出せる（docs/WEAPON_READY.md）
import { execFileSync } from 'node:child_process'; import { createRequire } from 'node:module'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const {chromium}=createRequire(import.meta.url)('playwright'), b=await chromium.launch(), p=await b.newPage(); await p.goto(pathToFileURL(path.join(path.dirname(path.dirname(fileURLToPath(import.meta.url))),'_site/theater/index.html')).href+'#demo');
const root=path.dirname(path.dirname(fileURLToPath(import.meta.url))); await p.addScriptTag({content:execFileSync('python3',['-B',path.join(root,'tools/calc_js.py'),'--up'],{encoding:'utf8',maxBuffer:1e8})});
const r=await p.evaluate(()=>{ let n=0; const bad=[]; for(const c in TYPES) for(const t of TYPES[c]){ if(!t.mn) continue; const el=ELEMENTS[c]; prep(t,el);
    /* 基準の武器は、型の式のまま（ダメージアップの量は式の中）。ほかの武器は、量を入れて当てる */
    const pct=(w,i,Q,full)=>{ const at=w===t.mn.at, b=at?baseW(c,t,w,full):baseW(c,t,w,full,{r:1}), u=at?t:{f:UPF[c][t.name]}, v=Q.map(k=>{ const x=new S({...b}); x.fhp+=4780; x.fatk+=311; t.main.forEach((m,j)=>{ const y=keyOf(j===i?k:m,el); x[y]+=MAINV[y]; }); for(const z in t.roll) x[z]+=t.roll[z]; return score(u,x); }), m=Math.max(...v); return v.map(y=>Math.round(100*y/m)); };
    /* 基準の武器の条件つきの効果は、型の前提で入れていないものがある（星鷲の紅き羽の拡散など）。あり・なしのどちらかと合えばよい */
    const see=(w,i,Q,V)=>{ const off=E=>E.map((e,z)=>Math.abs(e-V[z])), E=(w===t.mn.at?[1,0]:[1]).map(f=>pct(w,i,Q,f)).sort((a,b)=>Math.max(...off(a))-Math.max(...off(b)))[0]; E.forEach((e,z)=>{ n++; if(Math.abs(e-V[z])>1) bad.push([c,t.name,w,SLOTS[i+2],Q[z],e+'≠'+V[z]].join(' ')); }); };
    t.mn.s.forEach((L,i)=>{ const q=L.filter(x=>x[1]!=null); if(q.length>1&&q.some(x=>x[1]===100)&&!L.some(x=>x[0]==='CR'||x[0]==='CD')) see(t.mn.at,i,q.map(x=>x[0]),q.map(x=>x[1])); });
    /* 条件しだいには、条件がちょうど1つ。境目は、手前では本命が上、超えたら入れ替わること */
    t.mn.s.forEach((L,i)=>L.forEach(x=>{ const q=t.mn.c.filter(y=>y[0]===i&&y[1]===x[0]); if(q.length!==(x[2]===2?1:0)) bad.push([c,t.name,SLOTS[i+2],x[0],'条件の数',q.length].join(' ')); }));
    for(const [i,k,z,v] of t.mn.c) if(z==='d'||z==='a'){ const at=(m0,a)=>{ const x=new S({...t.b}); x.fhp+=4780; x.fatk+=311; t.main.forEach((m,j)=>{ const y=keyOf(j===i?m0:m,el); x[y]+=MAINV[y]; }); for(const r in t.roll) x[r]+=t.roll[r]; if(z==='a') x.fatk+=a; else { x.ele+=a; x.phys+=a; } return score(t,x); }, over=a=>at(k,a)>Math.max(...t.mn.s[i].filter(x=>x[2]===1).map(x=>at(x[0],a))), g=z==='a'?50:.02; n++; if(!over(v+g/2)||over(v-g*1.5)) bad.push([c,t.name,SLOTS[i+2],k,'境目',v].join(' ')); }
    if(t.mn.w){ const [W,X]=t.mn.w; for(const i in X) W.forEach((w,q)=>see(w,+i,X[i][0],X[i][1][q])); } } return {n,bad}; });
console.log('比べた数字',r.n,r.bad.length?'問題 '+r.bad.length+'件\n'+r.bad.slice(0,20).join('\n'):'問題なし'); if(r.bad.length||r.n<300) process.exitCode=1; await b.close();
