#!/usr/bin/env python3
"""計算式の一覧（/theater/formulas/。確認用で、どこからもリンクしない）を作る。build_pages.py が呼ぶ。
使い方: python3 tools/build_formulas.py <出力の index.html>
  - 式は tools/types_def.py だけにある。ここでは、式を「もとになる値×上乗せ×元素ダメージ×反応×会心」の列に分けて、日本語に直すだけ
  - 画面に出す式を文字のまま読み返して計算し（read）、元の式と合わなければ止まる
  - 「伸びるOP」は、お手本の装備から、サブOPを抜いた所・半分・そのままの3か所で、5回ぶん足したときの伸びの平均（docs/IMPACT.md と同じ測り方。味方のバフなし・基準の武器）
  - 式で伸びるOPと、いまの有効OP（src/eff_draft.csv）が食い違う型は赤くする。理由を決めてあるものは KNOWN に書く
  - 「合うメインOP」（src/eff_draft.csv）は、お手本の装備の1か所だけを替えて、その部位でいちばん良いものの何%かを出す（mains_of）。
    KQMの表にない分（src/mains_added.csv）が ADDED 未満なら、根拠がないので組み立てを止める。KQMの表にある分が WEAK 未満なら赤くする（式の誤りか、味方のバフ込みのすすめ）"""
import ast, csv, html, json, math, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import build_types as B, eff_uses
D, E = B.D, html.escape
ELEM = json.loads((ROOT / 'src/theater/elements.json').read_text(encoding='utf-8'))
OP = dict(cr='会心率', cd='会心ダメージ', atkp='攻撃力%', hpp='HP%', defp='防御力%', em='熟知', er='チャージ')
FULL = {**{v: k for k, v in OP.items()}, '元素熟知': 'em', '元素チャージ効率': 'er'}
KNOWN = {('ニィロウ', '開花バフ', 'em'): '熟知は、自分で起こす開花のために残すと決めたもの（docs/EFF_ALL.md）'}
STAT = dict(atk='攻撃力', defe='防御力', hp='HP', em='熟知', er='チャージ', heal='治療効果', phys='物理', ba='基礎攻撃力', atkp='攻撃力%', fatk='攻撃力の実数')
BASE7 = '(1＋攻撃力100ごと0.7%、14%まで)'

def const(n): return None if re.search(r'\bs\b', ast.unparse(n)) else eval(ast.unparse(n), {'min': min, 'max': max})
def num(v): return f'{v:,.1f}'.replace('.0', '') if abs(v) >= 1000 else f'{v:.6f}'.rstrip('0') if abs(v) < .001 else f'{v:.4g}'
def bin_(n, op): return isinstance(n, ast.BinOp) and isinstance(n.op, op)
def terms(n): return terms(n.left) + terms(n.right) if bin_(n, ast.Add) else [n]
def factors(n):
    if bin_(n, ast.Mult): return factors(n.left) + factors(n.right)
    if bin_(n, ast.Div) and const(n.right) is not None: return factors(n.left) + [ast.Constant(1 / const(n.right))]
    return [n]

