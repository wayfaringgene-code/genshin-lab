# 検算のページ（src/theater/check.html）を組み立てる。build_pages.py が呼ぶ。試作で、いまは神里綾華だけ。
#   使い方：python3 tools/build_check.py <出力の index.html>            … 公開ページ用（_site/theater/check/）
#           python3 tools/build_check.py <出力の .html> --single        … 1ファイルだけで動く版（試作を見てもらうとき用）
#   値は src/terms.csv（1行に1項）だけに置く。tools/types_def.py の式と食い違うと、ここで止まる
import base64, csv, itertools, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build_types as B, types_def as D
rd = lambda *p: open(os.path.join(ROOT, *p), encoding='utf-8-sig').read()
SOURCES = {
  'KQM標準': 'https://compendium.keqingmains.com/',
  'KQM資料集・綾華': 'https://library.keqingmains.com/characters/cryo/kamisato-ayaka',
  'KQMガイド・綾華': 'https://keqingmains.com/q/ayaka-quickguide/',
  'genshin-db': 'https://www.npmjs.com/package/genshin-db',
}
rows = list(csv.DictReader(rd('src', 'terms.csv').splitlines()))
for r in rows:
  assert not r['出どころ'] or r['出どころ'] in SOURCES, f'出どころが分からない：{r}'
  r['値'] = float(r['値']) if r['値'] else None
aya = [r for r in rows if r['キャラ'] == '神里綾華']
add = lambda kou, on: sum(r['値'] for r in aya if r['項'] == kou and (not r['条件'] or r['条件'] in on))
for t in (t for t in D.T if t['char'] == '神里綾華'):
  on = {'巴紋1', '巴紋2', '巴紋3', '固有', '氷'} | ({'凍結'} if t['name'].endswith('凍結') else set())
  for cr, cd, atk, er in itertools.product((0, 3, 9), (0, 6), (0, 5), (0, 4)):
    n = dict(cr=cr, cd=cd, atkp=atk, er=er)
    a = t['f'](B.state(t, ('atkp', 'ele', 'cr'), n))
    b = ((add('基礎攻撃力', on)) * (1.466 + atk * B.ROLL['atkp']) + 311) * (1 + add('ダメージバフ', on) / 100 + .466) * (1 + min(1, add('会心率', on) / 100 + .311 + cr * B.ROLL['cr']) * (add('会心ダメージ', on) / 100 + cd * B.ROLL['cd']))
    assert abs(a / b - 1) < 1e-3, f'terms.csv と types_def.py が食い違う：{t["name"]} {n} {a:.1f} {b:.1f}'
s = rd('src', 'theater', 'check.html')
single = '--single' in sys.argv
face = 'data:image/webp;base64,' + base64.b64encode(open(os.path.join(ROOT, 'src/icons/Ayaka.webp'), 'rb').read()).decode() if single else '../../icons/Ayaka.webp'
js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
for k, v in (('/*__TERMS__*/[]', js(rows)), ('/*__SOURCES__*/{}', js(SOURCES)), ('__FACE__', face)):
  assert s.count(k) == 1, k
  s = s.replace(k, v)
if single: s = s.replace('<!--site-->', '<!--').replace('<!--/site-->', '-->')
os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write(s)
print('wrote', sys.argv[1], len(s))
