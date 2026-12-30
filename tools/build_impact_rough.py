#!/usr/bin/env python3
# サブOPの影響度を、全キャラ・全部の型（src/eff_draft.csv）に付ける → src/impact_all.csv（docs/EFF_ALL.md）
#   使い方：python3 tools/build_impact_rough.py          … 作り直す（20秒ほど）。つづけて、概算の当たり具合を正確な式と照らして出す
#   正確な式がある型（tools/types_def.py）はそれを使う。ほかは、天賦Lv10の倍率から組んだ下の概算の式を使う。
#   概算の前提：武器は名前で選ばず、性格のちがう4本（会心ダメージ・会心率・チャージ・主なステータス）。セットは「主なステータス+18%・ダメージ+35%・会心率+10%」。味方のバフは24通り（build_impact.py と同じ）
#   数字は武器×バフの全部の真ん中。幅は10%目〜90%目。いちばん伸びるOPが100
import csv, itertools, json, math, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_impact as X
B, D, SRC = X.B, X.D, X.SRC; OPS = ['cr', 'cd', 'atkp', 'hpp', 'defp', 'em', 'er']; NEED = {}
BASE = json.loads((SRC / 'base90.json').read_text(encoding='utf-8'))

emb = lambda s: min(.75, .25 * s.er)                                   # 絶縁の旗印4
sp = lambda em: 1.25 / 1.15 * D.agg(em)                                # 草激化
half = lambda r: lambda em: 1 - r + r * 1.5 * D.amp(em)                # r の割合の攻撃が蒸発・溶解
one = lambda em: 1
# 本人の火力。a・h・d・e＝攻撃力・HP・防御力・熟知の倍率、x＝ダメージアップ、amp＝蒸発・溶解する割合、add＝固定で足す分
def hit(a=0, h=0, d=0, e=0, x=0, amp=0, add=lambda s: 0, bonus=lambda s: 0, em=False):
  r = half(amp) if amp else one
  f = lambda s: (a * s.atk() + h * s.hp() + d * s.defe() + e * s.em + add(s)) * (1 + s.ele + s.phys + .35 + x + bonus(s)) * s.crit() * r(s.em)
  return f, dict(a=a, h=h, d=d, em=bool(em or e or amp), amp=amp)
