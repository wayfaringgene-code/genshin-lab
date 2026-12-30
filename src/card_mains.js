/* カードを開いた先の「あなたの武器で、裏をとる」：いまの武器と聖遺物のまま、砂と杯のメインOPだけを替えて火力を比べる（docs/CARD_MAINS.md）
   tools/calc_js.py が、火力の型・武器の表・src/calc.js といっしょに1つの関数に包んで、カードに入れる。カードの側の usePick・rollAvg・USE_JP・SLOTS・esc を使う */
const NEAR=.02; // これより小さい差は「ほぼ同じ」。いちばん良いサブOP1回ぶん（まん中の値で約2.4%）より小さい
/* 逆転する境目を探す目盛り。tools/build_mains.py の UP と同じ（docs/THEATER_LOOK.md「合うメインOPの言葉」）。武器の「ダメージ+◯%」はもう計算に入っているので、ここで足すのは味方のバフなどの残り */
const UP=[[Array.from({length:50},(_,i)=>(i+1)/50),x=>({up:x}),x=>`ダメージアップがあと約${Math.max(1,Math.round(x*10))*10}%増えると`],[Array.from({length:20},(_,i)=>(i+1)*50),x=>({fatk:x}),x=>`攻撃力があと約${Math.max(1,Math.round(x/100))*100}増えると`]];
/* 武器の入口はここだけ（docs/WEAPON_READY.md）。分からなければ null。UIDのカードはUIDの武器、ほかは動画か手で入れた武器（lab:wpnCard） */
const weaponOf=c=>{ if(c&&!c.uidStat&&!isUid(c)) return wpnBook().by[String(c.name||'').trim()]||null; const w=c&&c.uidStat&&c.uidStat.w, n=w&&WID[w.id]; return n?{name:n,lv:+w.lv||0,r:Math.min(5,Math.max(1,+w.r||1)),src:'uid'}:null; };
/* 固有効果の表にある武器。ない武器（新しく出た武器など）は、固有効果が抜けた計算になるので比べない */
const KNOWN=new Set(Object.values(WID));
const isUid=c=>/^uid-/.test(c.id||'');
const nm=m=>USE_JP[m]||({PHYS:'物理ダメージ',HEAL:'治療効果'})[m]||String(m||'').replace(/^DMG_(.+)$/,'$1元素');
const uniq=L=>[...new Set(L)], pair=x=>`${nm(x[0])}×${nm(x[1])}`;
/* いまのセットの効果が、型の前提と同じか */
const setOk=(c,t)=>{ const P=String(c.set||'').split('＋'), four=P.filter(x=>/4$/.test(x)).map(x=>x.slice(0,-1)), two=P.filter(x=>/2$/.test(x)).map(x=>x.slice(0,-1)); return t.set.length===1?four[0]===t.set[0]:!four.length&&two.length>0&&t.set.every(x=>x==='どれでも'||two.includes(x)); };
/* 選んでいる使い方の、火力の型。いまのセットに合う型を先に。同じくらいなら types.csv の「使う」で選ぶ（シアターの typesOf と同じ） */
function typesFor(c){ const u=usePick(c); if(u&&u.u.s) return []; const L=(TYPES[String(c.name||'').trim()]||[]).filter(t=>!u||u.u.ty.includes(t.name)||u.u.t===t.name), fit=L.filter(t=>setOk(c,t)), T=fit.length?fit:L, on=T.filter(t=>t.use==='○'), ok=on.length?on:T.filter(t=>t.use!=='×'); return ok.length?ok:T; }
/* メインOPを m に替えた1個。サブOPはそのまま。ただし m と同じサブOPは付けられないので、同じ回数ぶんを、付いていないほかの効くOPに移す（元のメインOPが先。何通りもあれば、あとで低いほうを採る） */
const CODE=Object.fromEntries(Object.entries(S2K).map(([a,b])=>[b,a]));
function remain(p,m,t){ if(p.main===m) return [p]; const q={...p,main:m}, i=(p.subs||[]).findIndex(x=>x.s===m&&!x.off); if(i<0) return [q];
  const n=(parseFloat(p.subs[i].v)||0)/rollAvg(m), to=t.st.filter(k=>k!=='er').map(k=>CODE[k]).filter(k=>k!==m&&!p.subs.some(x=>x.s===k)), L=to.includes(p.main)?[p.main]:to;
  return (L.length?L:['']).map(k=>({...q,subs:p.subs.map((x,j)=>j!==i?x:{s:k,v:k?String(n*rollAvg(k)):'0'})})); }
