#!/usr/bin/env python3
# 有効OPの下書き（src/eff_draft.csv。全キャラ×役割・型）を、似た変更ごとにまとめた見比べ表にする。まだどのアプリにもつないでいない（docs/EFF_ALL.md）
#   使い方：python3 tools/build_eff.py <出力先.html> [--ok '名前、名前［役割・型］、…']。--ok は持ち主がOKした型を src/eff_ok.json に記録する（名前だけなら、その子の全部の型。案が変わった型は、自動で「まだ」に戻る）。1つの型を1行にした表で、計算と理由は小窓に出す。
#   ランクの動きは src/eff_days.json（node tools/make_eff_days.mjs で作り直す）
import base64, csv, hashlib, html, json, re, sys
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent / 'src'
R = list(csv.DictReader(open(SRC / 'eff_draft.csv', encoding='utf-8'))); e = html.escape; ER = '元素チャージ効率'
DAYS, ICON = json.loads((SRC / 'eff_days.json').read_text(encoding='utf-8')), json.loads((SRC / 'icons' / 'icons.json').read_text(encoding='utf-8'))
SH = {'会心率': '会心率', '会心ダメージ': '会心ダメ', '攻撃力%': '攻撃力', 'HP%': 'HP', '防御力%': '防御力', '元素熟知': '熟知', ER: 'チャージ', '攻撃力': '攻撃力（固定値）'}
OPS = ['会心率', '会心ダメージ', '攻撃力%', 'HP%', '防御力%', '元素熟知', ER]
# 影響度（src/impact_all.csv。python3 tools/build_impact_rough.py で作り直す）
IMP = {(r['キャラ'], r['仕事'], r['型']): {k: int(r[k].split('/')[0]) for k in OPS} for r in csv.DictReader(open(SRC / 'impact_all.csv', encoding='utf-8'))}
g = lambda v: '大' if v >= 60 else '中' if v >= 30 else '小' if v >= 5 else 'なし'
# 持ち主が持っていない子は、builds.csv に仮の値が入っているだけなので「設定なし」とみなす（docs/BUILDS.md）
BU = {r['キャラ'].strip(): r for r in csv.DictReader(open(SRC / 'builds.csv', encoding='utf-8-sig'))}
UNSET = {n for n, r in BU.items() if r['有効OP'] == '会心率・会心ダメージ・攻撃力%' and not any(r[k].strip() for k in ('使えるセット', '砂', '杯', '冠', '確認済み'))}
n0 = lambda r: r['キャラ'] in UNSET
AUX = {'チャージ込み': 'チャージ', '西風武器': 'チャージ＋会心率', '会心率だけ': '会心率'}
BST = '元素爆発を切らさない'      # 支援のうち、効果が聖遺物で強くならない子の仕事。何をするかは「ひとこと」に書く
side = lambda r: '火力' if r['役割'] in ('アタッカー', 'サブアタッカー') else '支援'      # 表に出す役割は2つだけ。CSVの細かい役割は、OKの記録の鍵に使うので変えない
def base(r):
  if r['型'] not in AUX or r['仕事'] == BST: return r
  L = [q for q in by[r['キャラ']] if q['型'] not in AUX]; o = set(r['有効OPの案'].split('・'))
  return next((q for q in L if q['仕事'] == r['仕事']), None) or next(q for q in L if set(q['有効OPの案'].split('・')) <= o)      # バフが聖遺物で変わらない子は、本人の火力の型が元
def label(r): b = base(r); return (r['ひとこと'] if r['仕事'] == BST else b['型'] or b['ひとこと']) + ('＋' + (AUX[r['型']].replace('チャージ＋', '') if ER in b['有効OPの案'] and b is not r else AUX[r['型']]) if r['型'] in AUX and (b is not r or r['仕事'] == BST) else '')
def stem(r):
  """計算のもと：式に出てくるステータスと、反応があるか（src/eff_calc.json の式から機械で読む）"""
  if r['仕事'] == BST: return '数字なし'
  b = base(r); c = CALC.get(ck(b))
  if not c: return '反応' if METHOD.get((b['キャラ'], b['仕事'], b['型'])) == '反応' else '・'.join(SH[x] for x in b['有効OPの案'].split('・'))
  w = c['w']; z = re.sub(r'(1 ＋ )?[\d.]+ × \(?熟知(?: ＋ [\d.]+ × 防御力)?(?: ＋ \d+)?\)? ÷ \((?:1200|1400|2000) ＋ 熟知(?: ＋ [\d.]+ × 防御力)?(?: ＋ \d+)?\)', '', w); L = [x for x in ('攻撃力', 'HP', '防御力', '熟知', 'チャージ') if x in z]
  return '+'.join(L + (['反応'] if z != w else []))
def cell(x, r, now, new):
  """OP1つ分のます。緑＝今回足す、枠だけ＝いまのまま（外すOPは「いま」の行に赤で出す）、薄い数字＝入れない"""
  v = IMP[r['キャラ'], r['仕事'], r['型']][x]; on = x in r['有効OPの案'].split('・')
  why = r['兼ねる仕事'].split('=')[1] if r['兼ねる仕事'].startswith(x + '=') else '西風用' if x == '会心率' and r['型'] in ('西風武器', '会心率だけ') else '必要量まで' if x == ER and r['仕事'] != '本人の火力' else ''
  if on: return f'<td class="v"><i class="{"" if x in now or n0(r) else "p "}{"v0" if why else dict(大="v3", 中="v2").get(g(v), "v1")}" title="{SH[x]}：{why or f"{v}（{g(v)}）"}">{"○" if why else v}</i></td>'
  return f'<td class="v"><i class="n" title="{SH[x]}：入れない（{v}・{g(v)}）">{v}</i></td>' if v >= 5 else '<td class="v"></td>'
def odd(L):
  """数字と案が食い違うところ。境目（25〜35）は、KQMの順番に載っていれば入れる・いなければ外す"""
  o = []
  for r in L:
    v = IMP[r['キャラ'], r['仕事'], r['型']]; q = r['有効OPの案'].split('・')
    if r['型'] in AUX: continue
    o += [f"{SH[x]}{v[x]}" for x in OPS if not r['兼ねる仕事'].startswith(x) and (x in q and v[x] < 25 or x not in q and v[x] > 35)]
  return '数字とのずれ：' + '・'.join(dict.fromkeys(o)) if o else ''
