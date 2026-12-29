#!/usr/bin/env python3
# 有効OPの確定版の表と、決まり方（5つ）・決まりから外れる型の一覧（docs/EFF_ALL.md の「決まり方は5つ」）
#   使い方：python3 tools/build_eff_rules.py <出力先.html>
import ast, base64, csv, html, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent / 'src'; e = html.escape
rd = lambda f: list(csv.DictReader((SRC / f).open(encoding='utf-8')))
OPS = ['会心率', '会心ダメージ', '攻撃力%', 'HP%', '防御力%', '元素熟知', '元素チャージ効率']; SH = ['会心率', '会心ダメ', '攻撃力%', 'HP%', '防御力%', '熟知', 'チャージ']
CR, CD, EM, ER = OPS[0], OPS[1], OPS[5], OPS[6]
IMP = {(r['キャラ'], r['仕事'], r['型']): r for r in rd('impact_all.csv')}; R = [r for r in rd('eff_draft.csv') if not r['扱い']]
FIRE = '本人の火力'; ops = lambda r: r['有効OPの案'].split('・'); mid = lambda r, o: int((IMP[r['キャラ'], r['仕事'], r['型']][o] or '0/').split('/')[0])
AUX = ('チャージ込み', '西風武器', '会心率だけ'); name = lambda r: r['ひとこと'] or (r['型'] if r['型'] not in AUX else '')
OPT = set(ast.literal_eval('{' + re.search(r'^SUPW = \{(.*?)\}', (SRC.parent / 'tools' / 'build_eff.py').read_text(encoding='utf-8'), re.S | re.M)[1] + '}')) - {'シトラリ', 'ジン', '楓原万葉'}      # チャージを積まない組み方をKQMが認めている子。引いた3人は「西風武器を持つなら」の条件つき
NOER = {'鍾離', 'ニィロウ', 'ディシア'}; NOFAV = {'バーバラ', '辛炎', 'ヴォジャニーツァ'}      # チャージがまったく要らない子／KQMのガイドに西風武器のすすめがない子

# ───── 決まりどおりか
def rule(r):
  o = ops(r)
  if r['仕事'] == FIRE: return 3 if CR not in o else 2 if EM in o else 1
  return 5 if r['仕事'] == '元素爆発を切らさない' else 4
def want(r):
  """決まりから出した有効OP"""
  k = rule(r)
  if k == 3 or r['仕事'] == FIRE and r['KQMの優先順'] == '熟知': return {EM}      # KQMの順番に熟知しか出てこない型は、反応だけの型
  if k < 3: return {CR, CD} | {o for o in OPS[2:] if mid(r, o) >= 30}
  return {o for o in OPS[1:6] if mid(r, o) >= 30} | ({EM} if r['兼ねる仕事'] else set()) | (set(ops(r)) & {CR, ER})
KNOWN = {('ウェンティ', '月感電')}      # 決まりとKQMが割れ、KQMに合わせた型（攻撃力%は概算37だが、KQMの順番にない）
bad = [(r, want(r)) for r in R if want(r) != set(ops(r)) and (r['キャラ'], r['型']) not in KNOWN]; form = defaultdict(set)
for r in R:
  if r['仕事'] != FIRE: form[r['キャラ'], r['仕事'], '付着' if r['兼ねる仕事'] else ''].add((ER in ops(r), CR in ops(r)))
def forms(n, job):
  w = {(0, 0), (0, 1)} if n in NOER else {(1, 0), (1, 1)} | ({(0, 0), (0, 1)} if n in OPT and job != '元素爆発を切らさない' else set())
  return {(bool(a), bool(b)) for a, b in w if not (b and n in NOFAV)}
odd = [(k, sorted(v - forms(*k[:2])), sorted(forms(*k[:2]) - v)) for k, v in form.items() if v != forms(*k[:2])]
print('型', len(R), '決まり方', dict(sorted(Counter(map(rule, R)).items())), '組み合わせ', len({r['有効OPの案'] for r in R}))
for r, w in bad: print('  中身が違う', r['キャラ'], name(r) or r['型'], '／'.join((r['有効OPの案'], '→ ' + '・'.join(o for o in OPS if o in w))))
for k, a, b in odd: print('  形が違う', k, '多い', a, '足りない', b)

