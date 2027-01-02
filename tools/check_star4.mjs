// ★4の教官（src/theater/star4.json）の扱いを試す（docs/THEATER_LOOK.md）。使い方：python3 tools/build_pages.py のあとに node tools/check_star4.mjs（10秒ほど）
//   見ること：4つ付けていれば揃っている（希少ランクは出さない）／ガイドに挙がらない子の3個以下は空きと同じ／2個以上付けている子には残りの教官を足す／何も付けていないところからは、★5で揃えられないときだけ／ほかの子に★4を混ぜない／メインOPの値が★4の表どおり／取り込みで★4の教官だけが残る
import { createRequire } from 'node:module'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const {chromium}=createRequire(import.meta.url)('playwright'), at=f=>pathToFileURL(path.join(path.dirname(path.dirname(fileURLToPath(import.meta.url))),'_site',f)).href, bad=[];
const b=await chromium.launch(), p=await b.newPage(); p.on('pageerror',e=>bad.push('JSエラー '+e.message)); await p.goto(at('theater/index.html')+'#demo'); await p.waitForSelector('.tabs');
const out=await p.evaluate(()=>{ const bad=[], o={試した子:0,教官を足した:0,最後の手段:0,見本で教官をすすめた:0}, X='教官', ok=(x,m)=>{ if(!x) bad.push(m); }; ST.el=['炎','水','風','雷','草','氷','岩']; ST.sp=['旅人']; ST.off=[]; ST.skip=[];
  const base=demoInv().arts.map(a=>({...a,p:{...a.p,lv:20}})) /* 見本には+12が混ざるので、育て終わった形にそろえる */, mk=(slot,main,loc,lv=16)=>({set:X,slot,lk:false,loc,r:4,p:{main,lv,subs:[{s:'ER',v:'5.2'},{s:main==='EM'?'HP':'EM',v:main==='EM'?'209':'19'},{s:'DEF',v:'19'},{s:'DEF%',v:'5.8'}]}}), five=n=>base.filter(a=>a.loc===n), names=Object.keys(BUILDS).filter(inCast), who=S4.sets[X];
  const run=(n,arts,arts4)=>{ const skip=ST.skip; ST.skip=names.filter(x=>x!==n); const r=look({arts,arts4}).find(r=>r.n===n); ST.skip=skip; return r; };
  for(const n of names){ if(five(n).length<5) continue; o.試した子++; USE={}; const mains=SLOTS.map((s,i)=>i===0?'HP':i===1?'ATK':(mainsOf(n,s)||['ATK%'])[0]), on=who.includes(n), full=five(n), four=SLOTS.slice(0,4).map((s,i)=>mk(s,mains[i],n)), rest=full.filter(a=>a.slot==='circlet');
    let r=run(n,rest,four); ok(r.k===5&&!r.need,n+' 教官4個なのに揃っていない'); ok(!r.rk&&!digCx(r),n+' ★4なのに希少ランクか見込みが出た'); ok(!r.lb.some(x=>/ふだんと違う/.test(x[0]))===on||!LOOK.sets[n],n+' ふだんと違うセットの注意');
    r=run(n,full.slice(2),four.slice(0,2)); ok(r.k===(on?5:3),n+' 教官2個の数え方');
    /* 倉庫：使い方の推定で合うメインOPが変わるので、その子が使いうるものを全部1個ずつ */ const st=SLOTS.flatMap((s,i)=>(i<2?[mains[i]]:[...new Set([mains[i],...mainsAll(RANK.useList(n)||[],i-2)])]).map(m=>mk(s,m,''))); r=run(n,rest,[...four.slice(0,2),...st]); if(on){ ok(r.plan&&r.plan.set===X+' 4セット'&&r.plan.mv.length===2,n+' 残りの教官を足さない'); if(r.plan) o.教官を足した++; }
    r=run(n,rest,st); const sup=useOf(n).u&&useOf(n).u.s; ok(!!(r.plan&&r.plan.mv.some(a=>a.r))===!!(on&&sup),n+' ★5が無いときの教官'); if(r.plan) o.最後の手段++;
    r=run(n,full,st); ok(!(r.sw&&r.sw.mv.some(a=>a.r))&&!(r.plan&&r.plan.mv.some(a=>a.r)),n+' ★5が揃っているのに★4をすすめた'); }
  for(const r of look({arts:base,arts4:SLOTS.flatMap((s,i)=>['HP','ATK','EM','EM','EM'].slice(i,i+1).flatMap(m=>[mk(s,m,''),mk(s,m,'',0)]))})) if(r.plan&&r.plan.mv.some(a=>a.r)){ o.見本で教官をすすめた++; ok(who.includes(r.n)&&r.plan.set===X+' 4セット',r.n+' に教官を混ぜた'); }
  for(const [s,m,v] of [['flower','HP','3,571'],['plume','ATK','232'],['sands','EM','139'],['goblet','DMG_炎','34.8%'],['circlet','CR','23.2%'],['circlet','CD','46.4%']]) ok(gMain(mk(s,m,''))===v,`${m} が ${gMain(mk(s,m,''))}（正しくは ${v}）`);
  const w1=who.find(n=>names.includes(n)&&five(n).length===5); ok(/取り込み直す/.test(run(w1,five(w1).slice(1)).fix.join(''))&&!/取り込み直す/.test(run(w1,five(w1).slice(1),[]).fix.join('')),'前の版の手持ちに、取り込み直しの案内がない'); return {bad,o}; });
console.log(JSON.stringify(out.o)); bad.push(...out.bad);
const q=await b.newPage(); q.on('pageerror',e=>bad.push('カード JSエラー '+e.message)); await q.goto(at('index.html')+'#add'); await q.waitForTimeout(800);
const a=(setKey,rarity,location)=>({setKey,rarity,location,slotKey:'flower',level:16,mainStatKey:'hp',lock:false,substats:[{key:'atk',value:18},{key:'def',value:19},{key:'eleMas',value:19},{key:'atk_',value:4.7}]});
await q.setInputFiles('#goodFile',{name:'t.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({format:'GOOD',version:3,source:'t',artifacts:[a('EmblemOfSeveredFate',5,''),a('Instructor',4,'Illuga'),a('Instructor',3,''),a('Berserker',4,'')]}))}); await q.waitForFunction(()=>localStorage.getItem('lab:inv'),null,{timeout:5000}).catch(()=>bad.push('取り込めない'));
const inv=await q.evaluate(()=>{ const v=JSON.parse(localStorage.getItem('lab:inv')||'{"arts":[],"arts4":[]}'); return {n:v.arts.length,f:v.arts4.map(x=>x.set+x.r+x.loc).join(),m:document.body.innerText.includes('★4の教官 1個')}; });
if(inv.n!==1||inv.f!=='教官4イルーガ'||!inv.m) bad.push('取り込み '+JSON.stringify(inv));
await b.close(); console.log(bad.length?`問題 ${bad.length}件\n${bad.slice(0,25).join('\n')}`:'問題なし'); if(bad.length) process.exitCode=1;