by = {}
for r in R: by.setdefault(r['キャラ'], []).append(r)
# 支える子に、チャージを積まない型・会心率だけの型を置く理由（KQMのガイドの要旨。非公式の訳）
SUPW = {
 'バーバラ': '元素爆発は最後の手段で、毎回使うものではないので、チャージは勧めない', '鍾離': '元素爆発は動作が長く火力も低いので、たいていは勧めない', '七七': '元素爆発を1周おきか、必要なときだけ使うなら、チャージは積まなくてよい',
 'スクロース': '多くの編成で元素爆発は要らない。使う編成でも、チャージはあると助かる程度', '珊瑚宮心海': '元素スキルだけ使う編成なら、チャージを気にしなくてよい', 'ゴロー': '1周の短い編成では元素爆発を1周おきにし、チャージの分を防御力に回す',
 '綺良々': 'チャージを積まず、元素爆発を1周おきに使う形でもよい', 'ニィロウ': 'チャージを積む必要はない。元素爆発は飛ばすか、たまったときに使えばよい', 'レイラ': '元素爆発を毎回は使わない形にして、チャージの分をHP%に回せる',
 'シュヴルーズ': '元素爆発は毎回使わなくてよく、チャージは必須ではない', 'シグウィン': '元素爆発は、たいていの編成で使う価値が低い', 'シロネン': '元素爆発をたまったときだけ使うなら、チャージは要らない。その場合も西風武器は味方の助けになる',
 'イファ': '元素爆発が1周おきなら、チャージは積まなくてよい', 'ニコ': '元素爆発を使わないか1周おきなら、チャージは積まなくてよい', 'ヴォジャニーツァ': '水が主役の編成のほかでは、元素爆発は飛ばすか、たまったときに使うので、HPだけを積めばよい',
 'シトラリ': '西風秘典を持つなら、チャージを積まなくてよい', 'ジン': '西風剣を持つなら、必要なチャージはほとんど気にしなくてよい', '楓原万葉': '元素爆発が1周おきで西風剣を持つなら、チャージは積まなくてよい'}
# 1人ずつ見てほしい子：私の案と理由
NOTE = {
 'モナ': '火力の型からチャージを外します。天賦で、チャージの20%が水元素ダメージになりますが、それだけなら影響度は「小」です。前に「中」としたのは、絶縁の旗印を付けた計算でした（KQMはモナに絶縁を勧めていません）。攻撃力%は抜けていたので足します。火力と支援を同時にこなす人は、「火力」の型を選びます（必要なチャージを満たしたあとは、火力に振るため）。「支援」の型は、本人の火力を考えない人向けです（敵の被ダメージを増やす強さは天賦レベルで決まり、聖遺物では変わりません）。',
 'アリョーシャ': '本人の火力にはチャージを入れます。チャージ200%まではダメージが伸びるため（それまでは「中」、200%を超えると伸びません）。',
 '荒瀧一斗': '攻撃力%を足します。通常攻撃が攻撃力で伸びるため。計算で「中」、KQMの順番とも合います。',
 '神里綾人': 'HP%を足します。天賦でHPが通常攻撃に乗るため。計算で「中」、KQMの順番とも合います。',
 'ディシア': '火力の型にHP%は入れません。技にHPの分もありますが、計算すると「小」でした。支援の型では、味方のダメージの肩代わりがHPで伸びるので、HP%が主役です。KQMは、しっかり育てない限り火力役はすすめていません。',
 'シュヴルーズ': '支援の型だけにします。攻撃力バフがHPで伸びるので、HP%が主役です。',
 'ゴロー': '支援の型だけにします。防御力・岩ダメージのバフは聖遺物で変わらず、KQMが「本人の火力は極端に低い」と書いているためです。防御力%が生きるのは、4凸の回復や、一部の月結晶編成などに限られます。',
 'カーヴェ': '攻撃力%を足します。開花が多いほど熟知が強くなり、会心と攻撃力%は小〜大で揺れます。KQMが3つとも挙げているので、全部入れます。',
 'ガイア': '溶解の型にだけ熟知を足します。ほかの溶解する子と同じ扱いです。',
 '早柚': 'KQMが熟知と攻撃力%を同じ重さにしているので、両方入れます。',
 'リネット': '拡散で戦う人のために、熟知だけの組を足します。いまの組も残ります。',
 '久岐忍': '超激化の型に会心を足します。いまの熟知だけの組も残ります。',
 'ニィロウ': '会心と攻撃力%を外して、HP%と熟知にします。HPが高いほど、味方の開花が強くなるためです。熟知は、ニィロウ自身が起こした開花だけに効きます。開花3回のうち1回を起こす前提で計算すると「中」以上で、KQMの順番でもHP%の次なので残します。自分では開花をほとんど起こさない編成なら、HP%だけで足ります。',
 '藍硯': 'ガイドにシールド役の順番がないので、天賦で決めました。シールドの厚さは攻撃力で伸びます。',
 'エスコフィエ': 'ガイドに回復役の順番がないので、天賦で決めました。回復量は攻撃力で伸びます。',
 'リンネア': 'ガイドに回復役の順番がないので、天賦で決めました。回復量は防御力で伸びます。',
 '辛炎': 'KQMにガイドがないので、天賦で決めました。元素爆発は攻撃力、シールドは防御力で伸びます。シールドは元素スキルで張るので、無凸ならチャージなしでも成り立ちます（元素爆発でも張れるのは2凸から）。「重撃（完凸）」だけは6凸の型です。重撃に防御力の50%ぶんの攻撃力が足されるので、防御力%が「中」（34）になります。',
 '旅人': '7つの元素ぶんを見て、有効OPが同じ型は1行にまとめました（カッコの中が元素）。KQMのガイドがあるのは草・水・炎だけで、風・岩・雷・氷は天賦から決めています。'}
