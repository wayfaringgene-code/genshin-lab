#!/usr/bin/env python3
# 型と基準の表（src/types.csv）を作る。式と前提は tools/types_def.py。
#   使い方：python3 tools/build_types.py          … 計算して src/types.csv を書き直す（「使う」の列は残す）
#           python3 tools/build_types.py --check  … 書き直さず、表が定義と合っているかだけ見る（違えば終了コード1）
# 計算の決まり：お手本は KQM標準（版3.0.0）。サブOPは全部で40回＝10種類に2回ずつ＋自由な20回、伸びは平均。1種類に足せるのは「メインOPが違う部位の数×2回」まで。
#   「お手本のメインOP」は計算でいちばん良かったもの（差が2%以内のものも）。すすめるメインOPの表は src/eff_draft.csv の1つだけ
#   必要チャージ（src/er_kqm.csv）を先に満たし、残りを f がいちばん大きくなるように配る。味方のバフは入れない
import csv, io, itertools, math, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import types_def as D

ROOT = Path(__file__).resolve().parent.parent
CSV, BUILDS = ROOT / 'src' / 'types.csv', ROOT / 'src' / 'builds.csv'
ROLL = dict(cr=.0331, cd=.0662, atkp=.0496, hpp=.0496, defp=.0620, em=19.82, er=.0551, fatk=16.54, fdef=19.68, fhp=253.94)
MAIN = dict(cr=.311, cd=.622, atkp=.466, hpp=.466, defp=.583, em=186.5, er=.518, ele=.466, ele2=.466, phys=.583, heal=.359)
NAME = dict(cr='会心率', cd='会心ダメージ', atkp='攻撃力%', hpp='HP%', defp='防御力%', em='元素熟知', er='元素チャージ効率', phys='物理ダメージ', heal='治癒効果', ele2='味方の元素ダメージ')
COLS = ['キャラ', '型', '使う', '役割', '判定', '使えるセット', '武器', '必要チャージ', 'お手本のメインOP', 'お手本', '同じ基準でよい型', '頭打ち', '注意', '出典']
NEED = {r['キャラ']: r['必要チャージ'] for r in csv.DictReader((ROOT / 'src' / 'er_kqm.csv').open(encoding='utf-8'))}

def need_er(t):
  if t.get('need') is not None: return t['need'] or None      # この型だけの値（tools/types_def.py）
  v = NEED.get(t['char'], 'なし')
  return None if v == 'なし' else int(v) / 100

def judge(t):
  """何で判定するか。アタッカーは火力、サポートはバフや回復の元になる値。それも聖遺物で変わらない子はセットだけ"""
  return '火力' if t['eff'] is None else t['eff'] or 'セットだけ'

def state(t, mains, n, buff=True):
  s = D.S(cr=.05, cd=.50, er=1.0, **t['base'])
  for d in (t['show'],) + ((t['buff'],) if buff else ()):
    for k, v in d.items(): s[k] = s.get(k, 0) + v
  for m in mains: s[m] = s.get(m, 0) + MAIN[m]
  for k, v in n.items(): s[k] = s.get(k, 0) + v * ROLL[k]
  return s

_MEMO = {}
def solve(t, mains=None):
  """solve_ の答え。types_def.py の型は、同じ計算をくり返さないよう覚えておく（武器を替えた型などは、そのつど計算）"""
  if mains or not any(t is x for x in D.T): return solve_(t, mains)
  if id(t) not in _MEMO: _MEMO[id(t)] = solve_(t)
  r = _MEMO[id(t)]; return r and (r[0], r[1], dict(r[2]))

def solve_(t, mains=None):
  """いちばん良い (値, メインOP, サブOPの回数)。回数は固定の2回も含む。mains を渡せばその組み合わせだけ"""
  need, best, free = need_er(t), None, [x for x in t['st'] if x != 'er']
  for m in ([mains] if mains else itertools.product(t['sa'], t['go'], t['ci'])):
    cap = lambda k: 2 * (5 - sum(x == k for x in m))
    e = max(0, math.ceil((need - state(t, m, dict.fromkeys(ROLL, 2), False)['er']) / ROLL['er'] - 1e-9)) if need else 0   # 必要量はキャラ画面の値で見る（戦闘中だけの分は数えない）
    for er in range(e, cap('er') + 1) if 'er' in t['st'] else [e] if e <= cap('er') else []:
      for c in itertools.product(*[range(cap(k) + 1) for k in free]):
        if sum(c) != min(20 - er, sum(map(cap, free))): continue                                # 効く行が少ない型は、入りきる回数まで
        n = {k: 2 + dict(zip(free, c), er=er).get(k, 0) for k in ROLL}
        v = t['f'](state(t, m, n))
        if best is None or v > best[0] + 1e-12: best = (v, m, n)
  return best

