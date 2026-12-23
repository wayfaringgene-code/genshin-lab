#!/usr/bin/env python3
# 型と基準の表（src/types.csv）を作る。式と前提は tools/types_def.py。
#   使い方：python3 tools/build_types.py          … 計算して src/types.csv を書き直す（「使う」の列は残す）
#           python3 tools/build_types.py --check  … 書き直さず、表が定義と合っているかだけ見る（違えば終了コード1）
# 計算の決まり：効くサブOPの強化は平均の伸び。1行に入るのは3回まで、1部位は「5＋効く行の数」回まで。
#   会心を使う型　：「合格」は効くサブOPに合計20回、「理想」は30回（必要なチャージ効率に使う回数も含む）
#   会心を使わない型：「合格」は必要なチャージ効率＋主なサブOP 3回、「理想」は＋6回。効果に上限があるときは、上限に届く値で止める
#   その回数で f がいちばん大きい配分を選ぶ。
import csv, io, itertools, math, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import types_def as D

ROOT = Path(__file__).resolve().parent.parent
CSV, BUILDS = ROOT / 'src' / 'types.csv', ROOT / 'src' / 'builds.csv'
ROLL = dict(cr=.03305, cd=.066125, atkp=.049575, hpp=.049575, defp=.061975, em=19.815, er=.05505)
MAIN = dict(cr=.311, cd=.622, atkp=.466, hpp=.466, defp=.583, em=186.5, er=.518, ele=.466, phys=.583, heal=.359)
NAME = dict(cr='会心率', cd='会心ダメージ', atkp='攻撃力%', hpp='HP%', defp='防御力%', em='元素熟知', er='元素チャージ効率', phys='物理ダメージ', heal='治癒効果')
TIER = dict(合格=20, 理想=30)
PLAIN = {20: 3, 30: 6}   # 会心を使わない型の回数（チャージ効率の分とは別）
COLS = ['キャラ', '型', '使う', '役割', '使えるセット', '武器', '砂', '杯', '冠', '必要チャージ', '合格', '理想', '同じ基準でよい型', '頭打ち', '注意', '出典']
CAP, TEAM = 3, 25
ELEM = {}

def need_er(t):
  if not t['er']: return None
  cost, back, part, bcd, scd, fav = t['er']
  return max(1.0, (cost - back) / (part * bcd / scd * 3 + TEAM + fav))

def state(t, mains, n, buff=True):
  s = D.S(cr=.05, cd=.50, er=1.0, **t['base'])
  for d in (t['show'],) + ((t['buff'],) if buff else ()):
    for k, v in d.items(): s[k] = s.get(k, 0) + v
  for m in mains: s[m] = s.get(m, 0) + MAIN[m]
  for k, v in n.items(): s[k] = s.get(k, 0) + v * ROLL[k]
  return s

def feasible(n, mains, st):
  av = [[x for x in st if x != m][:4] if len(st) <= 4 else [x for x in st if x != m] for m in (None, None) + mains]
  for r in range(1, len(st) + 1):
    for S in itertools.combinations(st, r):
      if sum(n.get(x, 0) for x in S) > sum(min(CAP * min(4, sum(x in S for x in a)), 5 + min(4, len(a))) for a in av): return False
  return True

def solve(t, N, mains=None):
  """いちばん良い (値, メインOP, 配分)。mains を渡せばその組み合わせだけ"""
  need, best = need_er(t), []
  for m in ([mains] if mains else itertools.product(t['sa'], t['go'], t['ci'])):
    free, st = [x for x in t['st'] if x != 'er'], list(t['st'])
    have = state(t, m, {}, False)['er']                       # 必要量はキャラ画面の値で見る（戦闘中だけの分は数えない）
    ne = max(0, math.ceil((need - have) / ROLL['er'] - 1e-9)) if need else 0
    if ne and 'er' not in st: st.append('er')
    ers = range(ne, 16) if 'er' in t['st'] else [ne]
    top = None
    for total in range(N if 'cr' in t['st'] else ne + PLAIN[N], 0, -1):                             # 効く行が少ない型は、入りきる回数まで
      for e in ers:
        for c in itertools.product(*[range(0, 16)] * (len(free) - 1)):
          last = total - e - sum(c)
          if last < 0 or last > 15: continue
          n = dict(zip(free, c + (last,)))
          if e: n['er'] = e
          v = t['f'](state(t, m, n))
          if top and v <= top[0] + 1e-12: continue
          if feasible(n, m, st): top = (v, m, n)
      if top: break
    if top: best.append(top)
  return max(best, key=lambda x: x[0]) if best else None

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
  r = {k: solve(t, N) for k, N in TIER.items()}
  alt = {}                                                    # 同じキャラのほかの型の装備で、この型の何%出るか
  for j, u in enumerate(D.T):
    if j != i and u['char'] == t['char'] and u['set'] == t['set']:
      q = solve(u, TIER['理想'])
      nd, s = need_er(t), state(t, q[1], q[2], False)
      alt[u['name']] = t['f'](state(t, q[1], q[2])) / r['理想'][0] if not nd or s['er'] >= nd - .001 else 0
  near = {}
  for slot, opts in (('冠', t['ci']), ('砂', t['sa']), ('杯', t['go'])):   # 差が2%以内のメインOPも挙げる
    k = {'砂': 0, '杯': 1, '冠': 2}[slot]; best = r['理想']; ok = [best[1][k]]
    for o in opts:
      if o == best[1][k]: continue
      m = tuple(o if x == k else best[1][x] for x in range(3)); q = solve(t, TIER['理想'], m)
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
    if not all(r.values()): sys.exit(f'{t["char"]}：{t["name"]} は必要なチャージ効率に届く組み合わせがありません')
    nd = need_er(t)
    rows.append({'キャラ': t['char'], '型': t['name'], '使う': old.get((t['char'], t['name']), ''), '役割': t['role'], '使えるセット': t['set'], '武器': t['weapon'],
      **{k: '・'.join(nm(x) for x in near[k]) for k in ('砂', '杯', '冠')}, '必要チャージ': f'{nd*100:.0f}' if nd else '',
      **{k: screen(t, r[k][1], r[k][2]) for k in TIER}, '同じ基準でよい型': '・'.join(k for k, v in alt.items() if v >= .97),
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