# ───── 2026-12-29 に洗い出して直したところ（「いま」は直す前）
N = lambda *a: a      # 番号・キャラ・型・いま・案・理由
C2 = '会心率・会心ダメージ'
A = [N('珊瑚宮心海', '火力・開花', 'HP%・元素熟知', '元素熟知', '開花のダメージは熟知だけで伸びます。HP%は回復用ですが、同じ「反応で戦う回復・シールド役」の久岐忍・ドリー・トーマには入れていません。回復もしたい人には「支援」の型があります。'),
  N('ヨォーヨ', '火力・開花', 'HP%・元素熟知', '元素熟知', '心海と同じ理由です。ただし、KQMはHP%と熟知を同じ重さで並べているので、心海ほどはっきりした外れではありません。'),
  N('放浪者', '火力・拡散', C2 + '・攻撃力%・元素熟知', '元素熟知', 'KQMの組み方は、3部位とも熟知で、順番にも熟知しかありません。会心と攻撃力%が入ったのは、私の計算が本人の攻撃を多めに見積もったためです。KQMはこの使い方自体を「スクロースに見劣りする」としています。'),
  N('楓原万葉', '支援・バフ＋会心率', '会心率・元素熟知', '出さない', '「西風剣ならチャージ不要」という条件は、ジン・シトラリとまったく同じです。2人では出さないと決めたのに、万葉だけ残っていました。「＋チャージ」「＋チャージ＋会心率」は残ります。'),
  N('ニィロウ', '支援・開花バフ＋会心率', '出さない', '会心率・HP%・元素熟知', 'KQMは、味方のチャージが苦しいときの武器として西風剣をすすめています。同じく「チャージ不要」の鍾離には、会心率ありの型があります。')]
B = [N('ディシア', '支援・ダメージの肩代わり', 'なし', 'HP%／会心率・HP%', '火力の型しかありませんでした。KQMは、しっかり育てない限り火力役はすすめず、最初に挙げるのは支援です。肩代わりはHPで伸び、元素爆発を使わないのでチャージは要りません。'),
  N('旅人', '元素ごとの型', '反応なし／反応ありの2型', '元素を書いた7型', '7つの元素ぶんを見て、有効OPが同じ型は1行にまとめ、支援の型も足しました。KQMのガイドがあるのは草・水・炎だけです。風・岩・雷・氷は、天賦から私が決めました。'),
  N('マーヴィカ', '火力・反応なし', 'なし', C2 + '・攻撃力%', 'KQMは、熟知に「蒸発・溶解のとき」と条件を付けています。ディルックや宵宮には反応なしの型があります。'),
  N('重雲', '火力・元素爆発（溶解）', 'なし', C2 + '・攻撃力%・元素熟知', 'KQMは「元素爆発を溶解させられるなら熟知も」としています。ガイア・ロサリア・アーロイには溶解の型があります。'),
  N('ウェンティ', '火力・月感電', 'なし', C2 + '・元素熟知', 'KQMが、月感電の編成だけ別の順番（会心≧熟知）を載せています。'),
  N('リオセスリ', '火力・凍結・氷だけ', 'なし', C2 + '・攻撃力%', '前回ローエンに足した型と同じ立場です。KQMは、星電導が組めないときの編成として載せています。'),
  N('クロリンデ', '火力・激化', 'なし', C2 + '・攻撃力%・元素熟知', '計算では熟知が42〜52で「中」です。30以上は入れる、という決まりなら入ります。ただしKQMは攻撃力%よりずっと下に置いています。')]
