# 幻想シアターのページ（src/theater/index.html）を組み立てる。build_pages.py が呼ぶ。
# 使い方: python3 tools/build_theater.py <組み立て済みのカードの index.html> <出力の index.html>
#   - セットの表（builds.csv）、キャラ名・セット名、アイコンの表は、組み立て済みのカードに入っている1行をそのまま使う（二重に作らない）
#   - 月ごとの指定元素・開幕キャスト・特別招待は src/theater/season.json（毎月ここだけ直す）
#   - 型ごとの基準（KQM標準のお手本）は tools/types_def.py の式と src/types.csv の「使う」から作る。式は JavaScript に機械的に直して埋め込む（二重に書かない）
import ast, csv, hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
rd = lambda *p: open(os.path.join(*p), encoding='utf-8').read()

card, dst = rd(sys.argv[1]), sys.argv[2]
m = re.search(r'^var (GOOD_NAMES=\{.*\}, BUILDS=\{.*\}, ICONS=\{[^}]*\}, RELICS=\{[^}]*\});$', card.replace('\r', ''), re.M | re.S)
assert m, 'カードの中に、キャラ・セットの表が見つからない'
seasons, elems = json.loads(rd(SRC, 'theater', 'season.json')), json.loads(rd(SRC, 'theater', 'elements.json'))
known = set(re.findall(r'"([^"]+)": \{"eff"', m.group(1)))
bad = [n for q in seasons for n in q['opening'] + q['special'] if n not in known]
assert not bad, 'season.json のキャラ名が builds.csv にない：' + '・'.join(bad)
bad = [q['id'] for q in seasons if len(set(q['opening'])) != 6 or set(q['opening']) & set(q['special'])]
assert not bad, 'season.json の開幕が6人でないか、特別招待と重なっている：' + '・'.join(bad)
assert seasons and all(set(q['elements']) <= set('炎水風雷草氷岩') for q in seasons) and [q['end'] for q in seasons] == sorted({q['end'] for q in seasons}), 'season.json の指定元素か、月の並び（終わる日の早い順）がおかしい'
port = {v['name']: [v['file'], round((v['bb'][0] + v['bb'][2]) / 2, 3), v['bb'][1]] for v in json.loads(rd(SRC, 'portraits', 'portraits.json')).values() if v.get('file')}
dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

# 式を掛け算の部品に分け、部品ごとに名前を付ける（「伸びの出し方」。src/theater/index.html の fxBody）。名前は式の形から決まるので、型を足しても手で書かなくてよい
STAT = dict(atk='攻撃力', defe='防御力', hp='HP', em='元素熟知', er='チャージ', heal='治療効果')
def factors(n):
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mult): return factors(n.left) + factors(n.right)
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) and not re.search(r's\.', ast.unparse(n.right)):
        L = factors(n.left); return L[:-1] + [ast.BinOp(L[-1], ast.Div(), n.right)]
    return [n]
def stats_in(x):      # 出てくるステータス（表示の順）
    return [k for k, r in (('atk', r's\.atk\(|s\.ba\b'), ('defe', r's\.defe\('), ('hp', r's\.hp\('), ('em', r's\.em\b'), ('cr', r's\.crit\('), ('cd', r's\.crit\('), ('ele', r's\.dmg\(|s\.ele\b'), ('ele2', r's\.ele2\b'), ('phys', r's\.phys\b'), ('er', r's\.er\b'), ('heal', r's\.heal\b')) if re.search(r, x)]
def linear(n):        # 攻撃力＋防御力×0.72 のように、ステータスと数の足し算だけなら、そのまま書く
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
        a, b = linear(n.left), linear(n.right); return a and b and a + '＋' + b
    F = factors(n); c, v = 1, []
    for x in F:
        u = ast.unparse(x); m = re.fullmatch(r's\.(atk|defe|hp)\(\)|s\.(em)', u)
        if m: v.append(STAT[m.group(1) or m.group(2)])
        elif re.search(r'[a-z]', re.sub(r'\de-\d', '', u)): return ''
        else: c *= eval(u)
    return '' if len(v) > 1 else (v[0] + (f'×{c:.4g}' if abs(c - 1) > 1e-9 else '') if v else f'{c:,.0f}')