# 2026-12-29 に役割と式を見直して、案が変わった子
CHG = {
 '鹿野院平蔵': '拡散の型は、「熟知だけ」をやめ、本人の火力も数えて計算し直しました。前に出て戦うので、自分の攻撃のダメージも小さくないためです。KQMの順番（熟知>攻撃力%>会心）とも合います。',
 '放浪者': '拡散の型は「熟知だけ」です。KQMの順番に熟知しかないためです。KQMは、この使い方を「スクロースに見劣りする」とも書いています。',
 '久岐忍': '超激化の型は、元素爆発のダメージがHPで決まるので（回復のほうは元素スキル）、HPを入れます。影響度は境目の30で、KQMの順番にもあります。攻撃力は「小」（22）なので入れません。',
 'アイノ': '支援の型だけにします。バフは聖遺物で変わらず、KQMも「火力用に組まないか、反応のために熟知を積む」としているので、会心ダメージと攻撃力%は入れません。',
 'クレー': '蒸発の型を足します。KQMに、水元素の味方と組んで蒸発させる編成が載っています。時計は攻撃力%のままがよく、熟知はサブOPだけで数えます。',
 'タルタリヤ': '水元素は、炎の付いた敵に当てると蒸発でダメージが2倍になり、その倍率が熟知で伸びます。KQMの順番でも3番目です。蒸発しない編成（感電・凍結）では、熟知を外します。',
 'フレミネ': '前に出て、自分で氷と物理のダメージを出す子です。大剣で凍った敵を攻撃すると「氷砕き」が起き、そのダメージが熟知で伸びます。',
 'リオセスリ': '星電導の型を足します。有効OPは溶解の型と同じです。KQMは、星電導では氷元素ダメージの杯を使わないとしています。',
 'ローエン': '溶解しない型（凍結・氷だけ）を足します。KQMは溶解のほうが強いとしていますが、使える編成として載せています。',
 'シグウィン': '火力の型は、元素爆発も撃って自分でもダメージを出す組み方です。KQMの2つの使い方のうちの1つで、無凸でもできるので残します。',
 'トーマ': '烈開花の型は残します。KQMが「火力役としてトーマが輝く場所」と書いています。ダメージは熟知だけで伸びます。',
 'ラウマ': '支援として、熟知を見ます。ほかの支える子と同じで、「＋チャージ」と「＋チャージ＋会心率」の型から選びます。本人の火力の型は外しました。',
 'キャンディス': '支援の型だけにします。HPが高いほど、味方の通常攻撃が強くなります。開花の型は、支援「水の付着」に置き換えました。ニィロウの開花編成などで組む型で、KQMも専用の組み方として載せています（開花のほかでは出番が限られる、とも書いています）。KQMの順番が、チャージ>熟知>西風の会心率>HP%のためです。',
 '胡桃': '攻撃力%を足します。計算で「中」（46）で、KQMの順番の最後にもあります。',
 'アルベド': '攻撃力%は入れません。KQMが「元素爆発は撃つ価値がない」としているので、撃たない計算に直すと「小」（10）でした。',
 'リンネア': '熟知が入るのは、主な火力の月結晶が熟知で伸びるためです（46の「中」。KQMの順番でも3番目）。回復の型は、KQMに順番がないので外しました。',
 'エスコフィエ': '回復の型を外しました。リンネアと同じで、KQMに回復役の順番がないためです。',
 'アリョーシャ': '支援の型だけにしました。KQMの戦い方が、補助しかないためです。',
 'ヤフォダ': '本人の火力の型を外しました。KQMが「本人の火力は重要ではない」としています。',
 'プルーネ': '本人の火力の型を外しました。KQMが、会心の差は「ほとんどの場合わずか」としています。',
 'イルーガ': '本人の火力の型を外しました。KQMが「火力役としては使えない」としています。',
 '北斗': '超激化の型は、熟知が28で「中」（30）に届かないので、有効OPから外しました。数字は残しています。KQMも「北斗では熟知の価値は低め」と書いています。',
 'チャスカ': '蒸発・溶解の型を足します。KQMの順番にある熟知は、この編成の話です。',
 'ジン': 'ベネットと組んで拡散で戦う「サンファイア」を足します。KQMでは熟知がいちばん上です。',
 '早柚': '拡散の型は、転がる攻撃の火力も数えて計算し直しました。会心・攻撃力%も「中」になり、「元素スキル＋拡散」と同じ有効OPです。',
 'ウェンティ': '拡散の型（熟知だけ）を足します。KQMが、場に出ないときの組み方に挙げています。月感電の型は、KQMの順番（会心≧熟知）どおりです。',
 '藍硯': '拡散の型は、「熟知だけ」をやめ、本人の火力も数えて計算し直しました。前に出て戦うので、自分の攻撃のダメージも小さくないためです。シールドの厚さは攻撃力で伸びます。',
 '雷電将軍': '超開花・過負荷の型（熟知だけ）を足します。',
 'イネファ': '超開花・過負荷の型は、使う人が少ないので出さない案です。',
 'リサ': '超開花・過負荷の型（熟知だけ）と、支援の型を足します。KQMにも、火力ではなくバフ役として使う組み方があります（防御ダウン、味方を強くする法器）。', 'アンバー': 'KQMの組み方に「爆発サポート」があります。炎を付けて翠緑の影を助けたり、装備の効果で味方を強くしたりする役で、本人の火力は目的ではないので、会心ダメージと攻撃力%は入れません。',
 '煙緋': '4凸からは、元素爆発がHPの45%のシールドになるので、シールドの型を足します。シールドは元素爆発でしか張れず、KQMも多くのチャージが要るとしているので、チャージも入れます。過負荷・烈開花の型は、本人の火力も数えると「重撃」の型と同じ有効OPになったので、そちらに統合する案です。',
 'オロルン': '支援の型も選べるようにします。KQMは「本人の火力もそれなりにある」としているので、火力の型も残します。過負荷の型は、使う人が少ないので出さない案です。',
 'レザー': '過負荷・超開花の型は、「熟知だけ」をやめ、本人の火力も数えて計算し直しました。前に出て戦うので、自分の攻撃のダメージも小さくないためです。KQMにある超激化の型は、計算すると熟知が20で、いまの型と同じ有効OPになるので足していません。',
 'バーバラ': '回復は、元素爆発をあまり使わない子なので「回復」と「回復＋チャージ」の両方を残します。開花の型は、本人の火力も数えて計算し直しました。',
 '九条裟羅': '火力の型と支援の型に分けます。両方やる人は「火力」を選びます（必要なチャージを満たしたあとは、火力に振るため）。攻撃力バフの強さは基礎攻撃力と天賦で決まり、聖遺物では変わりません。一方で、KQMは「かなりの爆発ダメージも出す」と書いているので、火力の型も残します。',
 'ファルザン': '支援の型だけにします。風ダメージのバフと耐性ダウンは聖遺物で変わらず、KQMの順番もチャージがずば抜けて上のためです。',
 'カチーナ': '支援の型も選べるようにします。KQMが「火力は物足りないので、味方を強くするセットを優先」とし、西風長槍をいちばん役に立つ武器に挙げているためです。火力の型も残します。',
 'コレイ': 'KQMが「草の付着と支援のほうが、本人の火力より大事」としているので、支援の型を足します。開花の型はこれに置き換えます。草激化の型は、火力用に組む人のために残します。'}
