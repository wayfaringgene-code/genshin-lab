#!/usr/bin/env python3
# 武器の固有効果の文（ゲームの日本語、精錬1）と武器の絵を用意する。幻想シアターの「合う武器」のカードで使う（docs/THEATER_LOOK.md）
#   使い方：python3 tools/build_wpn_text.py            … 文を src/theater/wpn_text.json に書き直し、足りない絵だけ取る
#           python3 tools/build_wpn_text.py --check    … 書かずに、印を付けた所を一覧で出す（目で見て確かめる用）
#           python3 tools/build_wpn_text.py --draft 武器名 … 新しい武器の psv（src/theater/wpn_kqm.json）の下書きを、原文から機械で出す
#   - 文は npm の genshin-db（非公式のデータ）から。版は DBV。手元に展開したものを使うときは環境変数 GENSHIN_DB に data.min.json の場所
#   - 計算に入れたもの（psv の a・c・s）が、文のどこにあたるかを機械で探して印を付ける。機械で決まらないものは OV に手で書く
#   - 出力：{武器名: {i:絵の番号, e:固有効果の名前, t:[文…]}}。文は「文字」か「[文字, [[項目, 攻撃種類]…], 添え書き]」の並び
#   - 絵は Enka.Network から1秒に1枚。128px の WebP にして src/icons/weapon/ に置く
import io, json, os, re, sys, tarfile, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DBV = '5.2.18'
OUT, ICON = os.path.join(ROOT, 'src', 'theater', 'wpn_text.json'), os.path.join(ROOT, 'src', 'icons', 'weapon')
KEY = {'会心ダメージ': 'cd', '会心率': 'cr', '元素チャージ効率': 'er', '元素熟知': 'em', 'HP上限': 'hpp', 'HP': 'hpp', '防御力': 'defp', '攻撃力': 'atkp'}; NM = '|'.join(KEY)
SRC = {'元素熟知': 'em', 'HP上限': 'hp', '防御力': 'def', '元素チャージ効率': 'er'}; KJ = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5}
# 機械で場所や倍率が決まらないもの：{武器: [(項目, 攻撃種類, 原文の言い回し（{番号} のまま）, 添え書き)]}。その武器の印は、ここに書いたものだけになる
OV = {'始まりの大魔術': [('atkp', '', '攻撃力がそれぞれ+{1}', '16%で計算')], '狩人の道': [('em>fatk', 'H', '元素熟知{1}分アップ', '')],
      # H・T・L・M は、その効果を計算に入れた子だけの印（セトス・ティナリ・アルハイゼン・ネフェル。src/theater/wpn_kqm.json の main）。Y は旅人（tools/types_def.py の CARD）
      '萃光の裁葉': [('cr', '', '会心率+{0}', ''), ('em>fatk', 'L', '元素熟知の{1}分アップ', '')], '真言の匣': [('cr', '', '会心率+{0}', ''), ('em', '', '元素熟知+{1}', ''), ('cd', 'M', '会心ダメージ+{2}', '×1.5')],
      '秘星の聖典': [('cd', '', '会心ダメージ+{0}', ''), ('em', '', '元素熟知+{1}', ''), ('em', '', '元素熟知+{2}', '×3')],
      'シンフォニーの鋳影': [('atkp', '', '攻撃力+{0}', '平均6%で計算'), ('em', '', '元素熟知+{1}', '平均40で計算')],
      '草薙の稲光': [('er>atkp', '', 'その超えた部分の{0}分、攻撃力', ''), ('er', '', '元素チャージ効率+{2}', '')], '香りのシンフォニスト': [('atkp', '', '攻撃力+{0}', ''), ('atkp', '', '攻撃力がさらに+{1}', ''), ('atkp', '', '攻撃力+{2}', '')],
      'サイフォスの月明かり': [('em>er', '', '元素チャージ効率+{0}', '')], '異端を狩る熔刃': [('atkp', '', '少なくとも{0}', '')], '静水流転の輝き': [('hpp', '', 'HP上限+{1}', '×2')], '狼牙': [('cr', 'EQ', '会心率+{1}', '×4'), ('cr', 'EQ', '会心率+{2}', '×4')],
      '「スーパーアルティメット覇王魔剣」': [('atkp', '', '攻撃力+{0}', ''), ('atkp', '', '攻撃力がさらに最大{1}', '')],
      '満悦の実': [('em', '', '元素熟知+{0}', '×5'), ('atkp', '', '攻撃力-5%', '×5')], '羅網の針': [('em', '', '元素熟知+{0}', ''), ('em', '', '元素熟知アップ効果がさらに+{1}', '')], '籠釣瓶一心': [('atkp', '', '攻撃力+15%', '')]}
