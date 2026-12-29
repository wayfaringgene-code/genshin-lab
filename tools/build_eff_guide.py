#!/usr/bin/env python3
# 有効OPの一覧（初めて見る人にも分かる版。作業の跡は書かない）。使い方：python3 tools/build_eff_guide.py <出力先.html>
#   元：src/eff_draft.csv（型）・impact_all.csv（影響度）・eff_calc.json（式）・eff_notes.json（補足と、載せていない使い方）・build_eff.py の SUPW（チャージの条件）
#   決まり方5つ（docs/EFF_ALL.md）から外れた型・行き先のない補足・理由のない「載せていない使い方」があると止まる
import ast, base64, csv, html, json, re, sys
from collections import Counter
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent / 'src'; e = html.escape
rd = lambda f: list(csv.DictReader((SRC / f).open(encoding='utf-8'))); js = lambda f: json.loads((SRC / f).read_text(encoding='utf-8'))
OPS = ['会心率', '会心ダメージ', '攻撃力%', 'HP%', '防御力%', '元素熟知', '元素チャージ効率']; SH = ['会心率', '会心ダメ', '攻撃力%', 'HP%', '防御力%', '熟知', 'チャージ']; CR, CD, EM, ER = OPS[0], OPS[1], OPS[5], OPS[6]
ALL = rd('eff_draft.csv'); R = [r for r in ALL if not r['扱い']]; IMP = {(r['キャラ'], r['仕事'], r['型']): r for r in rd('impact_all.csv')}; CALC, NT, EL, ICON = js('eff_calc.json'), js('eff_notes.json'), js('theater/elements.json'), js('icons/icons.json')
SUPW = ast.literal_eval('{' + re.search(r'^SUPW = \{(.*?)\}', (SRC.parent / 'tools' / 'build_eff.py').read_text(encoding='utf-8'), re.S | re.M)[1] + '}')
FIRE, BST, AUX = '本人の火力', '元素爆発を切らさない', ('チャージ込み', '西風武器', '会心率だけ')
ops = lambda r: r['有効OPの案'].split('・'); val = lambda r, o: [int(x) for x in (IMP[r['キャラ'], r['仕事'], r['型']][o] or '0/0/0').split('/')]; mid = lambda r, o: val(r, o)[0]

# ───── 決まりどおりか
OPT = set(SUPW) - {'シトラリ', 'ジン', '楓原万葉'}; NOER = {'鍾離', 'ニィロウ', 'ディシア'}; NOFAV = {'バーバラ', '辛炎', 'ヴォジャニーツァ'}      # チャージを積まない形もある子（引いた3人は「西風武器を持つなら」の条件つき）／チャージが要らない子／KQMに西風武器のすすめがない子
KNOWN = {('ウェンティ', '月感電')}      # 概算では攻撃力%も「中」だが、KQMの順番に合わせた型
rule = lambda r: (3 if CR not in ops(r) else 2 if EM in ops(r) else 1) if r['仕事'] == FIRE else 5 if r['仕事'] == BST else 4
def want(r):
  k = rule(r)
  if k == 3 or r['仕事'] == FIRE and r['KQMの優先順'] == '熟知': return {EM}
  if k < 3: return {CR, CD} | {o for o in OPS[2:] if mid(r, o) >= 30}
  return {o for o in OPS[1:6] if mid(r, o) >= 30} | ({EM} if r['兼ねる仕事'] else set()) | (set(ops(r)) & {CR, ER})
assert not (bad := [(r['キャラ'], r['型']) for r in R if want(r) != set(ops(r)) and (r['キャラ'], r['型']) not in KNOWN]), bad
def forms(n, job):
  w = {(0, 0), (0, 1)} if n in NOER else {(1, 0), (1, 1)} | ({(0, 0), (0, 1)} if n in OPT and job != BST else set())
  return {(bool(a), bool(b)) for a, b in w if not (b and n in NOFAV)}

