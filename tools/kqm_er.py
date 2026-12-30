#!/usr/bin/env python3
# KQMのキャラ別ガイドの「ER Requirements」を読み、必要チャージの候補を出す。表は src/er_kqm.csv（決まりは docs/ER_KQM.md）
#   使い方：python3 tools/kqm_er.py              … 表にある全員を読み直し、候補が表とずれた子と、行を人が選んだ子を並べる
#           python3 tools/kqm_er.py mavuika Fav  … 表にない子。ガイドの名前と、武器の行を選ぶ語（省略可）。表の中身も全部出す
#   行の選び方：同じ元素の味方がもう1人・無凸・型の武器 → 残った幅のまん中を5%きざみ。書き込みはしない（1つに絞れない子は人が選んで「当てた行」に書く）
#   サポートの表（src/theater/er_kqm.json。画面にそのまま出す日本語の写し）の数字が、いまのガイドと同じかも見る
#           python3 tools/kqm_er.py --max [HTMLを置いたフォルダ]  … 全員の表の「いちばん重い条件」を抜いて src/theater/er_max.json を書き直す（フォルダがあれば、そこの <ガイドの名前>.html を読む）
#   KQMに迷惑をかけないよう、1ページずつ1.5秒あけて読む。動かすのはゲームの更新ごとに1回で足りる。公開ページからは読みに行かない
import csv, json, re, sys, time, urllib.request
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
CSV = Path(__file__).resolve().parent.parent / 'src' / 'er_kqm.csv'
TABLES = CSV.parent / 'theater' / 'er_kqm.json'
UA = 'er-table-check/1.0 (run by hand, one page at a time)'
_last = [0.0]

class P(HTMLParser):
  def __init__(s): super().__init__(); s.out=[]; s.buf=''; s.t=None; s.c=None; s.skip=0
  def flush(s):
    x=re.sub(r'\s+',' ',s.buf).strip(); s.buf=''
    if x: s.out.append(x)
  def handle_starttag(s,t,a):
    a=dict(a)
    if t in('script','style','svg'): s.skip+=1
    if t=='table': s.flush(); s.t=[]
    elif t=='tr' and s.t is not None: s.t.append([])
    elif t in('td','th') and s.t is not None: s.c=''; s.at=(int(a.get('colspan') or 1),int(a.get('rowspan') or 1))
    elif t in('p','li','h1','h2','h3','h4','h5','h6','div','summary') and s.t is None: s.flush()
    elif t=='br' and s.c is not None: s.c+=' / '
  def handle_endtag(s,t):
    if t in('script','style','svg'): s.skip-=1
    if t in('td','th') and s.c is not None and s.t: s.t[-1].append((re.sub(r'\s+',' ',s.c).strip(),*s.at)); s.c=None
    elif t=='table' and s.t is not None:
      g={}
      for r,row in enumerate(s.t):
        c=0
        for tx,cs,rs in row:
          while (r,c) in g: c+=1
          for i in range(rs):
            for j in range(cs): g[r+i,c+j]=tx
          c+=cs
      if g:
        R=max(k[0] for k in g)+1; C=max(k[1] for k in g)+1
        s.out.append(('T',[' | '.join(g.get((r,c),'') for c in range(C)) for r in range(R)]))
      s.t=None
    elif t in('p','li','h1','h2','h3','h4','h5','h6','div','summary') and s.t is None: s.flush()
  def handle_data(s,d):
    if s.skip>0: return
    if s.c is not None: s.c+=d
    elif s.t is None: s.buf+=d

NO = r'effectively nonexistent|should not seek out ER|not worth building ER|practically negligible|generally not recommended to burst|can forgo using'
def rng(x):
  m = re.search(r'(\d{3}) ?%? ?[–-] ?(\d{3})', x) or re.search(r'(\d{3})() ?%', x)
  return (int(m[1]), int(m[2] or m[1])) if m else None