/* 1つの型の答え */
function look(c,t){ const n=String(c.name).trim(), w=weaponOf(c), P=c.pieces, now=[P.sands.main,P.goblet.main];
  /* 旅人は元素を替えられる：いま付けている元素の杯を、自分の元素とみなす。元素の杯でなければ「自分の元素」と書く */
  const any=ELEMENTS[n]==='*', el=any?/^DMG_/.test(now[1])?now[1].slice(4):'自分の':ELEMENTS[n], fit=L=>(any?uniq(L.map(k=>/^DMG_/.test(k)?'DMG_'+el:k)):L).filter(k=>k!=='ER'&&keyOf(k,el));
  /* チャージの砂は、火力では良し悪しを測れない：付けている人は砂をそのままにして杯だけを、付けていない人には出さない */
  /* 味方の元素の杯（ファルカ）：炎・水・雷・氷はどれも同じ値なので、1つにまとめる。いま付けていれば、その元素のまま */
  const ally=k=>keyOf(k,el)==='ele2', sa=now[0]==='ER'?['ER']:uniq([...fit(t.ok[0]),now[0]]), go=uniq([...fit(t.ok[1]).map(k=>ally(k)?ally(now[1])?now[1]:'DMG_味方の':k),now[1]]);
  const sum=(a,b)=>remain(P.sands,a,t).flatMap(x=>remain(P.goblet,b,t).map(y=>SLOTS.reduce((o,s)=>put(o,{slot:s,p:s==='sands'?x:s==='goblet'?y:P[s]},el),{...K0})));
  const V=sa.flatMap(a=>go.map(b=>({k:[a,b],now:a===now[0]&&b===now[1],v:sum(a,b)}))), cur=V.findIndex(x=>x.now);
  const table=(full,more)=>{ const b=baseW(n,t,w.name,full,w); for(const k in more||{}) b[k]+=more[k]; const L=V.map(x=>Math.min(...x.v.map(v=>valOf(t,b,v)))), top=Math.max(...L); return {L:L.map(x=>x/top),top:L.indexOf(top),b}; };
  const psv=LOOK.wpn.psv[w.name]||{}, A=table(1), up=1/A.L[cur]-1, next=V.map((_,i)=>i).filter(i=>i!==A.top).sort((a,b)=>A.L[b]-A.L[a])[0];
  const v0=V[cur].v[0], a0=valOf(t,A.b,v0), one=Math.max(...t.st.filter(k=>k!=='er').map(k=>{ const v={...v0}, a=rollAvg(CODE[k]); v[k]+=k==='em'?a:a/100; return valOf(t,A.b,v)/a0-1; })); // いちばん良いサブOPが、もう1回伸びたときの伸び
  /* いまの砂・杯のメインOPが、この型の火力にまったく効かない＝型にない育て方（物理のアンバーなど）かもしれないので、本命を言い切らない。チャージの砂はもともと比べない。表（src/eff_draft.csv）にあるもの（回復のためのHP%など）も、別の育て方とは見なさない */
  const dead=['sands','goblet'].filter((q,i)=>now[i]!=='ER'&&!t.ok[i].includes(now[i])&&Math.abs(valOf(t,A.b,SLOTS.reduce((o,s)=>put(o,{slot:s,p:s===q?{...P[s],main:'なし'}:P[s]},el),{...K0}))/a0-1)<1e-9);
  /* 前提が変わると本命が替わるもの。固有効果は、はっきり差があるときだけ。境目は、上限（+100%・+1000）まで足してもはっきり離れないなら書かない */
  /* 文の型は「◯は、条件なら本命。」、条件は1つの組に1つだけ（固有効果 → ダメージアップ → 攻撃力の順で、先に当たったもの） */
  const ifs=[], ups=upsOf(n,t,w.name,w.r,1), B=psv.c||ups.some(x=>x[2])?table(0):A; if(B.top!==A.top&&B.L[A.top]<1-NEAR) ifs.push({why:'武器の固有効果が発動しないときに',i:B.top});
  UP.forEach(([G,add,f],q)=>{ if(table(1,add(G[G.length-1])).L[A.top]>1-NEAR) return; for(const x of G){ const Y=table(1,add(x)); if(Y.top!==A.top){ if(!ifs.some(y=>y.i===Y.top)) ifs.push({why:f(x),i:Y.top,at:x,d:!q}); break; } } });
  return {t,w,sa,go,V,cur,ups,pct:A.L,top:A.top,next,up,one,ifs,dead,set:setOk(c,t),kind:dead.length&&cur!==A.top?'off':up>=NEAR?'up':cur===A.top&&(next==null||A.L[next]<=1-NEAR)?'ok':'near'}; }
