#!/usr/bin/env python3
# 「使い方」（火力・回復・シールドなど）ごとの有効OPとメインOPを、src/eff_draft.csv から作る（メインOPの表はここだけ）。build_card.py・build_pages.py・build_eff_guide.py が使う
#   embed() ＝ {キャラ: [{t:名前, s:支援なら1, v:[有効OPの組, …], ty:[シアターの式の型]}]}
#     m:[v と同じ順の [砂, 杯, 冠]。空＝どれでもよい], g:メインOPの出どころ（無い＝KQMのガイドの表、1＝KQMに表がなくこのアプリの見立て、2＝KQMの表に式などから足した）
#   v が2つ以上なのは支援だけ（チャージを数えるか・西風武器を持たせるか）。どれかは画面のボタンで選ぶ。押していなければ聖遺物から推定する（src/lab.html の usePick）
#   有効OPが同じ使い方は1つにまとめる（選んでも何も変わらないため）
# 使い方: python3 tools/eff_uses.py（一覧を出す）
import csv, re
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent / 'src'
FIRE, BST, AUX = '本人の火力', '元素爆発を切らさない', ('チャージ込み', '西風武器', '会心率だけ')
CODE = {'会心率': 'CR', '会心ダメージ': 'CD', '攻撃力%': 'ATK%', 'HP%': 'HP%', '防御力%': 'DEF%', '元素熟知': 'EM', '元素チャージ効率': 'ER'}
rd = lambda f: list(csv.DictReader((SRC / f).open(encoding='utf-8-sig')))
ops = lambda r: r['有効OPの案'].split('・')
# メインOP。ゲームで付くものだけを書ける
MAIN = {**CODE, '治癒効果': 'HEAL', '物理ダメージ': 'PHYS', **{x + '元素ダメージ': 'DMG_' + x for x in '炎水氷雷風岩草'}}
FIVE = ['HP%', 'ATK%', 'DEF%', 'EM']; CAN = {'砂': FIVE + ['ER'], '杯': FIVE + ['PHYS'] + ['DMG_' + x for x in '炎水氷雷風岩草'], '冠': FIVE + ['CR', 'CD', 'HEAL']}
def mains(r):
    out = []
    for s in CAN:
        L = [MAIN.get(x, x) for x in r[s].split('・') if x]
        assert all(x in CAN[s] for x in L) and len(L) == len(set(L)), f'src/eff_draft.csv：{r["キャラ"]}「{r["型"]}」の{s}「{r[s]}」'
        out.append(L)
    return out
def join(a, b): return [x + [y for y in z if y not in x] if x and z else [] for x, z in zip(a, b)]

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

def one_job(U):
    """支援の使い方が1つだけの子。式の型は、名前が違っても（「味方へのバフ」と「味方への熟知バフ」など）その使い方に結ぶ。2つ以上ある子は、名前の一致で結ぶ"""
    n = [u['n'] for u in U if u['r']['仕事'] != FIRE]; return {x for x in n if n.count(x) == 1}

def title(ts):
    """有効OPが同じ使い方の名前を1つに：「重撃（星電導）」「重撃（溶解）」→「重撃（星電導・溶解）」"""
    m = [re.fullmatch(r'(.+?)（(.+)）', t) for t in ts]
    return f'{m[0][1]}（{"・".join(x[2] for x in m)}）' if len(ts) > 1 and all(m) and len({x[1] for x in m}) == 1 else '／'.join(ts)

def embed():
    out = {}; types = {}; U = group(rd('eff_draft.csv')); one = one_job(U)
    for r in rd('types.csv'): types.setdefault(r['キャラ'], []).append(r)
    order = list(CODE.values()); base = {r['キャラ'].strip(): {CODE[o] for o in r['有効OP'].split('・') if o in CODE} for r in rd('builds.csv')}
    for u in U:
        L = out.setdefault(u['n'], []); s = int(u['r']['仕事'] != FIRE)
        assert all(r['メインOPの根拠'] for r in u['G']), f'src/eff_draft.csv：{u["n"]}「{u["t"]}」のメインOPがない'
        vm = sorted(((sorted((CODE[o] for o in ops(r)), key=order.index), mains(r)) for r in u['G']), key=lambda x: len(x[0])); v, m = [x[0] for x in vm], [x[1] for x in vm]
        on = {('ER' in x, 'CR' in x) for x in v}; assert not s or len(on) == len(v) == len({a for a, _ in on}) * len({b for _, b in on}), (u['n'], u['t'], v)      # 2つのボタンの、どの押し方にも組がある
        ty = [r['型'] for r in types.get(u['n'], []) if (r['役割'] == 'サポート') == bool(s) and (s and u['n'] in one or r['型'] == u['t'])]
        same = next((x for x in L if x['s'] == s and x['v'] == v), None)
        if same: same['ts'].append(u['t']); same['ty'] += [t for t in ty if t not in same['ty']]; same['m'] = [join(a, b) for a, b in zip(same['m'], m)]
        else: L.append(dict(ts=[u['t']], s=s, v=v, ty=ty, m=m, **({'KQM': {}}.get(u['r']['メインOPの根拠'], {'g': 2 if u['r']['メインOPの根拠'].startswith('KQM') else 1}))))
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

def type_mains():
    """シアターの式の型ごとのメインOP → {(キャラ, 型): [砂, 杯, 冠]}。支援は、その使い方のどの組でもよいもの全部"""
    out = {}
    U = group(rd('eff_draft.csv')); one = one_job(U)
    for r in rd('types.csv'):
        G = [x for u in U if u['n'] == r['キャラ'] and (u['r']['仕事'] != FIRE) == (r['役割'] == 'サポート') and (r['役割'] == 'サポート' and u['n'] in one or u['t'] == r['型']) for x in u['G']]
        m = mains(G[0])
        for x in G[1:]: m = join(m, mains(x))
        out[r['キャラ'], r['型']] = [x or CAN[k] for x, k in zip(m, CAN)]      # 空＝どれでもよい
    return out

if __name__ == '__main__':
    E = embed(); m = {n: L for n, L in E.items() if len(L) > 1}
    for n, L in m.items(): print(n, ' ／ '.join(f"[{x['t']}] {'|'.join('+'.join(v) for v in x['v'])} {x['ty'] or ''} メイン {'|'.join('/'.join('+'.join(y) for y in m) for m in x['m'])}" for x in L))
    print(len(E), '人。使い方を選べるのは', len(m), '人')