NO_MAX = {'ネフェル': '表が「元素爆発は1周おき」の条件しか載せていないので、いちばん重い条件とは言えない'}
def heavy(out):
  """いちばん重い条件（表の中でいちばん大きい数字, 「以上」と書いてあるか）。表がなければ None。文の中の数字は拾わない"""
  best = None
  for i in [i for i, x in enumerate(out) if isinstance(x, str) and len(x) < 60 and re.search(r'(ER|Energy Recharge) (Requirement|Req|Recommend)', x)]:
    for x in out[i:i + 25]:
      if isinstance(x, str):
        if re.match(r'(Artifact Stats|Artifacts?$|Artifact Sets|Stat Priority|Weapons$)', x): break
        continue
      if any('Sands' in r for r in x[1][:2]): break
      for c in (c for r in x[1] for c in r.split(' | ') if 'Particles' not in c and 'less' not in c):
        for m in re.finditer(r'(?<![\d.])([1-4]\d\d) ?(%\+?|\+)', c):
          v = (int(m[1]), '+' in m[2] or bool(re.search(r'[>≥] ?$', c[:m.start()])))
          if best is None or v > best: best = v
  return best if best and best[0] > 100 else None      # 100%だけの表は「盛らなくてよい」の意味（バーバラ）

def write_max(folder=None):
  slugs = {r['キャラ']: r['ガイド'] for r in csv.DictReader((CSV.parent / 'eff_draft.csv').open(encoding='utf-8')) if r['ガイド']}
  out, none = {}, []
  for n, slug in slugs.items():
    p = P()
    if folder: p.feed((Path(folder) / f'{slug}.html').read_text(encoding='utf-8'))
    else: p.feed(fetch(slug))
    ver = next((x for x in p.out if isinstance(x, str) and x.startswith('Updated for')), '')
    ver = re.sub(r'^Updated for (Version )?', '', ver).strip(' .').translate({0x201c: None, 0x201d: None}); v = None if n in NO_MAX else heavy(p.out)
    if v: out[n] = [v[0], int(v[1]), slug, ver]
    else: none.append(n)
  f = TABLES.parent / 'er_max.json'
  f.write_text('{\n' + ',\n'.join(f'{json.dumps(n, ensure_ascii=False)}:{json.dumps(v, ensure_ascii=False)}' for n, v in out.items()) + '\n}\n', encoding='utf-8', newline='\n')
  print(f'{len(out)}人を書いた。書かない子（表がない・盛らなくてよい・NO_MAX）：' + '・'.join(none))

def fetch(slug):
  time.sleep(max(0, _last[0] + 1.5 - time.time())); _last[0] = time.time()
  return urllib.request.urlopen(urllib.request.Request(f'https://keqingmains.com/q/{slug}-quickguide/', headers={'User-Agent': UA}), timeout=40).read().decode('utf-8')

def guide(slug):
  """(ガイドの版, 文章, 表)"""
  p = P(); p.feed(fetch(slug)); o, txt, tables = p.out, [], []
  ver = next((x for x in o if isinstance(x, str) and x.startswith('Updated for')), '?')
  at = [i for i, x in enumerate(o) if isinstance(x, str) and x.startswith('ER Requirements') and len(x) < 60]
  if not at: raise ValueError('ER Requirements の節がない')
  for x in o[at[-1]:at[-1] + 40]:
    if isinstance(x, str):
      if re.match(r'(Artifact Stats|Artifacts?$|Artifact Sets|Stat Priority|Weapons$)', x): break
      txt.append(x)
    elif any('Sands' in r for r in x[1][:2]): break
    else: tables.append((txt[-1] if txt else '', [r.split(' | ') for r in x[1]]))
  return ver, txt, tables

