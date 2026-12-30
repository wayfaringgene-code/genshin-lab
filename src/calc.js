/* 火力の計算の部品。シアター（tools/build_theater.py）とカード（tools/build_card.py）が、組み立てのときにこのまま取り込む。写しを作らない（docs/ASSETS.md）。
   先に要るもの：TYPES（型の式と土台。tools/calc_js.py が tools/types_def.py から訳す）・ELEMENTS（キャラの元素）・LOOK（武器の数値と固有効果）・S4main（★4のメインOPの値）。どれも関数の中で読むので、宣言はあとでもよい */
/* 型の式で使う関数（tools/types_def.py と同じもの。式そのものは組み立てのときに埋め込む） */
class S{ constructor(o){ Object.assign(this,o); } atk(){ return this.ba*(1+this.atkp)+311+this.fatk; } defe(){ return this.bd*(1+this.defp)+this.fdef; } hp(){ return this.bh*(1+this.hpp)+4780+this.fhp; } crit(x=0){ return 1+Math.min(1,Math.max(0,this.cr+x))*this.cd; } dmg(x=0){ return 1+this.ele+this.up+this.upe+x; } }
const AGG=1.15*1446.85, LV=1446.85, amp=(em,r=0)=>1+2.78*em/(1400+em)+r, agg=(em,r=0)=>AGG*(1+5*em/(1200+em)+r), star=(em,r=0)=>1+6*em/(2000+em)+r, base7=a=>1+Math.min(a/100*.007,.14);
/* ステータスの名前と、メインOPの値（+20） */
const KEYS=['cr','cd','atkp','hpp','defp','em','er','ele','ele2','phys','heal','fatk','fhp','fdef'], K0=Object.fromEntries([...KEYS,'up','upe','rx'].map(k=>[k,0])); // up・upe・rx＝武器のダメージアップ（どのダメージにも・元素だけ・反応だけ）。聖遺物には付かないので KEYS に入れない。入るのは baseW に q を渡したときだけ
const S2K={CR:'cr',CD:'cd','ATK%':'atkp','HP%':'hpp','DEF%':'defp',EM:'em',ER:'er',HEAL:'heal',PHYS:'phys',ATK:'fatk',HP:'fhp',DEF:'fdef'};
const MAINV={cr:.311,cd:.622,atkp:.466,hpp:.466,defp:.583,em:186.5,er:.518,ele:.466,ele2:.466,phys:.583,heal:.359};
const keyOf=(m,el)=>m==='DMG_'+el?'ele':/^DMG_([炎水雷氷]|味方の)$/.test(m)?'ele2':S2K[m]; // ele2＝本人と違う元素の杯。効くのは、味方の元素でも攻撃する子（ファルカ）だけ
/* 聖遺物1個 a＝{slot, p:{main, lv, subs:[{s,v,off}]}, r:★4なら4} をステータス o に足す。レベルを省くと+20 */
const lvOf=a=>a.p.lv==null?20:a.p.lv;
const mainV=(a,k)=>a.r?S4main[k][Math.min(16,lvOf(a))]:({fhp:4780,fatk:311}[k]||MAINV[k])*(.15+.85*lvOf(a)/20);
function put(o,a,el){ const k=keyOf(a.p.main,el); if(a.slot==='flower') o.fhp+=mainV(a,'fhp'); else if(a.slot==='plume') o.fatk+=mainV(a,'fatk'); else if(k) o[k]+=mainV(a,k);
  for(const s of a.p.subs||[]){ const q=S2K[s.s]; if(q&&!s.off) o[q]+=(parseFloat(s.v)||0)*(q==='em'||q[0]==='f'?1:.01); } return o; }