def raw(f, a=0, h=0, d=0, em=True): return f, dict(a=a, h=h, d=d, em=em)
st = D.star
R = {}
for n in '行秋 香菱 ベネット'.split(): pass
A1 = hit(a=1)
for k in '''ジン ガイア ディルック・反応なし アンバー・バフ役の火力 魈 凝光 クレー 辛炎 ロサリア・反応なし 宵宮・反応なし 九条裟羅 鹿野院平蔵 アーロイ・反応なし 放浪者 ファルザン
リネット リネ ナヴィア アルレッキーノ・反応なし クロリンデ キィニチ Somnia 旅人・反応なし（炎・水・岩） マーヴィカ・元素爆発（反応なし） リオセスリ・通常攻撃・重撃（凍結・氷だけ）'''.split(): R[k] = A1
for k in 'ガイア・溶解 ディルック・蒸発・溶解 アンバー・溶解 ベネット ロサリア・溶解 煙緋 宵宮・蒸発・溶解 アーロイ・溶解 嘉明 アルレッキーノ・蒸発 マーヴィカ バーバラ・蒸発 旅人・蒸発・溶解・星電導（炎・水・氷）'.split(): R[k] = hit(a=1, amp=1)
for k in 'タルタリヤ リオセスリ ローエン'.split(): R[k] = hit(a=1, amp=.5)      # 半分ほどの攻撃が反応する
R.update({'行秋': hit(a=1, bonus=emb), '香菱・反応なし': hit(a=1, bonus=emb), '香菱・蒸発・溶解': hit(a=1, bonus=emb, amp=1), 'エウルア': (A1[0], {**A1[1], 'phys': 1}),
  '辛炎・重撃（完凸）': (raw(lambda s: (s.atk() + .5 * s.defe()) * (1.5 + s.phys) * s.crit())[0], dict(a=1, h=0, d=.5, em=False, phys=1)),
  'モナ・反応なし': hit(a=1, x=.25, bonus=lambda s: .2 * s.er), 'モナ・蒸発': hit(a=1, x=.25, bonus=lambda s: .2 * s.er, amp=1),
  'エミリエ': hit(a=1, bonus=lambda s: min(.36, .00015 * s.atk())), 'ファルカ': hit(a=1, bonus=lambda s: 2 * min(.25, .0001 * s.atk())),
  'シュヴルーズ': raw(lambda s: (s.atk() + s.ba * min(.4, s.hp() / 1e5)) * (1.35 + s.ele) * s.crit(), a=1, h=.01, em=False),
  'リサ': hit(a=1, add=lambda s: .35 * D.agg(s.em), em=1), 'コレイ': hit(a=1, add=lambda s: .4 * sp(s.em), em=1), 'ティナリ': hit(a=1.2, add=lambda s: .45 * sp(s.em), bonus=lambda s: min(.6, .0006 * s.em), em=1),
  'ドリー・超激化': hit(a=.4, add=lambda s: .35 * D.agg(s.em), em=1), 'ヨォーヨ・草激化': hit(a=.54, add=lambda s: .4 * sp(s.em), em=1), '久岐忍・超激化': hit(a=5, h=.4545, e=2, add=lambda s: 5 * D.agg(s.em)),      # 元素爆発はHPで伸びる
  'チャスカ・蒸発・溶解': hit(a=1, amp=.35), '北斗・超激化': hit(a=1, add=lambda s: .19 * D.agg(s.em), em=1),
  'アルハイゼン': hit(a=3.3, e=4.84, add=lambda s: sp(s.em), bonus=lambda s: min(1, .001 * s.em)),
  'ナヒーダ': raw(lambda s: (1.86 * s.atk() + 3.72 * s.em + sp(s.em)) * (1.35 + s.ele + min(.8, .001 * max(0, s.em - 200))) * D.S(s, cr=s.cr + min(.24, .0003 * max(0, s.em - 200))).crit(), a=1),
  '早柚': raw(lambda s: .5 * .95 * s.atk() * (1.35 + s.ele) * s.crit() + .5 * 868 * (1.6 + 16 * s.em / (2000 + s.em)), a=1),
  'カーヴェ': raw(lambda s: .5 * 1.6 * s.atk() * (1.35 + s.ele) * s.crit() + .4 * 2893 * (1.495 + 16 * s.em / (2000 + s.em)), a=1),
  'シトラリ': hit(a=18.3, e=26.4, amp=.5), '藍硯': hit(a=16.5, e=29.4), 'ジン・サンファイア（拡散）': raw(lambda s: .5 * 14 * s.atk() * (1.35 + s.ele) * s.crit() + 12 * 868 * (1.6 + 16 * s.em / (2000 + s.em)), a=1),
  # 月感電：元素爆発の間に7回。参加する人のうち2番目に強い人の分は半分だけ足される
  'アイノ・月感電': raw(lambda s: (.5 * (9.65 * s.atk() + 7 * s.em) * (1.35 + s.ele) + 7 * .5 * 2604 * st(s.em, .3)) * s.crit(), a=1),
  'ノエル': hit(a=1, d=.72), 'アルベド': hit(a=2.35, d=19.2), '荒瀧一斗': hit(a=1.95, d=2.37), 'ゴロー': hit(a=1.93, d=11), '千織': hit(a=1, d=1.25), 'カチーナ': hit(d=1),
  '胡桃': hit(a=1, h=.0626, amp=1), '夜蘭': hit(h=1), 'レイラ': hit(a=4.4, h=1.08), '神里綾人': hit(a=1.165, h=.045), 'ヌヴィレット': hit(h=1), 'フリーナ': hit(h=1), 'シグウィン': hit(h=1), 'ムアラニ': hit(h=1, amp=1),
  'ディシア・反応なし': hit(a=1.85, h=.032), 'ディシア・蒸発・溶解': hit(a=1.85, h=.032, amp=1),
  # 月反応の直接ダメージは防御力で減らない代わりにダメージアップが乗らない。ふつうの攻撃は半分にして足し合わせる
  'コロンビーナ': raw(lambda s: s.hp() * (.5 * 2.9 * (1.35 + s.ele) + 1.25 * st(s.em, .8)) * s.crit(), h=1),
  '兹白': raw(lambda s: s.defe() * (.5 * 7.9 * (1.35 + s.ele) + 5.85 * st(s.em, .4)) * s.crit(), d=1),
  'リンネア': raw(lambda s: s.defe() * (.5 * 8.6 * (1.35 + s.ele) + 4.5 * st(s.em + .05 * s.defe(), .4)) * s.crit(), d=1),
  'ネフェル': raw(lambda s: (.5 * (1.02 * s.atk() + 2.04 * (s.em + 220)) * (1.35 + s.ele) + 5.76 * (s.em + 220) * st(s.em + 220, .4)) * s.crit(), a=.3),
  # 支える値が2つのステータスで決まる子
  '早柚／回復': raw(lambda s: 1.44 * s.atk() + 1101 + .8 * (300 + 1.2 * s.em), a=1), '久岐忍／回復': raw(lambda s: .064 * s.hp() + 600 + .75 * s.em, h=1),
  'ニィロウ／バフ': raw(lambda s: 1 + (16 * s.em / (2000 + s.em)) / 3 + 3 + min(4, max(0, .09 * (s.hp() / 1000 - 30))), h=1)})
