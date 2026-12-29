#!/usr/bin/env python3
# 有効OPの下書き（src/eff_draft.csv。全キャラ×役割・型）を、似た変更ごとにまとめた見比べ表にする。まだどのアプリにもつないでいない（docs/EFF_ALL.md）
#   使い方：python3 tools/build_eff.py <出力先.html>。ランクの動きは src/eff_days.json（node tools/make_eff_days.mjs で作り直す）
import base64, csv, html, json, sys
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent / 'src'
R = list(csv.DictReader(open(SRC / 'eff_draft.csv', encoding='utf-8'))); e = html.escape; ER = '元素チャージ効率'
DAYS, ICON = json.loads((SRC / 'eff_days.json').read_text(encoding='utf-8')), json.loads((SRC / 'icons' / 'icons.json').read_text(encoding='utf-8'))
SH = {'会心率': '会心率', '会心ダメージ': '会心ダメ', '攻撃力%': '攻撃力', 'HP%': 'HP', '防御力%': '防御力', '元素熟知': '熟知', ER: 'チャージ', '攻撃力': '攻撃力（固定値）'}
OPS = ['会心率', '会心ダメージ', '攻撃力%', 'HP%', '防御力%', '元素熟知', ER]
# 影響度（src/impact_all.csv。python3 tools/build_impact_rough.py で作り直す）
IMP = {(r['キャラ'], r['役割'], r['型']): {k: int(r[k].split('/')[0]) for k in OPS} for r in csv.DictReader(open(SRC / 'impact_all.csv', encoding='utf-8'))}
g = lambda v: '大' if v >= 60 else '中' if v >= 30 else '小' if v >= 5 else 'なし'
def chip(x, r, c=''):
  if x not in OPS: return f'<i class="{c}">{SH[x]}</i>'
  if x == ER and r['役割'] != '本人の火力': return f'<i class="{c}">{SH[x]}<s>必要量まで</s></i>'
  v = IMP[r['キャラ'], r['役割'], r['型']][x]; return f'<i class="{c} {dict(大="v3", 中="v2", 小="v1", なし="v1")[g(v)]}">{SH[x]}<b>{v}</b><s>{g(v)}</s></i>'
def rest(r):
  """入れていないOPのうち、影響度が10以上のもの"""
  L = [x for x in OPS if x not in r['有効OPの案'].split('・') and IMP[r['キャラ'], r['役割'], r['型']][x] >= 10]
  return '<div class="r"><span>入れない</span>' + ''.join(chip(x, r) for x in L) + '</div>' if L else ''
def odd(L):
  """数字と案が食い違うところ"""
  up, low, no = [], [], []
  for r in L:
    v = IMP[r['キャラ'], r['役割'], r['型']]; q = r['有効OPの案'].split('・')
    for x in OPS:
      if x == ER and r['役割'] != '本人の火力': continue
      if x in q and v[x] < 30: (low if v[x] >= 5 else no).append(x)
      if x not in q and v[x] >= 30: up.append(x)
  f = lambda z, t: 'と'.join(dict.fromkeys(z)) + t if z else ''
  return '数字とのずれ：' + f(up, 'は「中」ですが、いまの案では外しています。') + f(low, 'は「小」ですが、KQMが上のほうに挙げているので入れています。') + f(no, 'は反応のダメージに効きませんが、KQMが挙げているので入れています。') if up or low or no else ''
