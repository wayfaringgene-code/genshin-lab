#!/usr/bin/env python3
# 有効OPの下書き（src/eff_draft.csv。全キャラ×役割・型）を、似た変更ごとにまとめた見比べ表にする。まだどのアプリにもつないでいない（docs/EFF_ALL.md）
#   使い方：python3 tools/build_eff.py <出力先.html> [--ok 名前・名前…]。--ok は持ち主がOKした子を src/eff_ok.json に記録する（案が変わると、その子は自動で「まだ」に戻る）。
#   ランクの動きは src/eff_days.json（node tools/make_eff_days.mjs で作り直す）
import base64, csv, hashlib, html, json, sys
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent / 'src'
R = list(csv.DictReader(open(SRC / 'eff_draft.csv', encoding='utf-8'))); e = html.escape; ER = '元素チャージ効率'
DAYS, ICON = json.loads((SRC / 'eff_days.json').read_text(encoding='utf-8')), json.loads((SRC / 'icons' / 'icons.json').read_text(encoding='utf-8'))
SH = {'会心率': '会心率', '会心ダメージ': '会心ダメ', '攻撃力%': '攻撃力', 'HP%': 'HP', '防御力%': '防御力', '元素熟知': '熟知', ER: 'チャージ', '攻撃力': '攻撃力（固定値）'}
OPS = ['会心率', '会心ダメージ', '攻撃力%', 'HP%', '防御力%', '元素熟知', ER]
# 影響度（src/impact_all.csv。python3 tools/build_impact_rough.py で作り直す）
IMP = {(r['キャラ'], r['仕事'], r['型']): {k: int(r[k].split('/')[0]) for k in OPS} for r in csv.DictReader(open(SRC / 'impact_all.csv', encoding='utf-8'))}
g = lambda v: '大' if v >= 60 else '中' if v >= 30 else '小' if v >= 5 else 'なし'
def chip(x, r, c=''):
  if x not in OPS: return f'<i class="{c}">{SH[x]}</i>'
  if r['兼ねる仕事'].startswith(x + '='): return f'<i class="{c}">{SH[x]}<s>{r["兼ねる仕事"].split("=")[1]}</s></i>'
  if x == '会心率' and r['型'] == '西風武器': return f'<i class="{c}">{SH[x]}<s>西風用</s></i>'
  if x == ER and r['仕事'] != '本人の火力': return f'<i class="{c}">{SH[x]}<s>必要量まで</s></i>'
  v = IMP[r['キャラ'], r['仕事'], r['型']][x]; return f'<i class="{c} {dict(大="v3", 中="v2", 小="v1", なし="v1")[g(v)]}">{SH[x]}<b>{v}</b><s>{g(v)}</s></i>'
def rest(r):
  """入れていないOPのうち、影響度が10以上のもの"""
  L = [x for x in OPS if x not in r['有効OPの案'].split('・') and IMP[r['キャラ'], r['仕事'], r['型']][x] >= 10]
  return '<div class="r"><span>入れない</span>' + ''.join(chip(x, r) for x in L) + '</div>' if L else ''
def odd(L):
  """数字と案が食い違うところ。境目（25〜35）は、KQMの順番に載っていれば入れる・いなければ外す"""
  o = []
  for r in L:
    v = IMP[r['キャラ'], r['仕事'], r['型']]; q = r['有効OPの案'].split('・')
    if r['型'] in ('チャージ込み', '西風武器'): continue
    o += [f"{SH[x]}{v[x]}" for x in OPS if not r['兼ねる仕事'].startswith(x) and (x in q and v[x] < 25 or x not in q and v[x] > 35)]
  return '数字とのずれ：' + '・'.join(dict.fromkeys(o)) if o else ''