# 前に出て戦う子の反応の型：本人の攻撃も数える。own＝反応1回ぶんのあいだに当てる攻撃（攻撃力の倍率）。反応は防御力で減らないので、本人の側を半分にする
em16 = lambda s: 16 * s.em / (2000 + s.em)
react = lambda own, n, k, e=0: raw(lambda s: .5 * (own * s.atk() + e * s.em) * (1.35 + s.ele) * s.crit() + n * 1447 * k * (1 + em16(s)), a=1)
swirl = lambda own, e=0: raw(lambda s: .5 * (own * s.atk() + e * s.em) * (1.35 + s.ele) * s.crit() + 2 * 868 * (1.6 + em16(s)) + 2893 * (1 + em16(s)), a=1)
R.update({'鹿野院平蔵・拡散': swirl(4.2), '放浪者・拡散': swirl(7.5), '藍硯・拡散': swirl(3.7, 3.2), '早柚・拡散': swirl(3.4), 'ウェンティ・星拡散': raw(lambda s: (.5 * 23.5 * s.atk() * (1.35 + s.ele) + 1447 * 7.2 * st(s.em, .4)) * s.crit(), a=1), '煙緋・過負荷・烈開花': react(6.1, 1.5, 2.75), 'バーバラ・開花': react(2.06, 1, 2),
  'レザー・過負荷・超開花など': raw(lambda s: .5 * s.atk() * (5.6 + 3.1 * (1.35 + s.ele)) * s.crit() + 1447 * 2.75 * (1 + em16(s)), a=1)})
R.update({'フレミネ': react(6.8, 1, 3), 'クレー・通常攻撃・重撃（蒸発）': hit(a=1, amp=1 / 3), 'ローエン・元素スキル（凍結・氷だけ）': A1, 'タルタリヤ・スキル・爆発（感電・凍結）': A1, '重雲・元素爆発（溶解）': hit(a=1, amp=.5),
  'ウェンティ・月感電': raw(lambda s: .5 * 18.5 * s.atk() * (1.35 + s.ele) * s.crit() + 8 * 868 * (1.6 + em16(s)) + 6 * 2604 * st(s.em, .3) * s.crit(), a=1),
  'リオセスリ・通常攻撃・重撃（星電導）': raw(lambda s: s.atk() * (.5 * (1.35 + s.ele) + 1.45 * st(s.em, .4)) * s.crit(), a=1)})
ONLY = '元素熟知'      # 拡散・開花・烈開花・超開花だけの型。反応のダメージは熟知だけで伸びる

def weapons(m, em):
  p = {'atkp': .496, 'hpp': .496, 'defp': .517}[m]
  return [('会心ダメージの武器', 608, dict(cd=.662)), ('会心率の武器', 674, {'cr': .221, m: .20}), ('チャージの武器', 565, dict(er=.306)), ('熟知の武器', 608, dict(em=198)) if em else ('主なステータスの武器', 565, {m: p})]

def types():
  L = []
  for k, (f, i) in R.items():
    n = next(x for x in sorted(BASE, key=len, reverse=True) if k.startswith(x)) if not k.startswith('Somnia') else None; b = BASE.get(n) or [330, 12000, 700, 'cd', .384]
    m = max(('atkp', i['a'] * b[0] * 3), ('hpp', i['h'] * b[1]), ('defp', i['d'] * b[2]), key=lambda x: x[1])[0]; crit = '／' not in k
    keys = [q for q, on in (('atkp', i['a'] > .02 or i['a'] and m == 'atkp'), ('hpp', i['h']), ('defp', i['d']), ('em', i['em'])) if on]
    for w, ba, ws in weapons(m, i['em']):
      sh = {b[3]: b[4]} if b[3] != 'heal' else {}
      for q, v in [*ws.items(), (m, .18), ('cr', .10)]: sh[q] = sh.get(q, 0) + v
      D.t(n or 'Somnia', k, D.A, '-', w, 0, f, (['cr', 'cd'] if crit else []) + keys + ['er'], keys + ['er'], ['phys'] if i.get('phys') else (['ele'] if crit else []) + keys[:3], ['cr', 'cd'] if crit else keys, sh, {}, ba=b[0] + ba, bh=b[1], bd=b[2])
      t = D.T.pop(); t['need_'] = 1.4; t['key'] = k; L.append(t)
  return L

