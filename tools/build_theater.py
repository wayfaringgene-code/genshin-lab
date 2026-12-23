# 幻想シアターのページ（src/theater/index.html）を組み立てる。build_pages.py が呼ぶ。
# 使い方: python3 tools/build_theater.py <組み立て済みのカードの index.html> <出力の index.html>
#   - セット・メインOPの表（builds.csv）、キャラ名・セット名、アイコンの表は、組み立て済みのカードに入っている1行をそのまま使う（二重に作らない）
#   - 月ごとの指定元素・開幕キャスト・特別招待は src/theater/season.json（毎月ここだけ直す）
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
rd = lambda *p: open(os.path.join(*p), encoding='utf-8').read()

card, dst = rd(sys.argv[1]), sys.argv[2]
m = re.search(r'^var (GOOD_NAMES=\{.*\}, BUILDS=\{.*\}, ICONS=\{[^}]*\}, RELICS=\{[^}]*\});$', card.replace('\r', ''), re.M | re.S)
assert m, 'カードの中に、キャラ・セットの表が見つからない'
season, elems = json.loads(rd(SRC, 'theater', 'season.json')), json.loads(rd(SRC, 'theater', 'elements.json'))
known = set(re.findall(r'"([^"]+)": \{"eff"', m.group(1)))
bad = [n for n in season['opening'] + season['special'] if n not in known]
assert not bad, 'season.json のキャラ名が builds.csv にない：' + '・'.join(bad)
assert set(season['elements']) <= set('炎水風雷草氷岩'), season['elements']
port = {v['name']: v['file'] for v in json.loads(rd(SRC, 'portraits', 'portraits.json')).values() if v.get('file')}
s = rd(SRC, 'theater', 'index.html')
dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
for key, val in (('/*__TABLES__*/', 'const ' + m.group(1) + ';'), ('/*__SEASON__*/{}', dump(season)), ('/*__ELEMENTS__*/{}', dump(elems)), ('/*__PORTRAITS__*/{}', dump(port))):
    assert s.count(key) == 1, key
    s = s.replace(key, val)
os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('wrote', dst, len(s))