# ───── 使い方ごとにまとめる（支援は、チャージ・会心率のあり／なしを1つに）
U = []
for n in dict.fromkeys(r['キャラ'] for r in R):
  L = [r for r in R if r['キャラ'] == n]; T = [dict(n=n, r=r, k=rule(r), t=r['ひとこと'] or r['型'], G=[r]) for r in L if r['仕事'] == FIRE]; g = {}
  for r in L:
    if r['仕事'] != FIRE: g.setdefault((r['仕事'], r['ひとこと'] if r['仕事'] == BST else ''), []).append(r)
  for (job, h), G in g.items():
    lab = h or next((r['型'] for r in G if r['型'] not in AUX), '') or next((r['ひとこと'] for r in G if r['ひとこと']), '') or next(r['ひとこと'] for r in ALL if r['キャラ'] == n and r['仕事'] == job and r['ひとこと'])
    assert lab == 'シールド（4凸〜）' or (f := {(ER in ops(r), CR in ops(r)) for r in G}) == forms(n, job), (n, lab, f)
    T.append(dict(n=n, r=G[0], k=rule(G[0]), t=lab, G=G))
  U += T
side = lambda u: '火力' if u['k'] < 4 else '支援'; used = set()
def notes(u):
  d = NT['note'].get(u['n'], {}); K = [k for k in ('*', side(u), u['t']) if k in d]; used.update((u['n'], k) for k in K); return ''.join(d[k] for k in K)
NOTE = [notes(u) for u in U]; assert not (x := {(n, k) for n, d in NT['note'].items() for k in d} - used), x
gone = {n for n in {r['キャラ'] for r in ALL if r['扱い'] and r['仕事'] == FIRE} if n not in NT['out']}; assert gone <= {'アンバー', '北斗', '煙緋', '早柚', 'ゴロー', 'コレイ', 'キャンディス', '九条裟羅', 'ファルザン'}, gone      # この子たちは、ほかの型と有効OPが同じか、支援の型に含めた

# ───── ことば
NM = {'攻撃力%': '攻撃力', 'HP%': 'HP', '防御力%': '防御力', EM: '熟知', ER: 'チャージ'}; SPECIAL = {'ナヒーダ', 'セトス'}
def why(u):
  r, k, n, t = u['r'], u['k'], u['n'], u['t']; o = ops(r); s = 'と'.join(NM[x] for x in sorted((x for x in o if x in NM and x != EM), key=lambda x: -mid(r, x)))
  re_ = re.search(r'蒸発・溶解・星電導|蒸発・溶解|蒸発|溶解|超激化|草激化|星電導・星拡散|星拡散|月感電|月開花|月結晶|月反応|氷砕き|星電導|拡散|開花', t); x = re_[0] if re_ else ''
  if k == 1: return f'ダメージが{s}で伸びる'
  if k == 2: return (f'ダメージが{s}で伸び、' if s else '') + (f'{x}が熟知で伸びる' if x and n not in SPECIAL else '天賦のダメージが熟知でも伸びる' if s else '天賦のダメージが熟知で伸びる')
  if k == 3: return f'{re.sub("（.*", "", t)}のダメージは、熟知だけで伸びる'
  if k == 5: return ('付着の量' if t.endswith('の付着') else '味方への効果') + 'は聖遺物で変わらない。元素爆発を切らさないのが仕事' + ('。自分でも反応を起こす' if r['兼ねる仕事'] else '')
  g = [NM[x] for x in OPS[2:6] if any(x in ops(q) for q in u['G'])]
  w = '回復量' if t == '回復' else 'シールドの厚さ' if t.startswith('シールド') else '肩代わりの量' if '肩代わり' in t else re.sub('の上乗せ$', 'の上乗せ量', t)
  return f'{w}が{"と".join(g)}で伸びる'
def state(u, o):
  """ます1つ：(見せる文字, 種類, 読み上げ)"""
  G, k = u['G'], u['k']; on = [o in ops(r) for r in G]; v = mid(u['r'], o)
  if k > 3 and o == ER and any(on): return ('必要', 'w', '必要な量まで') if all(on) or u['t'] == 'シールド（4凸〜）' else ('任意', 'c', '元素爆発を毎回使うなら')
  if k > 3 and o == CR and any(on): return ('西風用', 'c', '西風武器を持つなら')
  if k == 5 and o == EM and any(on): return ('反応用', 'w', '自分で起こす反応のため')
  if any(on): return (str(v), 'a' if v >= 60 else 'b', f'影響度{v}、有効')
  return (str(v), 'n', f'影響度{v}、有効ではない') if v >= 5 else ('', '', '')