def solve(t, need):
  """build_types.solve と同じ決まりの速い版：必要なチャージを満たしたあと、サブOPを1回ずついちばん伸びるほうへ振る"""
  best, free = None, [x for x in t['st'] if x != 'er']
  for m in itertools.product(t['sa'], t['go'], t['ci']):
    cap = lambda k: 2 * (5 - sum(x == k for x in m)); n = dict.fromkeys(B.ROLL, 2)
    e = max(0, math.ceil((need - B.state(t, m, n, False)['er']) / B.ROLL['er'] - 1e-9)) if need else 0
    if e > cap('er'): continue
    n['er'] += e; s = B.state(t, m, n); left = min(20 - e, sum(map(cap, free))); up = dict.fromkeys(free, 0)
    for _ in range(left):
      k = max((k for k in free if up[k] < cap(k)), key=lambda k: t['f'](D.S(s, **{k: s.get(k, 0) + B.ROLL[k]}))); up[k] += 1; n[k] += 1; s = D.S(s, **{k: s.get(k, 0) + B.ROLL[k]})
    v = t['f'](s)
    if best is None or v > best[0]: best = v, m, dict(n)
  return best

def measure(t, need):
  r = solve(t, need)
  if not r: return None
  v, m, n = r; out = []
  for team in X.ALL:
    g = dict.fromkeys(OPS, 0)
    for q in (0, .5, 1):
      s = X.at(t, m, n, q, {}, team); f0 = t['f'](s)
      for k in OPS: y = D.S(s); y[k] = y.get(k, 0) + X.ADD * B.ROLL[k]; g[k] += (t['f'](y) / f0 - 1) / 3
    top = max(g.values()); out.append({k: 100 * x / top for k, x in g.items()})
  return out

# ───── 検算：式を、言葉と数字で書き出す（見比べ表の「計算を見る」）。式をそのまま動かして書くので、計算と説明がずれない
class Sym:
  def __init__(s, v, w=None, n=None, p=9): s.v, s.w, s.n, s.p = v, w or num(v), n or num(v), p
  def bi(s, o, f, sg, p, right=False):
    o = o if isinstance(o, Sym) else Sym(o); a, b = (o, s) if right else (s, o)
    if sg == '×' and '0' in (a.w, b.w): return Sym(0)
    if sg in '×÷' and b.v == 1 and b.w == '1': return a
    if sg == '×' and a.v == 1 and a.w == '1': return b
    if sg in '＋－' and b.v == 0 and b.w == '0': return a
    if sg == '＋' and a.v == 0 and a.w == '0': return b
    if a.w == num(a.v) and b.w == num(b.v): return Sym(f(a.v, b.v))
    q = lambda x, t, r: f'({t})' if x.p < p or r and x.p == p and sg in '－÷' else t
    return Sym(f(a.v, b.v), f'{q(a, a.w, 0)} {sg} {q(b, b.w, 1)}', f'{q(a, a.n, 0)} {sg} {q(b, b.n, 1)}', p)
  __add__ = lambda s, o: s.bi(o, lambda a, b: a + b, '＋', 1); __radd__ = lambda s, o: s.bi(o, lambda a, b: a + b, '＋', 1, True)
  __sub__ = lambda s, o: s.bi(o, lambda a, b: a - b, '－', 1); __rsub__ = lambda s, o: s.bi(o, lambda a, b: a - b, '－', 1, True)
  __mul__ = lambda s, o: s.bi(o, lambda a, b: a * b, '×', 2); __rmul__ = lambda s, o: s.bi(o, lambda a, b: a * b, '×', 2, True)
  __truediv__ = lambda s, o: s.bi(o, lambda a, b: a / b, '÷', 2); __rtruediv__ = lambda s, o: s.bi(o, lambda a, b: a / b, '÷', 2, True)
  __lt__ = lambda s, o: s.v < getattr(o, 'v', o); __gt__ = lambda s, o: s.v > getattr(o, 'v', o)
  __le__ = lambda s, o: s.v <= getattr(o, 'v', o); __ge__ = lambda s, o: s.v >= getattr(o, 'v', o)