# 人が見て決めるしかない言い回し（編成・敵・重ね方しだい）。下書きに「要確認」を付ける
ASK = re.compile(r'敵を倒し|拾った|次に登場|元の\d*|2倍|出身|元素タイプ|順序|ランダム|につき|ごとに|毎に、|旅人|HPが|以下の敵|魔導秘儀|輝映|月兆|少なくとも|人未満|変更|同時に|段階|消費|さらに')

def db():
    p = os.environ.get('GENSHIN_DB')
    if p: return json.load(open(p, encoding='utf-8'))
    with urllib.request.urlopen(f'https://registry.npmjs.org/genshin-db/-/genshin-db-{DBV}.tgz', timeout=120) as r: b = r.read()
    with tarfile.open(fileobj=io.BytesIO(b)) as t: return json.load(t.extractfile('package/src/min/data.min.json'))

tpl = lambda w: re.sub(r'<[^>]+>', '', w['effectTemplateRaw'])
def read(w):
    """原文 → [(項目, 重ねた合計, {番号}, 1つ分, 始まり, 終わり)]"""
    t, V, out = tpl(w), w['r1']['values'], []
    for sm in re.finditer(r'[^。\n]+。?', t):
        s, o = sm[0], sm.start(); nxt = re.match(r'\n?([^。\n]+)', t[sm.end():])
        for m in re.finditer(r'\{(\d+)\}', s):
            k = int(m[1]); raw = V[k].split('/')[-1]; pre, post = s[:m.start()], s[m.end():]; f = float(re.sub(r'[^\d.]', '', raw) or 0); val = f / 100 if '%' in raw else f
            g = re.search(r'(元素熟知|HP上限|防御力|元素チャージ効率)の?$', pre); h = re.match(r'(?:分|を基準に)[^。]*?(攻撃力|元素熟知)(?=が)', post)
            if g and h and not re.search('周囲|ダメージ', h[0]): ks, a, b = [SRC[g[1]] + '>' + {'攻撃力': 'fatk', '元素熟知': 'em'}[h[1]]], g.start(), m.end() + h.end()
            else:
                q = re.search(r'((?:(?:%s)(?:と|、|および|・)?(?:移動速度|攻撃速度)?)+)(?:(?:がさらに|がそれぞれ|が|をさらに|さらに)?\+|(?:がさらに|がそれぞれ|が|さらに))$' % NM, pre)
                if not q or re.search(r'(装備者を除|自身を除|他の?キャラ|フィールド上キャラ|フィールド上にいるキャラ)[^。]*$|敵の$', pre[:q.start()]): continue
                ks, a, b = [KEY[x] for x in re.findall(NM, q[1])], q.start(), m.end()
            N = 1
            if '/' not in V[k] and not re.search(r'(\d|[一二三四五])層(の時|持|に達|を持つ|以上|になった|の効果を持つ|ある時)[^。]*$', pre):
                st = r'最大(\d|[一二三四五])(?:層|重|回|つ|枚)'; x = re.search(st, post) or (nxt and '{' not in nxt[1] and re.search(st, nxt[1]))
                if x: N = int(KJ.get(x[1], x[1]))
            for kk in ks: out.append(('fatk' if kk == 'atkp' and '%' not in raw else kk, round(val * N, 6), k, val, o + a, o + b, V[k]))
    return out

