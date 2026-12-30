#!/usr/bin/env python3
"""合うメインOPの中で、どれが本命かを式から計算する（docs/EFF_ALL.md）。使えるメインOPは src/eff_draft.csv で人が決め、ここはその中の順番だけを出す。
手で書く表ではないので、ファイルには残さない。組み立てのたびに計算し、シアター（build_theater.py）と計算式の一覧（build_formulas.py）が使う
使い方: python3 tools/build_mains.py（一覧を出す）
  - お手本の装備の1か所だけを替えて比べる。サブOPはお手本のまま
  - 武器は、KQMがおすすめに挙げているもの全部（build_impact.py の arms。精錬1、条件つきの効果も発動、「ダメージ+◯%」の量も入れる）
  - 札は3つだけ（docs/THEATER_LOOK.md の「合うメインOPの言葉」）。本命＝基準の武器・バフなしで1番（差が1%未満なら同着）。条件しだい＝条件がそろえば本命になる。これも可＝それ以外
  - 条件は、1つのメインOPに1つだけ：武器（1%以上の差をつけて1番になる）→ ダメージアップ（あと何%で逆転するか。+100%まで）→ 攻撃力（あといくつで逆転するか。+1000まで）の順で、先に当たったもの。チャージ・治癒効果は火力で測れないので、いつも条件しだい"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_types as B, build_impact as X, eff_uses, wpn_up_twin as W2
D = B.D; ELEM = json.loads((B.ROOT / 'src/theater/elements.json').read_text(encoding='utf-8'))
KEY = {'CR': 'cr', 'CD': 'cd', 'ATK%': 'atkp', 'HP%': 'hpp', 'DEF%': 'defp', 'EM': 'em', 'PHYS': 'phys'}; key = lambda x, el: 'ele' if x == 'DMG_' + el else 'ele2' if x[:4] == 'DMG_' else KEY.get(x)      # チャージ・治癒効果は、火力では測れない
NAME = {v: k for k, v in eff_uses.MAIN.items() if v[:4] != 'DMG_'}; name = lambda x: NAME.get(x) or x[4:] + '元素ダメージ'
# 逆転する境目を探す目盛り。味方のバフも武器の「ダメージ+◯%」も、元素の杯と同じ枠で足されるので、分けずに「ダメージアップ」と呼ぶ
UP = {'d': ([x / 100 for x in range(2, 101, 2)], lambda a: {'ele': a, 'ele2': a, 'phys': a}), 'a': (range(50, 1001, 50), lambda a: {'fatk': a})}
HALF = lambda n: {k: 2 + (y - 2) * .5 for k, y in n.items()}

def mains_of(t, ok):
    """[[(メインOP, 何%か。測らないものは None), …] × 砂・杯・冠]。根拠の検査用。サブOPは、お手本のままと、自由な分を半分にした2通りの良いほう（会心の上限で、たまたま低く出るのを避ける）。
    会心率と会心ダメージの冠は、サブOPしだいで入れ替わるので数字を出さない"""
    _, m, n = B.solve(t); out = []; ky = lambda x: key(x, ELEM[t['char']])
    for j, L in enumerate(ok):
        v = {x: [t['f'](B.state(t, m[:j] + (ky(x),) + m[j + 1:], z)) for z in (n, HALF(n))] for x in L if ky(x)}
        top = [max(x[q] for x in v.values()) for q in (0, 1)] if v else []
        out.append([(x, None if x not in v or x in ('CR', 'CD') else 100 * max(v[x][q] / top[q] for q in (0, 1))) for x in L])
    return out

def arm(t, w):
    """武器を w に替えた型（精錬1、条件つきも発動）。ダメージアップの量も入れる（src/theater/wpn_up.json。基準の武器の分は先に引く）。計算は、カードの確認に使っている tools/wpn_up_twin.py"""
    if w == t['weapon']: return t
    s, cv = W2.base(t['char'], t, w, 1, True); z = dict(cr=.05, cd=.5, er=1)
    for d in (t['base'], t['show'], t['buff']):
        for k, v in d.items(): z[k] = z.get(k, 0) + v
    def f(x):
        v = {k: x.get(k, 0) - z.get(k, 0) for k in {*x, *z}}; v['fatk'] += 311; v['fhp'] += 4780; return W2.val(t, s, cv, v, {})      # val は、羽と花の分が入った合計を受け取る
    z.update({k: z.get(k, 0) for k in ('fatk', 'fhp')}); return {**t, 'f': f}

def guide(t, ok):
    """1つの型の答え。s＝砂・杯・冠ごとの [メインOP, %（測らないものは null）, 札（1 本命／2 条件しだい／0 これも可）]
    c＝条件しだいの条件 [部位, メインOP, 'w' 武器・'d' ダメージアップ・'a' 攻撃力・'er' チャージ・'heal' 回復, 値（武器の名前の並び・+0.58・+700・null）]。条件しだいのメインOPに、必ず1つずつ
    w＝武器ごとの数字 [武器名の並び, {部位:[[メインOP…], [[%…]…]]}]（武器で本命が替わる部位だけ）、x＝同じメインOPを砂と杯に重ねると落ちるもの [メインOP, 片方だけ, 両方, 重ねてもよい武器]
    z＝表の武器のうち、ダメージアップの量を決められず、入れていないもの"""
    ky = lambda x: key(x, ELEM[t['char']]); _, m, n = B.solve(t); W = X.arms(t); U = [arm(t, w) for w in W]
    val = lambda u, mm, team: u['f'](X.at(u, mm, n, 1, {}, team)); out = dict(s=[], c=[], n=len(W), at=W[0]); wt = {}
    for j, L in enumerate(ok):
        Q = [x for x in L if ky(x)]; put = lambda x: m[:j] + (ky(x),) + m[j + 1:]
        pct = lambda u, team={}: (lambda v: {x: 100 * y / max(v.values()) for x, y in v.items()})({x: val(u, put(x), team) for x in Q})
        base = pct(t); lead = [x for x in Q if base[x] >= 99 or x in ('CR', 'CD')]; byw = [pct(u) for u in U]; cond = {}
        over = lambda p, x, k=1: p[x] > k * max(p[y] for y in lead)
        for x in L:
            if x in lead: continue
            if x not in base: cond[x] = ['er' if x == 'ER' else 'heal', None]; continue
            ws = [w for w, p in zip(W, byw) if over(p, x, 1.01)]
            if ws: cond[x] = ['w', ws]; continue
            for k, (grid, team) in UP.items():
                a = next((a for a in grid if over(pct(t, team(a)), x)), None)
                if a is not None: cond[x] = [k, a]; break
        if any(k == 'w' for k, _ in cond.values()): wt[j] = [Q, [[round(p[x]) for x in Q] for p in byw]]
        out['c'] += [[j, x, *c] for x, c in cond.items()]
        out['s'].append(sorted(([x, None if x not in base or x in ('CR', 'CD') else round(base[x]), 1 if x in lead else 2 if x in cond else 0] for x in L), key=lambda r: ((1, 2, 0).index(r[2]), r[1] is None, -(r[1] or 0))))
    if wt: out['w'] = [W, wt]
    z = [w for w in W if w in W2.UP['skip']]
    if z: out['z'] = z
    x = []; S, G = ([y for y in L if ky(y)] for L in ok[:2]); pair = lambda u: {(a, b): val(u, (ky(a), ky(b), m[2]), {}) for a in S for b in G}; P = pair(t); top = max(P.values(), default=1)
    for e in S:      # 砂だけ・杯だけなら、どちらでも90%以上なのに、両方だと落ちるもの
        one = min(max((P[e, b] for b in G if b != e), default=0), max((P[a, e] for a in S if a != e), default=0)) / top if e in G else 0
        if one >= .9 and P[e, e] / top < min(one - .04, .93): x.append([e, round(100 * one), round(100 * P[e, e] / top), [w for w, u in zip(W, U) if (lambda q: q[e, e] > .99 * max(q.values()))(pair(u))]])
    if x: out['x'] = x
    return out

def table():
    """{(キャラ, 型): guide の答え}。式のある火力の型だけ（支援のメインOPは、式の値だけでは決めていない）"""
    ok = eff_uses.type_mains(); return {(t['char'], t['name']): guide(t, ok[t['char'], t['name']]) for t in D.T if t['role'] != D.SUP}

if __name__ == '__main__':
    J = {1: '本命', 2: '条件しだい', 0: 'これも可'}; T = table()
    for k, g in T.items(): print(*k, '｜', ' ／ '.join(p + ' ' + '・'.join(f'{J[c]}:{name(x)}{"" if v is None else v}' for x, v, c in L) for p, L in zip('砂杯冠', g['s'])), *([f'｜{"砂杯冠"[j]}の{name(x)} {k}:{v}' for j, x, k, v in g['c'] if v is not None]), *([f'｜重ねると {name(e)} {a}→{b}' for e, a, b, _ in g.get('x', [])]))
    print(len(T), '型', {j: sum(len(L) > 1 and x[2] == c for g in T.values() for L in g['s'] for x in L) for c, j in J.items()}, '条件', {k: sum(c[2] == k for g in T.values() for c in g['c']) for k in ('w', 'd', 'a', 'er', 'heal')}, '重ねると落ちる', sum('x' in g for g in T.values()))
