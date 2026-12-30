"""火力の計算を画面に渡す係。tools/types_def.py の式を JavaScript に訳し、src/calc.js（計算の部品）と合わせる。build_theater.py と build_card.py が使う（docs/ASSETS.md）"""
import ast, csv, hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build_types as B, eff_uses
rd = lambda *p: open(os.path.join(*p), encoding='utf-8').read()
dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
calc = lambda: rd(SRC, 'calc.js')
to_js = lambda n: re.sub(r'\b(min|max)\(', r'Math.\1(', ast.unparse(n))

def bodies(fn='t', L=None):
    """[(型, 式の中身)]。types_def.py に書いてある順。bodies('only_card', D.TC) は、カードだけで使う型"""
    L = B.D.T if L is None else L
    src = [n for n in ast.walk(ast.parse(rd(ROOT, 'tools', 'types_def.py'))) if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == fn]
    src.sort(key=lambda n: n.lineno)
    assert len(src) == len(L)
    out = [(t, next(a for a in c.args if isinstance(a, ast.Lambda)).body) for t, c in zip(L, src)]
    for _, b in out: assert not re.search(r' if |\*\*|//', to_js(b)), to_js(b)
    return out

def with_up(body, key, part=False):
    """式に、武器のダメージアップの枠（up・upe・rx。src/calc.js の K0）を足す。量が0なら、もとの式と同じ値。part＝式を分けた部品（build_theater.py の parts_js）。dmg() の分は calc.js の S がする。ここでは、dmg() を通らない所と反応だけ"""
    add = lambda n, *ks: ast.BinOp(n, ast.Add(), ks[0] if len(ks) == 1 else ast.BinOp(ks[0], ast.Add(), ks[1])); at = lambda k: ast.Attribute(ast.Name('s'), k); num = [0]
    const = lambda n: isinstance(n, ast.Constant) or isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and const(n.left) and const(n.right)
    first = lambda n: first(n.left) if isinstance(n, ast.BinOp) else n.value
    class V(ast.NodeTransformer):
        def visit_Call(s, n):
            if getattr(n.func, 'id', '') == 'star': return ast.Call(n.func, [s.visit(n.args[0]), add(n.args[1] if len(n.args) > 1 else ast.Constant(0), at('rx'))], [])
            return s.generic_visit(n)
        def visit_Attribute(s, n): return add(n, at('up')) if n.attr == 'phys' else add(n, at('up'), at('upe')) if n.attr in ('ele', 'ele2') else n
        def visit_BinOp(s, n):
            if isinstance(n.op, ast.Add) and const(n) and first(n) == 1: num[0] += 1; return add(n, at('up'), at('upe'))      # 「1＋数字だけ」のかっこ＝杯の元素が効かない攻撃（チャスカの、ほかの元素の矢）
            return s.generic_visit(n)
    src = ast.unparse(body); out = V().visit(ast.parse(src, mode='eval').body); assert part or num[0] == (key == 'チャスカ'), (key, src)
    return add(out, at('rx')) if src.startswith('1 + 16 * s.em') else out      # 開花・超開花・烈開花だけの式は star() を使わずに書いてある。本人の攻撃と混ざった式の反応（拡散・氷砕きなど）には、効く武器がない（tools/build_wpn_up.py が確かめる）

def uses():
    """src/types.csv の「使う」→ {(キャラ, 型): ○・×・空欄}"""
    use = {(r['キャラ'], r['型']): r['使う'].strip() for r in csv.DictReader(open(os.path.join(SRC, 'types.csv'), encoding='utf-8-sig'))}
    for t in B.D.T: assert use.get((t['char'], t['name'])) in ('', '○', '×'), f'src/types.csv：{t["char"]}「{t["name"]}」の「使う」は ○・×・空欄のどれか（行がないときは tools/build_types.py で作り直す）'
    return use

def card_js():
    """カードの「あなたの武器で、裏をとる」（src/card_mains.js）。火力の型と、そこで使う武器の表だけを入れる"""
    R = lambda f: json.loads(rd(SRC, 'theater', f)); look, wpn, up, el = R('look.json'), R('wpn_kqm.json'), R('wpn_up.json'), R('elements.json'); use, ok, T = uses(), eff_uses.type_mains(), {}
    for z in ('own', 'main', 'hp', 'df'): assert not set(wpn[z]) & set(B.D.CARD.get(z, {})); wpn[z] = {**wpn[z], **B.D.CARD.get(z, {})}
    look['weapon_of'] = {**look['weapon_of'], **B.D.CARD['weapon_of']}
    for t in B.D.TC: k = t['char'], t['name']; G = [u for u in eff_uses.group(eff_uses.rd('eff_draft.csv')) if (u['n'], u['t']) == k]; assert len(G) == 1, k; use[k] = ''; ok[k] = eff_uses.mains(G[0]['r'])
    for t, body in bodies() + bodies('only_card', B.D.TC):
        if t['role'] == B.D.SUP: continue
        k = t['char'], t['name']; d = dict(name=t['name'], use=use[k], set=t['set'].replace('＋', '+').split('+'), weapon=t['weapon'], base=t['base'], show=t['show'], buff=t['buff'], st=t['st'], ok=ok[k][:2])
        T.setdefault(t['char'], []).append(dump(d)[:-1] + ',"f":s=>' + to_js(with_up(body, t['char'])) + '}')
    pick = lambda d: {k: v for k, v in d.items() if k.split('｜')[0] in T}
    L = dict(weapons=look['weapons'], weapon_of=pick(look['weapon_of']), er_min=pick(look['er_min']), wpn=dict(star3=wpn['star3'], main=pick(wpn['main']), own=pick(wpn['own']), hp=pick(wpn['hp']), df=pick(wpn['df']), psv={k: {q: x for q, x in v.items() if q in 'acd'} for k, v in wpn['psv'].items()}, up={k: v for k, v in up.items() if k != 'about'}))
    head = 'const TYPES={' + ','.join(f'{json.dumps(k, ensure_ascii=False)}:[{",".join(v)}]' for k, v in T.items()) + '},\n ELEMENTS=' + dump({k: el[k] for k in T}) + ', S4main=null,\n LOOK=' + dump(L) + ',\n WID=' + dump({v['i']: k for k, v in R('wpn_text.json').items()}) + ';\n'
    return 'const MAINS_CHECK=window.MAINS_CHECK=(()=>{\n ' + (head + calc() + rd(SRC, 'card_mains.js')).rstrip().replace('\n', '\n ') + '\n})();\n'      # 行の頭を空ける：シアターが、カードの同じ名前の行を探して抜き出すため（build_theater.py の grab）
