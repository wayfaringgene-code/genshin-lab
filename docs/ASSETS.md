# 計算とデータの目録（ほかのアプリでも使うもの）

2026-12-30。カード・シアター・ラボと、これから作るもの（例：理想の聖遺物を選び出すアプリ）が使い回せる資産と、その置き場所。**同じ数字や式を二重に書かない**ための地図。ここにあるものは写さず、読みに行く。

## データ

| もの | 正 | 出どころ | 確かめ方 |
|---|---|---|---|
| 型・有効OP・使えるメインOP（121人） | `src/eff_draft.csv`（読むのは `tools/eff_uses.py`） | KQMのガイド＋持ち主の判断 | 組み立てで検算。[EFF_ALL.md](EFF_ALL.md) |
| KQMの表にないのに足したメインOP | `src/mains_added.csv` | このアプリの見立て | `tools/build_formulas.py` が95%の線で止める |
| 武器の基礎攻撃力・伸びる項目（Lv90） | `src/theater/look.json` の `weapons` | genshin-db | — |
| 武器の固有効果（精錬1） | `src/theater/wpn_kqm.json` の `psv`。おすすめ武器は `by` | genshin-db・KQM | `tools/check_mains.mjs`・`check_wpn.mjs` |
| 武器の文・id・絵 | `src/theater/wpn_text.json`（`i`＝ゲームの武器id。UIDの取り込みの `uidStat.w.id` と同じ） | genshin-db | 組み立てで検算 |
| キャラのLv90の値 | `src/base90.json` | genshin-db | — |
| 2セット効果 | `tools/set_bonus.json` | genshin-db | — |
| 必要チャージ | `src/er_kqm.csv`・`src/theater/er_kqm.json` | KQM | [ER_KQM.md](ER_KQM.md) |

## 計算

| できること | 場所 | 確かめ方 |
|---|---|---|
| 概算の火力の式（くわしい式がない子も含めた、全121人の有効OPのもと） | `tools/build_impact_rough.py` の `R`。武器は仮の4本、セットは全員同じ仮の値 | 杯の比較にそのまま使わない（くわしい式がある26型・104通りで照らすと、チャスカの杯だけ外れる）。くわしい式に直す下書きに使う |
| 火力の式（112人・153型。火力の型は89人・117型） | `tools/types_def.py` だけ。画面用のJSは `build_theater.py` がここから訳す | `/theater/formulas/`（計算式の一覧）、[TYPES_BASE.md](TYPES_BASE.md) |
| いちばん良いメインOPとサブOPの配り方 | `tools/build_types.py` の `solve` | `build_types.py --check` |
| 武器を替えた型 | `tools/build_impact.py` の `arms`・`arm`（Python）、`src/calc.js` の `baseW`（シアターとカード） | `check_mains.mjs`（両方が同じ答え） |
| 本命・条件しだい（逆転する境目も）・重ねすぎ | `tools/build_mains.py` | 同上 |
| 聖遺物1個を足した値・替えたときの伸び | `src/calc.js` の `put`・`addV`・`valOf`、シアターの `swapOf`・`stepsOf`・`solve` | `check_swap.mjs`・`check_plan.mjs` |
| 武器のダメージアップの量と、精錬1〜5の値 | `src/theater/wpn_up.json`（`tools/build_wpn_up.py`。[WPN_UP.md](WPN_UP.md)） | `build_wpn_up.py --check`・`check_card_mains.mjs` |
| 武器の名前と、レベルごとの基礎攻撃力・サブOPの値（全259本） | `src/scanner/weapons.js`（`tools/build_scan_wpn.py`。[WEAPON_SCAN.md](WEAPON_SCAN.md)） | `build_scan_wpn.py --check`・`check_wpn_scan.mjs` |
| 砂×杯を、持っている武器で比べる | `src/card_mains.js`（[CARD_MAINS.md](CARD_MAINS.md)） | `check_card_mains.mjs`（別の作り方の計算と同じ答え） |
| 珍しさ（希少ランク） | カードの `rvDist`・`model`・`charStats`（シアターは組み立てのときに抜き出す） | `check_use.mjs` |

## 分かったこと（式から出た、使い回せる知識）

- **同じ種類の足し算は、重ねるほど薄まる**。元素の杯は、味方や武器のダメージアップと同じ枠に入るので、もらうほど価値が下がり、攻撃力%・HP%の杯に抜かれる
- 逆転する境目は計算で出せる（お手本の聖遺物・基準の武器で、味方のダメージアップを足していったとき）：ヌヴィレット HP% +58%、綾華 +44%、スカーク +54%、甘雨（反応なし）+50%、夜蘭 +68%。荒瀧一斗は+164%、ノエルは+268%で、まず起きない
- **砂と杯は別々に選べない**。フリンズの元素熟知は、片方だけなら95%、両方だと79%
- 固有効果で「熟知の◯%ぶん攻撃力」が付く武器（赤砂の杖など）は、答えを逆にすることがある。武器1本で結論が変わる子がいる
- 会心率の上限（100%）の近くでは、会心率のサブOPや冠の価値が急に0になる

## 足りないもの・弱い所

1. 済み（2026-12-30）：画面の計算を `src/calc.js` に切り出した。ほかのアプリは `tools/calc_js.py` の `card_js` をまねて取り込む
2. **カードのフリンズの式が別にある**（`build_card.py` の `DMG_MODELS`）。`types_def.py` と二重なので、`src/calc.js` に置き換える
3. 武器のLv90未満の値がない。量と精錬は用意した（[WPN_UP.md](WPN_UP.md)）。カードと、シアターの「合うメインOP」で使っている。シアターの付け替え・合う武器・伸びの出し方（精錬を渡さない `baseW`）は、量を入れず、どの武器を当てても基準の武器の量が残っている（[WPN_UP.md](WPN_UP.md) の「シアターで入れた所・入れていない所」）
4. 前提は無凸・天賦Lv10・精錬1。支援の子は、火力の式から本命を付けない

## 理想の聖遺物を選び出すアプリを作るなら

- 部品は上でほぼ足りる。要るのは、手持ち全部から5部位の組を選ぶ探し方。シアターの `solve`・`stepsOf` は「替える数を少なく」「候補は部位ごとに10〜14個まで」と手を抜いているので、**いちばん良い組とは限らない**。そのまま使わない
- シアターの「最高を探さない」「全員の最適な分け方を解かない」（[THEATER_LOOK.md](THEATER_LOOK.md)）は、武器が分からないシアターの決まり。こちらは**武器を決めてから**探すので、別の決まりを立てる