NOTE = {k: v for k, v in NOTE.items() if k not in CHG}
G = [('fix', 'やりとりで直した子（追認してください）', '見比べ表の返事と、そのあとのやりとりで直した型に「直し」の印を付けました。この中の、印のない型は前のままです。何をどう直したかは「見る」のいちばん上と、メモ欄の薄い字にあります。よければ「OK」を押してください。全部OKになった子は、次に作る表で元のまとまりに戻ります。'),
     ('chg', '今回、案を直した子', 'いただいた返事をもとに、役割・計算・型を見直して変わった子です。理由は「見る」にあります。'),
     ('note', '1人ずつ見てほしい子', '前に「要計算」としていた子です。計算や天賦で決めました。理由は「見る」にあります。'),
     ('sup', '支える子：仕事に効くOPにする', '回復・シールド・バフが仕事なのに、会心や攻撃力の仮置きが残っていた子です。支える子も、アタッカーと同じように型を1つ選びます。基本は「＋チャージ」と、西風武器を持つ人の「＋チャージ＋会心率」の2つ。KQMがチャージを積まない組み方を認めている子には「チャージなし」と「＋会心率」も置きます（理由は「見る」）。会心率は、西風武器をすすめられている子だけです（会心が出ると元素エネルギーがたまるため）。'),
     ('hp', 'HPで伸びる子：HP%を入れる', '技のダメージがHPで伸びるのに、HP%が入っていなかった子です。'),
     ('df', '防御力で伸びる子：防御力%を入れる', '技のダメージが防御力で伸びるのに、防御力%が入っていなかった子です。攻撃力%も伸びる子は、両方入れます。'),
     ('em', '反応で戦う子：熟知を入れる', '蒸発・溶解・開花などが主な戦い方で、KQMが熟知をすすめている子です。'),
     ('at', '攻撃力まわりの直し', '攻撃力%が抜けていた子と、伸びの小さい攻撃力の固定値を外す子です。'),
     ('er', 'チャージを外す子', '行秋・香菱は、絶縁の旗印を付けても、チャージの火力への影響が「小」でした（上の北斗も同じです）。香菱には、反応で戦う組も足します。'),
     ('add', '組が増える子（いまの組も残る）', 'いまの組はそのままで、別の戦い方の組を足します。型は選べるので、いまの組を選べばランクは変わりません。'),
     ('same', '変わらない子', 'いまの表が、そのまま合っていた子です。'),
     ('out', '出さない型（追認はここでまとめて）', '有効OPの型として出さないと決めた行です。アプリの選択肢には出ません。理由はメモ欄の薄い字と「見る」にあります。これでよければ、下の「残りを全部OK」でまとめて押せます。戻したい型だけ「気になる」を押してください。')]
CALC = json.loads((SRC / 'eff_calc.json').read_text(encoding='utf-8'))
METHOD = {(q['キャラ'], q['仕事'], q['型']): q['出し方'] for q in csv.DictReader((SRC / 'impact_all.csv').open(encoding='utf-8'))}
ck = lambda r: f'{r["キャラ"]}／{"バフ" if r["仕事"] == "味方を強くする" else "回復"}' if r['仕事'] != '本人の火力' else r['キャラ'] + ('・' + r['型'] if r['型'] else '')
def calc(r):
  """計算を見る：式（言葉）・数字・お手本・伸び（src/eff_calc.json。build_impact_rough.py が式をそのまま動かして書く）"""
  n, ty = r['キャラ'], r['型']
  if r['仕事'] == BST: return '<p>味方への効果は、この子の聖遺物では強くなりません。元素爆発を切らさないためのチャージと、西風武器用の会心率だけを数えます。強さで測る仕事ではないので、数字は出していません。</p>' + ('<p>熟知は、この子が反応を起こす編成でダメージになるので入れています。</p>' if '元素熟知' in r['有効OPの案'] else '')
  if ty in AUX:
    b = next((q for q in by[n] if q['仕事'] == r['仕事'] and q['型'] not in AUX), None)
    return '<p>チャージと西風用の会心率は「技を切らさないため」のOPなので、数字にしていません。ほかのOPの計算は次のとおりです。</p>' + calc(b) if b else ''
  c = CALC.get(ck(r))
  if not c: return '<p>仕事に効くOPが1つだけなので、それが100です（式はありません）。</p>' if METHOD.get((n, r['仕事'], ty)) == 'これだけ' else ''
  top = max(c['up']) or 1; up = '　'.join(f'{SH[x]} +{v}%（{v / top * 100:.0f}）' for x, v in zip(OPS, c['up']) if v)
  return (f'<p><b>式</b>{e(c["w"])}</p><p><b>数字を入れると</b>{e(c["n"])} ＝ 約{c["v"]:,}</p>' + (f'<p><b>数字の意味</b>{e(c["what"])}</p>' if c['what'] else '') +
          f'<p><b>この例の装備と味方</b>{e(c["arm"])}／メインOP {e(c["m"])}／味方のバフ {e(c["team"])}</p><p><b>サブOPを5回ぶん足した伸び</b>{e(up)}</p><p>カッコは、いちばん伸びるOPを100にした数です。これは1つの例なので、いろいろな武器と味方の真ん中を取った表の数字とは、少しずれます。</p>')
lab = lambda r: r['役割'] + ('・' + r['型'] if r['型'] else ''); key = lambda r: f"{r['キャラ']}［{lab(r)}］"
sig = lambda r: hashlib.md5('|'.join([r[k] for k in ('役割', '型', '有効OPの案', '兼ねる仕事')] + [x for x in (r['初期メモ'], '直し' if r['直し'] else '') if x]).encode()).hexdigest()[:8]
SIG = {n: hashlib.md5('/'.join('|'.join(r[k] for k in ('役割', '型', '有効OPの案', '兼ねる仕事')) for r in L).encode()).hexdigest()[:8] for n, L in by.items()}      # 1つ前の表（子ごとの印）を引き継ぐため
disp = lambda r: f"{r['キャラ']}［{side(r)}・{label(r)}］"
assert not any(n > 1 for n in __import__('collections').Counter(disp(r) for r in R if not r['扱い']).values())
assert len({key(r) for r in R}) == len(R) and not any(c in key(r)[:-1].replace('［', '', 1) for r in R for c in '、［］')
OKF = SRC / 'eff_ok.json'; OK = json.loads(OKF.read_text(encoding='utf-8')) if OKF.exists() else {}
if '--ok' in sys.argv:
  K = {**{disp(r) + ('（出さない）' if r['扱い'] else ''): r for r in R}, **{key(r): r for r in R}}; ask = [x.strip() for x in sys.argv[sys.argv.index('--ok') + 1].split('、') if x.strip()]; lost = [x for x in ask if x not in by and x not in K]
  if lost: sys.exit('表にない名前：' + '、'.join(lost))
  OK.update({key(r): sig(r) for x in ask for r in (by[x] if x in by else [K[x]])}); OKF.write_text('{\n' + ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}:"{v}"' for k, v in OK.items()) + '\n}\n', encoding='utf-8', newline='\n')
