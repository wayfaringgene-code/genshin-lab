# 幻想シアターのページ（src/theater/index.html）を組み立てる。build_pages.py が呼ぶ。
# 使い方: python3 tools/build_theater.py <組み立て済みのカードの index.html> <出力の index.html>
#   - セット・メインOPの表（builds.csv）、キャラ名・セット名、アイコンの表は、組み立て済みのカードに入っている1行をそのまま使う（二重に作らない）
#   - 月ごとの指定元素・開幕キャスト・特別招待は src/theater/season.json（毎月ここだけ直す）
#   - 型ごとの基準（KQM標準のお手本）は tools/types_def.py の式と src/types.csv の「使う」から作る。式は JavaScript に機械的に直して埋め込む（二重に書かない）
import ast, csv, hashlib, json, os, re, sys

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
dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

def types_js():
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import build_types as B
    src = [n for n in ast.walk(ast.parse(rd(ROOT, 'tools', 'types_def.py'))) if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 't']
    src.sort(key=lambda n: n.lineno)
    assert len(src) == len(B.D.T)
    use = {(r['キャラ'], r['型']): r['使う'].strip() for r in csv.DictReader(open(os.path.join(SRC, 'types.csv'), encoding='utf-8-sig'))}
    code = dict(cr='CR', cd='CD', atkp='ATK%', hpp='HP%', defp='DEF%', em='EM', er='ER', phys='PHYS', heal='HEAL')
    # 「秘境〇日ぶん」の表（N 日回った装備がKQM標準の何%か）。--no-farm は、その表を作る tools/make_farm.mjs だけが使う
    farm = {} if '--no-farm' in sys.argv else json.loads(rd(SRC, 'theater', 'farm.json'))
    kqm = json.loads(rd(SRC, 'theater', 'er_kqm.json'))
    out = {}
    for t, call in zip(B.D.T, src):
        u = use.get((t['char'], t['name']))
        assert u in ('', '○', '×'), f'src/types.csv：{t["char"]}「{t["name"]}」の「使う」は ○・×・空欄のどれか（行がないときは tools/build_types.py で作り直す）'
        js = re.sub(r'\b(min|max)\(', r'Math.\1(', ast.unparse(next(a for a in call.args if isinstance(a, ast.Lambda)).body))
        assert ' if ' not in js and '**' not in js and '//' not in js, js
        v, m, n = B.solve(t)
        c = lambda x: 'DMG_' + elems[t['char']] if x == 'ele' else code[x]
        d = dict(name=t['name'], sup=int(t['role'] == B.D.SUP), eff=t['eff'] or '', use=u, set=t['set'].replace('＋', '+').split('+'), weapon=t['weapon'], base=t['base'], show=t['show'], buff=t['buff'], need=B.need_er(t) or 0,
                 ok=[[c(x) for x in v] for v in (t['sa'] + t['sa2'], t['go'], t['ci'])], main=[c(x) for x in m], roll={k: round(x * B.ROLL[k], 5) for k, x in n.items()}, st=t['st'])
        d['key'] = hashlib.sha1((dump({k: x for k, x in d.items() if k != 'use'}) + js).encode()).hexdigest()[:8]
        if d['sup']: d['kqm'] = kqm[t['char']]      # KQMのチャージの表の写し。合否には使わず、そのまま見せる
        if farm:
            f = farm['types'].get(t['char'] + '｜' + t['name'], {})
            assert f.get('key') == d['key'], f'src/theater/farm.json が古い：{t["char"]}「{t["name"]}」。node tools/make_farm.mjs で作り直す'
            d['farm'] = f['pct']
        out.setdefault(t['char'], []).append(dump(d)[:-1] + ',"f":s=>' + js + '}')
    return '{' + ','.join(f'{json.dumps(k, ensure_ascii=False)}:[{",".join(v)}]' for k, v in out.items()) + '}'

s = rd(SRC, 'theater', 'index.html')
for key, val in (('/*__TABLES__*/', 'const ' + m.group(1) + ';'), ('/*__SEASON__*/{}', dump(season)), ('/*__ELEMENTS__*/{}', dump(elems)), ('/*__PORTRAITS__*/{}', dump(port)), ('/*__TYPES__*/{}', types_js()), ('/*__CHECK__*/{}', dump({r['キャラ']: r['slug'] for r in csv.DictReader(open(os.path.join(SRC, 'check', 'chars.csv'), encoding='utf-8-sig'))}))):
    assert s.count(key) == 1, key
    s = s.replace(key, val)
os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('wrote', dst, len(s))