class JP:
    """式の木 → 日本語の式"""
    def __init__(s, t): s.ele, s.rx = ELEM[t['char']] + '元素', '星反応' if '星' in t['name'] else '月反応'
    def add(s, L, pct=False):      # 足し算。数はまとめて、1前後なら頭に、大きい数（回復の固定分など）は後ろに
        c, o = 0, []
        for x in (y for z in L for y in terms(z)):
            v = const(x)
            if v is None: o.append(s.go(x))
            else: c += v
        if abs(c) < 1e-9: return o
        return o + [num(c * 100) + '%'] if pct else [num(c)] + o if abs(c) < 10 else o + [num(c)]
    def go(s, n, top=False):
        v = const(n)
        if v is not None: return num(v)
        if isinstance(n, ast.Attribute): return s.ele if n.attr == 'ele' else STAT[n.attr]
        if isinstance(n, ast.Call):
            f, a = n.func, n.args
            if isinstance(f, ast.Attribute):
                return '会心' if f.attr == 'crit' else '(' + '＋'.join(['1', s.ele] + s.add(a, True)) + ')' if f.attr == 'dmg' else STAT[f.attr]
            if f.id == 'base7': return BASE7
            if f.id in ('amp', 'agg', 'star'):
                x, r = dict(amp='蒸発・溶解', agg='激化で足す分', star=s.rx)[f.id] + f'({s.go(a[0], True)})', s.add(a[1:], True)
                return '(' + '＋'.join([x] + r) + ')' if r else x
            k = next(i for i, y in enumerate(a) if const(y) is not None); x = s.go(a[1 - k])      # min・max
            return f'{x}（{num(const(a[k]))}まで）' if f.id == 'min' else x                         # max(0, 攻撃力-1000) は、下がりきらないことだけ。読み返しでは攻撃力1000以上で確かめる
        if bin_(n, ast.Add): x = '＋'.join(s.add([n])); return x if top else f'({x})'
        if bin_(n, ast.Sub): return f'({s.go(n.left)}−{s.go(n.right)})'
        if bin_(n, ast.Div) and const(n.right) is None: return s.go(n.left) + '÷' + s.go(n.right)
        c, o = 1, []
        for y in factors(n):
            v = const(y)
            if v is None: o.append(s.go(y))
            else: c *= v
        return '×'.join(o) + (f'×{num(c)}' if abs(c - 1) > 1e-9 else '')

COL = ('base', 'up', 'dmg', 'react', 'mix', 'crit')
def columns(body, jp):
    out = {k: [] for k in COL}
    for f in factors(body):
        x = ast.unparse(f)
        if const(f) is not None: continue                      # 比べると消える倍率
        dmg, rx, st = (bool(re.search(p, x)) for p in (r's\.(dmg|ele|phys)\b', r'\b(amp|star)\(|2000 \+ s\.em', r's\.(atk|defe|hp)\('))
        k = 'crit' if x == 's.crit()' else 'up' if x.startswith('base7') or re.match(r'\(?1 \+ min\(', x) or 's.heal' in x else 'mix' if (dmg and rx) or (st and rx and not x.startswith('star(')) else 'dmg' if dmg else 'react' if rx else 'base'
        out[k].append(jp.go(f, True))
    return out

def read(x, s, ele):
    """画面の式を読み返して計算する"""
    x = x.replace(BASE7, '#7')
    while (y := re.sub(r'((?:\([^()]*\)|[^＋−()（）])+)（([\d.,]+)まで）', lambda m: f'min[{m[1]};{m[2]}]', x)) != x: x = y
    for a, b in (('攻撃力の実数', 's.fatk'), ('基礎攻撃力', 's.ba'), ('攻撃力%', 's.atkp'), ('攻撃力', 's.atk[]'), ('防御力', 's.defe[]'), ('HP', 's.hp[]'), ('熟知', 's.em'), ('チャージ', 's.er'), ('治療効果', 's.heal'), (ele, 's.ele'), ('物理', 's.phys'), ('会心', 's.crit[]'),
                 ('蒸発・溶解', 'amp'), ('激化で足す分', 'agg'), ('月反応', 'star'), ('星反応', 'star'), ('#7', 'base7(s.atk())'), ('＋', '+'), ('−', '-'), ('×', '*'), ('÷', '/')): x = x.replace(a, b)
    x = re.sub(r'(\d),(?=\d{3})', r'\1', x); x = re.sub(r'([\d.]+)%', r'(\1/100)', x)
    return eval(x.translate(str.maketrans('[];', '(),')), {**vars(D), 's': s})