by = {}
for r in R: by.setdefault(r['キャラ'], []).append(r)
# 1人ずつ見てほしい子：私の案と理由
NOTE = {
 'モナ': 'チャージを残します。天賦で、チャージの20%が水元素ダメージになるため。計算すると「中」でした。攻撃力%は抜けていたので足します。',
 'アリョーシャ': '本人の火力にはチャージを入れます。チャージ200%まではダメージが伸びるため（それまでは「中」、200%を超えると伸びません）。',
 '荒瀧一斗': '攻撃力%を足します。通常攻撃が攻撃力で伸びるため。計算で「中」、KQMの順番とも合います。',
 '神里綾人': 'HP%を足します。天賦でHPが通常攻撃に乗るため。計算で「中」、KQMの順番とも合います。',
 'ディシア': 'HP%は入れません。技にHPの分もありますが、計算すると「小」でした。烈開花の型だけはHP%を数えます。',
 'シュヴルーズ': '本人の火力の型では、HP%を外します。計算すると「小」でした。味方を強くする型ではHP%が主役です。',
 'ゴロー': '味方へのバフは聖遺物で変わらないので、本人の火力で数えます。攻撃力%は「小」なので入れません。',
 'カーヴェ': '攻撃力%を足します。開花が多いほど熟知が強くなり、会心と攻撃力%は小〜大で揺れます。KQMが3つとも挙げているので、全部入れます。',
 'ガイア': '溶解の型にだけ熟知を足します。ほかの溶解する子と同じ扱いです。',
 '早柚': 'KQMが熟知と攻撃力%を同じ重さにしているので、両方入れます。',
 '鹿野院平蔵': '拡散の型は、熟知だけにします。拡散のダメージは熟知だけで伸びるためで、放浪者・リネットと同じ扱いです。',
 '放浪者': '拡散で戦う人のために、熟知だけの組を足します。いまの組も残ります。',
 'リネット': '拡散で戦う人のために、熟知だけの組を足します。いまの組も残ります。',
 '久岐忍': '超激化の型に会心を足します。いまの熟知だけの組も残ります。',
 'ニィロウ': '会心と攻撃力%を外して、HP%と熟知にします。HPが高いほど、味方の開花が強くなるためです。',
 '藍硯': 'ガイドにシールド役の順番がないので、天賦で決めました。シールドの厚さは攻撃力で伸びます。',
 'エスコフィエ': 'ガイドに回復役の順番がないので、天賦で決めました。回復量は攻撃力で伸びます。',
 'リンネア': 'ガイドに回復役の順番がないので、天賦で決めました。回復量は防御力で伸びます。',
 '辛炎': 'KQMにガイドがないので、天賦で決めました。攻撃は攻撃力、シールドは防御力で伸びます。',
 '旅人': '元素で戦い方が変わるのに、表では1人にまとまっています。いまは、熟知ありとなしの2組にしておく案です。',
 'Somnia': '資料がないので、いまの表のままにします。資料が出たら決め直します。'}
# 2026-12-29 に役割と式を見直して、案が変わった子
CHG = {
 '久岐忍': '超激化の型は、元素爆発のダメージがHPで決まるので（回復のほうは元素スキル）、HPを入れます。影響度は境目の30で、KQMの順番にもあります。攻撃力は「小」（22）なので入れません。',
 'アイノ': '月感電と開花のダメージを、計算に入れ忘れていました。月感電の型は熟知が「中」（39）、開花の型は熟知だけにします。バフは聖遺物で変わりません。',
 'ラウマ': 'バッファーとして、熟知だけを見ます。ほかの支える子と同じで、チャージ込みと西風武器の組もあります。本人の火力の型は外しました。',
 'キャンディス': '役割をバッファーに直しました（前は「回復・盾」）。HPが高いほど、味方の通常攻撃が強くなります。開花の型のHPも、バフのために残します。',
 '胡桃': '攻撃力%を足します。計算で「中」（46）で、KQMの順番の最後にもあります。',
 'アルベド': '攻撃力%は入れません。KQMが「元素爆発は撃つ価値がない」としているので、撃たない計算に直すと「小」（10）でした。',
 'リンネア': '回復の型を外しました。KQMにも回復役の順番がありません。',
 'エスコフィエ': '回復の型を外しました。リンネアと同じで、KQMに回復役の順番がないためです。',
 'アリョーシャ': 'バッファーだけにしました。KQMの戦い方が、補助しかないためです。',
 'ヤフォダ': '本人の火力の型を外しました。KQMが「本人の火力は重要ではない」としています。',
 'プルーネ': '本人の火力の型を外しました。KQMが、会心の差は「ほとんどの場合わずか」としています。',
 'イルーガ': '本人の火力の型を外しました。KQMが「火力役としては使えない」としています。',
 '北斗': '超激化の型を足します。熟知は境目の28で、KQMの順番に「超激化なら」とあります。',
 'チャスカ': '蒸発・溶解の型を足します。KQMの順番にある熟知は、この編成の話です。',
 'ジン': 'ベネットと組んで拡散で戦う「サンファイア」を足します。KQMでは熟知がいちばん上です。',
 '早柚': '拡散の型（熟知だけ）を足します。KQMが、攻撃力・会心で組むか、熟知だけで組むかの2通りとしています。',
 'ウェンティ': '拡散の型（熟知だけ）を足します。KQMが、場に出ないときの組み方に挙げています。',
 '藍硯': '拡散の型（熟知だけ）を足します。シールドの厚さは攻撃力で伸びます。',
 '雷電将軍': '超開花・過負荷の型（熟知だけ）を足します。',
 'イネファ': '超開花・過負荷の型（熟知だけ）を足します。',
 'リサ': '超開花・過負荷の型（熟知だけ）を足します。',
 '煙緋': '過負荷・烈開花の型（熟知だけ）を足します。',
 'オロルン': '過負荷の型（熟知だけ）を足します。',
 'レザー': '過負荷や超開花で戦う型（熟知だけ）を足します。KQMは「実用は難しい」とも書いています。',
 'バーバラ': '開花の型（熟知だけ）を足します。',
 'コレイ': '開花の型（熟知だけ）を足します。'}