def label(n, el, name):
    x = ast.unparse(n); k = stats_in(x); react = re.search(r'\b(amp|agg|star)\(', x)
    if x.startswith('s.crit('): return '会心（率×ダメージ）' if x == 's.crit()' else '会心（率×ダメージ。元素熟知で増える分も）'
    m = re.fullmatch(r'min\(s\.(\w+)\(\), (\d+)\)', x)
    if m: return f'{STAT[m.group(1)]}（{int(m.group(2)):,}まで）'
    if not react and x != 's.em' and linear(n): return linear(n)
    if x.startswith('base7(') or re.match(r'\(?1 \+ min\(', x): return f'{STAT[k[0]]}による上乗せ'
    if re.search(r'/ \(2000 \+ s\.em\)', x): return f'{name}（元素熟知）'
    dmg = [y for y in (('phys' in k) and '物理ダメージ', ('ele' in k) and f'{el}元素ダメージ', ('ele2' in k) and '味方の元素ダメージ') if y]
    more = [STAT[y] for y in k if y in STAT]
    if not react: return 'と'.join(dmg) + (f'（{"・".join(more)}で増える分も）' if more and dmg else '') if dmg else f'{more[0]}（チャージで増える分も）' if more[1:] == ['チャージ'] else '・'.join(more)
    r = dict(amp='蒸発・溶解', agg='激化', star='星反応' if '星' in name else '月反応')[react.group(1)]
    base = [y for y in more if y != '元素熟知'] if not dmg and not x.startswith('star(') else []
    return 'と'.join(base + dmg + [f'{r}（{"・".join(["元素熟知"] + [y for y in more if y != "元素熟知" and y not in base])}）'])
def parts_js(B, t, body, el, up_js):
    F = [f for f in factors(body) if stats_in(ast.unparse(f))]; L = [label(f, el, t['name']) for f in F]; ns = vars(B.D)
    for a, x in zip(L, F): assert a and not re.search(r'[a-z_]', a), f'部品の名前が付かない：{t["char"]}「{t["name"]}」{ast.unparse(x)} → {a}'
    q = []      # 部品を掛けたものと元の式の比が、ステータスを変えても同じ（＝定数しか落としていない）こと
    for z in (0, 1, 2):
        s = B.D.S(ba=800 + 90 * z, bd=700, bh=12000, atkp=.5 + .2 * z, defp=.4 + .1 * z, hpp=.3 + .2 * z, em=60 + 90 * z, er=1.1 + .2 * z, cr=.5 + .1 * z, cd=1 + .3 * z, ele=.5 + .1 * z, ele2=.4 + .2 * z, phys=.2 * z, heal=.1 * z, fatk=100, fdef=50, fhp=500)
        v = 1
        for x in F: v *= eval(ast.unparse(x), dict(ns, s=s))
        q.append(t['f'](s) / v)
    assert max(q) / min(q) - 1 < 1e-9, f'部品を掛けても元の式にならない：{t["char"]}「{t["name"]}」'
    return dump(stats_in(ast.unparse(body))), '[' + ','.join(f'[{dump(a)},s=>{up_js(x)}]' for a, x in zip(L, F)) + ']'

