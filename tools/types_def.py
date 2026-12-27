# 型の定義（キャラ×型ごとの式と前提）。tools/build_types.py が読んで src/types.csv を作る。
#   単位は割合（会心率 24.2% → .242）。熟知だけ実数。無凸・Lv90・天賦Lv10・味方のバフなし。
#   ba/bd/bh … 基礎攻撃力（キャラ＋武器）・基礎防御力・基礎HP
#   show    … キャラ画面に出る分（突破・武器のメイン・常に効く武器効果・2セット効果）。会心率5%・会心ダメ50%・チャージ100%は自動で足す
#   buff    … 戦闘中だけ効く分（自分の天賦・武器・4セット）。キャラ画面には出ない
#   f       … 比べる値（ダメージや回復量に比例する数）。S のメソッドで書く。幻想シアターのページ用に JavaScript へ機械的に直すので、四則・min・max・下の関数だけで書く
#   eff     … サポートだけ。必要チャージのほかに見る項目の名前（f がその値）。'' ならチャージだけで判定し、f は同点のときの順番にだけ使う
#   fav     … 西風武器の型だけ。(出場中に当てる回数, 弱点に当てれば必ず会心になる攻撃があるか, 数えた中身)。1周・敵1体。数え方は docs/TYPES_BASE.md
#   sa2     … お手本には使わないが、候補として認める砂
#   st      … 効くサブOP。必要チャージは src/er_kqm.csv（KQMのキャラ別ガイドから）
#   cap     … (ステータス名, 上限値) そこで効果が頭打ちになる値（表の注記用）
#   memo    … 仮置き・注意
#   サポートの砂がチャージだけの型は、builds.csv の砂に合わせて固定している（動かすと、チャージをサブOPだけで稼ぐ非現実的な答えになりやすい）
G = 'https://game8.jp/genshin/'
AGG = 1.15 * 1446.85   # 超激化の上乗せの土台（Lv90）
LV = 1446.85

class S(dict):
  def __getattr__(s, k): return s.get(k, 0)
  def atk(s): return s.ba * (1 + s.atkp) + 311 + s.fatk
  def defe(s): return s.bd * (1 + s.defp) + s.fdef
  def hp(s): return s.bh * (1 + s.hpp) + 4780 + s.fhp
  def crit(s): return 1 + min(1, max(0, s.cr)) * s.cd
  def dmg(s, x=0): return 1 + s.ele + x
def amp(em, r=0): return 1 + 2.78 * em / (1400 + em) + r          # 蒸発・溶解（×1.5・×2 は比べると消える）
def agg(em, r=0): return AGG * (1 + 5 * em / (1200 + em) + r)     # 超激化で足される分
def star(em, r=0): return 1 + 6 * em / (2000 + em) + r            # 月反応・星反応
def base7(atk): return 1 + min(atk / 100 * .007, .14)             # 攻撃力100ごとに基礎+0.7%（上限14%）

T = []
def t(char, name, role, wset, weapon, gid, f, st, sa, go, ci, show, buff=None, cap=None, memo='', eff=None, fav=None, sa2=(), **b):
  assert (eff is not None) == (role == SUP), f'{char}：eff はサポートにだけ、必ず書く'
  assert (fav is not None) == weapon.startswith('西風'), f'{char}：fav は西風武器の型にだけ、必ず書く'
  T.append(dict(char=char, name=name, role=role, set=wset, weapon=weapon, src=G + str(gid), f=f, st=st, sa=sa, go=go, ci=ci,
                show=show, buff=buff or {}, cap=cap, memo=memo, eff=eff, fav=fav, sa2=list(sa2), base=b))
A, C = 'アタッカー', ['cr', 'cd']
SUB, SUP = 'サブアタッカー', 'サポート'
AE = ['atkp', 'ele']

# ───── 雷
t('レザー', '通常攻撃（魔導秘儀あり）', A, '風立ちの日＋どれでも', '狼の武勲詩', 352606,
  lambda s: s.atk() * (1.86 * (1 + s.phys + .30) + (1.86 * .432 + .70 + .5) * (1 + s.ele + .30)) * s.crit(), C + ['atkp'], ['atkp'], ['atkp', 'ele', 'phys'], C,
  dict(cr=.331, atkp=.18, phys=.30), dict(cd=.30), ba=233.6 + 608.1, memo='物理と雷が混ざる。雷の追撃の割合は概算')
