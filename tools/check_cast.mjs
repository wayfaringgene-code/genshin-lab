// シアターの人数の数え方とベンチを試す（docs/THEATER_CAST.md）。使い方：python3 tools/build_pages.py のあとに node tools/check_cast.mjs（5秒ほど）
//   1人を2回数えない・開幕はいつも6人ぶん・フレンドは1人・装備のない子とベンチの子は数えない・難易度の文が人数と合う・ベンチへ下げて戻せる
import { createRequire } from 'node:module'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const {chromium}=createRequire(import.meta.url)('playwright'), page=pathToFileURL(path.join(path.dirname(path.dirname(fileURLToPath(import.meta.url))),'_site/theater/index.html')).href, bad=[];
const b=await chromium.launch(), p=await (await b.newContext({viewport:{width:390,height:844}})).newPage(); p.on('pageerror',e=>bad.push('JSエラー '+e.message)); await p.goto(page+'#demo'); await p.waitForSelector('.st');
const r=await p.evaluate(()=>{ const bad=[], ok=(x,m)=>{ if(!x) bad.push(m); }, I=demoInv(), only=f=>({arts:I.arts.filter(a=>!a.loc||f(a.loc))}); let n=0;
  const see=(k,inv)=>{ n++; const R=look(inv), m=members(R), O=SEASON.opening, on=R.filter(r=>r.k).map(r=>r.n), L=[...m.stay,...m.open,...m.rest]; ok(new Set(L).size===L.length,k+'：同じ子を2回数えている'); ok(O.every(x=>L.includes(x)),k+'：開幕が6人ぶん入っていない');
    ok(m.all===L.length+1&&m.base===m.stay.length+m.open.length+1,k+'：フレンドの1人の数え方'); ok(m.all===7+on.filter(x=>!O.includes(x)).length,k+'：開幕6＋フレンド1＋装備のある子 と合わない'); ok(L.every(x=>O.includes(x)||on.includes(x)),k+'：装備のない子を数えている'); return m; };
  for(const s of SEASONS){ SEASON=s; ST.el=s.elements.slice(); ST.sp=s.special.slice(); ST.skip=[]; ST.off=[]; const O=s.opening, k=s.id;
    const a=see(k+' 見本',I); see(k+' 開幕の装備なし',only(x=>!O.includes(x))); see(k+' 開幕だけ',only(x=>O.includes(x))); ok(see(k+' 装備なし',only(()=>false)).all===7,k+'：装備が1つもないときは7人');
    ST.sp=[...s.special,...Object.keys(BUILDS).filter(x=>s.elements.includes(ELEMENTS[x])).slice(0,2)]; ok(see(k+' 指定元素の特別招待',I).all===a.all,k+'：指定元素の特別招待を2回数えている'); ST.sp=s.special.slice();
    ST.el=['草']; see(k+' 元素を変えた',I); ST.el=s.elements.slice(); ST.skip=[a.stay.find(x=>!O.includes(x))||a.rest[0]]; ok(see(k+' ベンチ',I).all===a.all-1,k+'：ベンチの子を数えている'); ST.skip=[O.find(x=>I.arts.some(q=>q.loc===x))].filter(Boolean); ok(see(k+' 開幕をベンチ',I).all===a.all,k+'：開幕をベンチに下げると人数が減る'); ST.skip=[]; }
  const M=SEASON.modes, say=(base,all)=>sayTxt({base,all}).replace(/<[^>]+>/g,''); ok(/^イージーまで、あと1人。$/.test(say(7,7)),'7人：'+say(7,7)); ok(/ハードの人数.*ちょうど.*マスターまで、あと6人/.test(say(16,16)),'16人：'+say(16,16)); ok(/マスターの人数.*月諭まで足ります（フレンド/.test(say(23,28)),'23/28人：'+say(23,28)); ok(!/あと|ちょうど/.test(say(30,34)),'30/34人：'+say(30,34)); for(let i=1;i<40;i++) ok(!/undefined|NaN/.test(gauge({stay:Array(i),open:[],rest:[],base:i+1,all:i+1})+say(i,i+3)),i+'人の表示'); return {n,bad}; }); bad.push(...r.bad);
// ベンチへ下げて、戻す（端末に残るかも）
await p.evaluate(()=>{ localStorage.setItem('lab:inv',JSON.stringify(demoInv())); }); await p.goto(page); await p.reload(); await p.waitForSelector('.po'); const all=()=>p.evaluate(()=>CNT.all), a0=await all(), who=await p.evaluate(()=>RES.find(r=>r.k&&!isOpen(r.n)).n);
{ const h=await p.evaluate(()=>[...document.querySelectorAll('.mem li')].map(x=>x.offsetHeight)); if(h.length<3||h.some(x=>x>90)) bad.push('人数の内訳が崩れている（1行の高さ '+h.join('・')+'px）'); }
await p.evaluate(n=>detail(n),who); await p.click('#dlg [data-off="1"]'); await p.reload(); await p.waitForSelector('.bench'); if(await all()!==a0-1) bad.push('ベンチへ下げても人数が減らない'); await p.click(`.bench [data-on="${who}"]`); if(await all()!==a0||await p.$('.bench')) bad.push('ベンチから戻らない');
console.log(`${r.n}通り`,bad.length?'問題 '+bad.length+'件\n'+bad.join('\n'):'問題なし'); if(bad.length) process.exitCode=1; await b.close();