def verify(t, col):
    q = []
    for z in range(4):
        s = D.S(ba=800 + 90 * z, bd=700 + 60 * z, bh=12000 + 1500 * z, atkp=.5 + .2 * z, defp=.4 + .1 * z, hpp=.3 + .2 * z, em=60 + 90 * z, er=1.1 + .4 * z, cr=.5 + .1 * z, cd=1 + .3 * z, ele=.5 + .1 * z, phys=.2 * z, heal=.1 * z, fatk=100, fdef=50, fhp=500)
        q.append(t['f'](s) / math.prod(read(x, s, ELEM[t['char']] + '元素') for k in COL for x in col[k]))
    assert max(q) / min(q) - 1 < 2e-3, f'計算式の一覧：{t["char"]}「{t["name"]}」の書き方が、元の式と合わない {col} {q}'

def gains(i):
    t = D.T[i]; _, m, n = B.solve(t); o = dict.fromkeys(OP, 0)
    for q in (0, .5, 1):
        v = {k: t['f'](B.state(t, m, {r: x * q + 5 * (r == k) for r, x in n.items()})) for k in [*OP, None]}
        for k in OP: o[k] += v[k] / v[None] - 1
    top = max(o.values()) or 1
    return {k: 100 * x / top for k, x in o.items()}

# 合うメインOP。サブOPは、お手本のままと、自由な分を半分にした2通りで比べ、良いほうを取る（会心の上限で、たまたま低く出るのを避ける）
ADDED, WEAK, LATER = 95, 90, '見直し待ち'      # 95＝シアターで「出せる」とみなす線（docs/TYPES_BASE.md）
MKEY = {**eff_uses.CODE, '物理ダメージ': 'PHYS'}; MSTAT = {'CR': 'cr', 'CD': 'cd', 'ATK%': 'atkp', 'HP%': 'hpp', 'DEF%': 'defp', 'EM': 'em', 'PHYS': 'phys'}; MNAME = {**{v: k for k, v in MKEY.items()}, 'HEAL': '治療効果'}
def mains_of(i, ok):
    """[[(メインOP, 何%か。測らないものは None), …] × 砂・杯・冠]。チャージの砂・治療効果の冠は火力で測れない。会心率と会心ダメージの冠は、サブOPしだいで入れ替わるので測らない"""
    t = D.T[i]; _, m, n = B.solve(t); out = []
    for j, L in enumerate(ok):
        v = {x: [t['f'](B.state(t, m[:j] + ('ele' if x[:4] == 'DMG_' else MSTAT[x],) + m[j + 1:], {k: 2 + (y - 2) * q for k, y in n.items()})) for q in (1, .5)] for x in L if x[:4] == 'DMG_' or x in MSTAT}
        top = [max(x[q] for x in v.values()) for q in (0, 1)] if v else []
        out.append([(x, None if x not in v or x in ('CR', 'CD') else 100 * max(v[x][q] / top[q] for q in (0, 1))) for x in L])
    return out
def mains_added():
    """KQMの表にないのに足したメインOP → {(キャラ, 型, 砂0・杯1・冠2, メインOP): 扱い}"""
    out = {(r['キャラ'], r['型'], '砂杯冠'.index(r['部位']), eff_uses.MAIN[r['メインOP']]): r['扱い'] for r in eff_uses.rd('mains_added.csv')}
    assert set(out.values()) <= {'', LATER}, 'src/mains_added.csv の「扱い」は、空欄か「見直し待ち」'
    return out
def mains_check(M):
    """M＝{(キャラ, 型): mains_of の答え}。根拠のないメインOPが表に残っていれば止める → 見直し待ちの数"""
    add, bad, P = mains_added(), [], {(*k, j, x): p for k, S in M.items() for j, L in enumerate(S) for x, p in L}
    name = lambda k: f'{k[0]}「{k[1]}」の{"砂杯冠"[k[2]]}の{MNAME.get(k[3]) or k[3][4:] + '元素ダメージ'}'
    for k, w in add.items():
        if k not in P: bad.append(f'{name(k)}：src/mains_added.csv にあるが、src/eff_draft.csv にない。mains_added.csv の行を消す'); continue
        low = P[k] is not None and P[k] < ADDED
        if low and not w: bad.append(f'{name(k)}：KQMの表になく、式でも {P[k]:.1f}%（{ADDED}%未満）。src/eff_draft.csv と src/mains_added.csv から外す')
        if w and not low: bad.append(f'{name(k)}：見直し待ちだが、もう {ADDED}%以上。「扱い」を空欄に戻す')
    for r in eff_uses.rd('eff_draft.csv'):
        k = (r['キャラ'], r['型'])
        if r['メインOPの根拠'] == 'KQM＋式' and not r['扱い'] and k in M and r['仕事'] == eff_uses.FIRE and not any(x[:2] == k for x in add): bad.append(f'{k[0]}「{k[1]}」：式で足したメインOPを src/mains_added.csv に書く')
    assert not bad, '合うメインOPの検査：\n  ' + '\n  '.join(bad)
    return add