by = {}
for r in R: by.setdefault(r['キャラ'], []).append(r)
# 1人ずつ見てほしい子：私の案と理由
NOTE = {
 'モナ': 'チャージを残します。天賦で、チャージの20%が水元素ダメージになるため。計算すると「中」でした。攻撃力%は抜けていたので足します。',
 'アリョーシャ': '本人の火力にはチャージを入れます。チャージ200%まではダメージが伸びるため（それまでは「中」、200%を超えると伸びません）。',
 '荒瀧一斗': '攻撃力%を足します。通常攻撃が攻撃力で伸びるため。計算で「中」、KQMの順番とも合います。',
 '神里綾人': 'HP%を足します。天賦でHPが通常攻撃に乗るため。計算で「中」、KQMの順番とも合います。',
 'ディシア': 'HP%は入れません。技にHPの分もありますが、計算すると「小」でした。烈開花の型だけはHP%を数えます。',
 'シュヴルーズ': '本人の火力の型では、HP%を外します。計算すると「小」でした。味方を強くする型ではHP%が主役です。',
 'ゴロー': '味方へのバフは聖遺物で変わらないので、本人の火力で数えます。攻撃力%は「小」なので入れません。',
 'カーヴェ': '攻撃力%を足します。開花が多いほど熟知が強くなり、会心と攻撃力%は小〜大で揺れます。KQMが3つとも挙げているので、全部入れます。',
 'ガイア': '溶解の型にだけ熟知を足します。ほかの溶解する子と同じ扱いです。',
 '早柚': 'KQMが熟知と攻撃力%を同じ重さにしているので、両方入れます。',
 '鹿野院平蔵': '拡散の型は、熟知だけにします。拡散のダメージは熟知だけで伸びるためで、放浪者・リネットと同じ扱いです。',
 '放浪者': '拡散で戦う人のために、熟知だけの組を足します。いまの組も残ります。',
 'リネット': '拡散で戦う人のために、熟知だけの組を足します。いまの組も残ります。',
 '久岐忍': '超激化の型に会心を足します。いまの熟知だけの組も残ります。',
 'ニィロウ': '会心と攻撃力%を外して、HP%と熟知にします。HPが高いほど、味方の開花が強くなるためです。',
 '藍硯': 'ガイドにシールド役の順番がないので、天賦で決めました。シールドの厚さは攻撃力で伸びます。',
 'エスコフィエ': 'ガイドに回復役の順番がないので、天賦で決めました。回復量は攻撃力で伸びます。',
 'リンネア': 'ガイドに回復役の順番がないので、天賦で決めました。回復量は防御力で伸びます。',
 '辛炎': 'KQMにガイドがないので、天賦で決めました。攻撃は攻撃力、シールドは防御力で伸びます。',
 '旅人': '元素で戦い方が変わるのに、表では1人にまとまっています。いまは、熟知ありとなしの2組にしておく案です。',
 'Somnia': '資料がないので、いまの表のままにします。資料が出たら決め直します。'}
G = [('note', '1人ずつ見てほしい子', '前に「要計算」としていた21人です。計算や天賦で決めました。名前の下が、その理由です。'),
     ('sup', '支える子：会心をやめて、仕事のOPにする', '回復・シールド・バフが仕事なのに、会心や攻撃力の仮置きが残っていた子です。仕事に効くOPだけの組と、それにチャージを足した組の両方で計算して、珍しいほうを使います。'),
     ('hp', 'HPで伸びる子：HP%を入れる', '技のダメージがHPで伸びるのに、HP%が入っていなかった子です。'),
     ('df', '防御力で伸びる子：防御力%を入れる', '技のダメージが防御力で伸びるのに、防御力%が入っていなかった子です。攻撃力%も伸びる子は、両方入れます。'),
     ('em', '反応で戦う子：熟知を入れる', '蒸発・溶解・開花などが主な戦い方で、KQMが熟知をすすめている子です。'),
     ('at', '攻撃力まわりの直し', '攻撃力%が抜けていた子と、伸びの小さい攻撃力の固定値を外す子です。'),
     ('er', 'チャージを外す子', '北斗・行秋・香菱は、絶縁の旗印を付けても、チャージの火力への影響が「小」でした。バーバラは、KQMが「元素爆発は基本使わない」としています。香菱とバーバラには、反応で戦う組も足します。'),
     ('add', '組が増える子（いまの組も残る）', 'いまの組はそのままで、別の戦い方の組を足します。珍しいほうを使うので、ランクが下がることはありません。'),
     ('same', '変わらない子', 'いまの表が、そのまま合っていた子です。')]