def types_js():
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import build_types as B, build_mains, calc_js, eff_uses
    MN = build_mains.table()             # 合うメインOPの中の本命（式から毎回計算する）
    MAINS = eff_uses.type_mains()      # 認めるメインOP（src/eff_draft.csv）
    use = calc_js.uses()
    code = dict(cr='CR', cd='CD', atkp='ATK%', hpp='HP%', defp='DEF%', em='EM', er='ER', phys='PHYS', heal='HEAL', ele2='DMG_炎')      # ele2＝味方の元素（ファルカ）。炎・水・雷・氷のどれでも同じなので、炎で代表する
    # 「秘境〇日ぶん」の表（N 日回った装備がKQM標準の何%か）。--no-farm は、その表を作る tools/make_farm.mjs だけが使う
    farm = {} if '--no-farm' in sys.argv else json.loads(rd(SRC, 'theater', 'farm.json'))
    kqm = json.loads(rd(SRC, 'theater', 'er_kqm.json'))
    out = {}
    for t, body in calc_js.bodies():
        u = use[t['char'], t['name']]
        js = calc_js.to_js(body); up = lambda x, part=True: calc_js.to_js(calc_js.with_up(x, t['char'], part))      # 画面で使う式には、武器のダメージアップの枠を足す（武器が分かる子だけで使う。分からなければ0）
        v, m, n = B.solve(t)
        c = lambda x: 'DMG_' + elems[t['char']] if x == 'ele' else code[x]
        d = dict(name=t['name'], sup=int(t['role'] == B.D.SUP), eff=t['eff'] or '', use=u, set=t['set'].replace('＋', '+').split('+'), weapon=t['weapon'], base=t['base'], show=t['show'], buff=t['buff'], need=B.need_er(t) or 0,
                 ok=MAINS[t['char'], t['name']], main=[c(x) for x in m], roll={k: round(x * B.ROLL[k], 5) for k, x in n.items()}, st=t['st'])
        assert all(x in o for x, o in zip(d['main'], d['ok'])), f'お手本のメインOPが src/eff_draft.csv にない：{t["char"]}「{t["name"]}」{d["main"]} {d["ok"]}'
        d['key'] = hashlib.sha1((dump({k: x for k, x in d.items() if k != 'use'}) + js).encode()).hexdigest()[:8]
        if (t['char'], t['name']) in MN: d['mn'] = MN[t['char'], t['name']]
        if t['memo']: d['memo'] = t['memo']      # この計算のみなし。画面にそのまま出す
        if d['sup']: d['kqm'] = kqm[t['char']]      # KQMのチャージの表の写し。合否には使わず、そのまま見せる
        if farm:
            f = farm['types'].get(t['char'] + '｜' + t['name'], {})
            assert f.get('key') == d['key'], f'src/theater/farm.json が古い：{t["char"]}「{t["name"]}」。node tools/make_farm.mjs で作り直す'
            d['farm'] = f['pct']
        out.setdefault(t['char'], []).append(dump(d)[:-1] + ',"f":s=>' + up(body, False) + ',"k":%s,"p":%s}' % parts_js(B, t, body, elems[t['char']], up))
    return '{' + ','.join(f'{json.dumps(k, ensure_ascii=False)}:[{",".join(v)}]' for k, v in out.items()) + '}'