def group(n, L):
  now = set(L[0]['いまの有効OP'].split('・')); s = [set(r['有効OPの案'].split('・')) for r in L]; u = {frozenset(x) for x in s}; add = set().union(*s) - now
  L = [r for r in L if not r['扱い']]
  if any(r['直し'] and OK.get(key(r)) != sig(r) for r in L): return 'fix'
  if n in CHG: return 'chg'
  if n in NOTE: return 'note'
  if u == {frozenset(now)}: return 'same'
  if ER in now and not any(ER in x for x in s) and now - {ER} in s: return 'er'
  if now in s and len(u) > 1: return 'add'
  if L[0]['仕事'] != '本人の火力': return 'sup'
  return 'hp' if 'HP%' in add else 'df' if '防御力%' in add else 'em' if '元素熟知' in add else 'at'
TIER = [(365, 'S'), (90, 'A'), (30, 'B'), (7, 'C'), (0, 'D')]; tier = lambda d: next(t for m, t in TIER if d >= m)
face = lambda n: (lambda f: f'<img alt="" loading="lazy" src="data:image/webp;base64,{base64.b64encode((SRC / "icons" / f).read_bytes()).decode()}">' if f and (SRC / 'icons' / f).exists() else '<span class="nf"></span>')(next((f for f in (f'{ICON.get(n)}.webp', str(ICON.get(n))) if (SRC / 'icons' / f).exists()), ''))
rows, cnt, info = {k: [] for k, _, _ in G}, {}, []
for n, L in by.items():
  k = group(n, L); cnt[k] = cnt.get(k, 0) + 1; now = L[0]['いまの有効OP'].split('・'); new = {x for r in L if not r['扱い'] for x in r['有効OPの案'].split('・')}
  sl = L[0]['ガイド']; a = f'<a href="https://keqingmains.com/q/{sl}-quickguide/" target="_blank" rel="noopener">KQMのガイド</a>' if sl else 'KQMのガイドはありません'
  Z = list(zip(L, DAYS[n])); Z.sort(key=lambda z: (z[0]['扱い'] != '', side(z[0]) != '火力'))      # 火力、支援の順。型として出さない行は、別のまとまりへ
  if n not in UNSET:
    fx = [SH[x] for x in now if x not in OPS]
    rows[k].append(f'<tr class="h now"><th scope="row">{face(n)}<span class="nm">{e(n)}</span><small>いまの設定</small></th><td class="ro">いま</td><td class="ty">{"確認ずみ" if BU[n]["確認済み"].strip() else "装備からの推測"}{"・" + "・".join(fx) if fx else ""}</td><td class="mo"></td>' +
                   ''.join(f'<td class="v"><i class="{"v0" if x in new else "x"}" title="{SH[x]}：{"そのまま" if x in new else "外す"}">●</i></td>' if x in now else '<td class="v"></td>' for x in OPS) + '<td class="d"></td><td></td><td></td><td></td><td class="me"></td></tr>')
  for i, (r, d) in enumerate(Z, 0 if n in UNSET else 1):
    dead = r['扱い'] != ''; g0 = 'out' if dead else k; why0 = r['直し'] or r['初期メモ']; i = 0 if dead and (not rows['out'] or f'data-n="{e(n)}"' not in rows['out'][-1]) else 1 if dead else i
    q = r['KQMの優先順']; q = '' if 'ガイド' in q or '資料' in q else q; ty = label(r); od = odd([r]); fxb = '<b class="fx">直し</b>' if r['直し'] and not r['扱い'] else ''
    same = abs(d[1] - d[0]) <= 5 or tier(d[0]) == tier(d[1]) and d[1] - d[0] < 15
    rows[g0].append(f'<tr class="{"" if i else "h"}{" w" if r["扱い"] else ""}"{f' data-z="{e(r["初期メモ"])}"' if r["初期メモ"] else ""} data-t="{e(disp(r))}" data-k="{e(key(r))}" data-n="{e(n)}" data-s="{sig(r)}" data-o="{SIG[n]}"{" data-ok" if OK.get(key(r)) == sig(r) else ""}{f' data-f="{e(why0)}"' if why0 else ""}{" data-x" if dead else ""}><th scope="row">{face(n) if not i else '<span class="nf"></span>'}<span class="nm">{fxb}{e(n)}</span><small>{e(ty)}</small></th>'
                   f'<td class="ro">{side(r)}</td><td class="ty" title="{e(ty)}">{fxb}{e(ty)}</td><td class="mo">{e(stem(r))}</td>' + ''.join(cell(x, r, now, new) for x in OPS) +
                   f'<td class="d">{f"<b>{tier(d[1])}</b>{d[1]}日" if n in UNSET else "変わらず <b>" + tier(d[1]) + "</b>" if same else f"<b>{tier(d[0])}</b>{d[0]} → <b>{tier(d[1])}</b>{d[1]}日"}</td><td><button class="s" aria-label="{e(key(r))}の計算と理由">見る</button></td>'
                   f'<td><button class="k" aria-pressed="false">OK</button></td><td><button class="q1" aria-pressed="false" aria-label="気になる"><span>気になる</span></button></td><td class="me"><input aria-label="{e(key(r))}のメモ" placeholder="{e(why0) or "メモ"}"></td></tr>')
    why = NOTE.get(n) or CHG.get(n)
    info.append(f'<template data-k="{e(key(r))}">' + (f'<p class="fxp"><b>{"出さない理由" if dead else "やりとりで直したところ"}</b>{e(why0)}</p>' if why0 else '') + f'<p><b>型と計算のもと</b>{e(label(r))}／{e(stem(r))}</p>' + (f'<p><b>理由</b>{e(why)}</p>' if why else '') + (f'<p><b>KQMがチャージについて書いていること</b>{e(SUPW[n])}</p>' if n in SUPW and r['仕事'] != '本人の火力' or n == 'ゴロー' else '') + (f'<p>{e(od)}</p>' if od else '') + calc(r) +
                f'<p><b>KQMの順番</b>{e(q) or "―"}（{a}）</p><p><b>いまの有効OP</b>{"設定なし" if n in UNSET else e("・".join(SH[x] for x in now))}</p><p><b>希少ランクの見積もり</b>{"" if n in UNSET else f"いまの表 {tier(d[0])}（{d[0]}日） → "}この案 {tier(d[1])}（{d[1]}日）</p></template>')
