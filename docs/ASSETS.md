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
| 火力の式（87人・115型） | `tools/types_def.py` だけ。画面用のJSは `build_theater.py` がここから訳す | `/theater/formulas/`（計算式の一覧）、[TYPES_BASE.md](TYPES_BASE.md) |
| いちばん良いメインOPとサブOPの配り方 | `tools/build_types.py` の `solve` | `build_types.py --check` |
| 武器を替えた型 | `tools/build_impact.py` の `arms`・`arm`（Python）、`src/theater/index.html` の `baseW`・`gridOf`（画面） | `check_mains.mjs`（両方が同じ答え） |
| 本命・条件しだい（逆転する境目も）・重ねすぎ | `tools/build_mains.py` | 同上 |
| 聖遺物1個を足した値・替えたときの伸び | 画面の `put`・`addV`・`valOf`・`swapOf`・`stepsOf`・`solve` | `check_swap.mjs`・`check_plan.mjs` |
| 珍しさ（希少ランク） | カードの `rvDist`・`model`・`charStats`（シアターは組み立てのときに抜き出す） | `check_use.mjs` |

## 分かったこと（式から出た、使い回せる知識）

- **同じ種類の足し算は、重ねるほど薄まる**。元素の杯は、味方や武器のダメージアップと同じ枠に入るので、もらうほど価値が下がり、攻撃力%・HP%の杯に抜かれる
- 逆転する境目は計算で出せる（お手本の聖遺物・基準の武器で、味方のダメージアップを足していったとき）：ヌヴィレット HP% +58%、綾華 +44%、スカーク +54%、甘雨（反応なし）+50%、夜蘭 +68%。荒瀧一斗は+164%、ノエルは+268%で、まず起きない
- **砂と杯は別々に選べない**。フリンズの元素熟知は、片方だけなら95%、両方だと79%
- 固有効果で「熟知の◯%ぶん攻撃力」が付く武器（赤砂の杖など）は、答えを逆にすることがある。武器1本で結論が変わる子がいる
- 会心率の上限（100%）の近くでは、会心率のサブOPや冠の価値が急に0になる

## 足りないもの・弱い所

1. **画面の計算が `src/theater/index.html` の中に埋まっている**。ほかのアプリが使うには写すしかない。使う前に、1つの部品（例：`src/calc.js`）に切り出し、組み立てで各ページに入れる。切り出しの前後で `check_mains`・`check_swap`・`check_plan`・`check_wpn` が同じ数字になること
2. **カードのフリンズの式が別にある**（`build_card.py` の `DMG_MODELS`）。`types_def.py` と二重なので、1ができたら置き換える
3. 武器の「ダメージ+◯%」の量がない（207本中97本。あるなしだけ）。精錬2〜5・Lv90未満もない
4. 前提は無凸・天賦Lv10・精錬1。支援の子は、火力の式から本命を付けない

## 理想の聖遺物を選び出すアプリを作るなら

- 部品は上でほぼ足りる。要るのは、手持ち全部から5部位の組を選ぶ探し方。シアターの `solve`・`stepsOf` は「替える数を少なく」「候補は部位ごとに10〜14個まで」と手を抜いているので、**いちばん良い組とは限らない**。そのまま使わない
- シアターの「最高を探さない」「全員の最適な分け方を解かない」（[THEATER_LOOK.md](THEATER_LOOK.md)）は、武器が分からないシアターの決まり。こちらは**武器を決めてから**探すので、別の決まりを立てる