def rank_js():
    """カードの希少ランクの計算を、組み立て済みのカードからそのまま抜き出して1つの関数に包む（二重に書かない）"""
    L, out = card.replace('\r', '').split('\n'), []
    def grab(head):
        hit = [i for i, x in enumerate(L) if x.startswith(head)]
        assert len(hit) == 1, f'カードの中の「{head}」が {len(hit)} か所'
        i = hit[0] + 1
        while not re.match(r'(async )?function |const |let |var |/\*|//|if\(|\(function|\$\(|for\(|document\.|[A-Z]+\.', L[i]): i += 1
        out.append('\n'.join(L[hit[0]:i]))
    for h in ('const SUBS=', 'const FLAT=', 'const WEIGHT=', 'const ROLL=', 'const ELEMS=', 'const SLOTS=', 'const MAINS=', 'const DROP5=', 'const TIER=', 'function conv(', 'const TCONV=', 'const binom=',
              'function kDist(', 'function rvDist(', 'const MODEL_CACHE=', 'function model(', 'const MATCH_CACHE=', 'function matches(', 'function setKeyOf(', 'function effKeyOf(', 'function estPiece(', 'function exactPiece(',
              'function charMainKeys(', 'function ageOf(', 'const STYPES=', 'function scoreType(', 'function pieceScore(', 'function charStats(', 'const USES=', 'const USE_GAP=', 'const useList=', 'function useAge(', 'const USE_SW=', 'const useHas=', 'const useOpen=', 'function usePick(', 'function usePut(', 'function useSet(', 'function usePress(', 'const USE_JP=', 'const useOps=', 'const useBtns=', 'const useSw=', 'const useAuto=', 'function fmtMonths(', 'const BOX_P4=', 'const PLAN_CACHE=', 'const tailArr=', 'function boxTail(', 'function boxPlan('): grab(h)
    bonus = re.search(r'SET_BONUS2=(\{.*?\})', card.replace('\r', ''), re.S).group(1)
    tiers = re.search(r'karat:\{name:.*?tiers:(\[\[.*?\]\])\}', card).group(1)
    # ★5+ はなくすと決めた（docs/HANDOFF_CARD_RANK.md）。本番のカードにはまだ残っているので、ここで外す。
    # 呼び方は、武器やキャラの★と紛れないよう D・C・B・A・S にする（しきい日数と色はカードと同じ。カードはまだ★）
    return ("(()=>{ const LS=store.get('settings',null)||{}, S={p4:LS.p4||.2,runsPerDay:LS.runsPerDay||9,target:Object.assign({sands:'ATK%',goblet:'DMG_炎',circlet:'CR,CD'},LS.target)}, SET_BONUS2=" + dump(json.loads(bonus)) + ', TIERS=' + tiers + ".filter(x=>x[1]!=='★5+').map((x,i)=>[x[0],'DCBAS'[i],x[2]]);\n" + '\n'.join(out) +
            "\nreturn { stats:charStats, use:usePick, useList, usePut, usePress, useOps, useBtns, useSw, useAuto, key:effKeyOf, fmt:fmtMonths, tier:d=>TIERS.reduce((t,x)=>d>=x[0]?x:t,TIERS[0]), tiers:TIERS, ROLL, MAINS, SET_BONUS2, runs:S.runsPerDay, perDay:S.runsPerDay*DROP5, model, box:boxPlan, est:p=>exactPiece(p)||estPiece(p.main,p.subs||[],p.lv) }; })()").replace('</', '<\\/')

look = json.loads(rd(SRC, 'theater', 'look.json'))
for r in csv.DictReader(open(os.path.join(SRC, 'types.csv'), encoding='utf-8-sig')):
    assert r['武器'] in look['weapons'][look['weapon_of'][r['キャラ']]], f'src/theater/look.json に {r["キャラ"]} の武器「{r["武器"]}」がない'
look.pop('about')
wpn = json.loads(rd(SRC, 'theater', 'wpn_kqm.json')); wpn.pop('about')     # KQMのおすすめ武器（非公式の写し）
for n, r in wpn['by'].items():
    for L in r['w'].values() if isinstance(r['w'], dict) else [r['w']]:
        for x in L: assert x in look['weapons'][look['weapon_of'][n]] or x in wpn['star3'], f'src/theater/wpn_kqm.json：{n} の「{x}」が look.json にない'