Q = [('凸が前提の型', '辛炎「重撃（完凸）」と煙緋「シールド（4凸〜）」は残し、レイラとドリーの6凸の火力は出していません。', '「無凸が基本。凸の型は、名前に凸を書いて、使う人がいるものだけ」にそろえる。いまの4人はこのままでよい'),
  ('支える子の火力の型', 'KQMが同じように「自分でも火力を出す組み方」を載せているのに、シグウィンは残し、ベネットとシュヴルーズは出していません。', 'ベネットは戻す。KQMに会心型の順番がはっきりあり、4人の中でいちばん使われそうなため。シュヴルーズは出さないままでよい'),
  ('30のすぐそば', '神里綾人のHP%（33）と辛炎の防御力%（34）は入り、ナヒーダの攻撃力%（28）は入っていません。数字は概算なので、この差に大きな意味はありません。', 'いまのまま。KQMの順番にも合っている')]
got = {(r['キャラ']) for r, _ in bad} | {k[0] for k, _, _ in odd}; assert not got, got      # 決まりから外れた型が出たら止まる
WAIT = B[-1:]; B = B[:-1]      # 見送った型

# ───── ページ
ICON = json.loads((SRC / 'icons' / 'icons.json').read_text(encoding='utf-8'))
def face(n):
  f = next((SRC / 'icons' / x for x in (f'{ICON.get(n)}.webp', str(ICON.get(n))) if (SRC / 'icons' / x).is_file()), None)
  return f'<img alt="" src="data:image/webp;base64,{base64.b64encode(f.read_bytes()).decode()}">' if f else '<span class="nf"></span>'
used, css = {}, []
def ic(n):
  if n not in used: used[n] = face(n)
  return used[n]
chips = lambda t: ''.join(f'<span class="{"alt" if x == "／" else "op" if x in OPS else "tx"}">{e(SH[OPS.index(x)] if x in OPS else x)}</span>' for x in re.split('・(?=会心|攻|HP|防|元素[熟チ])|(／)', t) if x) if any(o in t for o in OPS) else f'<span class="tx">{e(t)}</span>'
GD = {r['キャラ']: r['ガイド'] for r in R}
def finds(L, i0): return ''.join(f'<li><div class="fh"><b class="no">{i}</b>{ic(n)}<strong>{e(n)}</strong><span>{e(t)}</span></div><div class="ch"><small>前</small>{chips(a)}<small class="ar">→ 後</small>{chips(b)}</div><p>{e(w)}{f""" <a href="https://keqingmains.com/q/{GD[n]}-quickguide/" target="_blank" rel="noopener">KQM</a>""" if re.fullmatch("[a-z-]+", GD[n]) else ""}</p></li>' for i, (n, t, a, b, w) in enumerate(L, i0))
RL = {1: ('自分で殴る', '会心率・会心ダメージ＋<b>伸びるステータス</b>', '魈・ナヴィア・夜蘭'), 2: ('殴って、熟知も効く', '①＋<b>元素熟知</b>', '胡桃・ティナリ・リオセスリ'), 3: ('反応だけで戦う', '<b>元素熟知</b>だけ', '久岐忍の超開花・トーマの烈開花'),
  4: ('効果が聖遺物で伸びる', '<b>伸びるステータス</b>（＋チャージ）（＋会心率）', '鍾離・ベネット・申鶴・万葉'), 5: ('効果が聖遺物で伸びない', '<b>チャージ</b>（＋会心率）', '九条裟羅・ファルザン・ゴロー')}
