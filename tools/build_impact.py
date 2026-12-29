#!/usr/bin/env python3
# サブOPの影響度の表を作る（docs/IMPACT.md）。アタッカー・サブアタッカーだけ。サポートは別に考える
#   使い方：python3 tools/build_impact.py            … src/impact.csv（一覧）と _site/theater/impact/index.html（検算つきのページ）を作る
#           python3 tools/build_impact.py --check    … src/impact.csv が式と合っているかだけ見る（違えば終了コード1）
#   人が直すのは tools/types_def.py（式と前提）・src/sub_kqm.csv（KQMの優先順の写しと検討メモ）・src/builds.csv（有効OP）。ここが作る2つは直さない
# 影響度：お手本の装備から、サブOPを抜いた所・半分の所・そのままの所の3か所で、そのOPを5回ぶん足したときの式の値の伸びを平均し、いちばん伸びるOPを100とする
import ast, csv, html, io, itertools, json, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_types as B
from check_builds import STAT
D, ROOT, SRC = B.D, B.ROOT, B.ROOT / 'src'
OUT, PAGE = SRC / 'impact.csv', ROOT / '_site' / 'theater' / 'impact' / 'index.html'
LINE = 40       # 「有効OP」とみなす線（仮）
NEAR = 10       # KQMの順番とくらべるとき、これより小さい差は同じとみなす
ADD = 5         # 何回ぶん足して測るか
# 味方のバフの条件。ページで切り替える。お手本の装備は変えない（同じ装備で、味方だけが変わったとき）
#   ベネット＝天賦Lv10・1凸・Lv90の西風剣で（基礎攻撃力191＋454）×(100.8%＋20%)≒780。フリーナ＝天賦Lv10でテンション300のとき75%。熟知はナヒーダが最大250、スクロースが50＋本人の20%
COND = [('攻撃力', [('なし', {}), ('炎共鳴 +25%', dict(atkp=.25)), ('ベネット +800', dict(fatk=800)), ('両方', dict(atkp=.25, fatk=800))]),
        ('熟知', [('なし', {}), ('+100', dict(em=100)), ('+200', dict(em=200))]),
        ('与ダメージ', [('なし', {}), ('フリーナ +75%', dict(ele=.75))])]
ALL = [{k: v for _, d in c for k, v in d.items()} for c in itertools.product(*(o for _, o in COND))]      # 24通り
KQ = ALL.index(dict(fatk=800, em=200))      # KQMの優先順（味方のバフ込みで書かれている）とくらべるときの「バフあり」
BIG, MID = 60, 30       # 大中小の線（仮）。24通りの条件で段がいちばん動かない所
OP = dict(cr='会心率', cd='会心ダメージ', atkp='攻撃力%', hpp='HP%', defp='防御力%', em='元素熟知', er='元素チャージ効率')
READ = {'攻撃力': 'atkp', 'HP': 'hpp', '防御力': 'defp', **{v: k for k, v in OP.items()}}      # 実数の書き方も%とみなす
READ.update({a: READ[k] for k, v in STAT.items() for a in v})                                  # builds.csv の別名（「元素チャージ」など）
rows_of = lambda p: list(csv.DictReader(p.open(encoding='utf-8-sig')))

def at(t, m, n, q, more={}, team={}):
  s = B.state(t, m, {k: v * q + more.get(k, 0) for k, v in n.items()})
  for k, v in team.items(): s[k] = s.get(k, 0) + v
  return s

def run(i):
  t = D.T[i]; v, m, n = B.solve(t); out = []
  for team in ALL:
    g = {k: [t['f'](at(t, m, n, q, {k: ADD}, team)) / t['f'](at(t, m, n, q, {}, team)) - 1 for q in (0, .5, 1)] for k in OP}
    avg = {k: sum(x) / 3 for k, x in g.items()}; top = max(avg.values())
    out.append((g, {k: round(100 * x / top) for k, x in avg.items()}))
  return i, m, n, v, out

def grade(v): return '大' if v >= BIG else '中' if v >= MID else '小' if v >= 5 else ''