def num(v): return f'{v:.0f}' if abs(v) >= 100 else f'{v:.3f}'.rstrip('0').rstrip('.') if abs(v) >= .01 or v == 0 else f'{v:.6f}'.rstrip('0').rstrip('.')
WORD = dict(cr='会心率', cd='会心ダメージ', em='熟知', er='チャージ', ele='元素ダメージ', phys='物理ダメージ', atkp='攻撃力%', ba='基礎攻撃力')
class SymS(D.S):
  def __getattr__(s, k): v = s.get(k, 0); return v if isinstance(v, Sym) else Sym(v, WORD[k], num(v)) if k in WORD and (v or k not in ('ele', 'phys')) else v
  atk = lambda s: Sym(D.S(s).atk(), '攻撃力', num(D.S(s).atk())); hp = lambda s: Sym(D.S(s).hp(), 'HP', num(D.S(s).hp())); defe = lambda s: Sym(D.S(s).defe(), '防御力', num(D.S(s).defe()))
# 倍率が何を足したものか（分かっているものだけ）
WHAT = {'久岐忍・超激化': '5＝元素スキル1.36＋草輪0.454×8回。2＝天賦で草輪に熟知の25%×8回。0.455＝元素爆発（HPの6.5%×7回）。1664から始まる分×5＝超激化が5回。KQMは超激化の編成について「本人の火力は元素爆発に大きく頼っている」と書いています。',
  '久岐忍・超開花': '超開花のダメージだけを数えています。熟知だけで伸びます。',
  'アイノ・月感電': '9.65＝元素スキル1.18＋3.4と、元素爆発の水弾0.362×14発。7＝天賦で水弾に熟知の50%×14発。後ろの項が月感電のダメージ（9114＝1447×1.8×7回の半分。2番目に強い人の分として半分）。月感電は防御力で減らないので、前の項を半分にしてそろえています。',
  'ジン・サンファイア（拡散）': '7＝元素スキル5.26と元素爆発7.65など（合わせて14）の半分。後ろの項が炎の拡散12回ぶん（868×12回）。拡散は防御力で減らないので、前の項を半分にしてそろえています。',
  'アルベド': '2.35＝元素スキル、19.2＝刹那の花2.4×8回。元素爆発は撃ちません。', 'シトラリ': '18.3と26.4は、霜落の嵐16回（攻撃力0.306・熟知0.9）と、氷晶の嵐（攻撃力9.68・熟知12）など。',
  '藍硯': '16.5＝翦月輪1.73×2＋元素爆発4.34×3。29.4＝天賦で熟知の3.09倍×2＋7.74倍×3。', '北斗・超激化': '0.19は、稲妻（攻撃力の1.73倍）の3発に1発が超激化になる分です。',
  'ナヒーダ': '1.86と3.72は、滅浄三業の倍率。', 'アルハイゼン': '3.3と4.84は、光幕の攻撃を中心にした1回ぶん。', 'ノエル': '0.72＝元素爆発で、防御力の72%が攻撃力に加わる分。',
  '夜蘭': 'HPだけで伸びる技なので、倍率は1にまとめています。', 'レイラ': '4.4＝元素スキルの攻撃力ぶん、1.08＝元素爆発のHPぶん。', 'モナ・反応なし': '0.2 × チャージは天賦（チャージの20%が水元素ダメージになる）。', '胡桃': '0.063 × HP は、元素スキルで攻撃力に加わる分。'}