def mark(n, w, p):
    """psv の項目ごとに、原文の場所を探す → [(始まり, 終わり, 項目, 攻撃種類, 添え書き)], 見つからなかった項目"""
    R, out, miss, t = read(w), [], [], tpl(w)
    if n in OV:
        for k, z, q, nt in OV[n]:
            assert t.count(q) == 1, (n, q); out.append((t.index(q), t.index(q) + len(q), k, z, nt))
        return out, miss
    used = set()
    for e in p.get('a', []) + [e for c in p.get('c', []) for e in c[1]]:
        k, v, z = e; c = [x for x in R if x[0] == k and (x[2], k) not in used]; eq = lambda a, b: abs(a - b) < 1e-6
        f = [x for x in c if eq(x[1], v)][:1] or (c if c and eq(sum(x[1] for x in c), v) else []) or [x for x in c if x[3] and eq(v / x[3], round(v / x[3])) and 1 < round(v / x[3]) <= 6][:1]
        if not f: miss.append((n, k, v))
        for x in f:
            used.add((x[2], k)); tm = round((v if len(f) == 1 else x[1]) / x[3]); out.append((x[4], x[5], k, z, x[6].split('/')[-1] + 'で計算' if '/' in x[6] else f'×{tm}' if tm > 1 else ''))
    return out, miss

def cut(w, M):
    """文ごとに分け、印の所を [文字, [[項目, 攻撃種類]…], 添え書き] にする"""
    t, V = tpl(w), w['r1']['values']; fill = lambda s: re.sub(r'\{(\d+)\}', lambda m: V[int(m[1])], s); G = {}
    for a, b, k, z, nt in M: g = G.setdefault((a, b), [[], nt]); g[0].append([k, z])
    out = []
    for sm in re.finditer(r'[^。\n]+。?', t):
        i, L = sm.start(), []
        for (a, b), (ks, nt) in sorted(G.items()):
            if not sm.start() <= a < sm.end(): continue
            assert b <= sm.end() and a >= i, (t[a:b], '印が重なっている')
            if a > i: L.append(fill(t[i:a]))
            L.append([fill(t[a:b]), ks, nt]); i = b
        if i < sm.end(): L.append(fill(t[i:sm.end()]))
        out.append(L[0] if len(L) == 1 and isinstance(L[0], str) else L)
    return out

def main():
    D = db(); W = {w['name']: (i, w) for i, w in D['data']['Japanese']['weapons'].items()}; im = D['image']['weapons']
    if '--draft' in sys.argv:
        n = sys.argv[sys.argv.index('--draft') + 1]; w = W[n][1]; t = tpl(w); print(n, w['r1']['description']); print('  下書き', json.dumps([[x[0], x[1], ''] for x in read(w)], ensure_ascii=False), '｜要確認：' + '・'.join(sorted(set(ASK.findall(t)))) if ASK.search(t) else '｜機械で読めた（それでも一度は目で見る）'); return
    psv = json.load(open(os.path.join(ROOT, 'src', 'theater', 'wpn_kqm.json'), encoding='utf-8'))['psv']; out, miss = {}, []
    for n, p in psv.items():
        if n not in W: miss.append((n, '原文なし', '')); continue
        i, w = W[n]; M, ms = mark(n, w, p); miss += ms; out[n] = {'i': str(w['id']), 'e': w['effectName'], 't': cut(w, M)}
        if '--check' in sys.argv and M: print(n, '｜', ' '.join(f'【{x[0]}{" " + x[2] if x[2] else ""}＝{",".join(k + (":" + z if z else "") for k, z in x[1])}】' for s in out[n]['t'] if not isinstance(s, str) for x in s if not isinstance(x, str)))
    print(f'文 {len(out)}本・場所が決まらない {len(miss)}', miss)
    if '--check' in sys.argv: return
    assert not miss, 'OV に手で書く'
    open(OUT, 'w', encoding='utf-8', newline='\n').write('{\n' + ',\n'.join(json.dumps(k, ensure_ascii=False) + ':' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) for k, v in out.items()) + '\n}\n')
    from PIL import Image
    os.makedirs(ICON, exist_ok=True); bad = []
    for n, v in out.items():
        f = os.path.join(ICON, v['i'] + '.webp'); m = im[W[n][0]]
        if os.path.exists(f): continue
        for nm in (m.get('filename_awakenIcon'), m.get('filename_icon')):
            try:
                with urllib.request.urlopen(urllib.request.Request(f'https://enka.network/ui/{nm}.png', headers={'User-Agent': 'icon-fetch/1.0'}), timeout=30) as r: Image.open(io.BytesIO(r.read())).convert('RGBA').resize((128, 128), Image.LANCZOS).save(f, 'WEBP', quality=80, method=6); break
            except Exception as e: err = e
            finally: time.sleep(1)
        else: bad.append(f'{n}（{err}）')
    print('絵', len(os.listdir(ICON)), '枚。取れなかった', bad)

if __name__ == '__main__': main()
