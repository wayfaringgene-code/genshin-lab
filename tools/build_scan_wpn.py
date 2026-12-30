#!/usr/bin/env python3
"""動画の読み取り（src/scanner）が武器の画面を読むときの表を作る → src/scanner/weapons.js（docs/WEAPON_SCAN.md）
使い方: python3 tools/build_scan_wpn.py（--check で、表が古くないかだけを見る）。原文は genshin-db。手元にあれば環境変数 GENSHIN_DB に data.min.json の場所
中身：list＝武器ごとに [名前, 種類, ★, サブOP, 基礎攻撃力のもと, 伸び方, サブOPのもと, 伸び方, 突破で足す攻撃力]。読んだ名前とLvが、画面の基礎攻撃力・サブOPの値と合うかを確かめるのに使う
　　　chars＝data.js（Genshin Optimizer）にまだいないキャラの名前（英語のキー → 日本語名）。聖遺物の「◯◯装備済」にも使う"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_wpn_text import db
OUT = Path(__file__).resolve().parent.parent / 'src/scanner/weapons.js'
SUB = {'攻撃力': 'atk_', 'HP': 'hp_', '防御力': 'def_', '元素熟知': 'eleMas', '元素チャージ効率': 'enerRech_', '会心率': 'critRate_', '会心ダメージ': 'critDMG_', '物理ダメージ': 'physical_dmg_'}

def text():
    D = db(); W, ST, CV = D['data']['Japanese']['weapons'], D['stats']['weapons'], D['curve']['weapons']; names, rows = [], []
    r3 = lambda v: round(v, 4)
    def cid(n):
        if n not in names: names.append(n)
        return names.index(n)
    for i, w in W.items():
        s = ST[i]; sub = w.get('mainStatText') or ''; assert not sub or sub in SUB, (w['name'], sub)
        row = [w['name'], w['weaponText'], int(w['rarity']), SUB.get(sub, ''), r3(s['base']['attack']), cid(s['curve']['attack']), r3(s['base']['specialized'] or 0), cid(s['curve']['specialized']) if sub else 0, [r3(p['attack']) for p in s['promotion']]]
        if row not in rows: rows.append(row)      # 「一心伝」名刀だけは、同じ名前で中身の違うものが3本ある
    j = (OUT.parent / 'data.js').read_text(encoding='utf-8'); have = set(json.JSONDecoder().raw_decode(j, j.index('{', j.index('GSCAN_DATA')))[0]['chars'].values()) | {'空', '蛍', '旅人'}
    E, J = D['data']['English']['characters'], D['data']['Japanese']['characters']; chars = {re.sub(r'[^A-Za-z]', '', ''.join(w[:1].upper() + w[1:] for w in E[i]['name'].split())): c['name'] for i, c in J.items() if c['name'] not in have and '元素' not in c['name']}
    d = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    return ('/* 武器のデータ：genshin-db（theBowja/genshin-db）から tools/build_scan_wpn.py が作る。手で直さない */\n(function(g){g.GSCAN_WPN={"curves":['
            + ',\n'.join(d([r3(CV[str(l)][n]) for l in range(1, 91)]) for n in names) + '],\n"list":[\n' + ',\n'.join(map(d, rows)) + '\n],\n"chars":' + d(chars) + '};})(typeof window!=="undefined"?window:globalThis);\n'), len(rows), chars

if __name__ == '__main__':
    t, n, ch = text()
    if '--check' in sys.argv: assert OUT.read_text(encoding='utf-8') == t, 'src/scanner/weapons.js が古い。作り直す'; print('weapons.js は原文と合っています', n, '本')
    else: OUT.write_text(t, encoding='utf-8', newline='\n'); print('wrote', OUT, n, '本', len(t.encode()), ch)