HOW = {'式': '天賦の倍率から組んだ、くわしい式', '概算': '天賦の主な倍率だけで組んだ概算の式', '反応': '反応のダメージに効くのは熟知だけなので、それを100としています', 'これだけ': '効くステータスが1つだけなので、それを100としています', '前の行と同じ': '効くステータスが1つだけなので、それを100としています', '数えない': '強さで測る仕事ではないので、数字はありません'}
SRCN = {'KQM＋天賦': 'KQMのガイドと天賦', '式': '天賦から組んだ式', 'KQM': 'KQMのガイド', 'KQM＋式（概算）': 'KQMのガイドと、天賦から組んだ概算の式', '式（概算）': '天賦から組んだ概算の式', 'KQM（草・水・炎のガイド）＋天賦': 'KQMの草・水・炎のガイドと天賦'}
ck = lambda r: f'{r["キャラ"]}／{"バフ" if r["仕事"] == "味方を強くする" else "回復"}' if r['仕事'] != FIRE else r['キャラ'] + ('・' + r['型'] if r['型'] else '')
join = lambda L: '＋'.join(SH[OPS.index(x)] for x in OPS[1:] + [CR] if x in L) if CD not in L else '＋'.join(SH[OPS.index(x)] for x in OPS if x in L)
def detail(u, note):
  r, n, k = u['r'], u['n'], u['k']; c = CALC.get(ck(r)); how = IMP[n, r['仕事'], r['型']]['出し方']
  if how == '前の行と同じ' and c: how = '概算'
  bars = ''
  for i, o in enumerate(OPS):
    t, cl, say = state(u, o); a, lo, hi = val(r, o)
    if cl in ('w', 'c'): bars += f'<li><span>{SH[i]}</span><em>{e(say)}</em></li>'
    elif a >= 5 or cl: bars += f'<li class="{cl}"><span>{SH[i]}</span><i class="tr"><i class="fi" style="width:{a}%"></i>{f"<i class=rg style=left:{lo}%;width:{hi - lo}%></i>" if hi > lo else ""}</i><b>{a}</b><small>{f"{lo}〜{hi}" if hi > lo else ""}</small></li>'
  q = r['KQMの優先順']; q = '' if 'ガイド' in q or '資料' in q else re.sub(r'\s*(≫|≥|≧|>|=)\s*', r' \1 ', q).replace('元素熟知', '熟知').replace('≧', '≥'); sl = r['ガイド']
  lk = f'<a href="https://keqingmains.com/q/{sl}-quickguide/" target="_blank" rel="noopener">KQMのガイド（英語）</a>' if sl else ' '.join(f'<a href="https://keqingmains.com/q/{a}-traveler-quickguide/" target="_blank" rel="noopener">{b}のガイド</a>' for a, b in (('dendro', '草'), ('hydro', '水'), ('pyro', '炎'))) if n == '旅人' else 'KQMにガイドはありません'
  D = [('KQMのサブOPの順番', (e(q) + '<br>' if q else '載っていません。<br>' if sl else '') + lk), ('決めるのに使ったもの', e(SRCN.get(r['根拠'], r['根拠'])))]
  if k > 3: D.append(('選べる組み合わせ', '<br>'.join(e(join(ops(x))) for x in u['G'])))
  if k > 3 and n in SUPW and r['仕事'] != BST: D.append(('KQMが書くチャージの条件', e(SUPW[n])))
  cal = ''
  if c:
    top = max(c['up']) or 1; ups = '、'.join(f'{SH[i]} +{v}%' for i, v in enumerate(c['up']) if v)
    cal = '<h4>計算の中身</h4><dl class="cal">' + ''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a, b in (('式', e(c['w'])), ('数字を入れると', f'{e(c["n"])} ＝ 約{c["v"]:,}'), ('前提', e(c['what'].replace('【反応の前提】', '').replace('【予想】', ''))), ('この例の装備と味方', f'{e(c["arm"])}／メインOP {e(c["m"])}／味方のバフ {e(c["team"])}'), ('サブOPを5回ぶん足した伸び', e(ups) + '。装備と味方を1つに決めた例なので、上の数字とは少しずれます')) if b) + '</dl>'
  o = ''.join(f'<li><b>{e(a)}</b>（{e(join(b.split("・")))}）：{e(w)}</li>' for a, b, w in NT['out'].get(n, []))
  return (f'<div class="de">{f"<p class=no>{e(note)}</p>" if note else ""}<div class="two"><section><h4>影響度</h4><ul class="ba">{bars}</ul><p class="sm">{HOW[how]}。</p></section><section><h4>もとにした情報</h4><dl>{"".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in D)}</dl></section></div>{cal}{f"<h4>{e(n)}の、載せていない使い方</h4><ul class=ou>{o}</ul>" if o else ""}</div>')