_SW = '拡散2回と感電1回のあいだに、本人の攻撃が攻撃力の{}倍ぶん当たる前提です（元素は3回当てるごとに1回付く、という基本から置いた仮の値）。反応は防御力で減らないので、本人の側を半分にしてそろえています。'
WHAT.update({'鹿野院平蔵・拡散': _SW.format('4.2'), '放浪者・拡散': _SW.format('7.5'), '藍硯・拡散': _SW.format('3.7'), '早柚・拡散': _SW.format('3.4'), 'ニィロウ／バフ': '開花3回のうち1回をニィロウが起こす前提です（仮の値）。熟知はその1回ぶんにだけ効くので、3で割っています。＋3は、残りの2回を起こす味方の熟知の分です。HPのバフは、全部の開花に効きます（HP 30000を超えた分。上限400%）。', '辛炎・重撃（完凸）': '0.5 × 防御力は、6凸の効果です（重撃のとき、防御力の50%が攻撃力に足される）。物理ダメージで計算しています。1.5には、シールドがあるときの物理ダメージ+15%（天賦）を含めています。', 'ウェンティ・星拡散': '【予想】KQMのガイドにまだない戦い方なので、仮の回数で組んだ式です。23.5＝元素爆発の風0.677×20回と、吸った氷0.338×15回、元素スキル4.968。後ろの項が星拡散（係数0.45の風が6回、係数1.8の嵐Lv.2が2.5回で、合わせて7.2）。本人がいちばん強い人として数えています。星拡散の回数を半分にすると熟知は14、1.7倍にすると34です。',
  '煙緋・過負荷・烈開花': '通常攻撃3回＋重撃1回（攻撃力の6.1倍）のあいだに、過負荷が1.5回起きる前提です（仮の値）。反応は防御力で減らないので、本人の側を半分にしてそろえています。',
  'バーバラ・開花': '通常攻撃3回（攻撃力の2.06倍）ごとに、開花が1回起きる前提です（仮の値）。反応は防御力で減らないので、本人の側を半分にしてそろえています。',
  'レザー・過負荷・超開花など': '攻撃を3回当てるごとに過負荷が1回起きる前提です（仮の値）。5.6＝通常攻撃3回（物理）、3.1＝元素爆発の狼と元素スキル（雷）。反応は防御力で減らないので、本人の側を半分にしてそろえています。'})
WHAT.update({'フレミネ': '元素スキル1回ごとに、氷砕きが1回起きる前提です（仮の値）。6.8＝元素スキル1.5＋潜入の2発目3.61＋通常攻撃1.67。氷砕きのダメージ（1447×3）は熟知で伸びます。氷砕きは防御力で減らないので、本人の側を半分にしてそろえています。凍らない敵では、熟知は効きません。',
  'リオセスリ・通常攻撃・重撃（星電導）': '攻撃の半分が星電導あつかいになる前提です（仮の値）。1.45＝星電導の基礎倍率。星電導は防御力で減らず、元素ダメージも乗りません。全部が星電導なら、熟知は81まで上がります。',
  'ウェンティ・月感電': '元素爆発1回のあいだに、拡散が8回、月感電が6回起きる前提です（仮の値）。18.5＝元素爆発の竜巻（攻撃力の約18.5倍）。攻撃力%は、この回数しだいで24〜56まで動きます。KQMの月感電の順番には攻撃力%がないので、有効OPに入れていません。',
  'クレー・通常攻撃・重撃（蒸発）': 'KQMは「蒸発するのは多くて3回に1回」と書いています。'})
WHAT['チャスカ・蒸発・溶解'] = '6発のうち、元素を付けられるのは2発に1回なので、反応できるのは最初に撃つ6番目と、4番目の弾の2発まで（KQM）。1発が6発ぶんの火力の2割強なので、1発だけ反応で約22%、2発とも反応で約44%。35%は、その間に置いた仮の値です。'
def often(k):
  """蒸発・溶解が、どのくらい起きる前提か"""
  r = 1 if k in ('甘雨・重撃・溶解', 'ドゥリン・黒蝕の龍（蒸発・溶解）') else R[k][1].get('amp', 0) if k in R else 0
  return '' if not r else f'【反応の前提】ダメージの{"全部" if r == 1 else f"{r:.0%}"}が蒸発・溶解する、と仮定しています。実際の回数を数えた値ではありません。' + ('反応しない攻撃が多いほど、熟知の数字は下がります。' if r == 1 else '')
def show(t, xs, mid):
  """表の数字（真ん中の値）にいちばん近い武器と味方を1つ選んで、式と数字を書き出す"""
  k = min(range(len(xs)), key=lambda i: sum(abs(xs[i][o] - mid[o][0]) for o in OPS)); return k
