# 検算のページ（src/check/check.html）を組み立てる。build_pages.py が呼ぶ。試作。キャラは src/check/chars.csv にある子だけ。
#   使い方：python3 tools/build_check.py <出力の index.html>            … 公開ページ用（_site/theater/check/）
#           python3 tools/build_check.py <出力の .html> --single        … 1ファイルだけで動く版（試作を見てもらうとき用）
#   src/check/chars.csv    … キャラの一覧（アイコン・元素・画面に最初に出す例の値）
#   src/check/scope.csv    … 何を入れて何を入れないかの決まり（全キャラ共通）。「型ごと＝要」の区分は、どのキャラも1行以上書く（無ければ「外す」と理由を書く）
#   src/check/premises.csv … キャラごとの前提の軸と選択肢。略を軸の順につなぐと、型の名前になる
#   src/check/terms.csv    … 1行に1項。条件は「軸=選択肢|選択肢;軸=選択肢」。凸は「凸>=2」（2凸以上）で、1〜6凸を必ず全部書く
#   書き忘れ・知らない区分・tools/types_def.py の式との食い違いがあると、ここで止まる
import base64, csv, itertools, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build_types as B, types_def as D
rd = lambda *p: open(os.path.join(ROOT, *p), encoding='utf-8-sig').read()
SOURCES = {
  'KQM標準': 'https://compendium.keqingmains.com/',
  'KQM資料集・綾華': 'https://library.keqingmains.com/characters/cryo/kamisato-ayaka',
  'KQMガイド・綾華': 'https://keqingmains.com/q/ayaka-quickguide/',
  'KQM資料集・一斗': 'https://library.keqingmains.com/characters/geo/arataki-itto',
  'KQMガイド・一斗': 'https://keqingmains.com/q/itto-quickguide/',
  'KQM資料集・スカーク': 'https://library.keqingmains.com/characters/cryo/skirk',
  'KQMガイド・スカーク': 'https://keqingmains.com/q/skirk-quickguide/',
  'genshin-db': 'https://www.npmjs.com/package/genshin-db',
}
load = lambda n: list(csv.DictReader(rd('src', 'check', n).splitlines()))
chars, rows, prem, scope = load('chars.csv'), load('terms.csv'), load('premises.csv'), load('scope.csv')
KOU = {'掛け算', '敵の防御ダウン', '戻るエネルギー', '基礎防御力', '防御力%', '防御力→攻撃力', '防御力→ダメージ', '基礎攻撃力', '攻撃力%', 'ダメージバフ', '会心率', '会心ダメージ', 'チャージ'}
for r in rows + prem:
  assert not r['出どころ'] or r['出どころ'] in SOURCES, f'出どころが分からない：{r}'
  r['値'] = float(r['値']) if r['値'] else None
TOTU = ['無凸'] + [f'{i}凸' for i in range(1, 7)]
def cond(c):   # 「凸>=2」は、2凸以上の選択肢を並べたものとみなす
  return [('凸', TOTU[int(x[3:]):]) if x.startswith('凸>=') else (x.split('=')[0], x.split('=')[1].split('|')) for x in c.split(';')] if c else []
hit = lambda r, on: all(on[k] in v for k, v in cond(r['条件']))
for CHAR in (c['キャラ'] for c in chars):
  aya, axes = [r for r in rows if r['キャラ'] == CHAR], {}
  for r in prem:
    if r['キャラ'] in (CHAR, '共通'): axes.setdefault(r['軸'], []).append(r)
  for k, o in axes.items(): assert sum(bool(r['既定']) for r in o) == 1, f'既定は1つだけ：{k}'
  for r in aya + [dict(r, 条件=r['出す条件']) for o in axes.values() for r in o]:
    for k, v in cond(r['条件']): assert all(x in [o['選択肢'] for o in axes[k]] for x in v), f'知らない条件：{r}'
  for r in aya:
    if r['区分'] == '倍率': continue
    assert r['区分'] in {s['区分'] for s in scope} and r['扱い'] in ('いつも', '条件', '外す'), f'知らない区分・扱い：{r}'
    assert (r['項'] in KOU and r['値'] is not None) if r['扱い'] != '外す' else r['説明'], f'項か値か理由がない：{r}'
  for s in scope:
    if not s['型ごと']: continue
    for w in axes['武器']:
      assert any(r['区分'] == s['区分'] and all(k != '武器' or w['選択肢'] in v for k, v in cond(r['条件'])) for r in aya), f'書き忘れ：{CHAR}・{w["選択肢"]}・{s["区分"]}'
  for i in range(1, 7): assert any(r['区分'] == '凸の効果' and r['条件'].split(';')[0] == f'凸>={i}' for r in aya), f'書き忘れ：{CHAR}・{i}凸'
  add = lambda kou, on: sum(r['値'] for r in aya if r['項'] == kou and r['扱い'] != '外す' and hit(r, on))
  if not any(t['char'] == CHAR for t in D.T): print(f'{CHAR}：types_def.py に型がないので、式どうしの照合はしていない')
  for t in (t for t in D.T if t['char'] == CHAR):
    on = {k: next(r['選択肢'] for r in o if r['既定']) for k, o in axes.items()} | {'武器': t['weapon']}
    for o in axes['敵・編成']:   # 型の名前に「凍結」のような選択肢の名前があれば、その前提にそろえる
      if o['選択肢'] in t['name']: on['敵・編成'] = o['選択肢']
    assert t['set'] == on['4セット'], f'セットが違う：{CHAR}'
    for cr, cd, atk, er in itertools.product((0, 3, 9), (0, 6), (0, 5), (0, 4)):
      n = dict(cr=cr, cd=cd, atkp=atk, er=er)
      a = t['f'](B.state(t, ('atkp', 'ele', 'cr'), n))
      b = ((add('基礎攻撃力', on)) * (1.466 + add('攻撃力%', on) / 100 + atk * B.ROLL['atkp']) + 311) * (1 + add('ダメージバフ', on) / 100 + .466) * (1 + min(1, add('会心率', on) / 100 + .311 + cr * B.ROLL['cr']) * (add('会心ダメージ', on) / 100 + cd * B.ROLL['cd']))
      assert abs(a / b - 1) < 1e-3, f'terms.csv と types_def.py が食い違う：{CHAR}・{t["name"]} {n} {a:.1f} {b:.1f}'
s = rd('src', 'check', 'check.html')
single = '--single' in sys.argv
for c in chars:
  f = f'icons/{c["アイコン"]}.webp'
  c['face'] = 'data:image/webp;base64,' + base64.b64encode(open(os.path.join(ROOT, 'src', f), 'rb').read()).decode() if single else '../../' + f
js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
for k, v in (('/*__CHARS__*/[]', js(chars)), ('/*__TERMS__*/[]', js(rows)), ('/*__PREMISES__*/[]', js(prem)), ('/*__SCOPE__*/[]', js(scope)), ('/*__SOURCES__*/{}', js(SOURCES))):
  assert s.count(k) == 1, k
  s = s.replace(k, v)
if single: s = s.replace('<!--site-->', '<!--').replace('<!--/site-->', '-->')
os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write(s)
print('wrote', sys.argv[1], len(s))