cnt = Counter(map(rule, R)); flag = {a[0]: i for i, a in enumerate(A + B, 1)}
cards = lambda ks: ''.join(f'<div class="rl"><div class="rt"><b class="k k{k}">{k}</b><strong>{RL[k][0]}</strong></div><p class="rq">{RL[k][1]}</p><small>{RL[k][2]}など、{cnt[k]}型</small></div>' for k in ks)
rows, order = [], list(dict.fromkeys(r['キャラ'] for r in R))
cell = lambda v, c='': f'<td class="o"><i class="{c}">{v}</i></td>' if v != '' else '<td class="o"></td>'
for n in order:
  L = [r for r in R if r['キャラ'] == n]; T = []
  for r in L:
    if r['仕事'] == FIRE: T.append((rule(r), '火力', name(r), ''.join(cell(mid(r, o) if rule(r) != 3 or o == EM else '●', 'a' if mid(r, o) >= 60 or rule(r) == 3 else 'b') if o in ops(r) else cell('') for o in OPS)))
  for k in dict.fromkeys((r['仕事'], '付着' if r['兼ねる仕事'] else '') for r in L if r['仕事'] != FIRE):
    G = [r for r in L if r['仕事'] == k[0] and bool(r['兼ねる仕事']) == bool(k[1])]; sets = [set(ops(r)) for r in G]; every, some = set.intersection(*sets), set.union(*sets)
    lab = next((name(r) for r in G if name(r)), '') or next((x['ひとこと'] for x in rd('eff_draft.csv') if x['キャラ'] == n and x['仕事'] == k[0] and x['ひとこと']), '')
    T.append((rule(G[0]), '支援', lab, ''.join(cell('●', 'a') if o in every else cell('○', 'c') if o in some else cell('') for o in OPS)))
  T.sort(key=lambda t: t[1] != '火力')
  for i, (k, side, lab, tds) in enumerate(T):
    nm = f'{ic(n)}<span>{e(n)}</span>' + (f'<a class="fl" href="#f{flag[n]}">{flag[n]}</a>' if n in flag else '') if i == 0 else ''
    rows.append(f'<tr class="{"h" if i == 0 else ""}" data-k="{k}" data-n="{e(n)}"{" data-f" if n in flag else ""}><th>{nm}</th><td class="s">{side}</td><td class="t">{e(lab)}</td>{tds}<td class="o"><b class="k k{k}">{k}</b></td></tr>')