def explain(t, need, z):
  v, m, n = solve(t, need); g = t.get('f0', t['f']); raw = X.at(t, m, n, 1, {}, X.ALL[z]); s = SymS(X.conv(raw, t.get('cv'))); r = g(s)      # 武器の「熟知の◯%ぶん攻撃力」などは、先にステータスへ足す
  f = g(D.S(s)); assert abs(r.v / f - 1) < 1e-9
  calc = X.calc(r.n); assert abs(calc / f - 1) < .02, (t['char'], t['name'], r.n, calc, f)      # 書いた数字は丸めてあるので、2%まで許す
  NM = {**X.OP, 'ele': '元素ダメージ', 'phys': '物理ダメージ'}; T = X.ALL[z]
  up = []
  for k in OPS: y = D.S(raw); y[k] = y.get(k, 0) + X.ADD * B.ROLL[k]; up.append(round(100 * (t['f'](y) / f - 1), 1))
  return dict(w=r.w, n=r.n, v=round(f), arm=t['weapon'], m='・'.join(NM[x] for x in m), team='・'.join(f"{dict(atkp='攻撃力', fatk='攻撃力の実数', em='熟知', ele='元素ダメージ')[a]}+{f'{b:.0%}' if b < 1 else b}" for a, b in T.items()) or 'なし', up=up)
T = types()
def rough(i): return T[i]['key'], measure(T[i], 1.4), i
def exact(j): i, w = j; t = X.arm(D.T[i], w); return i, w, measure(t, B.need_er(t))

