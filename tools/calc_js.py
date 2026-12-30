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

def bodies():
    """[(型, 式の中身)]。types_def.py に書いてある順"""
    src = [n for n in ast.walk(ast.parse(rd(ROOT, 'tools', 'types_def.py'))) if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 't']
    src.sort(key=lambda n: n.lineno)
    assert len(src) == len(B.D.T)
    out = [(t, next(a for a in c.args if isinstance(a, ast.Lambda)).body) for t, c in zip(B.D.T, src)]
    for _, b in out: assert not re.search(r' if |\*\*|//', to_js(b)), to_js(b)
    return out

def uses():
    """src/types.csv の「使う」→ {(キャラ, 型): ○・×・空欄}"""
    use = {(r['キャラ'], r['型']): r['使う'].strip() for r in csv.DictReader(open(os.path.join(SRC, 'types.csv'), encoding='utf-8-sig'))}
    for t in B.D.T: assert use.get((t['char'], t['name'])) in ('', '○', '×'), f'src/types.csv：{t["char"]}「{t["name"]}」の「使う」は ○・×・空欄のどれか（行がないときは tools/build_types.py で作り直す）'
    return use

def card_js():
    """カードの「あなたの武器で、裏をとる」（src/card_mains.js）。火力の型と、そこで使う武器の表だけを入れる"""
    R = lambda f: json.loads(rd(SRC, 'theater', f)); look, wpn, el = R('look.json'), R('wpn_kqm.json'), R('elements.json'); use, ok, T = uses(), eff_uses.type_mains(), {}
    for t, body in bodies():
        if t['role'] == B.D.SUP: continue
        k = t['char'], t['name']; d = dict(name=t['name'], use=use[k], set=t['set'].replace('＋', '+').split('+'), weapon=t['weapon'], base=t['base'], show=t['show'], buff=t['buff'], st=t['st'], ok=ok[k][:2])
        T.setdefault(t['char'], []).append(dump(d)[:-1] + ',"f":s=>' + to_js(body) + '}')
    pick = lambda d: {k: v for k, v in d.items() if k.split('｜')[0] in T}
    L = dict(weapons=look['weapons'], weapon_of=pick(look['weapon_of']), er_min=pick(look['er_min']), wpn=dict(star3=wpn['star3'], main=pick(wpn['main']), own=pick(wpn['own']), hp=pick(wpn['hp']), df=pick(wpn['df']), psv={k: {q: x for q, x in v.items() if q in 'acd'} for k, v in wpn['psv'].items()}))
    head = 'const TYPES={' + ','.join(f'{json.dumps(k, ensure_ascii=False)}:[{",".join(v)}]' for k, v in T.items()) + '},\n ELEMENTS=' + dump({k: el[k] for k in T}) + ', S4main=null,\n LOOK=' + dump(L) + ',\n WID=' + dump({v['i']: k for k, v in R('wpn_text.json').items()}) + ';\n'
    return 'const MAINS_CHECK=window.MAINS_CHECK=(()=>{\n ' + (head + calc() + rd(SRC, 'card_mains.js')).rstrip().replace('\n', '\n ') + '\n})();\n'      # 行の頭を空ける：シアターが、カードの同じ名前の行を探して抜き出すため（build_theater.py の grab）