wpn['up'] = {k: v for k, v in json.loads(rd(SRC, 'theater', 'wpn_up.json')).items() if k not in ('about', 'memo')}      # 武器のダメージアップの量と精錬（docs/WPN_UP.md）
look['wpn'] = wpn
look['er_max'] = json.loads(rd(SRC, 'theater', 'er_max.json'))             # KQMのチャージの表のいちばん重い条件（python3 tools/kqm_er.py --max）
assert set(look['er_max']) <= known, 'er_max.json のキャラ名が builds.csv にない'
look['er_asc'] = json.loads(rd(SRC, 'theater', 'er_asc.json'))             # 突破でチャージが伸びる子（Lv90。genshin-db）
B90 = json.loads(rd(SRC, 'base90.json')); assert known <= set(B90) | {'旅人', 'Somnia'}, f'base90.json にない：{known - set(B90)}'
look['base'] = {n: v for n, v in B90.items() if n in known}                # Lv90の基礎の値と突破（押した先の「キャラ画面の数字」）
look['pas'] = json.loads(rd(SRC, 'theater', 'passive.json')); look['pas'].pop('about'); look['pas_w'] = look['pas'].pop('武器'); assert set(look['pas_w']) <= set(wpn['psv']) | set(wpn['star3']) | {w for L in look['weapons'].values() for w in L} and set(look['pas']) <= known, 'passive.json のキャラ名'   # いつも効く固有天賦
look['asc'] = {n: v[3:5] for n, v in B90.items() if v[3] in ('em', 'cr')}   # 突破で熟知・会心率が伸びる子（「厳選する」のつまみの「いま」）
wtext = json.loads(rd(SRC, 'theater', 'wpn_text.json'))                     # 固有効果の文（tools/build_wpn_text.py）
for n in wpn['psv']: assert n in wtext, f'src/theater/wpn_text.json に「{n}」がない（python3 tools/build_wpn_text.py）'
for n, x in wtext.items(): assert os.path.exists(os.path.join(SRC, 'icons', 'weapon', x['i'] + '.webp')), f'src/icons/weapon/ に「{n}」の絵がない（python3 tools/build_wpn_text.py）'

# 聖遺物1個ずつの名前（ゲームの画面と同じ見出しに使う）。スキャナーの名前の表から、★5のあるセットだけ
g = rd(SRC, 'scanner', 'data.js'); g = json.JSONDecoder().raw_decode(g[g.index('GSCAN_DATA=') + 11:])[0]
pieces = {x['n']: [x['p'].get(k, '') for k in ('flower', 'plume', 'sands', 'goblet', 'circlet')] for x in g['sets'].values() if 5 in x['r']}
# ★4でも使うセット（src/theater/star4.json）。メインOPの値は、スキャナーの表から★4の+0〜+16を写す
star4 = {k: v['who'] for k, v in json.loads(rd(SRC, 'theater', 'star4.json'))['sets'].items()}
for k, L in star4.items():
    x = next(x for x in g['sets'].values() if x['n'] == k); assert 4 in x['r'] and 5 not in x['r'], f'star4.json：{k} は★4のセットではない'
    assert set(L) <= known and k in json.loads(rd(SRC, 'icons', 'relic', 'relic.json')), f'star4.json：{k} のキャラ名か、絵（python3 tools/build_relic_icons.py）がない'
    pieces[k] = [x['p'][s] for s in ('flower', 'plume', 'sands', 'goblet', 'circlet')]
main4 = {a: g['main']['4'][b] for a, b in dict(fhp='hp', fatk='atk', hpp='hp_', atkp='atk_', defp='def_', cr='critRate_', cd='critDMG_', em='eleMas', er='enerRech_', heal='heal_', phys='physical_dmg_', ele='pyro_dmg_', ele2='pyro_dmg_').items()}
look['star4'] = {'sets': star4, 'main': main4}

s = rd(SRC, 'theater', 'index.html')
for key, val in (('/*__CALC__*/', rd(SRC, 'calc.js').rstrip()), ('/*__TABLES__*/', 'const ' + m.group(1) + ';'), ('/*__SEASONS__*/[]', dump(seasons)), ('/*__ELEMENTS__*/{}', dump(elems)), ('/*__PORTRAITS__*/{}', dump(port)), ('/*__TYPES__*/{}', types_js()), ('/*__LOOK__*/{}', dump(look)), ('/*__PIECES__*/{}', dump(pieces)), ('/*__WTEXT__*/{}', dump({n: {'i': x['i']} for n, x in wtext.items()})), ('/*__RANK__*/{}', rank_js()), ('/*__CHECK__*/{}', dump({r['キャラ']: r['slug'] for r in csv.DictReader(open(os.path.join(SRC, 'check', 'chars.csv'), encoding='utf-8-sig'))}))):
    assert s.count(key) == 1, key
    s = s.replace(key, val)
os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('wrote', dst, len(s))