def screen(t, m, n):
  """キャラ画面の値"""
  s, b = state(t, m, n, False), t['base']
  out, used = [], set(t['st']) | set(m)
  if 'cr' in t['st'] and 'cd' in t['st']: out += [f'会心率{s.cr*100:.0f}', f'会心ダメ{s.cd*100:.0f}']
  most = lambda k, up, v: min(v, math.ceil(t['cap'][1] - up)) if t['role'] == D.SUP and t['cap'] and t['cap'][0].startswith(k) else v
  if 'ba' in b: out.append(f"攻撃力{most('攻撃力', t['buff'].get('atkp', 0) * s.ba, s.atk()):.0f}")
  if 'bd' in b: out.append(f"防御力{most('防御力', t['buff'].get('defp', 0) * s.bd, s.defe()):.0f}")
  if 'bh' in b and 'hpp' in used: out.append(f'HP{s.hp():.0f}')
  if 'em' in used and s.em: out.append(f'熟知{s.em:.0f}')
  if need_er(t) or 'er' in t['st']: out.append(f'チャージ{s.er*100:.0f}')
  return '・'.join(out)

def run(i):
  t = D.T[i]
  r = solve(t)
  alt = {}                                                    # 同じキャラのほかの型の装備で、この型の何%出るか
  for j, u in enumerate(D.T):
    if j != i and u['char'] == t['char'] and u['set'] == t['set']:
      q = solve(u)
      nd, s = need_er(t), state(t, q[1], q[2], False)
      alt[u['name']] = t['f'](state(t, q[1], q[2])) / r[0] if not nd or s['er'] >= nd - .001 else 0
  near = {}
  for slot, opts in (('冠', t['ci']), ('砂', t['sa']), ('杯', t['go'])):   # 差が2%以内のメインOPも挙げる
    k = {'砂': 0, '杯': 1, '冠': 2}[slot]; best = r; ok = [best[1][k]]
    for o in opts:
      if o == best[1][k]: continue
      m = tuple(o if x == k else best[1][x] for x in range(3)); q = solve(t, m)
      if q and q[0] >= .98 * best[0]: ok.append(o)
    near[slot] = ok
  return i, r, alt, near

def table():
  old = {}
  if CSV.exists():
    for x in csv.DictReader(CSV.open(encoding='utf-8-sig')): old[(x['キャラ'], x['型'])] = x['使う']
  import json
  el = json.loads((ROOT / 'src' / 'theater' / 'elements.json').read_text(encoding='utf-8'))
  names = {r['キャラ'] for r in csv.DictReader(BUILDS.open(encoding='utf-8-sig'))}
  with ProcessPoolExecutor() as ex: res = {i: x for i, *x in ex.map(run, range(len(D.T)))}
  rows = []
  for i, t in enumerate(D.T):
    if t['char'] not in names: sys.exit(f'{t["char"]} が builds.csv にありません')
    r, alt, near = res[i]; nm = lambda x: el[t['char']] + '元素ダメージ' if x == 'ele' else NAME[x]
    if not r: sys.exit(f'{t["char"]}：{t["name"]} は必要なチャージ効率に届く組み合わせがありません')
    nd = need_er(t)
    rows.append({'キャラ': t['char'], '型': t['name'], '使う': old.get((t['char'], t['name']), ''), '役割': t['role'], '判定': judge(t), '使えるセット': t['set'], '武器': t['weapon'],
      '必要チャージ': f'{nd*100:.0f}' if nd else '', 'お手本のメインOP': '／'.join('・'.join(nm(x) for x in near[k]) for k in ('砂', '杯', '冠')),
      'お手本': screen(t, r[1], r[2]), '同じ基準でよい型': '・'.join(k for k, v in alt.items() if v >= .97),
      '頭打ち': (f'{t["cap"][0]}{t["cap"][1]*100:.0f}%' if t['cap'][1] < 10 else f'{t["cap"][0]}{t["cap"][1]}') if t['cap'] else '', '注意': t['memo'],
      '出典': t['src'] if not t['src'].endswith('None') else ''})
  f = io.StringIO(); w = csv.DictWriter(f, COLS, lineterminator='\n'); w.writeheader(); w.writerows(rows)
  return f.getvalue(), rows

if __name__ == '__main__':
  s, rows = table()
  if '--check' in sys.argv:
    ok = CSV.exists() and CSV.read_text(encoding='utf-8') == s
    print('types.csv は定義と合っています' if ok else 'types.csv が古いです。python3 tools/build_types.py で作り直してください'); sys.exit(0 if ok else 1)
  CSV.write_text(s, encoding='utf-8'); print(f'wrote {CSV.relative_to(ROOT)}：{len({r["キャラ"] for r in rows})}人・{len(rows)}型')