def grades(xs, kqm):
  """24通りをまとめた大中小。会心率と会心ダメージの差は、いまの配分の偏りで決まるだけなので、高いほうで1つにする。式にないがKQMが挙げているOPは（小）"""
  g = {}
  for k in OP:
    v = [max(x['cr'], x['cd']) if k in ('cr', 'cd') else x[k] for x in xs]; a, b = grade(min(v)), grade(max(v))
    g[k] = (a if a == b else f'{a}〜{b}') if b else '（小）' if OP[k] in order(kqm)[0] else ''
  return g

def order(s):
  """KQMの優先順を [(前, 記号, 後)] に。「会心」は会心率と会心ダメージのうち影響度の高いほう"""
  p = re.split(r'\s*([>≥=])\s*', s) if s else []
  return p[0::2], [(p[i], p[i + 1], p[j]) for i in range(0, len(p) - 1, 2) for j in range(i + 2, len(p), 2)]

def clash(x, kqm):
  val = lambda nm: max(x['cr'], x['cd']) if nm == '会心' else x[READ[nm]]
  names, pairs = order(kqm)
  return [f'{nm}が式に入っていない' for nm in names if val(nm) < 5], [f'{q}が{p}より{val(q) - val(p)}高い' for p, _, q in pairs if val(q) - val(p) > NEAR and val(p) >= 5]

def judge(x, y, eff, kqm):
  """x＝バフなし、y＝バフあり。返すのは（式の見立て, その理由, 表の見立て, その理由）"""
  (no, a), (_, b) = clash(x, kqm), clash(y, kqm)
  f = ('相手なし', []) if not kqm else ('要確認', no + b) if no or b else ('前提の差', a) if a else ('合う', [])
  miss = [k for k in OP if k not in ('er', *eff) and x[k] >= LINE]; over = [k for k in eff if k != 'er' and x[k] < LINE]
  say = lambda k: f'{OP[k]}（影響度{x[k]}、バフありで{y[k]}）'
  return *f, '漏れ？' if miss else '余り？' if over else '合う', [say(k) + 'が表にない' for k in miss] + [say(k) + 'が表にある' for k in over]

def table():
  kq = {(r['キャラ'], r['型']): r for r in rows_of(SRC / 'sub_kqm.csv')}; ver = json.loads((SRC / 'theater' / 'wpn_kqm.json').read_text(encoding='utf-8'))['by']
  eff = {r['キャラ']: [READ[x] for x in r['有効OP'].split('・') if x] for r in rows_of(SRC / 'builds.csv')}
  I = [i for i, t in enumerate(D.T) if t['role'] != D.SUP]
  lost = [f'{D.T[i]["char"]}「{D.T[i]["name"]}」' for i in I if (D.T[i]['char'], D.T[i]['name']) not in kq]
  if lost: sys.exit('src/sub_kqm.csv に行がありません：' + '・'.join(lost))
  with ProcessPoolExecutor() as ex: res = list(ex.map(run, I))
  L = []
  for i, m, n, v, out in res:
    t = D.T[i]; k = kq[(t['char'], t['name'])]; w = ver.get(t['char'], {})
    x, y = out[0][1], out[KQ][1]
    L.append(dict(t=t, i=i, m=m, n=n, v=v, out=out, x=x, y=y, k=k, gr=grades([q for _, q in out], k['KQMの優先順']), ver=w.get('ver', ''), slug=w.get('slug', ''), eff=eff[t['char']], j=judge(x, y, eff[t['char']], k['KQMの優先順'])))
  f = io.StringIO(); w = csv.writer(f, lineterminator='\n')
  w.writerow(['キャラ', '型', *OP.values(), *('バフあり：' + v for v in OP.values()), '大中小', 'いまの有効OP', 'KQMの優先順', 'KQMの版', '式の見立て', '式の理由', '有効OPの表の見立て', '表の理由', '検討メモ'])
  for r in L:
    w.writerow([r['t']['char'], r['t']['name'], *(r['x'][k] for k in OP), *(r['y'][k] for k in OP), '・'.join(('会心' if k == 'cr' else OP[k]) + v for k, v in r['gr'].items() if v and k != 'cd'), '・'.join(OP[k] for k in r['eff']), r['k']['KQMの優先順'], r['ver'] if r['k']['KQMの優先順'] else '',
                r['j'][0], '／'.join(r['j'][1]), r['j'][2], '／'.join(r['j'][3]), r['k']['検討メモ']])
  return f.getvalue(), L