t('北斗', '元素爆発', SUB, '炉炎溶錬の心', '千烈の日輪', 352616,
  lambda s: s.atk() * s.dmg() * s.crit(), C + ['atkp'], ['atkp', 'er'], AE, C, dict(cr=.11, atkp=.18, ele=.24), dict(atkp=.40, cd=.20),
  ba=225.1 + 740.6, memo='元素スキルは受け止めて反撃する前提')
t('フィッシュル', 'オズ・反応なし', SUB, '天からの贈り物', '暁を告げる歴史', 352612,
  lambda s: s.atk() * s.dmg(.60) * s.crit(), C + ['atkp'], ['atkp'], AE, C + ['atkp'], dict(cd=.441, atkp=.24, er=.20), dict(ele=.20), ba=244.3 + 674.3)
t('フィッシュル', 'オズ・超激化', SUB, '天からの贈り物', '暁を告げる歴史', 352612,
  lambda s: (s.atk() * 1.60 + agg(s.em) / 2) * s.dmg(.60) * s.crit(), C + ['atkp', 'em'], ['atkp', 'em'], AE, C + ['atkp'], dict(cd=.441, atkp=.24, er=.20), dict(ele=.20), ba=244.3 + 674.3, memo='2回に1回が超激化とみなす')
t('刻晴', '雷の通常攻撃・重撃', A, '剣闘士のフィナーレ', '霧切の廻光', 352626,
  lambda s: s.atk() * s.dmg(.28 + .35) * s.crit(), C + ['atkp'], ['atkp'], AE, C, dict(cd=.384 + .441, atkp=.18, ele=.12), dict(cr=.15),
  ba=322.9 + 674.3)
t('刻晴', '超激化', A, '剣闘士のフィナーレ', '霧切の廻光', 352626,
  lambda s: (s.atk() * 1.18 + agg(s.em) / 3) * s.dmg(.28 + .35) * s.crit(), C + ['atkp', 'em'], ['atkp', 'em'], AE, C, dict(cd=.384 + .441, atkp=.18, ele=.12), dict(cr=.15),
  ba=322.9 + 674.3, memo='3回に1回が超激化とみなす')
t('雷電将軍', '元素爆発（夢想の一太刀）', A, '絶縁の旗印', '草薙の稲光', 395522,
  lambda s: (s.ba * (1 + s.atkp + min(.8, .28 * (s.er - 1))) + 311 + s.fatk) * s.dmg(.4 * (s.er - 1) + min(.75, .25 * s.er) + .27) * s.crit(),
  C + ['atkp', 'er'], ['er', 'atkp'], AE, C, dict(er=.32 + .551 + .20), dict(er=.30), ba=337.2 + 608.1)
t('九条裟羅', '攻撃力バフ＋元素爆発', SUP, '絶縁の旗印', '終焉を嘆く詩', 395525,
  lambda s: s.atk() * s.dmg(min(.75, .25 * s.er)) * s.crit(), C + ['atkp', 'er'], ['er', 'atkp'], AE, C, dict(er=.551 + .20, atkp=.24, em=60),
  ba=195.4 + 608.1, eff='', memo='バフの強さは基礎攻撃力（Lvと武器）だけで決まり、聖遺物では変わらない。聖遺物はチャージが先')
t('八重神子', '殺生櫻（星電導編成）', SUB, '影に沈む幻', '神楽の真意', 395523,
  lambda s: s.atk() * (1.706 * 3 / 2.9 * s.dmg(.36 + .12 + .0015 * s.em) + .5 * 1.45 / 4 * star(s.em, .40 + .36)) * s.crit(),
  C + ['atkp', 'em'], ['atkp', 'em'], AE, C, dict(cr=.192, cd=.662, atkp=.18), dict(cr=.16), ba=339.6 + 608.1, memo='星電導あつかいの追撃は4秒に1回とみなす')