/* 出すもの：null＝出さない（支援・式がない・比べる相手がない）／{no:理由}／{L:[型ごとの答え]} */
function check(c){ if(!c||!c.pieces) return null; const T=typesFor(c); if(!T.length) return null; if(isUid(c)&&(!c.uidStat||!c.uidStat.w)) return {no:'取り込みが古いので、武器が分かりません。UIDで取り直すと、砂と杯のメインOPを、あなたの武器で比べられます。'};
  if(SLOTS.some(s=>!c.pieces[s]||!c.pieces[s].main)) return {no:'★5の聖遺物が5部位そろうと、砂と杯のメインOPを、あなたの武器で比べられます。'}; const w=weaponOf(c), n=String(c.name).trim();
  if(!w||!KNOWN.has(w.name)||!(wepsOf(n)[w.name]||LOOK.wpn.star3[w.name])) return {no:'この武器の固有効果を、まだ計算に入れていないので、比べられません。'};
  const L=T.map(t=>look(c,t)).filter(r=>r.V.length>1); return L.length?{w,L}:null; }
const upTxt=([k,v,c,C])=>{ const q=k.split('>').pop(), pc=x=>+(100*x).toFixed(1)+'%'; return `${{up:'ダメージ',upe:'元素ダメージ',ele:'自分の元素のダメージ',rx:'反応のダメージ'}[q]}+${C?`最大${pc(C)}（${k[0]==='h'?'HP':'防御力'}で決まる）`:pc(v)}${c?`（${c}）`:''}`; };
function say(r){ const k=r.V.map(x=>pair(x.k)), n=Math.max(1,Math.round(r.up/r.one)), pre=r.set?'':`${esc(r.t.set.join('＋'))}${r.t.set.length===1?'の4セット':''}で使うなら、`, pc=x=>(100*x).toFixed(1).replace(/\.0$/,'')+'%';
  if(r.kind==='off') return ['別の育て方のようです',`いまの${r.dead.map(q=>q==='sands'?`砂の${nm(r.V[r.cur].k[0])}`:`杯の${nm(r.V[r.cur].k[1])}`).join('と')}は、${esc(r.t.name)}の火力には効きません。別の使い方をしているなら、下の表は当てはまりません。${esc(r.t.name)}で使うなら、本命は${k[r.top]}です。`];
  if(r.kind==='ok') return ['裏がとれました',`${pre}いまの${k[r.cur]}が本命です。次の${k[r.next]}より、火力が${pc(1/r.pct[r.next]-1)}高くなります。`];
  if(r.kind==='near'){ const o=r.V.map((_,i)=>i).filter(i=>i!==r.cur&&r.pct[i]>=r.pct[r.cur]*(1-NEAR)).sort((a,b)=>r.pct[b]-r.pct[a])[0]; return ['ほぼ同じ',`${pre}いまの${k[r.cur]}と${k[o]}の差は、${pc(Math.abs(r.pct[o]/r.pct[r.cur]-1))}だけです。サブOPの良いほうを付ければ大丈夫です。`]; }
  return [`本命は${k[r.top]}`,`${pre}いまの${k[r.cur]}から替えると、火力が${pc(r.up)}上がります（サブOPは同じとして）。サブOPが${n}回多く伸びたのと同じくらいの差です。`]; }