def family(t, x):
    if t['role'] == D.SUP: return 7
    if re.fullmatch(r's\.atk\(\) \* s\.dmg\([^s]*\) \* s\.crit\(\)', x): return 0
    if re.fullmatch(r's\.atk\(\) \* s\.dmg\([^s]*\) \* amp\([^)]*\) \* s\.crit\(\)', x): return 1
    return 4 if 'star(' in x else 3 if 'agg(' in x or 's.em * (' in x else 6 if 'crit' not in x else 2 if re.search(r's\.(hp|defe)\(', x) else 5
FAMILY = ['攻撃力×元素ダメージ×会心', '攻撃力×元素ダメージ×蒸発・溶解×会心', 'HP・防御力が入る', '激化・熟知を足す', '月反応・星反応', 'そのほか（チャージ・物理・攻撃力の上乗せなど）', '熟知だけ（開花など）', '支援（バフ・回復の元になる値）']
WORD = {**OP, 'ele': '元素ダメージ', 'phys': '物理', 'heal': '治療効果', 'fatk': '攻撃力'}
given = lambda d: '・'.join(WORD[k] + (f'+{v:.0f}' if k in ('em', 'fatk') else f'+{num(round(v * 100, 1))}%') for k, v in d.items() if abs(v) > 1e-9) or 'なし'

def row(t, col, g, eff, M, add):
    sup = t['role'] == D.SUP; why = {k: KNOWN.get((t['char'], t['name'], k)) for k in OP}; bad, note = [], [w for w in why.values() if w]
    if sup and not t['eff']: note.append('支援の強さは、聖遺物では変わらない。この式は本人の火力の目安')
    elif sup and t['cap'] and not any(g.values()): note.append(f'お手本では上限（{t["cap"][0]} {t["cap"][1]:,}）に届いているので、伸びは0になる')
    else:
        for k in OP:
            if why[k] or sup and k in ('cr', 'er'): continue          # 支援の会心率（西風武器）とチャージは、式とは別に決めている
            if g[k] >= 30 and k not in eff: bad.append(f'{OP[k]}は式で伸びる（{g[k]:.0f}）のに、有効OPにない')
            if g[k] < 5 and k in eff: bad.append(f'{OP[k]}は有効OPなのに、式ではほとんど伸びない（{g[k]:.0f}）')
    cell = lambda k: '<br>'.join(map(E, col[k])) or '<i>—</i>'
    mid = f'<td colspan="2">{cell("mix")}</td>' if col['mix'] else f'<td>{cell("dmg")}</td><td>{cell("react")}</td>'
    chips = ''.join(f'<span class="{"h" if g[k] >= 60 else "m" if g[k] >= 30 else "l"}">{OP[k]} {g[k]:.0f}</span>' for k in sorted(OP, key=lambda k: -g[k]) if g[k] >= 5) or '<i>—</i>'
    def mark(j, x, p):
        k = (t['char'], t['name'], j, x); c = 'x' if p is not None and p < (ADDED if k in add else WEAK) else ''
        return c, f'<span{" class=x" if c else ""}>{E("元素" if x[:4] == "DMG_" else MNAME[x])}{"" if p is None else f" {p:.0f}"}{"<u>式</u>" if k in add else ""}</span>'
    X = [[mark(j, x, p) for x, p in L] for j, L in enumerate(M or [])]
    main = ''.join(f'<div><i>{"砂杯冠"[j]}</i>{"".join(h for _, h in L)}</div>' for j, L in enumerate(X)) or '<i>—</i>'
    return bool(bad), any(c for L in X for c, _ in L), (f'<tr{" class=ng" if bad else ""}><th scope="row">{E(t["char"])}<small>{E(t["name"])}</small></th><td class="b">{cell("base")}</td><td>{cell("up")}</td>{mid}<td>{"○" if col["crit"] else "<i>—</i>"}</td><td class="g">{chips}</td>'
        f'<td>{E("・".join(OP[k] for k in OP if k in eff))}{"".join(f"<b>{E(x)}</b>" for x in bad)}{"".join(f"<em>{E(x)}</em>" for x in note)}</td><td class="g m3">{main}</td>'
        f'<td class="p">いつも：{E(given(t["show"]))}<br>戦闘中：{E(given(t["buff"]))}<em>{E(t["set"])}／{E(t["weapon"])}</em>{f"<em>{E(t["memo"])}</em>" if t["memo"] else ""}</td></tr>')

