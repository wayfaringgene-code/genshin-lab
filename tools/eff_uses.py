#!/usr/bin/env python3
# 有効OPの「使い方」（火力・回復・シールドなど）を src/eff_draft.csv から作る。build_card.py・build_pages.py・build_eff_guide.py が使う
#   embed() ＝ {キャラ: [{t:名前, s:支援なら1, v:[有効OPの組, …], ty:[シアターの式の型]}]}
#   v が2つ以上なのは支援だけ（チャージ・会心率を数えるか）。どれで数えるかは、画面のほうが聖遺物から決める（src/lab.html の useEff）
#   有効OPが同じ使い方は1つにまとめる（選んでも何も変わらないため）
# 使い方: python3 tools/eff_uses.py（一覧を出す）
import csv, re
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent / 'src'
FIRE, BST, AUX = '本人の火力', '元素爆発を切らさない', ('チャージ込み', '西風武器', '会心率だけ')
CODE = {'会心率': 'CR', '会心ダメージ': 'CD', '攻撃力%': 'ATK%', 'HP%': 'HP%', '防御力%': 'DEF%', '元素熟知': 'EM', '元素チャージ効率': 'ER'}
rd = lambda f: list(csv.DictReader((SRC / f).open(encoding='utf-8-sig')))
ops = lambda r: r['有効OPの案'].split('・')

def group(ALL):
    """使い方ごとにまとめる（支援は、チャージ・会心率のあり／なしを1つに）→ [{n:キャラ, r:代表の行, t:名前, G:[行, …]}]"""
    R = [r for r in ALL if not r['扱い']]; U = []
    for n in dict.fromkeys(r['キャラ'] for r in R):
        L = [r for r in R if r['キャラ'] == n]; g = {}
        U += [dict(n=n, r=r, t=r['ひとこと'] or r['型'], G=[r]) for r in L if r['仕事'] == FIRE]
        for r in L:
            if r['仕事'] != FIRE: g.setdefault((r['仕事'], r['ひとこと'] if r['仕事'] == BST else ''), []).append(r)
        for (job, h), G in g.items():
            t = h or next((r['型'] for r in G if r['型'] not in AUX), '') or next((r['ひとこと'] for r in G if r['ひとこと']), '') or next(r['ひとこと'] for r in ALL if r['キャラ'] == n and r['仕事'] == job and r['ひとこと'])
            U.append(dict(n=n, r=G[0], t=t, G=G))
    return U

def title(ts):
    """有効OPが同じ使い方の名前を1つに：「重撃（星電導）」「重撃（溶解）」→「重撃（星電導・溶解）」"""
    m = [re.fullmatch(r'(.+?)（(.+)）', t) for t in ts]
    return f'{m[0][1]}（{"・".join(x[2] for x in m)}）' if len(ts) > 1 and all(m) and len({x[1] for x in m}) == 1 else '／'.join(ts)

def embed():
    out = {}; types = {}
    for r in rd('types.csv'): types.setdefault(r['キャラ'], []).append(r)
    order = list(CODE.values()); base = {r['キャラ'].strip(): {CODE[o] for o in r['有効OP'].split('・') if o in CODE} for r in rd('builds.csv')}
    for u in group(rd('eff_draft.csv')):
        L = out.setdefault(u['n'], []); s = int(u['r']['仕事'] != FIRE)
        v = sorted((sorted((CODE[o] for o in ops(r)), key=order.index) for r in u['G']), key=len)
        ty = [r['型'] for r in types.get(u['n'], []) if (r['役割'] == 'サポート') == bool(s) and (s or r['型'] == u['t'])]
        same = next((x for x in L if x['s'] == s and x['v'] == v), None)
        if same: same['ts'].append(u['t']); same['ty'] += [t for t in ty if t not in same['ty']]
        else: L.append(dict(ts=[u['t']], s=s, v=v, ty=ty))
    for n, L in out.items():
        fire = sum(not x['s'] for x in L)
        for x in L:
            ts = x.pop('ts'); x['t'] = '火力' if not x['s'] and fire == 1 else title(ts)
        # 聖遺物がまだない子は、いちばん前の使い方で始める：これまでの初期値（builds.csv の有効OP）に近いものを前に
        old = base.get(n, set()); near = lambda x: max(len(old & set(v)) / len(old | set(v)) for v in x['v'])
        top = max(L, key=near); L.sort(key=lambda x: x is not top)
        assert len({x['t'] for x in L}) == len(L), (n, [x['t'] for x in L])
        miss = [r['型'] for r in types.get(n, []) if sum(r['型'] in x['ty'] for x in L) != 1]
        assert not miss, f'{n} の式の型「{"・".join(miss)}」に合う使い方が1つに決まらない（src/types.csv と src/eff_draft.csv）'
    return out

if __name__ == '__main__':
    E = embed(); m = {n: L for n, L in E.items() if len(L) > 1}
    for n, L in m.items(): print(n, ' ／ '.join(f"[{x['t']}] {'|'.join('+'.join(v) for v in x['v'])} {x['ty'] or ''}" for x in L))
    print(len(E), '人。使い方を選べるのは', len(m), '人')
