#!/usr/bin/env python3
# KQMのキャラ別ガイドの「ER Requirements」を読み、必要チャージの候補を出す。表は src/er_kqm.csv（決まりは docs/ER_KQM.md）
#   使い方：python3 tools/kqm_er.py              … 表にある全員を読み直し、候補が表とずれた子と、行を人が選んだ子を並べる
#           python3 tools/kqm_er.py mavuika Fav  … 表にない子。ガイドの名前と、武器の行を選ぶ語（省略可）。表の中身も全部出す
#   行の選び方：同じ元素の味方がもう1人・無凸・型の武器 → 残った幅のまん中を5%きざみ。書き込みはしない（1つに絞れない子は人が選んで「当てた行」に書く）
import csv, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
CSV = Path(__file__).resolve().parent.parent / 'src' / 'er_kqm.csv'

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

def guide(slug):
  """(ガイドの版, 文章, 表)"""
  h = urllib.request.urlopen(urllib.request.Request(f'https://keqingmains.com/q/{slug}-quickguide/', headers={'User-Agent': 'Mozilla/5.0'}), timeout=40).read().decode('utf-8')
  p = P(); p.feed(h); o, txt, tables = p.out, [], []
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
  if len(sys.argv) > 1:
    ver, txt, tables = guide(sys.argv[1]); v, L = pick(txt, tables, sys.argv[2] if len(sys.argv) > 2 else '')
    print(ver, *txt, *(' | '.join(r) for _, g in tables for r in g), '', f'候補：{v}', *L, sep='\n'); sys.exit()
  rows = list(csv.DictReader(CSV.open(encoding='utf-8')))
  def one(r):
    try: ver, txt, tables = guide(r['ガイド']); return ver, *pick(txt, tables, r['絞る語'])
    except Exception as e: return f'読めない：{e}', None, []
  with ThreadPoolExecutor(4) as ex: got = list(ex.map(one, rows))
  bad = 0
  for r, (ver, v, L) in zip(rows, got):
    same = str(v) == r['必要チャージ']
    if not re.search(re.escape(r['ガイドの版']) + r'\b', ver): print(f"{r['キャラ']}：ガイドの版が変わった（表 {r['ガイドの版']}、いま {ver}）"); bad += 1
    if r['決め方'] == '人': print(f"{r['キャラ']}：人が選んだ（表 {r['必要チャージ']}＝{r['当てた行']}。機械の候補 {v}、残った行 {len(L)}）")
    elif not same: print(f"{r['キャラ']}：候補が違う（表 {r['必要チャージ']}、機械 {v}）{[x[2] for x in L]}"); bad += 1
  print(f'{len(rows)}人を確認。見直しがいる項目 {bad}')