def main(dst):
    src = sorted((n for n in ast.walk(ast.parse((ROOT / 'tools/types_def.py').read_text(encoding='utf-8'))) if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 't'), key=lambda n: n.lineno)
    assert len(src) == len(D.T)
    with ProcessPoolExecutor() as ex: G = list(ex.map(gains, range(len(D.T)), chunksize=4))
    uses, code, F, ng = eff_uses.embed(), {v: FULL[k] for k, v in eff_uses.CODE.items()}, [[] for _ in FAMILY], 0
    MA = eff_uses.type_mains(); hit = [i for i, t in enumerate(D.T) if t['role'] != D.SUP]; KY = lambda i: (D.T[i]['char'], D.T[i]['name'])      # 支援のメインOPは、式の値だけでは決めていない
    M = {KY(i): mains_of(i, MA[KY(i)]) for i in hit}; add = mains_check(M); nx = 0
    for t, call, g in zip(D.T, src, G):
        body = next(a for a in call.args if isinstance(a, ast.Lambda)).body; col = columns(body, JP(t)); verify(t, col)
        u = next(x for x in uses[t['char']] if t['name'] in x['ty']); bad, weak, h = row(t, col, g, {code[k] for k in max(u['v'], key=len)}, M.get((t['char'], t['name'])), add)
        ng += bad; nx += weak; F[family(t, ast.unparse(body))].append(h)
    head = '<thead><tr>' + ''.join(f'<th scope="col">{x}</th>' for x in ('キャラ・型', 'もとになる値', '上乗せ', '元素ダメージなど', '反応', '会心', '伸びるOP（いちばんを100）', 'いまの有効OP', '合うメインOP（部位でいちばんを100）', '前提（聖遺物のほかに足す分）')) + '</tr></thead>'
    tables = ''.join(f'<h2 id="f{i}">{f}<small>{len(L)}型</small></h2><div class="sc" tabindex="0" role="group" aria-label="{f}（横に送れます）"><table>{head}<tbody>{"".join(L)}</tbody></table></div>' for i, (f, L) in enumerate(zip(FAMILY, F)))
    nav = ''.join(f'<a href="#f{i}">{f} {len(L)}</a>' for i, (f, L) in enumerate(zip(FAMILY, F)))
    page = (ROOT / 'src/theater/formulas.html').read_text(encoding='utf-8')
    for k, v in dict(N=len(D.T), C=len({t['char'] for t in D.T}), NG=ng, NX=nx, AGG=f'{D.AGG:,.0f}', NAV=nav, TABLES=tables).items():
        assert '{{' + k + '}}' in page, k; page = page.replace('{{' + k + '}}', str(v))
    Path(dst).parent.mkdir(parents=True, exist_ok=True); Path(dst).write_text(page, encoding='utf-8')
    print('wrote', dst, f'{len(D.T)}型 食い違い{ng} メインOPの見直し候補{nx}')

if __name__ == '__main__': main(sys.argv[1])