# ───── ページ
def face(n):
  f = next((SRC / 'icons' / x for x in (f'{ICON.get(n)}.webp', str(ICON.get(n))) if (SRC / 'icons' / x).is_file()), None)
  return f'<img alt="" src="data:image/webp;base64,{base64.b64encode(f.read_bytes()).decode()}">' if f else f'<span class="nf" aria-hidden="true">{e(n[0])}</span>'
EC = {'炎': '#d9532c', '水': '#2b7fc4', '風': '#2f9c86', '雷': '#8a5bc7', '草': '#5f9a2c', '氷': '#4aa5bd', '岩': '#b5862a', '全元素': '#7b8087'}
el = lambda n: '全元素' if EL.get(n) == '*' else EL.get(n); assert not (x := [n for n in {u['n'] for u in U} if el(n) not in EC]), x
KN = {1: '自分のダメージ', 2: '自分のダメージ＋反応', 3: '反応だけ', 4: '効果を伸ばす', 5: '切らさない'}
EX = {1: ('会心率・会心ダメージ＋伸びるステータス', '魈、ナヴィア、夜蘭'), 2: ('会心率・会心ダメージ＋伸びるステータス＋熟知', '胡桃、ティナリ、リオセスリ'), 3: ('熟知だけ', '久岐忍の超開花、トーマの烈開花'), 4: ('伸びるステータス', '鍾離、ベネット、楓原万葉'), 5: ('チャージ', '九条裟羅、ファルザン、ゴロー')}
QN = {1: '技のダメージが中心', 2: '技のダメージに、反応も加わる', 3: '反応のダメージだけで戦う', 4: '回復・シールド・バフが、聖遺物で強くなる', 5: '効果の強さが、聖遺物では変わらない'}
cnt = Counter(u['k'] for u in U); names = list(dict.fromkeys(u['n'] for u in U)); body = ''
for E_ in EC:
  N = [n for n in names if el(n) == E_]; body += f'<section class="el" data-e="{E_}" style="--e:{EC[E_]}"><h3>{E_ if E_ != "全元素" else "旅人"}<small>{len(N)}人</small></h3>'
  for n in N:
    body += f'<article data-n="{e(n)}"><div class="ch">{face(n)}<strong>{e(n)}</strong></div><div class="us">'
    for i, u in enumerate(U):
      if u['n'] != n: continue
      cells = ''.join(f'<span class="{c}" aria-label="{SH[j]} {e(s)}">{t}</span>' if t else '<span></span>' for j, o in enumerate(OPS) for t, c, s in [state(u, o)])
      body += f'<div class="u" data-k="{u["k"]}"><button aria-expanded="false" aria-controls="d{i}"><span class="ti"><span><small>{side(u)}</small>{e(u["t"])}</span><span class="wy">{e(why(u))}</span></span><span class="ce">{cells}</span><span class="ar" aria-hidden="true"></span></button><div id="d{i}" hidden>{detail(u, NOTE[i])}</div></div>'
    body += '</div></article>'
  body += '</section>'