NOTE = {k: v for k, v in NOTE.items() if k not in CHG}
G = [('chg', '今回、案を直した子', 'いただいた返事をもとに、役割・計算・型を見直して変わった子です。名前の下が、その理由です。'),
     ('note', '1人ずつ見てほしい子', '前に「要計算」としていた子です。計算や天賦で決めました。名前の下が、その理由です。'),
     ('sup', '支える子：仕事に効くOPにする', '回復・シールド・バフが仕事なのに、会心や攻撃力の仮置きが残っていた子です。仕事に効くOPだけの組と、それにチャージを足した組の両方で計算して、珍しいほうを使います。会心は回復量・シールド・バフを増やさないので、この2つでは数えません。KQMが西風武器をすすめている子には、会心率も入れた「西風武器」の型を足しています（会心が出ると元素エネルギーがたまるため）。'),
     ('hp', 'HPで伸びる子：HP%を入れる', '技のダメージがHPで伸びるのに、HP%が入っていなかった子です。'),
     ('df', '防御力で伸びる子：防御力%を入れる', '技のダメージが防御力で伸びるのに、防御力%が入っていなかった子です。攻撃力%も伸びる子は、両方入れます。'),
     ('em', '反応で戦う子：熟知を入れる', '蒸発・溶解・開花などが主な戦い方で、KQMが熟知をすすめている子です。'),
     ('at', '攻撃力まわりの直し', '攻撃力%が抜けていた子と、伸びの小さい攻撃力の固定値を外す子です。'),
     ('er', 'チャージを外す子', '行秋・香菱は、絶縁の旗印を付けても、チャージの火力への影響が「小」でした（上の北斗も同じです）。香菱には、反応で戦う組も足します。'),
     ('add', '組が増える子（いまの組も残る）', 'いまの組はそのままで、別の戦い方の組を足します。珍しいほうを使うので、ランクが下がることはありません。'),
     ('same', '変わらない子', 'いまの表が、そのまま合っていた子です。')]
