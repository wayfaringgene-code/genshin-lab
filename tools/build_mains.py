#!/usr/bin/env python3
"""合うメインOPの中で、どれが本命かを式から計算する（docs/EFF_ALL.md）。使えるメインOPは src/eff_draft.csv で人が決め、ここはその中の順番だけを出す。
手で書く表ではないので、ファイルには残さない。組み立てのたびに計算し、シアター（build_theater.py）と計算式の一覧（build_formulas.py）が使う
使い方: python3 tools/build_mains.py（一覧を出す）
  - お手本の装備の1か所だけを替えて比べる。サブOPはお手本のまま
  - 武器は、KQMがおすすめに挙げているもの全部（build_impact.py の arms・arm。精錬1、条件つきの効果も発動）。味方のバフは「元素ダメージ+50%」「攻撃力+1000」の2通り
  - 本命＝基準の武器・バフなしで1番（差が1%未満なら同着）。ほかの武器・バフで1%以上の差をつけて1番になるものは、武器しだい・バフしだい"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_types as B, build_impact as X, eff_uses
D = B.D
KEY = {'CR': 'cr', 'CD': 'cd', 'ATK%': 'atkp', 'HP%': 'hpp', 'DEF%': 'defp', 'EM': 'em', 'PHYS': 'phys'}; key = lambda x: 'ele' if x[:4] == 'DMG_' else KEY.get(x)      # チャージ・治癒効果は、火力では測れない
NAME = {v: k for k, v in eff_uses.MAIN.items() if v[:4] != 'DMG_'}; name = lambda x: NAME.get(x) or x[4:] + '元素ダメージ'
DMG = {'ele': .4, 'phys': .4}      # 武器の「ダメージアップ」は量を持っていない（wpn_kqm.json の d は、あるなしだけ）。元素の杯と効果が重なるので、大きめに+40%あるとみなして、1番が替わりうるかだけを見る
BUFF = {'e': {'ele': .5}, 'a': {'fatk': 1000}}
HALF = lambda n: {k: 2 + (y - 2) * .5 for k, y in n.items()}

def mains_of(t, ok):
    """[[(メインOP, 何%か。測らないものは None), …] × 砂・杯・冠]。根拠の検査用。サブOPは、お手本のままと、自由な分を半分にした2通りの良いほう（会心の上限で、たまたま低く出るのを避ける）。
    会心率と会心ダメージの冠は、サブOPしだいで入れ替わるので数字を出さない"""
    _, m, n = B.solve(t); out = []
    for j, L in enumerate(ok):
        v = {x: [t['f'](B.state(t, m[:j] + (key(x),) + m[j + 1:], z)) for z in (n, HALF(n))] for x in L if key(x)}
        top = [max(x[q] for x in v.values()) for q in (0, 1)] if v else []
        out.append([(x, None if x not in v or x in ('CR', 'CD') else 100 * max(v[x][q] / top[q] for q in (0, 1))) for x in L])
    return out

def guide(t, ok):
    """1つの型の答え。s＝砂・杯・冠ごとの [メインOP, %（測らないものは null）, 印]。印：1 本命／'w' 武器しだい／'b' バフしだい／0 これも可／'er' チャージ／'-' 測れない
    w＝武器ごとの数字 {武器名の並び, 部位:[[%…]…]}（武器で1番が替わる部位だけ）、d＝ダメージアップの大きい武器で1番になりうるもの、b＝バフで1番になるもの、x＝同じメインOPを砂と杯に重ねると落ちるもの [メインOP, 片方だけ, 両方, 重ねてもよい武器]"""
    _, m, n = B.solve(t); W = X.arms(t); U = [X.arm(t, w) for w in W]
    val = lambda u, mm, team: u['f'](X.at(u, mm, n, 1, {}, team)); out = dict(s=[], n=len(W), at=W[0]); wt = {}; bf = []; df = []
    for j, L in enumerate(ok):
        Q = [x for x in L if key(x)]; put = lambda x: m[:j] + (key(x),) + m[j + 1:]
        pct = lambda u, team={}: (lambda v: {x: 100 * y / max(v.values()) for x, y in v.items()})({x: val(u, put(x), team) for x in Q})
        base = pct(t); tag = {x: 1 if base[x] >= 99 or x in ('CR', 'CD') else 0 for x in Q}; lead = {x for x in Q if tag[x]}
        win = lambda p: [x for x in Q if not tag[x] and p[x] > 1.01 * max(p[y] for y in lead)] if lead else []
        byw = [pct(u) for u in U]; more = {x for w, u in zip(W[1:], U[1:]) if X.WPN['psv'].get(w, {}).get('d') for x in win(pct(u, DMG))}; hit = {x for p in byw for x in win(p)}; hb = {(x, k) for k, team in BUFF.items() for x in win(pct(t, team))}
        if hit: wt[j] = [Q, [[round(p[x]) for x in Q] for p in byw]]
        df += [[j, x] for x in Q if x in more - hit]
        bf += [[j, x, k] for x, k in sorted(hb) if x not in hit | more]
        out['s'].append(sorted(([x, None, 'er' if x == 'ER' else '-'] if x not in base else [x, None if x in ('CR', 'CD') else round(base[x]), tag[x] or ('w' if x in hit | more else 'b' if any(x == y for y, _ in hb) else 0)] for x in L), key=lambda r: (r[2] != 1, r[2] not in ('w', 'b'), r[1] is None, -(r[1] or 0))))
    if wt: out['w'] = [W, wt]
    if df: out['d'] = df
    if bf: out['b'] = bf
    x = []; S, G = ([y for y in L if key(y)] for L in ok[:2]); pair = lambda u: {(a, b): val(u, (key(a), key(b), m[2]), {}) for a in S for b in G}; P = pair(t); top = max(P.values(), default=1)
    for e in S:      # 砂だけ・杯だけなら、どちらでも90%以上なのに、両方だと落ちるもの
        one = min(max((P[e, b] for b in G if b != e), default=0), max((P[a, e] for a in S if a != e), default=0)) / top if e in G else 0
        if one >= .9 and P[e, e] / top < min(one - .04, .93): x.append([e, round(100 * one), round(100 * P[e, e] / top), [w for w, u in zip(W, U) if (lambda q: q[e, e] > .99 * max(q.values()))(pair(u))]])
    if x: out['x'] = x
    return out

def table():
    """{(キャラ, 型): guide の答え}。式のある火力の型だけ（支援のメインOPは、式の値だけでは決めていない）"""
    ok = eff_uses.type_mains(); return {(t['char'], t['name']): guide(t, ok[t['char'], t['name']]) for t in D.T if t['role'] != D.SUP}

if __name__ == '__main__':
    J = {1: '本命', 'w': '武器しだい', 'b': 'バフしだい', 0: 'これも可', 'er': 'チャージ', '-': '測れない'}; T = table()
    for k, g in T.items(): print(*k, '｜', ' ／ '.join(p + ' ' + '・'.join(f'{J[c]}:{name(x)}{"" if v is None else v}' for x, v, c in L) for p, L in zip('砂杯冠', g['s'])), *([f'重ねると {name(e)} {a}→{b}' for e, a, b, _ in g.get('x', [])]))
    print(len(T), '型　武器で替わる', sum('w' in g or 'd' in g for g in T.values()), '　バフで替わる', sum('b' in g for g in T.values()), '　重ねると落ちる', sum('x' in g for g in T.values()))