def pick(txt, tables, weapon=''):
  """(候補の値 か 'なし' か None, 残った行)"""
  if re.search(NO, ' '.join(txt), re.I): return 'なし', []
  cells = []
  for cap, g in tables:
    head = next((r for r in g if not any(map(rng, r))), [])
    for r in g:
      for j, x in enumerate(r):
        if rng(x): cells.append((cap + ' / ' + ' '.join(y for y in r if not rng(y)), head[j] if j < len(head) else '', rng(x)))
  keep = lambda L, f: [x for x in L if f(' '.join(x[:2]))] or L
  L = keep(cells, lambda t: re.search(r'Double (?!Electro / with)|\+1 \w+ Teammate|1 Pyro Teammate|With Raiden|other Electro\b(?! ch)', t, re.I))
  L = keep(L, lambda t: re.search(r'\bC0', t) or not re.search(r'\bC[1-6]\b|(?<!Pre-)(?<!pre-)\bC6|Constellation 1', t))
  L = keep(L, (lambda t: re.search(weapon, t, re.I)) if weapon else (lambda t: not re.search(r'Favonius|\bFav\b|Sacrificial|Amber|Thundering Fury', t, re.I)))
  L = keep(L, lambda t: not re.search(r'Solo|Triple|\+[02] |[02] Pyro', t))
  if not L: return None, []
  lo, hi = min(x[2][0] for x in L), max(x[2][1] for x in L)
  return 5 * int((lo + hi) / 10 + .5), L

if __name__ == '__main__':
  if sys.argv[1:2] == ['--max']: write_max(*sys.argv[2:3]); sys.exit()
  if len(sys.argv) > 1:
    ver, txt, tables = guide(sys.argv[1]); v, L = pick(txt, tables, sys.argv[2] if len(sys.argv) > 2 else '')
    print(ver, *txt, *(' | '.join(r) for _, g in tables for r in g), '', f'候補：{v}', *L, sep='\n'); sys.exit()
  rows = list(csv.DictReader(CSV.open(encoding='utf-8')))
  pages = {}
  def one(r):
    try: ver, txt, tables = pages[r['ガイド']] = guide(r['ガイド']); return ver, *pick(txt, tables, r['絞る語'])
    except Exception as e: return f'読めない：{e}', None, []
  got, bad = [one(r) for r in rows], 0
  for r, (ver, v, L) in zip(rows, got):
    same = str(v) == r['必要チャージ']
    if not re.search(re.escape(r['ガイドの版']) + r'\b', ver): print(f"{r['キャラ']}：ガイドの版が変わった（表 {r['ガイドの版']}、いま {ver}）"); bad += 1
    if r['決め方'] == '人': print(f"{r['キャラ']}：人が選んだ（表 {r['必要チャージ']}＝{r['当てた行']}。機械の候補 {v}、残った行 {len(L)}）")
    elif not same: print(f"{r['キャラ']}：候補が違う（表 {r['必要チャージ']}、機械 {v}）{[x[2] for x in L]}"); bad += 1
  # 画面に出す写し：数字の組が、ガイドの表と同じか（並べ替えは問わない。見出しの「100% Particles」は数えない）
  copy = json.loads(TABLES.read_text(encoding='utf-8'))
  for n, d in copy.items():
    if not d['slug']: continue      # ガイドがない子
    try: ver, _, tables = pages.get(d['slug']) or guide(d['slug'])
    except Exception as e: print(f'{n}：読めない：{e}'); bad += 1; continue
    a = Counter(rng(x) for _, g in tables for r in g for j, x in enumerate(r) if rng(x) and 'Particles' not in x and j != d.get('skip'))
    b = Counter(rng(x.replace('〜', '–')) for t in d['tables'] for r in t['rows'] for x in r[1:] if rng(x.replace('〜', '–')))
    if a != b: print(f'{n}：写しの数字が違う（ガイドだけ {list((a - b).elements())}、写しだけ {list((b - a).elements())}）'); bad += 1
    if not re.search(re.escape(d['ver']) + r'\b', ver): print(f"{n}：写しの版が古い（写し {d['ver']}、いま {ver}）"); bad += 1
  print(f'{len(rows)}人とサポートの写し{len(copy)}人を確認。見直しがいる項目 {bad}')