CALC = json.loads((SRC / 'eff_calc.json').read_text(encoding='utf-8'))
METHOD = {(q['キャラ'], q['仕事'], q['型']): q['出し方'] for q in csv.DictReader((SRC / 'impact_all.csv').open(encoding='utf-8'))}
def calc(r):
  """計算を見る：式（言葉）・数字・お手本・伸び（src/eff_calc.json。build_impact_rough.py が式をそのまま動かして書く）"""
  n, ty, sup = r['キャラ'], r['型'], r['仕事'] != '本人の火力'
  if ty in ('チャージ込み', '西風武器'): return ''
  c = CALC.get(f'{n}／{"バフ" if r["仕事"] == "味方を強くする" else "回復"}' if sup else n + ('・' + ty if ty else ''))
  if not c: return '<p class="r">計算なし：仕事に効くOPが1つだけなので、それが100</p>' if METHOD.get((n, r['仕事'], ty)) == 'これだけ' else ''
  top = max(c['up']) or 1; up = '　'.join(f'{SH[x]} +{v}%（{v / top * 100:.0f}）' for x, v in zip(OPS, c['up']) if v)
  return (f'<details class="cal"><summary>計算を見る</summary><p><b>式</b>{e(c["w"])}</p><p><b>数字を入れると</b>{e(c["n"])} ＝ 約{c["v"]:,}</p>' + (f'<p><b>数字の意味</b>{e(c["what"])}</p>' if c['what'] else '') +
          f'<p><b>この例の装備と味方</b>{e(c["arm"])}／メインOP {e(c["m"])}／味方のバフ {e(c["team"])}</p><p><b>サブOPを5回ぶん足した伸び</b>{e(up)}</p><p>カッコは、いちばん伸びるOPを100にした数です。これは1つの例なので、いろいろな武器と味方の真ん中を取った上の数字とは、少しずれます。</p></details>')
SIG = {n: hashlib.md5('/'.join('|'.join(r[k] for k in ('役割', '型', '有効OPの案', '兼ねる仕事')) for r in L).encode()).hexdigest()[:8] for n, L in by.items()}
OKF = SRC / 'eff_ok.json'; OK = json.loads(OKF.read_text(encoding='utf-8')) if OKF.exists() else {}
if '--ok' in sys.argv:
  new_ok = [x for x in sys.argv[sys.argv.index('--ok') + 1].split('・') if x]; lost = [x for x in new_ok if x not in by]
  if lost: sys.exit('表にない名前：' + '・'.join(lost))
  OK.update({x: SIG[x] for x in new_ok}); OKF.write_text('{\n' + ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}:"{v}"' for k, v in OK.items()) + '\n}\n', encoding='utf-8', newline='\n')
def who(z):
  ro = '・'.join(dict.fromkeys(a for a, _ in z)); ty = '／'.join(dict.fromkeys(b for _, b in z if b))
  return f'<u>{ro}</u>' + (f'<q>{e(ty)}</q>' if ty else '')
def group(n, L):
  now = set(L[0]['いまの有効OP'].split('・')); s = [set(r['有効OPの案'].split('・')) for r in L]; u = {frozenset(x) for x in s}; add = set().union(*s) - now
  if n in CHG: return 'chg'
  if n in NOTE: return 'note'
  if u == {frozenset(now)}: return 'same'
  if ER in now and not any(ER in x for x in s) and now - {ER} in s: return 'er'
  if now in s and len(u) > 1: return 'add'
  if L[0]['仕事'] != '本人の火力': return 'sup'
  return 'hp' if 'HP%' in add else 'df' if '防御力%' in add else 'em' if '元素熟知' in add else 'at'
