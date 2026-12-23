#!/usr/bin/env python3
# キャラの元素の表（src/theater/elements.json：日本語名 → 炎・水・風・雷・草・氷・岩）を、Enka.Network の公式リポジトリから作る。
#   使い方：python3 tools/build_elements.py <EnkaNetwork/API-docs の store/gi のフォルダ>
#   - avatars.json（元素）と locs.json（日本語名）だけを使う。新キャラが出たら取り直して回す
#   - 旅人は元素を変えられるので「*」（どの月でも対象になる）
import csv, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'src', 'theater', 'elements.json')
EL = {'Fire': '炎', 'Water': '水', 'Wind': '風', 'Electric': '雷', 'Grass': '草', 'Ice': '氷', 'Rock': '岩'}

g = sys.argv[1]
ld = lambda f: json.load(open(os.path.join(g, f), encoding='utf-8'))
ja, out = ld('locs.json')['ja'], {}
for k, v in ld('avatars.json').items():
    n = ja.get(str(v.get('NameTextMapHash')))
    if n and v.get('Element') in EL: out[n] = EL[v['Element']]
out['旅人'] = '*'
json.dump(dict(sorted(out.items())), open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
names = [r['キャラ'].strip() for r in csv.DictReader(open(os.path.join(ROOT, 'src', 'builds.csv'), encoding='utf-8-sig'))]
print(f'書いた {len(out)}人', '／ builds.csv にあって元素が分からない：', '・'.join(n for n in names if n not in out) or 'なし')