ok = len(R) - len(bad) - sum(len(a) for _, a, _ in odd)
P = f'''<!DOCTYPE html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>有効OPの決まり方と確定版の表</title><style>
:root{{color-scheme:dark;--g:#e9d39a;--l:#262b3d;--m:#a2a7ba;--p:#12162a}}*{{box-sizing:border-box}}body{{margin:0;background:#0b0d17;color:#ece7da;font:15px/1.7 "Hiragino Sans","Noto Sans JP",system-ui,sans-serif}}main{{max-width:1080px;margin:auto;padding:28px 16px 80px}}
h1{{font-size:24px;line-height:1.4;margin:0 0 8px;text-wrap:balance}}h2{{font-size:19px;margin:44px 0 6px;line-height:1.45}}h3{{font-size:15px;margin:24px 0 8px;color:var(--g)}}p{{margin:0 0 10px;max-width:70ch}}small,.lead{{color:var(--m)}}a{{color:#9cc4ff}}
.g{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}.g.two{{grid-template-columns:repeat(2,1fr)}}.rl{{background:var(--p);border:1px solid var(--l);border-radius:8px;padding:12px 14px}}.rt{{display:flex;gap:8px;align-items:center}}.rq{{margin:6px 0 2px}}.rq b{{color:var(--g)}}.rl small{{font-size:12.5px}}
.k{{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:50%;font-size:12px;line-height:1;background:#2b3354;color:#fff}}.k4,.k5{{background:#1f4a40}}
ol.fd{{list-style:none;margin:0;padding:0}}ol.fd li{{border-top:1px solid var(--l);padding:14px 0;scroll-margin-top:12px}}.fh{{display:flex;gap:8px;align-items:center;flex-wrap:wrap}}.fh span{{color:var(--m)}}.no,.fl{{display:inline-grid;place-items:center;min-width:24px;height:24px;border-radius:5px;background:#5a2d20;color:#ffd9c9;font-size:13px;line-height:1}}.fd p{{margin:4px 0 0}}
img,.nf{{width:32px;height:32px;border-radius:50%;background:#1b2036;flex:none}}.ch{{display:flex;gap:5px;align-items:center;flex-wrap:wrap;margin:8px 0 4px}}.ch small{{margin-right:2px}}.ar{{margin-left:10px}}.op{{background:#23294a;border-radius:4px;padding:1px 7px;font-size:13px}}.tx{{font-size:13.5px}}.alt{{color:var(--m)}}
dl{{margin:0}}dt{{font-weight:700;margin-top:14px}}dd{{margin:2px 0 0;max-width:70ch}}dd b{{color:var(--g)}}
.fb{{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0}}button{{font:inherit;font-size:13px;color:inherit;background:#171b2e;border:1px solid #333a54;border-radius:6px;padding:7px 11px;min-height:38px;cursor:pointer}}button[aria-pressed=true]{{background:var(--g);color:#14161f;border-color:var(--g)}}button:focus-visible,a:focus-visible{{outline:2px solid #9cc4ff;outline-offset:2px}}
table{{border-collapse:collapse;width:100%;table-layout:fixed}}thead th{{position:sticky;top:0;background:#141829;font-size:12px;color:var(--m);font-weight:500;padding:8px 2px;z-index:1}}.w1{{width:176px}}.w2{{width:46px}}.w4{{width:62px}}thead th:nth-child(-n+3){{text-align:left;padding-left:4px}}
td,tbody th{{height:42px;padding:0 4px;border-top:1px solid #171b2b}}tr.h td,tr.h th{{border-top-color:#333a54}}tbody th{{text-align:left;font-size:14px}}tbody th img,tbody th .nf{{vertical-align:middle;margin-right:8px}}tbody th .fl{{margin-left:6px;height:20px;min-width:20px;font-size:12px;text-decoration:none}}.s{{color:var(--m);font-size:12.5px}}.t{{font-size:13.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}.o{{text-align:center;padding:0}}
i{{font-style:normal;display:inline-block;min-width:36px;line-height:26px;border-radius:4px;font-size:13px;font-variant-numeric:tabular-nums}}i.a{{background:#2c3357;color:var(--g);font-weight:700}}i.b{{background:#20253c}}i.c{{box-shadow:inset 0 0 0 1px #46507a}}.lg{{font-size:13px;color:var(--m)}}.lg i{{color:#ece7da;margin:0 4px 0 10px}}.lg i.a{{color:var(--g)}}
@media(max-width:700px){{.g,.g.two{{grid-template-columns:1fr}}main{{padding:20px 10px 60px}}.w1{{width:auto}}.w2,.s,.w3,.t{{display:none}}.w4{{width:32px}}thead th{{font-size:10px}}i{{min-width:28px;font-size:12px}}tbody th{{font-size:12.5px;line-height:1.3;padding:0 2px}}tbody th img,tbody th .nf{{display:none}}tr:not(.h) th:before,tr.h th:after{{content:attr(data-t);display:block;color:var(--m);font-weight:400;font-size:11px;overflow-wrap:anywhere}}td,tbody th{{height:48px}}}}
</style><main><h1>有効OPの決まり方と、確定版の表</h1>
<p class="lead">121人・{len(R)}型。有効OPの組み合わせは{len({r["有効OPの案"] for r in R})}通りありますが、決まり方は5つだけでした。まだアプリにはつないでいません。</p>
<h2>決まり方は5つ</h2><h3>火力：本人のダメージのために選ぶ</h3><div class="g">{cards((1, 2, 3))}</div><h3>支援：味方のために選ぶ</h3><div class="g two">{cards((4, 5))}</div>
<h3>あとは3つを当てはめるだけ</h3><dl><dt>伸びるステータスは、天賦で決まる</dt><dd>攻撃力%・HP%・防御力%・熟知のどれか。影響度が30以上なら2つ入ることもあります（胡桃はHP%と攻撃力%、雷電将軍は攻撃力%とチャージ）。</dd>
<dt>支援のチャージは、元素爆発が仕事に要るかで決まる</dt><dd>要る子は必ず付けます。なくても仕事になる子（鍾離・シロネンなど）は、なしの型も選べます。</dd>
<dt>支援の会心率は、西風武器を持つかで決まる</dt><dd>持つなら会心率を足した型を選びます。自分から反応を起こす付着役の3人（コレイ・キャンディス・アイノ）だけは、熟知も足します。</dd></dl>
<h2>直したところ</h2><p>決まりに合わなかった{len(A + B)}か所を直しました。いまは{len(R)}型のうち{ok - len(KNOWN)}型が決まりどおりです。残る1つはウェンティの月感電で、計算では攻撃力%も「中」（37）ですが、KQMの順番にないので入れていません。</p>
<h3>中身や残し方が、ほかの子とそろっていなかった</h3><ol class="fd" id="A">{finds(A, 1)}</ol><h3>同じ立場の子にはある型が、抜けていた</h3><ol class="fd" id="B">{finds(B, len(A) + 1)}</ol><h3>見送った型</h3><p>クロリンデの激化。計算では熟知が「中」に入りますが、KQMは攻撃力%よりずっと下に置いています。</p>
<h3>決まりだけでは決められない（好みの問題）</h3><dl>{"".join(f"<dt>{a}</dt><dd>{b}<br><b>案：</b>{c}。</dd>" for a, b, c in Q)}</dl>
<h2>確定版の表</h2><p>支援は、チャージ・会心率のあり／なしを1行にまとめました。キャラ名の横の番号は、上の「直したところ」の番号です。</p>
<p class="lg"><i class="a">72</i>影響度60以上<i class="b">45</i>30〜59<i class="a">●</i>必ず入る（数字では測らない）<i class="c">○</i>選んだ型によって入る</p>
<div class="fb" role="group" aria-label="しぼり込み"><button data-q="" aria-pressed="true">全部</button>{"".join(f'<button data-q="{k}" aria-pressed="false">{k} {RL[k][0]}</button>' for k in RL)}<button data-q="f" aria-pressed="false">番号の付いた子だけ</button></div>
<table><colgroup><col class="w1"><col class="w2"><col class="w3">{'<col class="w4">' * 8}</colgroup><thead><tr><th>キャラ</th><th class="s">役割</th><th class="t">型</th>{"".join(f"<th>{x}</th>" for x in ("会心<br>率", "会心<br>ダメ", "攻撃<br>力%", "HP%", "防御<br>力%", "熟知", "チャ<br>ージ", "決ま<br>り方"))}</tr></thead><tbody>{"".join(rows)}</tbody></table></main>
<script>document.querySelectorAll('tbody tr').forEach(r=>r.cells[0].dataset.t=r.cells[1].textContent+'・'+r.cells[2].textContent);
document.querySelectorAll('ol.fd li').forEach((l,i)=>l.id='f'+(i+1));
const B=[...document.querySelectorAll('.fb button')],R=[...document.querySelectorAll('tbody tr')];
B.forEach(b=>b.onclick=()=>{{B.forEach(x=>x.setAttribute('aria-pressed',x===b));const q=b.dataset.q;const n=new Set(R.filter(r=>!q||(q==='f'?'f' in r.dataset:r.dataset.k===q)).map(r=>r.dataset.n));R.forEach(r=>r.hidden=!(!q||(q==='f'?n.has(r.dataset.n):r.dataset.k===q)));if(q&&q!=='f'){{const s=new Set();R.forEach(r=>{{if(r.hidden)return;const f=!s.has(r.dataset.n);s.add(r.dataset.n);nameOf(r,f)}})}}else R.forEach(r=>nameOf(r,r.classList.contains('h')))}});
const H={{}};R.forEach(r=>{{if(r.classList.contains('h'))H[r.dataset.n]=r.cells[0].innerHTML}});function nameOf(r,f){{r.cells[0].innerHTML=f?H[r.dataset.n]:''}}</script></html>'''
Path(sys.argv[1]).write_text(P, encoding='utf-8', newline='\n'); print(sys.argv[1], '決まりどおり', ok, '／', len(R), '洗い出し', len(A + B))