TIER = [(365, 'S'), (90, 'A'), (30, 'B'), (7, 'C'), (0, 'D')]; tier = lambda d: next(t for m, t in TIER if d >= m)
face = lambda n: (lambda f: f'<img alt="" loading="lazy" src="data:image/webp;base64,{base64.b64encode((SRC / "icons" / f).read_bytes()).decode()}">' if f and (SRC / 'icons' / f).exists() else '<span class="nf"></span>')(next((f for f in (f'{ICON.get(n)}.webp', str(ICON.get(n))) if (SRC / 'icons' / f).exists()), ''))
rows, cnt = {k: [] for k, _, _ in G}, {}
for n, L in by.items():
  k = group(n, L); cnt[k] = cnt.get(k, 0) + 1; now = L[0]['いまの有効OP'].split('・'); new = {x for r in L for x in r['有効OPの案'].split('・')}; seen, t = {}, ''
  for r, d in zip(L, DAYS[n]):       # 中身が同じ組は、数字もほぼ同じ（差が5以内）なら1行にまとめる
    v = IMP[n, r['仕事'], r['型']]; o = r['有効OPの案']
    k2 = next((x for x in seen if x[0] == o and all(abs(a - v[z]) <= 5 for z, a in zip(OPS, x[1]))), (o, tuple(v.values())))
    q = seen.setdefault(k2, [[], d, r]); q[0].append((r['役割'], r['型']))
  for (o, _), (names, d, r) in seen.items():
    t += (f'<div class="t"><span class="n">{who(names)}</span><span class="o">' + ''.join(chip(x, r, '' if x in now else 'p') for x in o.split('・')) +
          f'</span><span class="d">{"変わらず " + tier(d[1]) if abs(d[1] - d[0]) <= 5 or tier(d[0]) == tier(d[1]) and d[1] - d[0] < 15 else f"<b>{tier(d[0])}</b> {d[0]}日 → <b>{tier(d[1])}</b> {d[1]}日"}</span></div>' + rest(r) + calc(r))
  sl = L[0]['ガイド']; a = f'<a href="https://keqingmains.com/q/{sl}-quickguide/" target="_blank" rel="noopener">KQM</a>' if sl else '<span class="ng">ガイドなし</span>'
  q = '／'.join(dict.fromkeys(r['KQMの優先順'] for r in L if r['KQMの優先順'] and 'ガイド' not in r['KQMの優先順'] and '資料' not in r['KQMの優先順']))
  rows[k].append(f'<article data-n="{e(n)}" data-s="{SIG[n]}"{" data-ok" if OK.get(n) == SIG[n] else ""}>{face(n)}<div class="b"><h3>{e(n)}</h3>' + (f'<p class="w">{e(NOTE[n])}</p>' if n in NOTE else f'<p class="w">{e(CHG[n])}</p>' if n in CHG else '') + (f'<p class="w">{e(odd(L))}</p>' if odd(L) else '') +
                 ('' if k == 'same' else f'<div class="t now"><span class="n">いま</span><span class="o">' + ''.join(f'<i class="{"" if x in new else "x"}">{SH[x]}</i>' for x in now) + '</span></div>') + t +
                 f'<p class="q">{a}{" の順番：" + e(q) if q else ""}</p></div><div class="bt"><button class="k" aria-pressed="false">OK</button><button class="q1" aria-pressed="false">気になる</button></div></article>')