t('セノ', '元素爆発・超激化', A, '金メッキの夢', '赤砂の杖', 464157,
  lambda s: (s.atk() + s.em * (.52 + .84) + (1.5 * s.em + agg(s.em) / 3) / 1.65) * s.dmg() * s.crit(), C + ['em', 'atkp'], ['em', 'atkp'], AE, C,
  dict(cr=.441, cd=.384, em=80), dict(em=100 + 100, atkp=.14), ba=318.1 + 541.8, memo='3回に1回が超激化とみなす。金メッキは雷1人・ほか2人の編成')
t('セノ', '星電導（渡荒の雷）', A, '影に沈む幻', '赤砂の杖', 464157,
  lambda s: ((s.atk() + s.em * 1.36) * 2 * 1.45 * star(s.em, .40) + 6 * s.em) * s.crit(), C + ['em', 'atkp'], ['em', 'atkp'], ['atkp', 'em'], C,
  dict(cr=.441, cd=.384, atkp=.18), dict(em=100, cr=.16), ba=318.1 + 541.8)
t('久岐忍', '超開花', SUB, '金メッキの夢＋どれでも', '聖顕の鍵', 446098,
  lambda s: 1 + 16 * s.em / (2000 + s.em), ['em'], ['em'], ['em'], ['em'], dict(em=80, hpp=.24 + .20 + .662), dict(em=70), bh=12289, memo='熟知だけで決まる。会心は効かない')
t('セトス', '貫影の矢（重撃）', A, '大地を流浪する楽団', '狩人の道', 604468,
  lambda s: (s.atk() * 2.52 + s.em * (2.42 + 7 + 1.6)) * s.dmg(.35) * s.crit(), C + ['em', 'atkp'], ['em', 'atkp'], ['atkp', 'ele', 'em'], C,
  dict(cr=.441, em=96 + 80, ele=.12), ba=227.3 + 541.8, memo='元素爆発で通常攻撃を強める型は未計算')
t('イアンサ', '攻撃力バフ', SUP, '灰燼の都に立つ英雄の絵巻', '香りのシンフォニスト', 464293,
  lambda s: min(s.atk(), 2556), ['atkp'], ['er'], ['atkp'], ['atkp'], dict(atkp=.24 + .12),
  dict(atkp=.20 + .12), cap=('攻撃力（戦闘中）', 2556), ba=257.0 + 608.1, eff='攻撃力', memo='バフは攻撃力の27%で、上限690（攻撃力2556で頭打ち）')
t('ヴァレサ', '落下攻撃', A, '黒曜の秘典', 'ヴィヴィッド・ハート', 669311,
  lambda s: s.atk() * s.dmg(.15) * s.crit(), C + ['atkp'], ['atkp'], AE, C, dict(cr=.192, cd=.441, atkp=.28), dict(cr=.40, cd=.68, atkp=.35), ba=356.4 + 674.3)
t('オロルン', '宿霊玉・元素爆発', SUB, '灰燼の都に立つ英雄の絵巻', '終焉を嘆く詩', 624946,
  lambda s: s.atk() * s.dmg(.40) * s.crit(), C + ['atkp'], ['atkp', 'er'], AE, C, dict(atkp=.24, er=.551, em=60), ba=244.3 + 608.1)
t('イネファ', '月感電の追撃', SUB, '暁の星と月の歌', '砕け散る光輪', 700093,
  lambda s: s.atk() * (.65 * 3 * base7(s.atk()) * star(s.em + .06 * s.atk(), .60 + .40) + 1.728 * s.dmg()) * s.crit(), C + ['atkp', 'em'], ['atkp', 'em'], ['atkp', 'ele', 'em'], C,
  dict(cr=.192, cd=.662, em=80), dict(atkp=.24), cap=('攻撃力（戦闘中）', 2000), ba=330.1 + 608.1)
t('フリンズ', '月感電（雷霆のシンフォニー）', A, '天穹の顕現せし夜', '血染めの荒れ地', 707119,
  lambda s: s.atk() * base7(s.atk()) * star(s.em + min(160, .08 * s.atk()), .20 + .36 + .10) * s.crit(), C + ['atkp', 'em'], ['atkp', 'em'], ['atkp', 'em'], C,
  dict(cd=.384, cr=.221, em=80), dict(cr=.30, cd=.28), cap=('攻撃力（戦闘中）', 2000), ba=351.6 + 674.3)