function html(c,date){ const R=check(c); if(!R) return ''; const H='<div class="uv-sec vm"><h3>あなたの武器で、裏をとる</h3>'; if(R.no) return `${H}<p class="note">${R.no}</p></div>`;
  const w=R.w, st=c.uidStat||{}, er=LOOK.er_min[String(c.name).trim()], fp=st.fp&&st.fp.ER, N=[];
  if(er&&fp&&fp<er-.05) N.push(`<b>先にチャージを</b>：元素チャージ効率が${fp}%で、KQMの表のいちばん軽い条件（${er}%）に届いていません。`);
  if(c.pieces.sands.main==='ER') N.push('砂はチャージのまま、杯だけを比べています。');
  if(w.lv<90||st.lv&&st.lv<90) N.push('武器とキャラはLv90の値で計算しています。'); else if(!st.lv) N.push('キャラはLv90として計算しています。');
  if(ELEMENTS[String(c.name).trim()]==='*'&&/^DMG_/.test(c.pieces.goblet.main)) N.push('旅人の元素はカードでは分からないので、いま付けている元素の杯を、自分の元素とみなしています。');
  if(LOOK.wpn.up.skip[w.name]) N.push(`この武器の、${LOOK.wpn.up.skip[w.name]}分は、計算に入れていません。`); if(LOOK.wpn.up.memo[w.name]) N.push(LOOK.wpn.up.memo[w.name]+'。');
  const one=r=>{ const [a,b]=say(r); return `${R.L.length>1?`<h4>${esc(r.t.name)}</h4>`:''}<p class="vm-h ${r.kind}"><b>${a}</b><span>${b}</span></p>
    <div class="vm-t"><table><thead><tr><td></td>${r.go.map(x=>`<th scope="col"><small>杯</small>${nm(x)}</th>`).join('')}</tr></thead><tbody>${r.sa.map((x,i)=>`<tr><th scope="row"><small>砂</small>${nm(x)}</th>${r.go.map((_,j)=>{ const q=i*r.go.length+j; return `<td class="${q===r.top?'top':''}${q===r.cur?' now':''}">${Math.round(100*r.pct[q])}${q===r.cur?'<i>いま</i>':''}</td>`; }).join('')}</tr>`).join('')}</tbody></table></div>
    ${r.set?'':`<p class="note">いまのセットは${c.set?`「${esc(c.set)}」`:'そろっていません'}${c.set?'です':''}。計算は、${esc(r.t.set.join('＋'))}${r.t.set.length===1?'の4セット':''}の効果で行っています。</p>`}${r.ifs.map(x=>`<p class="note">${x.i===r.cur?'いまの':''}${pair(r.V[x.i].k)}は、${x.why}本命。</p>`).join('')}`; };
  return `${H}<p class="note">${esc(w.name)}（Lv${w.lv||'?'}・精錬${w.r}）${date?`・${esc(date)} ${{video:'に動画で読み取り',hand:'に手で入力'}[w.src]||'に取り込み'}`:''}</p>${R.L.map(one).join('')}${N.map(x=>`<p class="note">${x}</p>`).join('')}
    <details><summary>計算の決まり</summary><p class="note">火力がいちばん高い組を100としています。いまの武器と聖遺物のまま、砂と杯のメインOPだけを替えて比べます。新しいメインOPと同じサブOPは付けられないので、別の効くサブOPに同じ回数だけ移します。無凸・天賦Lv10・味方のバフなしで、武器の条件つきの効果は発動しているものとします。</p>${uniq(R.L.flatMap(r=>r.ups.map(upTxt))).map(x=>`<p class="note">武器のダメージアップ：${x}</p>`).join('')}</details></div>`; }
/* 手で選ぶときの武器の一覧。火力の型がない子（支援だけ・式がない）は null */
const options=c=>{ if(!c.pieces||!typesFor(c).length) return null; const L=Object.keys(wepsOf(String(c.name).trim())).filter(x=>KNOWN.has(x)); return L.length?L.sort((a,b)=>a.localeCompare(b,'ja')):null; };
return {html,check,weaponOf,options,uses:useList,types:TYPES}; // uses・types は確認用（tools/check_card_mains.mjs）