P = '''<!DOCTYPE html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>有効OPの見比べ表</title><style>
:root{color-scheme:dark;--g:#e9d39a;--l:#262b3d;--m:#a2a7ba}*{box-sizing:border-box}body{margin:0;background:#0b0d17;color:#ece7da;font:15px/1.65 "Hiragino Sans","Noto Sans JP",system-ui,sans-serif}main{max-width:820px;margin:auto;padding:20px 16px 110px}
h1{font-size:22px;margin:0 0 8px}p{margin:0 0 8px}.lead{color:var(--m);font-size:14px}ul{margin:0 0 14px;padding-left:1.2em;color:var(--m);font-size:14px}
details.g{border-top:1px solid var(--l)}summary{cursor:pointer;padding:14px 0;font-weight:700;font-size:16px}summary small{color:var(--g);font-size:14px;margin-left:8px;font-weight:400}summary em{font-style:normal;color:#ffb199;font-size:13px;margin-left:8px;font-weight:400}.g>p{color:var(--m);font-size:14px}
article{display:grid;grid-template-columns:44px 1fr auto;gap:0 12px;padding:14px 0;border-top:1px solid #191d2c}article>img,.nf{width:44px;height:44px;border-radius:50%;background:#1b2032}h3{font-size:16px;margin:0 0 2px}.b{min-width:0}.w{font-size:14px;line-height:1.6;color:#d8d4c8}
.t{display:grid;grid-template-columns:150px 1fr auto;gap:2px 10px;align-items:start;padding:3px 0}.n{font-size:12px;line-height:26px;color:var(--m)}.now .n{color:#7f859b}i{font-style:normal;display:inline-block;padding:1px 8px;margin:1px 4px 1px 0;border-radius:4px;background:#22273a;font-size:13px}i.p{background:#1f4d37;color:#c5f5d9}i.p:before{content:"＋"}i.x{background:none;color:#e59a8f;text-decoration:line-through;box-shadow:inset 0 0 0 1px #6b3a35}
.d{font-size:12px;line-height:26px;color:var(--m);white-space:nowrap}.d b{color:var(--g);font-size:14px}.q{font-size:12px;color:#8187a0;margin:4px 0 0}a{color:#9cc4ff}.ng{color:#8187a0}
button{font:inherit;font-size:13px;color:#d9d5c8;background:#151827;border:1px solid #333a55;border-radius:6px;padding:7px 11px;cursor:pointer;align-self:start;min-height:40px}button[aria-pressed=true]{background:#5a2f26;border-color:#c77b68;color:#ffd9cd}button:focus-visible,summary:focus-visible,a:focus-visible{outline:2px solid var(--g);outline-offset:2px}
footer{position:fixed;inset:auto 0 0;background:#10131f;border-top:1px solid #333a55;padding:10px 16px}footer>div{max-width:788px;margin:auto;display:flex;gap:12px;align-items:center;justify-content:space-between;font-size:14px}footer button{background:var(--g);color:#1b1608;border-color:var(--g);font-weight:700;white-space:nowrap}textarea{width:100%;height:90px;margin-top:8px;background:#0b0d17;color:inherit;border:1px solid #333a55;font:inherit;font-size:13px}
@media(max-width:560px){.t{grid-template-columns:1fr auto}.t .o{grid-column:1/-1;grid-row:2}.now{grid-template-columns:44px 1fr}.now .o{grid-column:2;grid-row:1}article{grid-template-columns:40px 1fr auto;gap:0 10px}article>img,.nf{width:40px;height:40px}.n{line-height:22px}.d{line-height:22px}}
i b{font-size:15px;margin-left:6px;font-weight:700}i s{font-size:11px;text-decoration:none;margin-left:3px;opacity:.75}.v3 b{color:#ffd873}.v2 b{color:#dfe3f2}.v1 b{color:#8f95ab}
.r{font-size:12px;color:#8187a0;margin:0 0 4px 160px}.r span{margin-right:8px}.r i{background:none;border:0;padding:0;margin:0 12px 0 0;color:#a2a7ba;font-size:12px}.r i b{font-size:13px;margin-left:4px}@media(max-width:560px){.r{margin-left:0}}
u{text-decoration:none;color:#ece7da;border:1px solid #3a415c;border-radius:4px;padding:1px 6px;margin-right:6px;white-space:nowrap}q{quotes:none;display:inline-block}.f{font-size:12px;color:var(--m);padding:3px 0}.bt{display:grid;gap:8px;align-content:start}button.k[aria-pressed=true]{background:#1f4d37;border-color:#5fae87;color:#c5f5d9}article.ok .b,article.ok>img{opacity:.5}.all{margin:4px 0 16px}.cal{margin:2px 0 8px;font-size:13px}.cal summary{padding:6px 0;font-size:13px;font-weight:400;color:#9cc4ff}.cal p{margin:0 0 8px;color:#d8d4c8;overflow-wrap:anywhere;line-height:1.7}.cal b{display:block;color:var(--m);font-weight:400;font-size:12px}</style><main><h1>有効OPの見比べ表（__N__人）</h1><p class="lead">似た変更ごとにまとめました。まとまりごとに見て、よければ「OK」、引っかかれば「気になる」を押してください。もう一度押すと取り消せます。まとまりの最後に「残りを全部OK」もあります。印はこの表に残ります。下のボタンで、返事の文をコピーできます。まだアプリにはつないでいません。</p>
<ul><li>枠の文字が役割です（アタッカー＝場に出て戦う、サブアタッカー＝裏や短い出番で火力を出す、バッファー、ヒーラー、シールド）。火力の役は本人のダメージ、ほかの役は仕事の値に効くOPを数えます。</li><li>30以上のOPを入れます。25〜35の境目だけは、KQMの順番に載っていれば入れ、載っていなければ外しています。</li><li>OPの横の数字は、火力への影響度です。サブOPを同じ回数だけ足したときの伸びで、いちばん伸びるOPが100です。60以上が「大」、30以上が「中」、5以上が「小」です。</li><li>数字は、いろいろな武器と味方の組み合わせの真ん中です。武器と味方しだいで動きます（たとえば攻撃力の71は、57〜97の真ん中）。26人は1人ずつ組んだ式、ほかは天賦の倍率から組んだ概算です。</li><li>支える子の数字は、回復量・シールド・バフの伸びです。チャージは強さではなく「技を切らさないため」なので、数字を付けていません。</li><li><i class="p">足す</i><i class="x">外す</i>は、いまの表との違いです。組が2つ以上ある子は、全部で計算して、いちばん珍しいほうをランクに使います。</li><li>右の日数は、秘境90日ぶんから、その戦い方に合わせて選んだ人の見積もりです（乱数で作った見本の、真ん中の値）。90日ぶんなので、<b>90日前後に出るのが正しい姿</b>です（BとAの境目も90日なので、BかAかは気にしなくて大丈夫）。逆に、外すOPを積んでいた人のランクは下がります。</li><li>KQMの順番は KeqingMains のガイドから写した非公式の訳です。チャージの必要量と固定値は省いています。</li></ul>__ROWS__</main>
<footer><div><span id="c"></span><button id="cp">返事をコピー</button></div></footer>
<script>const KEY='eff-look2',Q=(s,r=document)=>[...r.querySelectorAll(s)],A=Q('article'),C=document.getElementById('c'),ST={};
let old={};try{old=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(_){}
/* 印は案の中身（data-s）といっしょに覚える。案が変わった子の印は戻さない */
A.forEach(a=>{const o=old[a.dataset.n];ST[a.dataset.n]=o&&o[1]===a.dataset.s?o[0]:'ok' in a.dataset?'ok':''});
const names=z=>A.filter(a=>ST[a.dataset.n]===z).map(a=>a.dataset.n);
const draw=()=>{A.forEach(a=>{const z=ST[a.dataset.n];a.classList.toggle('ok',z==='ok');a.querySelector('.k').setAttribute('aria-pressed',z==='ok');a.querySelector('.q1').setAttribute('aria-pressed',z==='q')});
 Q('details.g').forEach(d=>{const L=Q('article',d).map(a=>ST[a.dataset.n]),q=L.filter(z=>z==='q').length,m=L.filter(z=>!z).length;d.querySelector('em').textContent=(m?`まだ ${m}`:'確認ずみ')+(q?`・気になる ${q}`:'');d.querySelector('.all').hidden=!m});
 C.textContent=`OK ${names('ok').length}・気になる ${names('q').length}・まだ ${names('').length}`;
 try{localStorage.setItem(KEY,JSON.stringify(Object.fromEntries(A.map(a=>[a.dataset.n,[ST[a.dataset.n],a.dataset.s]]))))}catch(_){}};
A.forEach(a=>[['.k','ok'],['.q1','q']].forEach(([s,z])=>a.querySelector(s).onclick=()=>{const n=a.dataset.n;ST[n]=ST[n]===z?'':z;draw()}));
Q('.all').forEach(b=>b.onclick=()=>{Q('article',b.closest('details')).forEach(a=>{ST[a.dataset.n]||='ok'});draw()});draw();
const cp=document.getElementById('cp');cp.onclick=async()=>{const k=names('ok'),q=names('q'),m=names('').length,t=`見比べ表の返事\\nOK（${k.length}人）：${k.join('・')||'なし'}\\n気になる（${q.length}人）：${q.join('・')||'なし'}\\nまだ：${m}人`+(q.length?'\\n気になる理由：':'');try{await navigator.clipboard.writeText(t);cp.textContent='コピーしました';setTimeout(()=>cp.textContent='返事をコピー',1800)}catch(_){let a=document.querySelector('textarea');if(!a){a=document.createElement('textarea');a.setAttribute('aria-label','返事の文');document.querySelector('footer').append(a)}a.value=t;a.select()}};</script></html>'''
body = '\n'.join(f'<details class="g"{" open" if k == "chg" else ""}><summary>{t}<small>{len(rows[k])}人</small><em></em></summary><p>{p}</p>{"".join(rows[k])}<button class="all">このまとまりの残りを全部OK</button></details>' for k, t, p in G if rows[k])
assert set(NOTE) <= set(by); Path(sys.argv[1]).write_text(P.replace('__ROWS__', body).replace('__N__', str(len(by))), encoding='utf-8', newline='\n'); print(sys.argv[1], {t: len(rows[k]) for k, t, _ in G})