def group(n, L):
  now = set(L[0]['いまの有効OP'].split('・')); s = [set(r['有効OPの案'].split('・')) for r in L]; u = {frozenset(x) for x in s}; add = set().union(*s) - now
  if n in NOTE: return 'note'
  if u == {frozenset(now)}: return 'same'
  if ER in now and not any(ER in x for x in s) and now - {ER} in s: return 'er'
  if now in s and len(u) > 1: return 'add'
  if L[0]['役割'] != '本人の火力': return 'sup'
  return 'hp' if 'HP%' in add else 'df' if '防御力%' in add else 'em' if '元素熟知' in add else 'at'
TIER = [(365, 'S'), (90, 'A'), (30, 'B'), (7, 'C'), (0, 'D')]; tier = lambda d: next(t for m, t in TIER if d >= m)
face = lambda n: (lambda f: f'<img alt="" loading="lazy" src="data:image/webp;base64,{base64.b64encode((SRC / "icons" / f).read_bytes()).decode()}">' if f and (SRC / 'icons' / f).exists() else '<span class="nf"></span>')(next((f for f in (f'{ICON.get(n)}.webp', str(ICON.get(n))) if (SRC / 'icons' / f).exists()), ''))
rows, cnt = {k: [] for k, _, _ in G}, {}
for n, L in by.items():
  k = group(n, L); cnt[k] = cnt.get(k, 0) + 1; now = L[0]['いまの有効OP'].split('・'); new = {x for r in L for x in r['有効OPの案'].split('・')}; seen, t = {}, ''
  for r, d in zip(L, DAYS[n]):       # 中身が同じ組は、数字もほぼ同じ（差が5以内）なら1行にまとめる
    v = IMP[n, r['役割'], r['型']]; o = r['有効OPの案']
    k2 = next((x for x in seen if x[0] == o and all(abs(a - v[z]) <= 5 for z, a in zip(OPS, x[1]))), (o, tuple(v.values())))
    q = seen.setdefault(k2, [[], d, r]); q[0].append(r['型'] or {'本人の火力': '火力', '味方を強くする': 'バフ', '回復・シールド': '回復・盾'}[r['役割']])
  for (o, _), (names, d, r) in seen.items():
    t += (f'<div class="t"><span class="n">{e("／".join(dict.fromkeys(names)))}</span><span class="o">' + ''.join(chip(x, r, '' if x in now else 'p') for x in o.split('・')) +
          f'</span><span class="d">{"変わらず " + tier(d[1]) if abs(d[1] - d[0]) <= 5 or tier(d[0]) == tier(d[1]) and d[1] - d[0] < 15 else f"<b>{tier(d[0])}</b> {d[0]}日 → <b>{tier(d[1])}</b> {d[1]}日"}</span></div>' + rest(r))
  sl = L[0]['ガイド']; a = f'<a href="https://keqingmains.com/q/{sl}-quickguide/" target="_blank" rel="noopener">KQM</a>' if sl else '<span class="ng">ガイドなし</span>'
  q = '／'.join(dict.fromkeys(r['KQMの優先順'] for r in L if r['KQMの優先順'] and 'ガイド' not in r['KQMの優先順'] and '資料' not in r['KQMの優先順']))
  rows[k].append(f'<article data-n="{e(n)}">{face(n)}<div class="b"><h3>{e(n)}</h3>' + (f'<p class="w">{e(NOTE[n])}</p>' if n in NOTE else '') + (f'<p class="w">{e(odd(L))}</p>' if odd(L) else '') +
                 ('' if k == 'same' else f'<div class="t now"><span class="n">いま</span><span class="o">' + ''.join(f'<i class="{"" if x in new else "x"}">{SH[x]}</i>' for x in now) + '</span></div>') + t +
                 f'<p class="q">{a}{" の順番：" + e(q) if q else ""}</p></div><button aria-pressed="false">気になる</button></article>')