t('アリョーシャ', '元素爆発・攻撃力バフ', SUP, '炉炎溶錬の心', '香りのシンフォニスト', 783867,
  lambda s: s.atk(), ['atkp'], ['er', 'atkp'], AE, ['atkp', 'heal'] + C, dict(er=.267, cd=.662, atkp=.18 + .12), dict(atkp=.12 + .12 + .32),
  ba=265.5 + 608.1, eff='攻撃力', memo='回復が攻撃力で伸びる。KQMは、本人の火力は低いので会心は後回しとしている')
# ───── 氷
t('神里綾華', '元素爆発・凍らない敵', A, '氷風を彷徨う勇士', '霧切の廻光', 366103,
  lambda s: s.atk() * s.dmg(.28 + .18) * s.crit(), C + ['atkp'], ['atkp'], AE, C, dict(cd=.384 + .441, ele=.12 + .15), dict(cr=.20), ba=342 + 674.3)
t('神里綾華', '元素爆発・凍結', A, '氷風を彷徨う勇士', '霧切の廻光', 366103,
  lambda s: s.atk() * s.dmg(.28 + .18) * s.crit(), C + ['atkp'], ['atkp'], AE, C, dict(cd=.384 + .441, ele=.12 + .15), dict(cr=.40), ba=342 + 674.3)
t('七七', '回復', SUP, '月を紡ぐ夜の歌＋海染硨磲', '西風剣', 352624,
  lambda s: (1.253 * s.atk() + 991) * (1 + s.heal), ['atkp'], ['atkp'], ['atkp'], ['heal', 'atkp'], dict(er=.20 + .613, heal=.222 + .15), ba=287 + 454.4,
  eff='回復量', fav=(2, 0, '元素スキル1＋寒病鬼差の追加攻撃1'), memo='回復量は攻撃力で決まる（今の builds.csv の砂はHP%）。元素爆発は考えない')
t('重雲', '元素スキル・元素爆発', SUB, '影に沈む幻＋どれでも', '葦海の標', 352621,
  lambda s: s.atk() * s.dmg() * s.crit(), C + ['atkp'], ['atkp'], AE, C, dict(cr=.331, atkp=.24 + .18), dict(atkp=.20), ba=223 + 608.1)
t('甘雨', '重撃・反応なし／凍結', A, '大地を流浪する楽団', '星鷲の紅き羽', 363710,
  lambda s: s.atk() * s.dmg(.35 + .48) * s.crit(), C + ['atkp'], ['atkp'], AE, C, dict(cd=.384 + .662, em=80), dict(cr=.20), ba=334.8 + 608.1)
t('甘雨', '重撃・溶解', A, '大地を流浪する楽団', '星鷲の紅き羽', 363710,
  lambda s: s.atk() * s.dmg(.35 + .48) * amp(s.em) * s.crit(), C + ['atkp', 'em'], ['atkp', 'em'], AE, C, dict(cd=.384 + .662, em=80), dict(cr=.20), ba=334.8 + 608.1)
t('ディオナ', 'シールド・回復', SUP, '千岩牢固', '終焉を嘆く詩', 358215,
  lambda s: s.hp(), ['hpp'], ['er'], ['hpp'], ['hpp'], dict(hpp=.20, er=.551, em=60), bh=9570, eff='HP')
t('申鶴', '氷翎（攻撃力バフ）', SUP, '追憶のしめ縄＋剣闘士のフィナーレ', '息災', 415138,
  lambda s: s.atk(), ['atkp'], ['atkp', 'er'], ['atkp'], ['atkp'], dict(atkp=.288 + .165 + .36, ele=.12), dict(atkp=.384), ba=303.8 + 740.6,
  eff='攻撃力', memo='元素爆発を毎回使う前提のチャージ。元素スキルだけなら要らない')
t('シャルロット', '回復＋旧貴族', SUP, '旧貴族のしつけ', '天空の巻', 527370,
  lambda s: (4.618 * s.atk() + 3539) * (1 + s.heal), ['atkp'], ['atkp', 'er'], ['atkp'], ['heal', 'atkp'], dict(atkp=.24 + .331), ba=173.1 + 674.3, eff='回復量')