# ───── 検算つきのページ
class Say(ast.NodeVisitor):
  """式を2通りに書く。words＝言葉、nums＝数字を入れた形（× を * にして計算すると式の値になる）"""
  ATTR = dict(cr='会心率', cd='会心ダメージ', em='熟知', er='チャージ', atkp='攻撃力%', ba='基礎攻撃力', ele='元素ダメージ', phys='物理ダメージ', fatk='攻撃力の実数', hpp='HP%', heal='治癒効果')
  PR = {ast.Add: 1, ast.Sub: 1, ast.Mult: 2, ast.Div: 2}
  def __init__(s, st=None): s.st = st
  def num(s, v): return f'{v:.4f}'.rstrip('0').rstrip('.') if .01 <= abs(v) < 100 else f'{v:.6f}'.rstrip('0').rstrip('.') if abs(v) < .01 else f'{v:.1f}'.rstrip('0').rstrip('.')
  def go(s, e, up=0):
    if isinstance(e, ast.BinOp):
      p = s.PR[type(e.op)]; o = {ast.Add: '＋', ast.Sub: '－', ast.Mult: '×', ast.Div: '÷'}[type(e.op)]
      r = f'{s.go(e.left, p)} {o} {s.go(e.right, p + (type(e.op) in (ast.Sub, ast.Div)))}'
      return f'({r})' if p < up else r
    if isinstance(e, ast.Constant): return s.num(e.value)
    if isinstance(e, ast.Attribute): return s.ATTR[e.attr] if s.st is None else s.num(getattr(s.st, e.attr))
    if isinstance(e, ast.Name): return s.num(getattr(D, e.id))
    f = e.func; n = f.attr if isinstance(f, ast.Attribute) else f.id; a = [s.go(x) for x in e.args]; g1 = [s.go(x, 2) for x in e.args]; z = s.st
    if n in ('min', 'max'): return {'min': '小さいほう', 'max': '大きいほう'}[n] + '(' + '、 '.join(a) + ')'
    if n == 'atk': return '攻撃力' if z is None else s.num(z.atk())
    if n == 'crit': return '会心' if z is None else f'(1 ＋ {s.num(min(1, z.cr))} × {s.num(z.cd)})'
    if n == 'dmg': r = ' ＋ '.join(['1', '元素ダメージ' if z is None else s.num(z.ele)] + a); return f'({r})'
    tail = f' ＋ {a[1]}' if len(a) > 1 else ''; h = s.go(e.args[0], 3)
    if n == 'star': return f'(1 ＋ 6 × {h} ÷ (2000 ＋ {a[0]}){tail})'
    if n == 'amp': return f'(1 ＋ 2.78 × {h} ÷ (1400 ＋ {a[0]}){tail})'
    if n == 'agg': return f'{s.num(D.AGG)} × (1 ＋ 5 × {h} ÷ (1200 ＋ {a[0]}){tail})'
    if n == 'base7': return f'(1 ＋ 小さいほう({h} ÷ 100 × 0.007、 0.14))'
    raise ValueError(n)

def calc(x):
  for a, b in (('小さいほう', 'min'), ('大きいほう', 'max'), ('＋', '+'), ('－', '-'), ('×', '*'), ('÷', '/'), ('、', ',')): x = x.replace(a, b)
  return eval(x, {'__builtins__': {}, 'min': min, 'max': max})