P = '''<!DOCTYPE html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>有効OPの見比べ表</title><style>
:root{color-scheme:dark;--g:#e9d39a;--l:#262b3d;--m:#a2a7ba}*{box-sizing:border-box}body{margin:0;background:#0b0d17;color:#ece7da;font:15px/1.65 "Hiragino Sans","Noto Sans JP",system-ui,sans-serif}main{max-width:820px;margin:auto;padding:20px 16px 110px}
h1{font-size:22px;margin:0 0 8px}p{margin:0 0 8px}.lead{color:var(--m);font-size:14px}ul{margin:0 0 14px;padding-left:1.2em;color:var(--m);font-size:14px}
details.g{border-top:1px solid var(--l)}summary{cursor:pointer;padding:14px 0;font-weight:700;font-size:16px}summary small{color:var(--g);font-size:14px;margin-left:8px;font-weight:400}summary em{font-style:normal;color:#ffb199;font-size:13px;margin-left:8px;font-weight:400}.g>p{color:var(--m);font-size:14px}
article{display:grid;grid-template-columns:44px 1fr auto;gap:0 12px;padding:14px 0;border-top:1px solid #191d2c}article>img,.nf{width:44px;height:44px;border-radius:50%;background:#1b2032}h3{font-size:16px;margin:0 0 2px}.b{min-width:0}.w{font-size:14px;line-height:1.6;color:#d8d4c8}
.t{display:grid;grid-template-columns:92px 1fr auto;gap:2px 10px;align-items:start;padding:3px 0}.n{font-size:12px;line-height:26px;color:var(--m)}.now .n{color:#7f859b}i{font-style:normal;display:inline-block;padding:1px 8px;margin:1px 4px 1px 0;border-radius:4px;background:#22273a;font-size:13px}i.p{background:#1f4d37;color:#c5f5d9}i.p:before{content:"＋"}i.x{background:none;color:#e59a8f;text-decoration:line-through;box-shadow:inset 0 0 0 1px #6b3a35}
.d{font-size:12px;line-height:26px;color:var(--m);white-space:nowrap}.d b{color:var(--g);font-size:14px}.q{font-size:12px;color:#8187a0;margin:4px 0 0}a{color:#9cc4ff}.ng{color:#8187a0}
button{font:inherit;font-size:13px;color:#d9d5c8;background:#151827;border:1px solid #333a55;border-radius:6px;padding:7px 11px;cursor:pointer;align-self:start;min-height:40px}button[aria-pressed=true]{background:#5a2f26;border-color:#c77b68;color:#ffd9cd}button:focus-visible,summary:focus-visible,a:focus-visible{outline:2px solid var(--g);outline-offset:2px}
footer{position:fixed;inset:auto 0 0;background:#10131f;border-top:1px solid #333a55;padding:10px 16px}footer>div{max-width:788px;margin:auto;display:flex;gap:12px;align-items:center;justify-content:space-between;font-size:14px}footer button{background:var(--g);color:#1b1608;border-color:var(--g);font-weight:700;white-space:nowrap}textarea{width:100%;height:90px;margin-top:8px;background:#0b0d17;color:inherit;border:1px solid #333a55;font:inherit;font-size:13px}
@media(max-width:560px){.t{grid-template-columns:1fr auto}.t .o{grid-column:1/-1;grid-row:2}.now{grid-template-columns:44px 1fr}.now .o{grid-column:2;grid-row:1}article{grid-template-columns:40px 1fr auto;gap:0 10px}article>img,.nf{width:40px;height:40px}.n{line-height:22px}.d{line-height:22px}}
i b{font-size:15px;margin-left:6px;font-weight:700}i s{font-size:11px;text-decoration:none;margin-left:3px;opacity:.75}.v3 b{color:#ffd873}.v2 b{color:#dfe3f2}.v1 b{color:#8f95ab}
.r{font-size:12px;color:#8187a0;margin:0 0 4px 102px}.r span{margin-right:8px}.r i{background:none;border:0;padding:0;margin:0 12px 0 0;color:#a2a7ba;font-size:12px}.r i b{font-size:13px;margin-left:4px}@media(max-width:560px){.r{margin-left:0}}
</style><main><h1>有効OPの見比べ表（__N__人）</h1><p class="lead">似た変更ごとにまとめました。まとまりごとに見て、引っかかる子だけ「気になる」を押してください。下のボタンで、返事の文をコピーできます。まだアプリにはつないでいません。</p>
<ul><li>OPの横の数字は、火力への影響度です。サブOPを同じ回数だけ足したときの伸びで、いちばん伸びるOPが100です。60以上が「大」、30以上が「中」、5以上が「小」です。</li><li>数字は、いろいろな武器と味方の組み合わせの真ん中です。武器と味方しだいで動きます（たとえば攻撃力の71は、57〜97の真ん中）。26人は1人ずつ組んだ式、ほかは天賦の倍率から組んだ概算です。</li><li>支える子の数字は、回復量・シールド・バフの伸びです。チャージは強さではなく「技を切らさないため」なので、数字を付けていません。</li><li><i class="p">足す</i><i class="x">外す</i>は、いまの表との違いです。組が2つ以上ある子は、全部で計算して、いちばん珍しいほうをランクに使います。</li><li>右の日数は、秘境90日ぶんから、その戦い方に合わせて選んだ人の見積もりです（乱数で作った見本の、真ん中の値）。90日ぶんなので、<b>90日前後に出るのが正しい姿</b>です（BとAの境目も90日なので、BかAかは気にしなくて大丈夫）。逆に、外すOPを積んでいた人のランクは下がります。</li><li>KQMの順番は KeqingMains のガイドから写した非公式の訳です。チャージの必要量・西風武器のための会心率・固定値は省いています。</li></ul>__ROWS__</main>
<footer><div><span id="c">気になる子：0人</span><button id="cp">返事をコピー</button></div></footer>
<script>const KEY='eff-look',sv=()=>{try{localStorage.setItem(KEY,on().join())}catch(e){}};const Q=s=>[...document.querySelectorAll(s)],on=()=>Q('article button[aria-pressed=true]').map(b=>b.closest('article').dataset.n);
Q('article button').forEach(b=>b.onclick=()=>{b.setAttribute('aria-pressed',b.getAttribute('aria-pressed')!=='true');sv();document.getElementById('c').textContent=`気になる子：${on().length}人`;Q('details.g').forEach(d=>{const k=d.querySelectorAll('button[aria-pressed=true]').length;d.querySelector('em').textContent=k?`気になる ${k}`:''})});
const cp=document.getElementById('cp');cp.onclick=async()=>{const L=on(),t=L.length?`見比べ表：気になる子は ${L.join('・')}。ほかはOK。\\n気になる理由：`:'見比べ表：全部OK。';try{await navigator.clipboard.writeText(t);cp.textContent='コピーしました';setTimeout(()=>cp.textContent='返事をコピー',1800)}catch(_){let a=document.querySelector('textarea');if(!a){a=document.createElement('textarea');a.setAttribute('aria-label','返事の文');document.querySelector('footer').append(a)}a.value=t;a.select()}};
try{(localStorage.getItem(KEY)||'').split(',').filter(Boolean).forEach(n=>{const x=Q('article').find(a=>a.dataset.n===n);if(x)x.querySelector('button').click()})}catch(e){}</script></html>'''
body = '\n'.join(f'<details class="g"{" open" if k == "note" else ""}><summary>{t}<small>{len(rows[k])}人</small><em></em></summary><p>{p}</p>{"".join(rows[k])}</details>' for k, t, p in G if rows[k])
assert set(NOTE) <= set(by); Path(sys.argv[1]).write_text(P.replace('__ROWS__', body).replace('__N__', str(len(by))), encoding='utf-8', newline='\n'); print(sys.argv[1], {t: len(rows[k]) for k, t, _ in G})