t('シトラリ', 'シールド・耐性ダウン', SUP, '灰燼の都に立つ英雄の絵巻', '祭星者の眺め', 624939,
  lambda s: s.em, ['em'], ['er'], ['em'], ['em'], dict(em=115.2 + 264.6 + 100), eff='元素熟知', memo='シールドの厚さは熟知で決まる。耐性ダウンは聖遺物では変わらない')
t('エスコフィエ', '元素スキル・耐性ダウン', SUB, '黄金の劇団', '香りのシンフォニスト', 678671,
  lambda s: s.atk() * s.dmg(.70) * s.crit(), C + ['atkp'], ['atkp', 'er'], AE, C, dict(cr=.192, cd=.662, atkp=.12), dict(atkp=.44), ba=346.8 + 608.1)
t('スカーク', '七相一閃の通常攻撃', A, '深廊の終曲', '蒼耀', 366282,
  lambda s: s.atk() * s.dmg(.20 + .60) * s.crit(), C + ['atkp'], ['atkp'], AE, C, dict(cd=.384, cr=.221, ele=.15), dict(atkp=.48, cd=.40), ba=358.8 + 674.3)
t('サンドローネ', '星電導（重撃・元素爆発）', A, '影に沈む幻', '超越の鍵', 466956,
  lambda s: s.atk() * base7(s.atk()) * star(s.em + min(160, .08 * s.atk()), .40 + .48) * s.crit(), C + ['atkp', 'em'], ['atkp', 'em'], ['atkp', 'em'], C,
  dict(cr=.192, cd=.441, atkp=.28 + .18), dict(cr=.16), cap=('攻撃力', 2000), ba=342 + 674.3, memo='星拡散の型は未計算')
t('オデット', '星反応（星電導・星拡散）', SUB, '炉炎溶錬の心', '白銀の湖を舞う翼', 793984,
  lambda s: s.atk() * base7(s.atk()) * (1 + min(.30, max(0, s.atk() - 1000) / 100 * .015)) * star(s.em, .50 + .60) * s.crit(), C + ['atkp', 'em'], ['atkp', 'em'], ['atkp', 'em'], C,
  dict(cd=.384, cr=.221, atkp=.18), dict(atkp=.12 + .24, cd=.50), cap=('攻撃力（戦闘中）', 3000), ba=334.8 + 674.3, memo='元素爆発は使わない前提（KQMのガイドが、使わないことを勧めている）。元素爆発で付く星反応のバフは入れていない')
# ───── 風
t('ジン', '回復・拡散', SUP, '翠緑の影', '西風剣', 352599,
  lambda s: 4.522 * s.atk() + 3389, ['atkp'], ['em'], ['atkp'], ['atkp'], dict(er=.613, heal=.222, ele=.15), ba=239.2 + 454.4,
  eff='回復量', fav=(4, 0, '元素スキル2回＋元素爆発の発動1とエリアに入る1'), sa2=['atkp'], memo='主な仕事は拡散（翠緑の耐性ダウン）で、装備は拡散のダメージより回復量を優先する。お手本の砂は熟知（builds.csv の確認済みの行）、攻撃力%でもよい')
t('ウェンティ', '暴風の矢（魔導秘儀あり）', A, '風立ちの日', '暁を告げる歴史', 352607,
  lambda s: s.atk() * s.dmg(.50 + .60) * s.crit(), C + ['atkp'], ['atkp'], AE, C, dict(cd=.441, atkp=.18, er=.32), dict(atkp=.25, cr=.20), ba=263.1 + 674.3)
t('スクロース', '熟知バフ・拡散', SUP, '翠緑の影', '寝正月の初晴', 352613,
  lambda s: s.em, ['em'], ['em'], ['em'], ['em'], dict(em=264.6, ele=.39), dict(em=128), eff='元素熟知', memo='元素爆発は考えない')
t('楓原万葉', '拡散・元素ダメージバフ', SUP, '翠緑の影', '蒼古なる自由への誓い', 390194,
  lambda s: s.em, ['em'], ['em', 'er'], ['em'], ['em'], dict(em=115.2 + 198.5, ele=.15), eff='元素熟知')