def page(L):
  src = [n for n in ast.walk(ast.parse((ROOT / 'tools' / 'types_def.py').read_text(encoding='utf-8'))) if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 't']
  src.sort(key=lambda n: n.lineno); body = [next(a for a in c.args if isinstance(a, ast.Lambda)).body for c in src]
  el = json.loads((SRC / 'theater' / 'elements.json').read_text(encoding='utf-8')); e = html.escape; out = []; DATA, HEADS = [], []
  pct = lambda v: f'{100 * v:.1f}%'
  for r in L:
    t, m, n = r['t'], r['m'], r['n']; st = at(t, m, n, 1); words, nums = Say().go(body[r['i']]), Say(st).go(body[r['i']])
    assert abs(calc(nums) / r['v'] - 1) < .002, f"{t['char']}「{t['name']}」：数字を入れた式 {calc(nums)} が、式の値 {r['v']} と合わない"
    used = [k for k in ('atkp', 'cr', 'cd', 'em', 'er', 'ele', 'phys') if re.search(r'\b%s\b' % k, ast.unparse(body[r['i']])) or k == 'atkp' and '.atk()' in ast.unparse(body[r['i']]) or k in ('cr', 'cd') and '.crit()' in ast.unparse(body[r['i']]) or k == 'ele' and '.dmg(' in ast.unparse(body[r['i']])]
    nm = lambda k: el[t['char']] + '元素ダメージ' if k == 'ele' else B.NAME[k]; f = lambda k, v: ('―' if abs(v) < 1e-9 else f'{v:.0f}' if k == 'em' else pct(v))
    own = dict(cr=.05, cd=.50, er=1.0); rows = ''
    for k in used:
      p = [own.get(k, 0), t['show'].get(k, 0), sum(B.MAIN[k] for x in m if x == k), n.get(k, 0) * B.ROLL.get(k, 0), t['buff'].get(k, 0)]
      assert abs(sum(p) - st.get(k, 0)) < 1e-6
      sub = f(k, p[3]) + (f'<i>{n[k]}回</i>' if p[3] else '')
      rows += f'<tr><th>{nm(k)}</th><td>{f(k, p[0])}</td><td>{f(k, p[1])}</td><td>{f(k, p[2])}</td><td>{sub}</td><td>{f(k, p[4])}</td><td><b>{f(k, st.get(k, 0))}</b></td></tr>'
    atk = f'<p class="n">攻撃力 ＝ 基礎{st.ba:.1f} × (1 ＋ {st.atkp:.3f}) ＋ 羽311 ＋ サブOPの実数{st.fatk:.0f} ＝ <b>{st.atk():.0f}</b></p>' if 'atkp' in used else ''
    ks = [k for k in OP if max(q[k] for _, q in r['out']) >= 1]
    data = [[[k, OP[k], (f'+{100 * ADD * B.ROLL[k]:.1f}%' if k != 'em' else f'+{ADD * B.ROLL[k]:.0f}'), *(f'{100 * z:.1f}' for z in g[k]), f'{100 * sum(g[k]) / 3:.1f}', q[k]] for k in ks] for g, q in r['out']]
    DATA.append([[c[3:] for c in o] for o in data]); HEADS.append([c[:3] for c in data[0]])
    cell = lambda k: f'<span class="c{" on" if k in r["eff"] else ""}" data-o="{k}" data-k="{SHORT.get(k, OP[k])}" data-g="{r["gr"][k]}"></span>'
    j = r['j']; tag = lambda a, c: f'<span class="t {c}">{a}</span>'
    CL = {'合う': 'ok', '前提の差': 'mid', '要確認': 'ng', '相手なし': 'no', '漏れ？': 'mis', '余り？': 'mis'}
    why = lambda a: f'<small>{e("、".join(a))}</small>' if a else ''
    kq = e(r['k']['KQMの優先順']) or '―'
    link = f'<a href="https://keqingmains.com/q/{r["slug"]}-quickguide/" rel="noreferrer" target="_blank">KQMのガイド（{e(r["ver"])}版）</a>' if r['slug'] else ''
    s_ = t['src']; s_ = f'<a href="{e(s_)}" rel="noreferrer" target="_blank">ゲームエイト</a>' if not s_.endswith('None') else ''
    nd = B.need_er(t); say = [('武器', t['weapon'] + '（精錬1）'), ('聖遺物', t['set'] + '／' + '・'.join(nm(x) for x in m)), ('必要チャージ', f'{nd * 100:.0f}%（先に満たす）' if nd else 'とくに決めていない'), ('この式のみなし', t['memo']), ('ガイドの補足', r['k']['ガイドの補足'])]
    out.append(f'''<details class="r" data-f="{CL[j[0]]}" data-e="{CL[j[2]]}"{' data-m' if r['k']['検討メモ'] else ''}><summary><span class="nm"><b>{e(t['char'])}</b><small>{e(t['name'])}</small></span>{''.join(cell(k) for k in SHOW)}<span class="kq"><em>KQM</em>{kq}</span><span class="jd"><span><em>式</em>{tag(j[0], CL[j[0]])}{why(j[1])}</span><span><em>有効OPの表</em>{tag(j[2], CL[j[2]])}{why(j[3])}</span></span></summary>
<div class="in">{f'<p class="memo"><b>検討メモ</b>{e(r["k"]["検討メモ"])}</p>' if r['k']['検討メモ'] else ''}
<h3>式</h3><p class="fx">{e(words)}</p><h3>お手本の数字を入れると（味方のバフなし）</h3><p class="fx">{e(nums)}<br>＝ <b>{r['v']:,.{1 if r['v'] >= 100 else 3}f}</b></p>
<h3>数字の内訳（味方のバフなし）</h3><div class="sc"><table><tr><th></th><th>もとから</th><th>武器・突破・2セット</th><th>メインOP</th><th>サブOP</th><th>戦闘中だけ</th><th>合計</th></tr>{rows}</table></div>{atk}
<h3>サブOPを5回ぶん足したときの、式の値の伸び</h3><p class="n cn"></p><div class="sc"><table class="gr"></table></div>
<h3>前提</h3><dl>{''.join(f'<dt>{a}</dt><dd>{e(b)}</dd>' for a, b in say if b)}</dl><p class="n">{'　'.join(x for x in (link, s_) if x)}</p></div></details>''')
  n = lambda a, k: sum(r['j'][a] == k for r in L)
  h = (ROOT / 'src' / 'theater' / 'impact.html').read_text(encoding='utf-8')
  v = dict(ROWS='\n'.join(out), N=str(len(L)), P=str(len({r['t']['char'] for r in L})), NG=str(n(0, '要確認')), MID=str(n(0, '前提の差')), OK=str(n(0, '合う')), NO=str(n(0, '相手なし')), MIS=str(n(2, '漏れ？') + n(2, '余り？')), MEMO=str(sum(bool(r['k']['検討メモ']) for r in L)), BIG=str(BIG), MID2=str(MID), DATA=json.dumps([HEADS, DATA], ensure_ascii=False, separators=(',', ':')), COND=''.join(f'<span class="g" data-n="{len(o)}"><em>{a}</em>' + ''.join(f'<button data-c="{i}" aria-pressed="{str(not i).lower()}">{b}</button>' for i, (b, _) in enumerate(o)) + '</span>' for a, o in COND), LINE=str(LINE), NEAR=str(NEAR),
           HEAD=''.join(f'<span>{SHORT.get(k, OP[k])}</span>' for k in SHOW))
  for k, x in v.items(): h = h.replace('{{' + k + '}}', x)
  assert '{{' not in h
  PAGE.parent.mkdir(parents=True, exist_ok=True); PAGE.write_text(h, encoding='utf-8')
SHORT = dict(cd='会心ダメ', er='チャージ', em='熟知')
SHOW = ['cr', 'cd', 'atkp', 'em', 'er']      # HP%・防御力%が効くアタッカーは、いまはいない

if __name__ == '__main__':
  s, L = table()
  if '--check' in sys.argv:
    ok = OUT.exists() and OUT.read_text(encoding='utf-8') == s
    print('impact.csv は式と合っています' if ok else 'impact.csv が古いです。python3 tools/build_impact.py で作り直してください'); sys.exit(0 if ok else 1)
  assert all(r['x'][k] < 1 for r in L for k in OP if k not in SHOW), 'HP%・防御力%が効く型が増えた。SHOW に足す'
  OUT.write_text(s, encoding='utf-8'); page(L); print(f'wrote {OUT.relative_to(ROOT)}：{len({r["t"]["char"] for r in L})}人・{len(L)}型')