P = '''<!DOCTYPE html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>有効OPの見比べ表</title><style>
:root{color-scheme:dark;--g:#e9d39a;--l:#262b3d;--m:#a2a7ba;--h:42px}*{box-sizing:border-box}body{margin:0;background:#0b0d17;color:#ece7da;font:14px/1.6 "Hiragino Sans","Noto Sans JP",system-ui,sans-serif}main{max-width:1300px;margin:auto;padding:20px 16px 110px}
h1{font-size:22px;margin:0 0 8px}p{margin:0 0 8px}.lead,.g>p,ul{color:var(--m);max-width:820px}ul{margin:0 0 14px;padding-left:1.2em}a{color:#9cc4ff}
summary{cursor:pointer;padding:14px 0;font-weight:700;font-size:16px}.how summary{font-size:14px;font-weight:400;padding:6px 0 14px;color:#9cc4ff}summary small{color:var(--g);font-size:14px;margin-left:8px;font-weight:400}summary em{font-style:normal;color:#ffb199;font-size:13px;margin-left:8px;font-weight:400}.g{border-top:1px solid var(--l)}
table{width:100%;table-layout:fixed;border-collapse:separate;border-spacing:0;font-size:13px}thead th{position:sticky;top:0;z-index:1;background:#141828;color:var(--m);font-size:11px;line-height:1.25;font-weight:400;height:36px;padding:0 4px;border-bottom:1px solid #333a55}thead th:nth-child(-n+4){text-align:left}
td,tbody th{height:var(--h);padding:0 4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;vertical-align:middle;text-align:center}tbody th{text-align:left;font-weight:600;font-size:14px}tr.h>*{border-top:1px solid #2b3148}tr:not(.h)>*{border-top:1px solid #151927}.ro,.ty,.mo{text-align:left}.ro,.mo{color:var(--m);font-size:12px}tbody th small{display:none}tr:not(.h) .nm{visibility:hidden}
tbody tr:hover>*{background:#12162a}img,.nf{display:inline-block;width:30px;height:30px;border-radius:50%;vertical-align:middle;margin-right:8px}
col.c1{width:158px}col.c2{width:52px}col.c3{width:246px}col.cm{width:100px}.mo{font-size:11px!important}col.c4{width:42px}col.c5{width:104px}col.c6{width:52px}col.c7{width:48px}col.c8{width:72px}i.fr{background:none;box-shadow:inset 0 0 0 1px #3a415c}tr.now>*{background:#111626}tr.now td{color:var(--m)}
i{font-style:normal;display:inline-block;min-width:34px;height:26px;line-height:26px;border-radius:4px;background:#262c42;font-weight:700;font-variant-numeric:tabular-nums;text-align:center}.v{padding:0}i.v3{color:#ffd873}i.v2{color:#e3e6f2}i.v1,i.v0{color:#b9bfd2}i.p{background:#1f5239}i.n{background:none;color:#6f768f;font-weight:400}i.x{background:none;color:#e59a8f;box-shadow:inset 0 0 0 1px #6b3a35;font-weight:400}
.d{font-size:12px;color:var(--m)}.d b{color:var(--g);font-size:14px;margin-right:2px}
button,input,textarea{font:inherit;color:#d9d5c8;background:#151827;border:1px solid #333a55;border-radius:6px}button{font-size:12px;cursor:pointer;white-space:nowrap}td button{width:100%;height:32px;padding:0}.s{color:#9cc4ff}.me input{width:100%;height:32px;padding:0 8px;font-size:13px}.k[aria-pressed=true]{background:#1f5239;border-color:#5fae87;color:#c5f5d9}.q1[aria-pressed=true]{background:#5a2f26;border-color:#c77b68;color:#ffd9cd}button:focus-visible,summary:focus-visible,a:focus-visible,input:focus-visible,textarea:focus-visible{outline:2px solid var(--g);outline-offset:1px}
tr.ok .nm,tr.ok img,tr.ok .ro,tr.ok .ty,tr.ok .mo,tr.ok .v,tr.ok .d,tr.ok small{opacity:.45}tr.q>*{background:#1d1518}.nm b.fx{display:none}b.fx{display:inline-block;margin-right:6px;padding:0 5px;border-radius:4px;background:#24406b;color:#cfe3ff;font-size:11px;font-weight:700;line-height:18px}tr.ok b.fx{background:none;box-shadow:inset 0 0 0 1px #3a415c}.fxp{background:#172642;border-radius:6px;padding:8px 10px}.fxp b{color:#9cc4ff}tr.w .v i{background:none;box-shadow:inset 0 0 0 1px #3a415c;opacity:.7}tr.ok.w .v i{opacity:1}.all{margin:12px 0 20px;padding:9px 14px}
footer{position:fixed;inset:auto 0 0;z-index:2;background:#10131f;border-top:1px solid #333a55;padding:10px 16px}footer>div{max-width:1268px;margin:auto;display:flex;gap:12px;align-items:center;justify-content:space-between}#cp{background:var(--g);color:#1b1608;border-color:var(--g);font-weight:700;font-size:13px;padding:10px 14px}footer textarea{width:100%;height:90px;margin-top:8px;font-size:13px}
dialog{width:min(620px,calc(100vw - 24px));max-height:calc(100dvh - 40px);overflow:auto;background:#121626;color:inherit;border:1px solid #3a4260;border-radius:10px;padding:0 20px 20px}dialog::backdrop{background:#05070dbb}.dh{position:sticky;top:0;background:#121626;display:flex;justify-content:space-between;align-items:center;gap:12px;padding:14px 0 10px}.dh h2{font-size:16px;margin:0}.dh button{padding:8px 14px}dialog p{overflow-wrap:anywhere;line-height:1.7}dialog p b{display:block;color:var(--m);font-weight:400;font-size:12px}
.act{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:8px}.act button{height:40px;font-size:13px}#dm{width:100%;height:64px;padding:8px;margin-bottom:12px;font-size:16px}
@media(max-width:1059px){col.cm,.mo,.h4{display:none}}@media(max-width:1279px){col.c5,.d,.hd,col.c9,.me,.hm{display:none}col.c1{width:146px}col.c2{width:46px}col.c3{width:auto}col.c4{width:40px}.q1.m span:after{content:" ✎"}}
@media(max-width:759px){:root{--h:50px}main{padding:16px 8px 110px}col.c2,col.c3,.ro,.ty,.h2,.h3,tbody img,tbody .nf{display:none}col.c1{width:auto}col.c4{width:26px}col.c6{width:34px}col.c7{width:34px}col.c8{width:34px}td,tbody th,thead th{padding:0 2px}thead th{font-size:9.5px}.v{padding:0}tbody th{font-size:12px;line-height:1.35}.nm b.fx{display:inline-block;margin:0 4px 0 0;padding:0 3px;font-size:9.5px;line-height:14px}tbody th .nm,tbody th small{display:block;overflow:hidden;text-overflow:ellipsis}tbody th small{color:var(--m);font-weight:400;font-size:10.5px}tr:not(.h) .nm{visibility:visible;font-weight:400;color:var(--m)}i{min-width:24px;font-size:11.5px}td button{height:38px;font-size:11px}.q1 span{font-size:0}.q1 span:before{content:"？";font-size:14px}.q1.m span:after{content:"✎";font-size:11px}}
</style><main><h1>有効OPの見比べ表（__N__人・__T__型）</h1><p class="lead">1つの型が1行です。よければ「OK」、引っかかれば「気になる」を押して、メモに理由を書けます。もう一度押すと取り消せます。印とメモはこの表に残ります。役割は「火力」と「支援」の2つだけです。両方やる子は、「火力」の型を選びます。やりとりの中で直した型には「直し」の印が付いています。まだアプリにはつないでいません。</p>
<p class="lead"><i class="v3">100</i> 有効OPに入れる　<i class="p v3">100</i> 今回足す　<i class="n">20</i> 入れない　<i class="v0">○</i> 入れるが数字にしない　<i class="fr">100</i> 出さない型（いちばん下にまとめて）　／　「いま」の行：<i class="v0">●</i> いま有効　<i class="x">●</i> 今回外す</p>
<details class="how"><summary>数字の見かた</summary><ul><li>数字は影響度です。サブOPを同じ回数だけ足したときの伸びで、いちばん伸びるOPが100です。60以上が「大」（金色）、30以上が「中」、5以上が「小」です。5より小さいものは空けています。</li><li>30以上のOPを入れます。30より小さいものは、例外なく入れません。</li><li>数字は、いろいろな武器と味方の組み合わせの真ん中です。26人は1人ずつ組んだ式、ほかは天賦の倍率から組んだ概算です。</li><li>火力の役は本人のダメージ、ほかの役は仕事の値（回復量・シールド・バフ）に効くOPを数えます。</li><li>「○」は、支える子のチャージ（必要量まで）、西風用の会心率、火力の型に足した回復用・バフ用などのHPです。</li><li>「火力」は本人のダメージ、「支援」は味方を助けること（回復・シールド・バフ・元素の付着など）を、聖遺物に期待する型です。</li><li>「型」は主な攻撃か仕事、「計算のもと」はその値を決めるステータスです。「反応」は、蒸発・超激化・開花などを式に入れていることを表します。</li><li>「いま」の行がない__U__人は、まだ設定していない子です。アプリは仮に「会心率・会心ダメ・攻撃力%」で計算しています。</li><li>アプリでは、使う人が型を1つ選びます。キャラ全体のランクも5部位のランクも、その型の有効OPだけで数えます。はじめの型は、いちばん珍しく出るものをアプリが入れておきます。</li><li>ランクの列は、秘境90日ぶんからその型に合わせて選んだ人の見積もりです（乱数で作った見本の、真ん中の値）。90日ぶんなので、<b>90日前後に出るのが正しい姿</b>です。逆に、外すOPを積んでいた人のランクは下がります。</li><li>KQMの順番は KeqingMains のガイドから写した非公式の訳です。チャージの必要量と固定値は省いています。</li></ul></details>__ROWS__</main>
<footer><div><span id="c"></span><button id="cp">返事をコピー</button></div></footer><dialog aria-labelledby="dt"><div class="dh"><h2 id="dt"></h2><button id="dx">閉じる</button></div><div class="act"><button class="k" aria-pressed="false">OK</button><button class="q1" aria-pressed="false">気になる</button></div><textarea id="dm" aria-label="メモ" placeholder="気になることのメモ"></textarea><div id="db"></div></dialog>__INFO__
<script>const KEY='eff-look3',Q=(s,r=document)=>[...r.querySelectorAll(s)],$=s=>document.querySelector(s),A=Q('tr[data-k]'),C=$('#c'),D=$('dialog'),DM=$('#dm'),ST={},rd=k=>{try{return JSON.parse(localStorage.getItem(k)||'{}')}catch(_){return {}}};
/* 印は案の中身（data-s）といっしょに覚える。案が変わった型の印は戻さず、メモだけ残す。1つ前の表（子ごとの印）も引き継ぐ */
const old=rd(KEY),pre=rd('eff-look2');let cur=null;
A.forEach(a=>{const d=a.dataset,o=old[d.k],p=pre[d.n];const mt=old[d.k.replace('西風武器］','まとめ］')];if(mt&&mt[0]&&d.k.endsWith('西風武器］')){ST[d.k]={z:mt[0],m:mt[2]||''};return}const same=o&&o[1]===d.s,ini='ok' in d?'ok':'',om=(o&&o[2]||'').replace(/([23]行を1行にまとめる案：この行の有効OPは取り下げて、?[上下]?の?「[^」]*」で計算する(（西風武器の型は残す）)?|統合前の行。ただし.*残す案|KQMニッチ判定：.*（KQM）)(／前のメモ：)?/,'');if('ok' in d&&!(same&&o[0]==='ok')){ST[d.k]={z:'ok',m:'',a:''};return}if('f' in d&&!same){const v=(om===d.z?'':om).replace(/^.*前のメモ：/,'').replace(/^(外す案：ジンに|「(元素爆発|重撃|元素スキル＋拡散)」に統合する案|ニッチ判定（持ち主）).*$/,'');const m=v&&!('ok' in d)?`前のメモ：${v}`:'';ST[d.k]={z:ini,m,a:m};return}if(same&&'x' in d&&o[0]==='q'&&(!om||om===d.z)){ST[d.k]={z:'',m:'',a:''};return}ST[d.k]=same?{z:o[0],m:om===d.z?'':om,a:o[3]||''}:{z:ini||(!o&&p&&p[1]===d.o&&p[0]||''),m:'ok' in d?'':om}});
const row=k=>A.find(a=>a.dataset.k===k),save=()=>{try{localStorage.setItem(KEY,JSON.stringify(Object.fromEntries(A.map(a=>[a.dataset.k,[ST[a.dataset.k].z,a.dataset.s,ST[a.dataset.k].m,ST[a.dataset.k].a||'']]))))}catch(_){}},n=z=>A.filter(a=>ST[a.dataset.k].z===z).length;
const paint=(r,t)=>{r.querySelector('.k').setAttribute('aria-pressed',t.z==='ok');const q=r.querySelector('.q1');q.setAttribute('aria-pressed',t.z==='q');q.classList.toggle('m',!!t.m)};
const draw=()=>{A.forEach(a=>{const t=ST[a.dataset.k],i=a.querySelector('input');a.classList.toggle('ok',t.z==='ok');a.classList.toggle('q',t.z==='q');paint(a,t);if(i.value!==t.m)i.value=t.m;i.title=t.m});if(cur){paint(D,ST[cur]);if(DM.value!==ST[cur].m)DM.value=ST[cur].m}
 Q('details.g').forEach(d=>{const L=Q('tr[data-k]',d).map(a=>ST[a.dataset.k].z),q=L.filter(z=>z==='q').length,m=L.filter(z=>!z).length;d.querySelector('em').textContent=(m?`まだ ${m}`:'確認ずみ')+(q?`・気になる ${q}`:'');d.querySelector('.all').hidden=!m});
 C.textContent=`OK ${n('ok')}・気になる ${n('q')}・まだ ${n('')}${(f=>f?`（直し ${f}）`:'')(A.filter(a=>'f' in a.dataset&&!('x' in a.dataset)&&!ST[a.dataset.k].z).length)}`;save()};
const set=(k,z)=>{ST[k].z=ST[k].z===z?'':z;draw()},memo=(k,v)=>{ST[k].m=v.replace(/\\s*\\n\\s*/g,' ');if(v&&ST[k].z!=='q')ST[k].z='q';draw()};
const open=(k,f)=>{cur=k;$('#dt').textContent=row(k).dataset.t;$('#db').replaceChildren(Q('template').find(t=>t.dataset.k===k).content.cloneNode(true));DM.value=ST[k].m;draw();D.showModal();D.scrollTop=0;f?DM.focus():$('#dx').focus()};
A.forEach(a=>{const k=a.dataset.k,i=a.querySelector('input');a.querySelector('.k').onclick=()=>set(k,'ok');a.querySelector('.s').onclick=()=>open(k);i.oninput=()=>memo(k,i.value);
 a.querySelector('.q1').onclick=()=>{set(k,'q');if(ST[k].z==='q'){if(i.offsetParent)i.focus({preventScroll:true});else open(k,true)}}});
D.querySelector('.k').onclick=()=>set(cur,'ok');D.querySelector('.q1').onclick=()=>set(cur,'q');DM.oninput=()=>{const v=DM.value,m=v.replace(/\\n/g,' '),p=DM.selectionStart;ST[cur].m=m;if(v)ST[cur].z='q';draw();if(m!==v)DM.setSelectionRange(p,p)} /* 日本語の変換中は、欄に触らない */;
$('#dx').onclick=()=>D.close();D.onclick=e=>{if(e.target===D)D.close()};D.onclose=()=>{cur=null};
Q('.all').forEach(b=>b.onclick=()=>{Q('tr[data-k]',b.closest('details')).forEach(a=>{ST[a.dataset.k].z||='ok'});draw()});draw();
const dn=k=>{const d=row(k).dataset;return d.t+('x' in d?'（出さない）':'')};const reply=()=>{const by={};A.forEach(a=>(by[a.dataset.n]||=[]).push(a.dataset.k));const ok=Object.entries(by).flatMap(([c,L])=>L.every(k=>ST[k].z==='ok')?[c]:L.filter(k=>ST[k].z==='ok').map(dn)),ks=A.map(a=>a.dataset.k),q=ks.filter(k=>ST[k].z==='q'),x=ks.filter(k=>ST[k].z!=='q'&&ST[k].m&&ST[k].m!==ST[k].a),li=L=>L.map(k=>`\\n- ${dn(k)}${ST[k].m?`：${ST[k].m}`:''}`).join('');
 return `見比べ表の返事\\nOK（${n('ok')}型。名前だけは全部の型）：${ok.join('、')||'なし'}\\n気になる（${q.length}型）：${li(q)||'なし'}${x.length?`\\n「気になる」ではないがメモあり：${li(x)}`:''}\\nまだ：${n('')}型`};
const cp=$('#cp');cp.onclick=async()=>{const t=reply();try{await navigator.clipboard.writeText(t);cp.textContent='コピーしました';setTimeout(()=>cp.textContent='返事をコピー',1800)}catch(_){let a=$('footer textarea');if(!a){a=document.createElement('textarea');a.setAttribute('aria-label','返事の文');$('footer').append(a)}a.value=t;a.select()}};</script></html>'''
HEAD = '<colgroup><col class="c1"><col class="c2"><col class="c3"><col class="cm">' + '<col class="c4">' * 7 + '<col class="c5"><col class="c6"><col class="c7"><col class="c8"><col class="c9"></colgroup><thead><tr><th>キャラ</th><th class="h2">役割</th><th class="h3">型</th><th class="h4">計算の<br>もと</th>' + ''.join(f'<th>{x}</th>' for x in ('会心<br>率', '会心<br>ダメ', '攻撃<br>力%', 'HP<br>%', '防御<br>力%', '元素<br>熟知', 'チャ<br>ージ')) + '<th class="hd">ランク<br>いま → 案</th><th>計算<br>理由</th><th>OK</th><th>気に<br>なる</th><th class="hm">メモ</th></tr></thead>'
cnt['out'] = len({r['キャラ'] for r in R if r['扱い']})
body = '\n'.join(f'<details class="g"{" open" if k == "fix" else ""}><summary>{t}<small>{cnt[k]}人・{sum('data-k' in x for x in rows[k])}型</small><em></em></summary><p>{p}</p><table>{HEAD}<tbody>{"".join(rows[k])}</tbody></table><button class="all">このまとまりの残りを全部OK</button></details>' for k, t, p in G if rows[k])
assert set(NOTE) <= set(by); Path(sys.argv[1]).write_text(P.replace('__ROWS__', body).replace('__INFO__', ''.join(info)).replace('__N__', str(len(by))).replace('__T__', str(sum(not r['扱い'] for r in R))).replace('__U__', str(len(UNSET))), encoding='utf-8', newline='\n'); print(sys.argv[1], {t: cnt.get(k, 0) for k, t, _ in G})