t('ファルザン', '風バフ・耐性ダウン', SUP, '翠緑の影', '西風猟弓', 491546,
  lambda s: s.atk() * s.dmg() * s.crit(), C + ['atkp'], ['er'], AE, C, dict(er=.613, atkp=.24, ele=.15), ba=196.5 + 454.4,
  eff='', fav=(4, 1, '元素スキル1＋狙い撃ち1＋風圧崩潰1＋元素爆発1'), memo='バフの強さは基礎攻撃力だけで決まり、聖遺物では変わらない。会心率は西風を発動させるため')
t('チャスカ', '重撃（ほか3人が別々の元素）', A, '黒曜の秘典', '星鷲の紅き羽', 624943,
  lambda s: s.atk() * (3 * 2.998 * (1 + .15 + .48 + .65) + 3 * .878 * (1 + s.ele + .15 + .48)) * s.crit(), C + ['atkp'], ['atkp'], AE, C, dict(cr=.192, cd=.662), dict(cr=.40), ba=346.8 + 608.1)
t('夢見月瑞希', '星拡散', A, '紅血の証', '寝正月の初晴', 662778,
  lambda s: star(s.em, .40 + .00045 * s.em) * s.crit(), C + ['em'], ['em'], ['em'], C + ['em'], dict(em=115.2 + 264.6, atkp=.18), dict(cr=.16, em=248 + 100), memo='翠緑の影で拡散サポートにする型は熟知だけでよい')
t('イファ', '風のアタッカー', A, '灰燼の都に立つ英雄の絵巻', '凛流の監視者', 639101,
  lambda s: s.atk() * s.dmg(.40 + .48) * s.crit(), C + ['atkp'], ['atkp'], AE, C, dict(cr=.221, atkp=.16, em=96), ba=178.4 + 674.3, memo='拡散サポートの型（熟知）は未計算')
t('ヴェスナ', '星拡散（飛翔の剣）', A, '紅血の証', '蝶の羽化', 793989,
  lambda s: s.atk() * base7(s.atk()) * star(s.em, .40 + .36) * s.crit(), C + ['atkp', 'em'], ['atkp', 'em'], ['atkp', 'em'], C, dict(cr=.192, cd=.441, atkp=.18),
  dict(cr=.16, cd=.56, atkp=.12, em=25), cap=('攻撃力（戦闘中）', 2000), ba=354 + 674.3, memo='シミュレータに未収録で、天賦の説明文から式を組んだ。チャージは未計算')
# ───── 特別招待
t('シロネン', '耐性ダウン・回復', SUP, '灰燼の都に立つ英雄の絵巻', '岩峰を巡る歌', 624941,
  lambda s: min(s.defe(), 3200), ['defp'], ['defp', 'er'], ['defp', 'er'], ['defp', 'heal'], dict(defp=.36 + .827), dict(defp=.16 + .20),
  cap=('防御力（戦闘中）', 3200), bd=930, eff='防御力')
t('アイノ', '元素爆発・熟知バフ', SUP, '月を紡ぐ夜の歌', '知恵の溶炎', 707114,
  lambda s: (.362 * s.atk() + .5 * s.em) * s.dmg() * s.crit(), C + ['em', 'atkp'], ['er'], ['em'], C + ['em'], dict(em=96 + 165.4, er=.20), dict(em=60 + 120),
  ba=242.1 + 509.6, eff='', memo='KQMは、本人の火力より必要チャージと西風の会心率を先にと書いている')
t('ドゥリン', '黒蝕の龍（蒸発・溶解）', A, '風立ちの日', '黒蝕', 707122,
  lambda s: s.atk() * (1 + min(.75, .0003 * s.atk())) * s.dmg() * amp(s.em, .40) * s.crit(), C + ['atkp', 'em'], ['atkp', 'em'], AE, C, dict(cd=.384, cr=.331, atkp=.18), dict(atkp=.45, cr=.20, cd=.16),
  cap=('攻撃力（戦闘中）', 2500), ba=346.8 + 608.1)
t('ドゥリン', '白焔の龍（耐性ダウン）', SUB, '風立ちの日', '黒蝕', 707122,
  lambda s: s.atk() * (1 + min(.75, .0003 * s.atk())) * s.dmg() * s.crit(), C + ['atkp'], ['atkp', 'er'], AE, C, dict(cd=.384, cr=.331, atkp=.18), dict(atkp=.45, cr=.20, cd=.16),
  cap=('攻撃力（戦闘中）', 2500), ba=346.8 + 608.1)