row = lambda k: f'<li><span class="q">{QN[k]}</span><span class="a">{EX[k][0]}</span><span class="x">{EX[k][1]}</span></li>'
P = f'''<!DOCTYPE html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>原神 有効OP一覧</title><style>
:root{{color-scheme:light dark;--bg:#fafaf7;--ink:#20262b;--mu:#626b72;--li:#dfe2de;--pa:#fff;--a:#1f6672;--ai:#fff;--b:#cfe4e6;--bi:#143f47;--lk:#17606d;--ho:#f0f3f0}}
@media(prefers-color-scheme:dark){{:root{{--bg:#15191b;--ink:#e6e9e7;--mu:#9aa4a8;--li:#2d3437;--pa:#1b2023;--a:#7fc4cd;--ai:#0f2226;--b:#29474c;--bi:#cdeaed;--lk:#8fd0d9;--ho:#1f2528}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.75 "Hiragino Sans","Noto Sans JP",system-ui,sans-serif}}main{{max-width:1120px;margin:auto;padding:48px 24px 96px}}a{{color:var(--lk)}}ul,ol,dl,dd{{margin:0;padding:0;list-style:none}}
h1{{font-size:30px;line-height:1.3;margin:0 0 10px;letter-spacing:.01em}}h2{{font-size:20px;line-height:1.4;margin:52px 0 12px}}p{{margin:0 0 10px;max-width:68ch}}.lead{{font-size:16px}}
.ru{{display:grid;grid-template-columns:1fr 1fr;gap:0 40px}}.ru h3{{font-size:15px;margin:0 0 4px;padding-bottom:8px;border-bottom:2px solid var(--ink)}}.ru li{{display:grid;padding:12px 0;border-bottom:1px solid var(--li)}}.ru .q{{color:var(--mu);font-size:14px}}.ru .a{{font-weight:700}}.ru .x{{font-size:13px;color:var(--mu)}}.ru .ad{{margin-top:16px}}.ru .ad li{{display:block;border:0;padding:0 0 6px}}
.lg{{display:flex;flex-wrap:wrap;gap:8px 20px;margin:0 0 6px;font-size:13.5px}}.lg li{{display:flex;gap:8px;align-items:center}}.lg .ce{{display:block}}
.fi_{{display:flex;flex-wrap:wrap;gap:10px 14px;margin:22px 0 18px;align-items:end}}.fi_ label{{display:grid;font-size:12.5px;color:var(--mu);gap:3px}}input,select{{font:inherit;font-size:16px;color:var(--ink);background:var(--pa);border:1px solid var(--mu);border-radius:6px;height:42px;padding:0 10px;min-width:190px}}.fi_ output{{font-size:13.5px;color:var(--mu);padding-bottom:9px}}:focus-visible{{outline:2px solid var(--lk);outline-offset:2px}}
.g{{display:grid;grid-template-columns:repeat(7,1fr);gap:4px}}.hd{{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--ink);padding:8px 34px 8px 0;display:grid;grid-template-columns:162px 1fr 434px;gap:12px;font-size:12px;color:var(--mu);line-height:1.3}}.hd .g{{text-align:center}}
.el h3{{font-size:17px;margin:34px 0 0;padding:0 0 8px;display:flex;gap:10px;align-items:baseline;border-bottom:3px solid var(--e)}}.el h3 small{{font-weight:400;color:var(--mu);font-size:13px}}article{{display:grid;grid-template-columns:170px 1fr;border-bottom:1px solid var(--li)}}.ch{{display:flex;gap:10px;align-items:center;align-self:start;height:64px;padding-right:8px;line-height:1.35}}.ch img,.nf{{width:40px;height:40px;border-radius:50%;background:color-mix(in srgb,var(--e) 22%,var(--bg));flex:none}}.nf{{display:grid;place-items:center;color:var(--mu)}}
.u+.u{{border-top:1px dashed var(--li)}}.u>button{{all:unset;box-sizing:border-box;cursor:pointer;width:100%;display:grid;grid-template-columns:1fr 434px 22px;gap:12px;align-items:center;min-height:64px;padding:8px 0}}.u>button:hover{{background:var(--ho)}}.u>button:focus-visible{{outline:2px solid var(--lk);outline-offset:-2px}}.ti{{display:grid;line-height:1.5;padding-left:4px}}.ti small{{color:var(--mu);font-size:12.5px;margin-right:8px}}.ti>span:first-child{{font-weight:600}}.ti small{{font-weight:400}}.wy{{font-size:13px;color:var(--mu)}}
.ce{{display:grid;grid-template-columns:repeat(7,1fr);gap:4px;text-align:center;font-variant-numeric:tabular-nums}}.ce span{{line-height:30px;height:30px;border-radius:5px;font-size:14px}}.ce .a{{background:var(--a);color:var(--ai);font-weight:700}}.ce .b{{background:var(--b);color:var(--bi);font-weight:600}}.ce .n{{color:var(--mu);font-size:12.5px}}.ce .w,.ce .c{{font-size:12px}}.ce .w{{background:var(--b);color:var(--bi);font-weight:600}}.ce .c{{box-shadow:inset 0 0 0 1px var(--mu);color:var(--ink)}}.lg .ce span{{display:inline-block;min-width:52px;text-align:center}}
.ar{{width:9px;height:9px;border:solid var(--mu);border-width:0 2px 2px 0;transform:rotate(45deg);margin:-4px auto 0}}[aria-expanded=true] .ar{{transform:rotate(-135deg);margin-top:4px}}
.de{{padding:8px 34px 26px 4px}}.de h4{{font-size:13.5px;margin:16px 0 6px}}.de .no{{max-width:76ch}}.two{{display:grid;grid-template-columns:1fr 1fr;gap:0 36px}}.ba li{{display:grid;grid-template-columns:72px 1fr 32px 62px;gap:8px;align-items:center;font-size:13.5px;min-height:28px;color:var(--mu)}}.ba li.a,.ba li.b{{color:var(--ink)}}.ba em{{grid-column:2/-1;font-style:normal;color:var(--ink)}}.ba b{{text-align:right;font-variant-numeric:tabular-nums}}.ba small{{color:var(--mu)}}.tr{{position:relative;height:10px;background:var(--li);border-radius:3px;display:block}}.fi{{position:absolute;inset:0 auto 0 0;background:var(--mu);border-radius:3px;opacity:.55}}.a .fi,.b .fi{{background:var(--a);opacity:1}}.rg{{position:absolute;top:13px;height:2px;background:var(--mu)}}
.sm{{font-size:12.5px;color:var(--mu);margin-top:6px}}.de dl div{{display:grid;grid-template-columns:150px 1fr;gap:12px;padding:6px 0;border-top:1px solid var(--li);font-size:13.5px;line-height:1.65}}.de dt{{color:var(--mu)}}.de dd{{overflow-wrap:anywhere}}.ou li{{font-size:13.5px}}.nr{{padding:30px 0;color:var(--mu)}}.src{{font-size:13.5px;color:var(--mu)}}.src li{{margin-bottom:6px;max-width:80ch}}[hidden]{{display:none!important}}
@media(max-width:820px){{main{{padding:28px 14px 70px}}h1{{font-size:25px}}.ru{{grid-template-columns:1fr;gap:26px}}.hd{{grid-template-columns:1fr;padding:8px 0;font-size:10.5px}}.hd>span{{display:none}}article{{grid-template-columns:1fr;padding:10px 0 6px}}.ch{{height:44px}}.ch img,.nf{{width:34px;height:34px}}.u>button{{grid-template-columns:1fr 16px;gap:8px 6px;padding:8px 0 12px}}.ce{{grid-row:2;grid-column:1/-1}}.ar{{grid-row:1;grid-column:2}}.ti{{padding-left:0}}.ce .w,.ce .c{{font-size:11px}}.two{{grid-template-columns:1fr}}.de{{padding:4px 0 20px}}.de dl div{{grid-template-columns:1fr;gap:0}}.fi_ label{{flex:1 1 140px}}input,select{{min-width:0;width:100%}}.ba li{{grid-template-columns:64px 1fr 28px 56px}}}}
</style><main><h1>原神 有効OP一覧</h1><p class="lead">聖遺物のサブOPのうち、伸びるとそのキャラの役に立つものを「有効OP」と呼びます。{len(names)}人ぶんを、使い方ごとにまとめました。</p>
<h2>有効OPの決まり方</h2><p>最初に「だれのために育てるか」を決めると、あとは5通りのどれかになります。</p>
<div class="ru"><div><h3>火力：本人のダメージのため</h3><ul>{"".join(map(row, (1, 2, 3)))}</ul></div><div><h3>支援：味方のため</h3><ul>{"".join(map(row, (4, 5)))}</ul>
<ul class="ad"><li><b>チャージ</b>は、元素爆発を使う仕事なら足します。</li><li><b>会心率</b>は、西風武器を持つなら足します。会心が出ると、味方の元素エネルギーがたまるためです。</li></ul></div></div>
<h2>一覧</h2><ul class="lg"><li><span class="ce"><span class="a">95</span></span>とても効く（60以上）</li><li><span class="ce"><span class="b">45</span></span>効く（30〜59）</li><li><span class="ce"><span class="n">18</span></span>効きが小さいので、有効OPに入れない</li><li><span class="ce"><span class="w">必要</span></span>仕事に欠かせない</li><li><span class="ce"><span class="c">西風用</span></span>組み方しだいで足す</li></ul>
<p>数字は影響度です。サブOPを同じ回数だけ伸ばしたとき、いちばん効くものを100としています。行を押すと、理由と計算が開きます。</p>
<div class="fi_"><label>キャラ名<input id="q" type="search" autocomplete="off"></label><label>元素<select id="fe"><option value="">すべて</option>{"".join(f'<option value="{x}">{x if x != "全元素" else "旅人"}</option>' for x in EC)}</select></label><label>決まり方<select id="fk"><option value="">すべて</option>{"".join(f'<option value="{k}">{"火力" if k < 4 else "支援"}：{QN[k]}</option>' for k in KN)}</select></label><output id="ct" aria-live="polite"></output></div>
<div class="hd"><span>キャラ</span><span>使い方</span><div class="g">{"".join(f"<span>{x}</span>" for x in SH)}</div></div>{body}<p class="nr" id="nr" hidden>当てはまるキャラはいません。</p>
<h2>数字と出典について</h2><ul class="src"><li>凸なしを基本にしています。凸が前提の型は、名前に凸を書いています。</li><li>影響度は、武器と味方を変えて何通りも計算した真ん中の値です。細い線と「72〜100」のような数字は、そのうち上下1割ずつを除いた幅です。反応の回数などは仮の前提を置いているので、細かい差に意味はありません。</li><li>KQM（KeqingMains）は、原神の攻略ガイドを公開している有志のサイトです。順番と条件は、ガイドを読んで短く訳したもので、公式の訳ではありません。</li><li>「載せていない使い方」の理由のうち、KQMと書いていないものは、この一覧での判断です。</li></ul></main>
<script>const $=s=>document.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
document.addEventListener('click',ev=>{{const b=ev.target.closest('.u>button');if(!b)return;const o=b.getAttribute('aria-expanded')!=='true';b.setAttribute('aria-expanded',o);b.nextElementSibling.hidden=!o}});
const kana=s=>s.replace(/[ぁ-ゖ]/g,c=>String.fromCharCode(c.charCodeAt(0)+96)).trim();
function f(){{const q=kana($('#q').value),E=$('#fe').value,k=$('#fk').value;let n=0,m=0;$$('.el').forEach(s=>{{let a=0;$$('article',s).forEach(x=>{{let v=0;const ok=(!E||s.dataset.e===E)&&kana(x.dataset.n).includes(q);$$('.u',x).forEach(u=>{{const y=ok&&(!k||u.dataset.k===k);u.hidden=!y;v+=y}});x.hidden=!v;a+=v>0;m+=v}});s.hidden=!a;n+=a}});$('#ct').textContent=`${{n}}人・${{m}}通り`;$('#nr').hidden=n>0}}
['#q','#fe','#fk'].forEach(s=>$(s).addEventListener('input',f));f()</script></html>'''
Path(sys.argv[1]).write_text(P, encoding='utf-8', newline='\n'); print(sys.argv[1], f'{len(names)}人・使い方{len(U)}・型{len(R)}', dict(sorted(cnt.items())), f'{len(P) // 1024}KB')
if '-v' in sys.argv: print('\n'.join(f"{u['n']}｜{side(u)}｜{u['t']}｜{why(u)}" for u in U))