def stat(xs):
  o = {}
  for k in OPS:
    v = sorted(x[k] for x in xs); o[k] = (round(v[len(v) // 2]), round(v[len(v) // 10]), round(v[len(v) * 9 // 10]))
  return o

if __name__ == '__main__':
  with ProcessPoolExecutor() as ex:
    a, b, SA, SB = {}, {}, {}, {}; csv0 = {(r['キャラ'], r['型']): r for r in csv.DictReader((SRC / 'impact.csv').open(encoding='utf-8'))}
    I = [i for i, t in enumerate(D.T) if (t['char'], t['name']) in csv0]
    E = ex.map(exact, [(i, w) for i in I for w in X.arms(D.T[i])], chunksize=8); Q = ex.map(rough, range(len(T)), chunksize=8)
    far = 0
    for i, w, r in E:
      c = csv0[D.T[i]['char'], D.T[i]['name']]
      if r and w == D.T[i]['weapon']: far = max(far, *(abs(round(r[z][k]) - int(c[p + X.OP[k]])) for z, p in ((0, ''), (X.KQ, 'バフあり：')) for k in OPS))
      u = dict(X.arm(D.T[i], w), f0=D.T[i]['f']); SA.setdefault((D.T[i]['char'], D.T[i]['name']), []).extend((u, B.need_er(u), z) for z in range(len(r or [])))
      a.setdefault((D.T[i]['char'], D.T[i]['name']), []).extend(r or [])
    for k, r, i in Q: b.setdefault(k, []).extend(r or []); SB.setdefault(k, []).extend((T[i], 1.4, z) for z in range(len(r or [])))
  XP = {}
  for d, sm, nm in ((a, SA, lambda k: '・'.join(k)), (b, SB, lambda k: k)):
    for k, xs in d.items():
      if not xs: continue
      t, need, z = sm[k][show(None, xs, stat(xs))]; XP[nm(k)] = dict(explain(t, need, z), what=often(nm(k)) + WHAT.get(nm(k), t['memo']))
  a, b = {k: stat(v) for k, v in a.items()}, {k: stat(v) for k, v in b.items()}
  (SRC / 'eff_calc.json').write_text('{\n' + ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}:{json.dumps(v, ensure_ascii=False)}' for k, v in XP.items()) + '\n}\n', encoding='utf-8', newline='\n')
  print('impact.csv とのずれ（最大）', far); rows, miss, same = [], [], {}
  for r in csv.DictReader((SRC / 'eff_draft.csv').open(encoding='utf-8')):
    n, ty, eff = r['キャラ'], r['型'], r['有効OPの案'].split('・'); sup = r['仕事'] != '本人の火力'; o, how = None, ''
    if r['仕事'] == '元素爆発を切らさない': o, how = {k: (0,) * 3 for k in OPS}, '数えない'      # 爆発サポ：強さで測る仕事ではない
    elif ty in ('チャージ込み', '西風武器', '会心率だけ') and sup: o, how = same.get((n, r['仕事'])) or same[n, ''], '前の行と同じ'      # 切らさないためのチャージは、強さの数字では測れない
    elif (n, ty) in a and not sup: o, how = a[n, ty], '式'
    elif not sup and [x for x in eff if x not in r['兼ねる仕事']] == [ONLY]: o, how = {k: (100,) * 3 if k == 'em' else (0,) * 3 for k in OPS}, '反応'
    elif sup and (k := f'{n}／{"バフ" if r["仕事"] == "味方を強くする" else "回復"}') in b: o, how = b[k], '概算'
    elif sup: o, how = {k: (100,) * 3 if X.OP[k] in eff and k != 'er' else (0,) * 3 for k in OPS}, 'これだけ'
    elif (k := n + ('・' + ty if ty else '')) in b: o, how = b[k], '概算'
    else: miss.append((n, ty))
    same.setdefault((n, r['仕事'] if sup else ''), o)      # 支える仕事のOPがない子（ゴロー・アイノなど）は、本人の火力の行を使う
    rows.append([n, r['仕事'], ty, how, *([x for k in OPS for x in ('/'.join(map(str, o[k])),)] if o else [''] * len(OPS))])
  with (SRC / 'impact_all.csv').open('w', encoding='utf-8', newline='') as f: w = csv.writer(f, lineterminator='\n'); w.writerow(['キャラ', '仕事', '型', '出し方', *(X.OP[k] for k in OPS)]); w.writerows(rows)
  print(len(rows), '型を書いた。式がない：', miss); G = X.grade
  # 検査：KQMの順番（本人の火力）と数字の食い違い。式の数え漏れは、ここに出る
  for r, x in zip(csv.DictReader((SRC / 'eff_draft.csv').open(encoding='utf-8')), rows):
    q, o = r['KQMの優先順'], dict(zip((X.OP[k] for k in OPS), x[4:]))
    if r['仕事'] != '本人の火力' or r['型'] == 'チャージ込み' or x[3] == '反応' or not re.search('[>≥=≫≈・]', q): continue
    v = {k: int(z.split('/')[0]) for k, z in o.items()}; v['会心'] = max(v.pop('会心率'), v.pop('会心ダメージ')); has = [k for k in v if (k.replace('元素', '') if k != '元素チャージ効率' else 'チャージ') in q]
    bad = [f'{k}{v[k]}はKQMにあるのに小さい' for k in has if v[k] < 20] + [f'{k}{v[k]}はKQMにないのに大きい' for k in v if k not in has and v[k] >= 30]
    names = [(k, q.index(k.replace('元素', '') if k != '元素チャージ効率' else 'チャージ')) for k in has]; names.sort(key=lambda z: z[1])
    bad += [f'{n1}>{n2}の順なのに{v[n1]}と{v[n2]}' for (n1, _), (n2, _) in zip(names, names[1:]) if v[n2] > v[n1] + 15]
    if bad: print('  要確認', x[0], x[2], x[3], '｜', '、'.join(bad), '｜', q)
  # 答え合わせ：式の形が同じ型で、概算と正確な式をくらべる
  P = {'攻撃力だけ': (R['魈'], [('北斗', '元素爆発'), ('フィッシュル', 'オズ・反応なし'), ('刻晴', '雷の通常攻撃・重撃'), ('ヴァレサ', '落下攻撃'), ('オロルン', '宿霊玉・元素爆発'), ('神里綾華', '元素爆発・凍らない敵'), ('神里綾華', '元素爆発・凍結'), ('重雲', '元素スキル・元素爆発'), ('甘雨', '重撃・反応なし／凍結'), ('エスコフィエ', '元素スキル・耐性ダウン'), ('スカーク', '七相一閃の通常攻撃'), ('チャスカ', '重撃（ほか3人が別々の元素）'), ('イファ', '風のアタッカー'), ('ドゥリン', '白焔の龍（耐性ダウン）')], '魈'),
       '蒸発・溶解': (None, [('甘雨', '重撃・溶解'), ('ドゥリン', '黒蝕の龍（蒸発・溶解）')], '宵宮・蒸発・溶解'), '激化': (None, [('フィッシュル', 'オズ・超激化'), ('刻晴', '超激化')], 'コレイ')}
  for nm, (_, L, k) in P.items():
    y = b[k]; print(f'{nm}：概算（{k}）', {q: y[q][0] for q in ('cr', 'cd', 'atkp', 'em')}); ok = n = 0
    for z in L:
      x = a[z]; S = [('会心', max(x['cr'][0], x['cd'][0]), max(y['cr'][0], y['cd'][0])), ('攻撃力%', x['atkp'][0], y['atkp'][0]), ('熟知', x['em'][0], y['em'][0])]; ok += sum(G(p) == G(q) for _, p, q in S); n += 3
      print('  ', *z, {k: x[k][0] for k in ('cr', 'cd', 'atkp', 'em')}, *(f'{q}が違う' for q, p, r in S if G(p) != G(r)))
    print(f'   段の一致 {ok}/{n}')