/* 変換（熟知の52%ぶん攻撃力、など）は、足し終わった値から計算する */
const conv=s=>{ const y=new S(s); for(const [k,v,cap] of s.cv){ const [a,b]=k.split('>'), x=a==='hp'?s.hp():a==='def'?s.defe():a==='er'?Math.max(0,s.er-1):s[a], m=k==='er>atkp'?cap||.8:cap; y[b]+=m?Math.sign(v)*Math.min(m,Math.abs(v)*x):v*x; } return y; };
const score=(t,s)=>t.f(s.cv?conv(s):s); // アタッカーの火力、またはサポートの見る項目（t.eff）の値。チャージは掛けない
const addV=(o,v,g=1)=>{ for(const k of KEYS) o[k]+=g*v[k]; return o; }, valOf=(t,b,v)=>score(t,addV(new S(b),v));
/* 型の土台 t.b：基準の武器を持ち、羽と花が付いていない状態（311 と 4780 を先に引いておく） */
function baseOf(t){ if(t.b) return t; t.b={...K0,ba:0,bd:0,bh:0,...t.base}; t.b.cr+=.05; t.b.cd+=.5; t.b.er+=1; for(const o of [t.show,t.buff]) for(const k in o) t.b[k]+=o[k]; t.b.fatk-=311; t.b.fhp-=4780; return t; }
const wepsOf=n=>LOOK.weapons[LOOK.weapon_of[n]]||{};
/* 武器を1本当てた土台：型の式に入っている基準の武器の固有効果（own）を引き、その武器の基礎攻撃力・伸びる項目・固有効果（精錬1）を足す。full＝条件つきの効果も発動している。
   q なし（シアター）：精錬1で、入れるのは会心・攻撃力%・熟知などの項目だけ。ダメージアップは、どのサブOPにもほぼ同じ倍率で掛かるので入れない（合う・合わないも、替えたときの伸びも、ほとんど変わらない）
   q＝{r:精錬}（カード）：その精錬の値で、ダメージアップの量も入れる（src/theater/wpn_up.json。元素の杯と同じ枠なので、杯を比べるには要る） */
const condOf=(t,p)=>t.sup&&p.s||p.c||[]; // 条件つきの分。サポーターは控えにいる前提の値があればそちら
/* 型ごとに違う子（own・job）は「キャラ｜型」で引く */
const wpnK=(k,n,t)=>t&&LOOK.wpn[k][n+'｜'+t.name]||LOOK.wpn[k][n];
const inScope=(n,z)=>!z||[...z].some(c=>(LOOK.wpn.main[n]||'').includes(c));
/* a・c・s の i 番目の項目の、精錬 r の値。表にないものは、1つごとに精錬1の25%ずつ */
function refV(w,z,i,v,r){ if(r===1) return v; const R=LOOK.wpn.up.r[w]; if(R===0) return v; const L=R&&R[z]&&R[z][i]; return L?L[r-1]:v*(.75+.25*r); }
/* 武器のダメージアップ：［枠, 値, 条件, 上限］。その子の攻撃・型の反応に効くものだけ。full でなければ、いつも効くものだけ */
function upsOf(n,t,w,r,full){ const U=LOOK.wpn.up, e=U.energy[n]||99, R=U.rx[n+'｜'+t.name]||{};
  return (U.up[w]||[]).flatMap(([k,V,z,c,C])=>{ if(c[0]==='@'){ if(c!==(e<=40?'@40':e<=60?'@60':'')) return []; c=''; } if(c&&!full) return []; const g=k==='rx'?Math.max(0,...z.split(' ').map(x=>R[x]||0)):inScope(n,z)?1:0; return g?[[k,g*V[r-1],c,C&&C[r-1]]]:[]; }); }
function baseW(n,t,w,full,q){ baseOf(t); const x=wepsOf(n)[w]||LOOK.wpn.star3[w], w0=wepsOf(n)[t.weapon], b={...t.b}, p=LOOK.wpn.psv[w]||{}, cv=[], r=q?Math.min(5,Math.max(1,q.r||1)):1, on=(k,v,c)=>{ if(k.includes('>')) cv.push([k,v,c]); else b[k]+=v; };
  b.ba+=x[0]-w0[0]; b[w0[1]]-=w0[2]; b[x[1]]+=x[2]; if(!b.bh) b.bh=LOOK.wpn.hp[n]||0; if(!b.bd) b.bd=LOOK.wpn.df[n]||0; for(const [k,v] of wpnK('own',n,t)||[]) on(k,-v);
  for(const [z,L] of [['a',p.a||[]],[t.sup&&p.s?'s':'c',(full?condOf(t,p):[]).flatMap(c=>c[1])]]) L.forEach((e,i)=>{ if(inScope(n,e[2])) on(e[0],refV(w,z,i,e[1],r),e[0]==='er>atkp'?.7+.1*r:undefined); });
  if(q){ const o=LOOK.wpn.up.own[n+'｜'+t.name]||{}; for(const k in o) b[k]-=o[k]; for(const [k,v,,C] of upsOf(n,t,w,r,full)) on(k,v,C); } if(cv.length) b.cv=cv; return b; }
