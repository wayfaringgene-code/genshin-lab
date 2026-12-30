#!/usr/bin/env python3
# カードの火力（武器のダメージアップの量と精錬を入れたもの）を、画面の計算を使わずに Python で出す。tools/check_card_mains.mjs が、カードの数字と突き合わせるのに呼ぶ
#   入力（標準入力）：[[キャラ, 型, 武器, 精錬, 条件つきも発動か, [聖遺物の合計…], 足すもの]…]　出力：[[値…]…]
#   式は types_def.py のものをそのまま動かし、枠（up・upe・rx）は S と star() の側で足す。画面側（tools/calc_js.py の with_up）は式の文を書き換えるので、作り方が違う
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import types_def as D
R = lambda f: json.load(open(os.path.join(os.path.dirname(D.__file__), '..', 'src', 'theater', f), encoding='utf-8')); LOOK, WPN, UP = R('look.json'), R('wpn_kqm.json'), R('wpn_up.json')
for _z in ('own', 'main', 'hp', 'df'): WPN[_z] = {**WPN[_z], **D.CARD[_z]}      # カードだけの子（旅人）
LOOK['weapon_of'] = {**LOOK['weapon_of'], **D.CARD['weapon_of']}
T = {(t['char'], t['name']): t for t in D.T + D.TC}; RXN = [0]; star0 = D.star; D.star = lambda em, r=0: star0(em, r) + RXN[0]
class S(D.S):
    def __getattr__(s, k): return s.get(k, 0) + (s.get('up', 0) if k in ('phys', 'ele', 'ele2') else 0) + (s.get('upe', 0) if k in ('ele', 'ele2') else 0)      # ele・phys には、ダメージアップも足して見せる。dmg() も ele を読むので、これで足りる
def base(c, t, w, r, full):
    look = LOOK['weapons'][LOOK['weapon_of'][c]]; x, x0 = look.get(w) or WPN['star3'][w], look[t['weapon']]; key = c + '｜' + t['name']; s, cv = S(cr=.05, cd=.5, er=1), []
    def add(k, v, cap=None):
        if '>' in k: cv.append((k, v, cap))
        else: s[k] = s.get(k, 0) + v
    for d in (t['base'], t['show'], t['buff']):
        for k, v in d.items(): add(k, v)
    s['ba'] = s.get('ba', 0) + x[0] - x0[0]; add(x0[1], -x0[2]); add(x[1], x[2]); s['bh'] = s.get('bh') or WPN['hp'].get(c, 0); s['bd'] = s.get('bd') or WPN['df'].get(c, 0)
    for k, v in WPN['own'].get(key, WPN['own'].get(c, [])): add(k, -v, .8 if k == 'er>atkp' else None)
    for k, v in UP['own'].get(key, {}).items(): add(k, -v)
    p, rf, main = WPN['psv'].get(w, {}), UP['r'].get(w, {}), WPN['main'].get(c, ''); hit = lambda z: not z or bool(set(z) & set(main))
    for q, L in (('a', p.get('a', [])), ('c', [e for y in p.get('c', []) for e in y[1]] if full else [])):
        for i, (k, v, z) in enumerate(L):
            y = None if rf == 0 else (rf.get(q) or [None] * len(L))[i]
            if hit(z): add(k, v if rf == 0 else y[r - 1] if y else v * (1 + (r - 1) / 4), (.8, .9, 1, 1.1, 1.2)[r - 1] if k == 'er>atkp' else None)
    en = UP['energy'].get(c, 80); rx = UP['rx'].get(key, {})
    for k, V, z, cond, *cap in UP['up'].get(w, []):
        if cond == '@60' and not 40 < en <= 60 or cond == '@40' and en > 40 or cond and cond[0] != '@' and not full: continue
        g = max([rx.get(y, 0) for y in z.split()] or [0]) if k == 'rx' else hit(z)
        if g: add(k, g * V[r - 1], cap[0][r - 1] if cap else None)
    return s, cv
def val(t, s, cv, v, more):
    y = S(s)
    for d in (v, more):
        for k, x in d.items(): y[k] = y.get(k, 0) + x
    y['fatk'] = y.get('fatk', 0) - 311; y['fhp'] = y.get('fhp', 0) - 4780; z = S(y)      # 羽と花は、聖遺物の合計に入っている
    for k, m, cap in cv:
        a, b = k.split('>'); x = {'hp': y.hp, 'def': y.defe, 'er': lambda: max(0, y.er - 1)}.get(a, lambda: y.get(a, 0))(); q = m * x
        z[b] = z.get(b, 0) + (math.copysign(min(cap, abs(q)), m) if cap else q)
    RXN[0] = z.get('rx', 0); f = t['f'](z); up = z.get('up', 0) + z.get('upe', 0)
    if t['char'] == 'チャスカ': f += z.atk() * 3 * 2.998 * up * z.crit()      # ほかの元素の矢3本。杯の元素は効かないが、武器のダメージアップは効く
    rx, RXN[0] = RXN[0], 0      # 残すと、このあとに t['f'] を直に呼ぶ計算（tools/build_mains.py）へ混ざる
    return f + (rx if '開花' in t['name'] and '月' not in t['name'] and t['f'](S()) == 1 else 0)      # 開花・超開花・烈開花は star() を使わない式
def main():
    out = []
    for c, ty, w, r, full, V, more in json.load(sys.stdin): t = T[c, ty]; s, cv = base(c, t, w, r, full); out.append([val(t, s, cv, v, more) for v in V])
    json.dump(out, sys.stdout)
if __name__ == '__main__': main()
