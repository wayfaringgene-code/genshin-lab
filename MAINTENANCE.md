# 保守メモ（聖遺物ラボ・命ノ星座カード）

しばらく触らなかったあとに、「どこに何があって、困ったら何を見ればいいか」を思い出すためのメモ。
最終更新：2026-11-16（命ノ星座カード v2.9）

> Claude に頼むときは「`wayfaringgene-code/genshin-lab` の `MAINTENANCE.md` を読んでから」と伝えると早い。
> 次のスレッドの本題は、幻想シアターのUIの改善。**[docs/HANDOFF_THEATER_UI.md](docs/HANDOFF_THEATER_UI.md)** から読む（2026-12-29）。火力の検算ページのことは [docs/HANDOFF_CHECK.md](docs/HANDOFF_CHECK.md)（凸の扱いは凍結中）

---

## 1. 全体図：どこに何があるか

| もの | 場所 | 役割 | ログイン |
|---|---|---|---|
| **GitHub リポジトリ** | https://github.com/wayfaringgene-code/genshin-lab | すべての元（ラボのコード・組み立てスクリプト・中継のコード・このメモ）。**正はここ** | Google で続行 |
| **命ノ星座カード（トップ）** | https://wayfaringgene-code.github.io/genshin-lab/ | 公開ページの入口。ホーム（UID → 演出 → ショーケースのカードが並ぶ）・キャラ一覧（動画・スクショ・手入力のキャラ。「カードを作成」）・カード（作成した1枚）・取り込む・設定 | 不要 |
| **聖遺物ラボ：キャラ** | https://wayfaringgene-code.github.io/genshin-lab/lab/ | くわしい分析（年表・山の全景など）。トップからリンク | 不要 |
| **幻想シアターの支度**（試作） | https://wayfaringgene-code.github.io/genshin-lab/theater/ | 今月の対象キャラを、「出せる／持ってくれば出せる／取り合い」に分けて一覧する。カードで取り込んだ手持ち（`lab:inv`）を読むだけ。どこからもリンクしていない | 不要 |
| （以前の /card/） | https://wayfaringgene-code.github.io/genshin-lab/card/ | トップへ転送するだけ（古いブックマーク・共有済みのリンクのため） | — |
| **Enka 中継（Cloudflare Workers）** | https://enka-proxy.wayfaringgene.workers.dev/uid/{UID} | カードの「UIDで取得」が Enka.Network に問い合わせるための窓口 | Cloudflare（Google で続行） |
| **GitHub Actions** | リポジトリの Actions タブ | push のたびにページを組み立てて公開する係 | — |
| claude.ai の artifact（予備） | 命ノ星座カード：https://claude.ai/artifact/CWeeXV4M4vmh2rh7JRabbP<br>聖遺物厳選ラボ（全タブ入り）：https://claude.ai/artifact/CyumpKAACPGCbSeY8sFpFA | 自分だけが見られる版。自動では更新されない（下の「artifact 版」） | claude.ai |

外部サービス（自分のものではない）：
- **Enka.Network**：UIDからショーケースのキャラの装備を返してくれるサービス。動いているかは https://status.enka.network/ で確認できる
- **EnkaNetwork/API-docs**（GitHub）：Enka の説明書と、キャラ名・セット名などの元データ

### 動きの流れ

```mermaid
flowchart LR
  A[自分のブラウザ] -->|ページを開く| B[GitHub Pages<br>ラボ・カード]
  A -->|UIDで取得| C[Cloudflare の中継<br>enka-proxy]
  C -->|代わりに問い合わせ| D[Enka.Network]
  E[リポジトリに push] --> F[GitHub Actions<br>組み立て] --> B
```

- ページはすべて **見る人のブラウザの中で動く**。GitHub Pages はファイルを置いて見せるだけ
- Enka はよそのページからの直接の呼び出しを許していない（CORS）ので、Cloudflare の中継を間に挟んでいる
- 中継は「UIDで取得」を押した瞬間だけ動く小さな JavaScript（`proxy/enka-proxy.js`）

---

## 2. データはどこに保存されているか

- キャラのデータ・設定は **ブラウザの中（localStorage）**、立ち絵は **ブラウザの中（IndexedDB）**。サーバーには何も送っていない
- **2つのライン**（v2.2）：
  - **UIDのショーケース**（保存名 `lab:uidShow`）：最後にUIDで取り込んだキャラだけ。ホームにカードで並ぶ。取り直すと、まるごと入れ替わる。履歴なし・引っ越しに入らない・ラボからは見えない。立ち絵はUIDのカード用に別に保存（id は `uid-{avatarId}`）
  - **キャラ一覧**（保存名 `lab:chars`）：動画・スクショ・手入力・引っ越しで取り込んだキャラ。ラボと共有。「カードを作成」でカードのページに1枚出す（最後に作ったキャラは `lab:cardLast`）
  - **手持ちの聖遺物**（保存名 `lab:inv`、v2.3 試作）：GOOD形式のファイルか動画の読み取りで入る★5すべて（装備中も含む）。1個ごとのIDがないので、読み込むたびにまるごと入れ替わる。聖遺物のページと育成候補に使う
- **有効OPは、使い方で決まる**（v2.11、保存名 `lab:effUse`）：表（`src/eff_draft.csv`）にいるキャラは、名前ごとに使い方を1つ選ぶだけ。カード・ラボ・シアターで同じ使い方になる。支援のチャージ・会心率を数えるかは、聖遺物から自動（[docs/EFF_ALL.md](docs/EFF_ALL.md)。検査は `node tools/check_use.mjs`）。表にいないキャラだけ、前からの「名前＋セットごとに1つ」（保存名 `lab:effMap`）
- 端末・ブラウザごとに別々。**別の端末へ移すときは**、カードアプリの「設定 → データの引っ越し」で書き出して、移した先で読み込む（**立ち絵は引っ越しに入らない**ので、選び直し）
- GitHub Pages では、カード（トップ）とラボ（`/lab/`）が **同じ保存場所を共有** する。キャラ一覧のキャラはラボにも出る（UIDのショーケースは出ない）。見た目の設定は取り合わない（カードは自分の決まった見た目で描く）
- artifact 版と GitHub 版は **別々の保存場所**（行き来は「データの引っ越し」で）
- ブラウザの「サイトのデータを消去」をするとデータも消える。心配なら、ときどき「データの引っ越し」で書き出して控えを取っておく

---

## 3. よくある作業

### ラボやカードを直したい
1. Claude に頼む（リポジトリ `wayfaringgene-code/genshin-lab` を指定）。自分で直すなら、ラボのコードは `src/lab.html`、カードアプリの差分は `tools/build_card.py`
2. `main` に push されると、GitHub Actions が組み立てて公開する（1分ほど）
3. 反映を確かめる：カードアプリの「設定」タブの一番下の版番号。古いままなら強制再読み込み（Mac：Command+Shift+R／Windows：Ctrl+F5）。GitHub Pages は最大10分ほどキャッシュすることがある

> 以前はラボを artifact で直していたが、**今は `src/lab.html` が正**。artifact だけを直すと GitHub と食い違う。

### 育成の方針の初期値を直す
キャラごとの有効OP・使えるセット・メインOPの初期値は `src/builds.csv`（GitHub で表の形で見られ、そのまま編集できる）。書き方は **[docs/BUILDS.md](docs/BUILDS.md)**。直したら `python3 tools/check_builds.py` で書き間違いを確かめる。v2.3 から組み立てのときにカードのページに埋め込んでいて（有効OPの初期値、聖遺物のページ・育成候補のセットとメインOP）、`main` に入れば自動で公開される。書き間違いがあると組み立てが止まり、公開ページは前のまま。列ごとの使われ方は docs/BUILDS.md。

### 立ち絵を足す・差し替える
手順は **[docs/PORTRAITS.md](docs/PORTRAITS.md)**。画像（ファイル名はキャラ名）を ZIP にして Claude に「立ち絵を登録して」と頼めば、`tools/build_portraits.py` で `src/portraits/` に登録して公開まで進める。

### キャラのアイコン（聖遺物のページ・育成候補）
ゲーム公式の正面のアイコンを `src/icons/`（128px の WebP、`icons.json` が日本語名 → ファイル名）に置いている。新キャラが出たら Claude に「アイコンを更新して」と頼む。中身は：
1. https://github.com/EnkaNetwork/API-docs の `store/characters.json` を取ってくる
2. `python3 tools/build_icons.py <characters.json>`（まだないキャラだけ、Enka.Network から1秒に1枚ずつ取る。表にまだ載っていない新キャラは、スキャナーの表の英語のキーから推測する）
- enka.network に接続できる環境が要る。Claude の作業環境は「genshin-lab」（enka.network を許可済み）を使う
- 取れなかったキャラ（2026-11-13 時点でサンドローネ・Somnia）は、名前の頭文字の丸で代わりに出る

### 聖遺物のアイコン（聖遺物のページ・育成候補）
ゲーム公式の部位ごとの絵を `src/icons/relic/`（96px の WebP、`{Enka のセットの番号}_{部位}.webp`。部位は 1＝杯・2＝羽・3＝冠・4＝花・5＝砂）に置いている。`relic.json` がセット名 → セットの番号で、組み立てのときにカードのページに埋め込む。対象はスキャナーの表で★5のあるセット（2026-11-15 に46セット・230枚）。新しいセットが出たら Claude に「聖遺物のアイコンを更新して」と頼む。中身は `python3 tools/build_relic_icons.py`（Enka の対応表 `tools/enka_tables.json` とスキャナーの表に新しいセットが入ったあとで。まだ絵がないセットだけ、1秒に1枚ずつ取る）。
- enka.network に接続できる環境が要る（作業環境「genshin-lab」）
- 絵がないセットは、★5の色の四角だけが出る

### 同梱の立ち絵（スプラッシュアート）を新キャラの分だけ足す
ゲーム公式のガチャの絵（背景が透明）を、Enka.Network から `src/portraits/` に入れている（2026-11-13 に118人分）。新キャラが出たら Claude に「立ち絵を更新して」と頼む。中身は `python3 tools/build_splash.py <characters.json>`（アイコンと同じ characters.json。まだ立ち絵がないキャラだけ、既定3秒に1枚ずつ取る）。手で集めた立ち絵（スカークなど）は上書きしない。サンドローネ・Somnia・旅人はまだない（手で集めるなら docs/PORTRAITS.md の手順）

### カードの見た目を直す（v2.9 から）
- 本番のカードは `tools/build_card.py` の `cardV2`（選んだ組み合わせ `CARD_V2_OPT`）が、`src/lab.html` の `constellationCardSVG(c,st,'v2')` を呼んで描く。新しいカードの中身は `build_card.py` の「カードのデザインの見直し」の差分（`if(V2){ … }`）。ラボ本体（`/lab/`）のカードは前の星座カードのまま
- トップのURLの末尾に `#card2` で、作り手の確認用の操作盤が開く（案・バッジ・グラフの見た目などの切り替え、見本のキャラ、同梱の立ち絵の全員、立ち絵の位置合わせ）。保存はしない。切り替えの選択肢は比べるために残してある（使わないものを消すときは、`CARD_V2_OPT` と `#card2` の初期値を見比べて）
- 立ち絵の位置合わせ：`#card2` の「立ち絵の位置合わせ」で合わせて「値をまとめてコピー」→ Claude に渡すと、`src/portraits/portraits.json` の各キャラに `c2: {x, y, s}` として登録する。同じファイルの `bb` は立ち絵の描かれている範囲（組み立てのとき Pillow があれば、まだないものだけ測る。なければブラウザで測る）
- 見た目を変えたら `src/og.png` も作り直す（下の「OGP」）

### 幻想シアターのページを直す（試作）
- **毎月**：`src/theater/season.json` の `id`・`title`・`elements`（指定元素）・`opening`（開幕）・`special`（特別招待）・`checked` を直す。キャラ名は `src/builds.csv` と同じ書き方（違うと組み立てが止まる）。`id` を変えると、遊ぶ人が画面で変えた元素・特別招待は新しい月の初期値に戻る
- 新キャラが出たら：元素の表 `src/theater/elements.json` を `python3 tools/build_elements.py <API-docs の store/gi>` で作り直す
- 画面と判定は `src/theater/index.html`、組み立ては `tools/build_theater.py`。使えるセット・メインOPは `src/builds.csv`（カードと共通）
- `tools/build_wpn_text.py`：武器の固有効果の文（`src/theater/wpn_text.json`）と武器の絵（`src/icons/weapon/`）を用意する。シアターの武器カード用。`--draft 武器名` で新しい武器の下書き
- `tools/build_impact.py`：サブOPの影響度の表（`src/impact.csv`）と検算つきのページを作る。検討中で、公開ページにはつないでいない（[docs/IMPACT.md](docs/IMPACT.md)）
- **一覧に何を出すか・出さないかの決まりは [docs/THEATER_LOOK.md](docs/THEATER_LOOK.md)**。変えたら `node tools/check_swap.mjs` で、替える候補が損をさせないかを試す。武器の数値とKQMのセットの表は `src/theater/look.json`（新しい武器・セットが出たら足す）
- 画面を変えたら `node tools/check_look.mjs <フォルダ>`（全員の詳細のはみ出し・JSエラー・欠けたデータ。フォルダを渡すとスマホとPCの撮影も置く）。合う武器を変えたら `node tools/check_wpn.mjs`
- **知らせる約束**：`tools/types_def.py` の式や `src/builds.csv` の有効OPを直すときは、影響度の表（`src/impact.csv`）の作り直しが要ることを持ち主に知らせる（持ち主の頼み、2026-12-29。公開の組み立てでは止まらない）。確かめは `python3 tools/build_impact.py --check`
- 「KQM標準とくらべる」に使う型ごとの基準の装備は `src/types.csv`。持ち主が書くのは「使う」の列だけで、残りは `python3 tools/build_types.py` が作る。100%はKQM標準のお手本、95%以上で「出せる」。必要チャージは `src/er_kqm.csv`（`python3 tools/kqm_er.py` でKQMのガイドと照らす）。型の式を変えたら `node tools/make_farm.mjs` で「秘境〇日ぶん」の表（`src/theater/farm.json`）も作り直す。見方は **[docs/TYPES_BASE.md](docs/TYPES_BASE.md)**。サポートの画面に出すKQMのチャージの表は `src/theater/er_kqm.json`（日本語の写し。合否には使わない）。ゲームの更新のたびに1回 `python3 tools/kqm_er.py` で、ガイドの版と数字が変わっていないか見る
- シアターの「チャージが、KQMの表のいちばん重い条件も超えています」の数字は `src/theater/er_max.json`。ゲームの更新のあとに `python3 tools/kqm_er.py --max` で作り直す（KQMを1ページずつ読むので約3分）
- 火力の%の検算（試作、神里綾華・スカーク・荒瀧一斗）：`/theater/check/#ayaka`・`#skirk`・`#itto`。キャラを足すときも `src/check/` の表だけを直す：`chars.csv`＝キャラの一覧、`scope.csv`＝入れるもの・入れないものの決まり（全キャラ共通）、`premises.csv`＝前提の選択肢と型の名前の略、`hits.csv`＝何が何発当たるか、`terms.csv`＝1行に1項。ページは `src/check/check.html` を `tools/build_check.py` が組み立てる。書き忘れた区分や、`tools/types_def.py` の式との食い違いがあると組み立てが止まる。直したら `node tools/verify_check.mjs` で、別に書いた計算と突き合わせる
- **新しい一覧の確認用ページ**（2026-12-28から、期間限定）：`/theater/next/`。`src/theater/next.html` は作業ブランチで組み立てたシアターの写しで、直接は直さない（直すときは作業ブランチで組み立て、`_site/theater/index.html` を写す）。どこからもリンクしない。本番のシアターを差し替えたら、`next.html` と `tools/build_pages.py` のかたまりを消す
- 見本は URL の末尾に `#demo`（端末には何も保存しない）。端末に残すもの（保存名 `lab:theater`）：今月の元素・特別招待、出さない子、天賦・武器の印、廻聖の回数

### 取り込んだあとの演出を確かめる・直す
- 演出のコードは `tools/build_card.py` の「カードの登場の演出（v2.1）」の部分（`revealPlay` から始まる）。考え方と経緯は `docs/ROADMAP.md` の2
- トップのURLの末尾に `#reveal` を付けて開くと、見本のキャラで演出を流す操作盤が出る（人数・最後のランクを選べる。保存はしない）
- 演出は設定の「カードの登場の演出」でオフにできる

### X に貼ったときの画像（OGP）を作り直す
トップの見本カード（フリーナ）を撮って `src/og.png`（1200×630）を作る。Playwright を全体に入れている環境で `Cannot find package 'playwright'` と出たら、スクリプトの `import` を全体の Playwright（`npm root -g` の下の `playwright/index.js`）に向けた写しで動かす。見本の立ち絵を入れたときや、カードの見た目を変えたときに Claude に頼む（`tools/make_og.mjs`。手順はファイルの先頭）。X 側は古い画像を覚えていることがあり、反映に時間がかかる。

### 新キャラ・新セットが出た（カードに「不明なキャラ（10000xxx）」と出る）
Enka の対応表を作り直す。Claude に「Enka の対応表を更新して」と頼めばよい。中身は：
1. https://github.com/EnkaNetwork/API-docs を取ってくる
2. `python3 tools/build_enka_tables.py <API-docs のフォルダ> tools/enka_tables.json`
3. 新しいセットが出たときは、2セット効果の表も作り直す：npm の genshin-db（新しいセットに対応した版）を取ってきて `python3 tools/build_set_bonus.py <package/src/min/data.min.json>`（手順はファイルの先頭）。表にないセットは「セット名＋2」で表示されるだけなので、急ぎではない
4. commit・push（あとは自動で公開）

動画の読み取り（ビデオスキャナー）の名前データ `src/scanner/data.js` は Genshin Optimizer のデータから作ったもの。**作り直す手順はまだリポジトリに入っていない**（別のスレッドで作成）。新キャラの名前が読めなくなったら、Claude に作り直しを頼む。

### 「UIDで取得」が動かない
上から順に確認する。

| 表示・症状 | 原因と対処 |
|---|---|
| 「ゲームのメンテナンス中か、更新の直後で…」 | Enka 側の都合（424）。時間をおく。https://status.enka.network/ |
| 「問い合わせが混み合っています」 | 呼びすぎ（429）。少し待つ |
| 「このUIDのプレイヤーが見つかりませんでした」 | UIDの打ち間違い（404） |
| 「キャラの詳細が見られませんでした」 | ゲームのプロフィールで、ショーケースにキャラを並べ、詳細を見られるようにする |
| 「このページからは Enka に直接つなげませんでした」 | 中継が動いていない／中継に断られた。下の「中継の確認」へ |
| 「この画面（claude.ai の中）からは…」 | artifact 版では中継も使えない決まり。GitHub 版を使うか、「うまくいかないとき」の貼り付けの手順で |

**中継の確認**
1. ブラウザで https://enka-proxy.wayfaringgene.workers.dev/uid/{自分のUID} を開く。文字だらけのデータが出れば中継は正常
2. 「Error 1027」→ 無料枠（1日10万回）を超えた。日本時間の朝9時に戻る。続くなら誰かに使われている可能性（下の「中継を作り直す」）
3. 何も出ない・別のエラー → Cloudflare のダッシュボード → Workers & Pages → `enka-proxy` を開いて、消えていないか・最後の Deploy が失敗していないかを見る
4. ページを別の場所（独自ドメインなど）に移した → `proxy/enka-proxy.js` の `ALLOW` にその場所を足して、中継を貼り直す（下）

### 中継を直す・作り直す
- 中身を直したとき：`proxy/enka-proxy.js` の中身を、Cloudflare の `enka-proxy` の **Edit code** に全部貼り直して **Deploy**（自動では反映されない）
- 作り直したとき（URL が変わったとき）：`tools/build_card.py` の `ENKA_PROXY` を新しい URL（末尾 `/uid/`）に変えて push
- 置き方の手順は `proxy/README.md`

### 公開が反映されない・失敗した
- リポジトリの **Actions** タブで、最新の「ページを組み立てて公開」が緑（成功）か見る。赤なら中を開いてエラーを Claude に見せる
- Settings → Pages の **Source が「GitHub Actions」** になっているか（「Deploy from a branch」に戻っていると、ルートに何も出なくなる）

### artifact 版も更新したいとき（任意）
artifact は自動では更新されない。Claude に「artifact 版も最新にして」と頼む（`python3 tools/build_card.py src/lab.html <出力>` で組み立てて、上の URL に公開し直す）。

---

## 4. お金とセキュリティ

- **Cloudflare は無料プランのまま使う**。無料プランでは、使い切っても止まるだけで請求は来ない。**有料プラン（Workers Paid）にはアップグレードしない**、支払い方法も登録しない
- GitHub・Cloudflare とも **Google で続行** でログイン。守りは Google アカウント次第（2段階認証・パスキーは有効にしてある）
- Claude の GitHub App は **`genshin-lab` だけ** に書き込める設定。やめたいときは GitHub → Settings → Applications → Installed GitHub Apps → Claude で外す
- リポジトリは **公開**。パスワード・APIキー・自分の Enka の応答データなどは入れない（中継は秘密の情報を使っていない）
- 中継は「Enka の `/api/uid/数字/` だけ」を問い合わせ、受け付けるのは GitHub Pages と手元の確認用（`http://localhost:8000`）だけ

---

## 5. 版の記録（命ノ星座カード）

| 版 | 内容 |
|---|---|
| v1.0 | ラボのコードから単品のカードアプリとして組み立て（artifact） |
| v1.1 | 動画から取り込む（ビデオスキャナー）、育成途中（+0〜+16・未発動のサブOP）の評価 |
| v1.2 | UIDから取り込む（Enka の JSON を貼り付け）、まとめて保存（ZIP） |
| v1.3 | 空の部位の不具合修正、立ち絵の縮小保存、一覧の並び順の切り替え、見えない図の計算を省略 |
| v1.4 | 「UIDで取得」ボタン |
| v1.5 | GitHub Pages に移行、Cloudflare の中継経由で UID から直接取得、ラボとの設定の取り合いを解消 |
| v2.0 | トップを命ノ星座カードのホームに（見本カード・UID入力・いちばんすごいカードを表示・前回の続き）、共有ボタン、カードの右下にURL、OGP、同梱の立ち絵の仕組み。キャラ版は `/lab/` へ |
| v2.1 | UIDで取り込んだあとの演出（夜空の漆の机にカードが落ちてくる。最後の1枚は溜めて、天板に灯る星座に重なって着地。押すと一覧へ広がる）。画面を押すと次へ・スキップ・設定でオフ。カードのページに「全員をまとめて保存」 |
| v2.2 | UIDで取り込んだキャラはキャラ一覧に入れず、ホームのショーケースに並べる（押すと保存・共有・有効OP・立ち絵）。演出のあと、カードがホームの並びに着地。キャラ一覧に「カードを作成」、カードのページは作成した1枚だけ。有効OPは「名前＋セット」ごとに1つ。セット欄を選ぶ形に、2＋2は2セット効果で表示 |
| v2.3 | 聖遺物のページ（手持ち＝GOOD形式のファイル・動画の読み取りの★5を `lab:inv` にまるごと保存。1個ごとに素質＝+20の見込みの秘境Lv、そのセットを4セットで使うキャラと更新できる確率、特色のバッジ、ロールの棒、吹き出しで「この1個／いまの1個」の見比べと秘境Lv・スコア・ダメージの いま／平均／最大）。キャラ一覧の行を押すと育成候補（カードは「カードを作成 ›」から）。有効OPの初期値の表（`src/builds.csv`）。期間の表記をすべて MONTHS（小数第1位）に。キャラのアイコンと公式のスプラッシュアート（Enka.Network から）を同梱。ダメージの見積もりはフリンズだけの試作。経緯は `docs/ROADMAP.md` の 2.7 |
| v2.4 | 聖遺物のページ・育成候補の1個ごとに、ゲーム公式の聖遺物のアイコン（Enka.Network から46セット分を同梱、`tools/build_relic_icons.py`）。`src/builds.csv` の使えるセットの区切りに「・」も使えるように（「／」と同じ） |
| v2.5 | 聖遺物のページの吹き出しを「いまの装備 → この1個（+20で平均）」の並びに。有効OPの増減を色と▲▼、有効OPごとの更新率、メインOPの変化、有効RV の行。いまこのセットの4セットでないキャラの札は「現在、他セット装備中（…）」「現在、4セット発動なし」（灰色、更新に数えない）。替えると4セットがそろうときは知らせる |
| v2.6 | 聖遺物のページで自由枠を扱う。いまの装備が「4セット＋ほかの1個」なら、その部位ではセットを問わず「自由枠 更新 ○%」（表にないセットの1個は更新率1%以上のときだけ。下限は使いながら決める）。自由枠に入る1個は「他セット装備中」にしない。吹き出しに「○○はいま自由枠（…）」、自由枠に付けている1個は「装備中（自由枠）」。表の「4+1」の列は使わなくなった |
| v2.7 | 聖遺物のページの右側：+20未満の1個は「+20で平均的に伸びたら」（+20での有効RVの平均を期間に直した値。だいたい半々の真ん中）。ランクのバッジは透けた色・数字は淡く、そのランク以上になる確率を添え、スコアは「平均」。+20の1個は「いまの実力」のまま |
| v2.8 | 聖遺物のページのキャラの札を2段に：1段目はこのセットを4セットで使うキャラ（装備中 → 更新の確率順 → 他セット装備中）、2段目は「自由枠でも使えるキャラ」（小さめの点線の札）。行の緑の枠は2段目も数える。右側の欄は+20の1個にも「+20まで強化済み」の行を置き、バッジと数字の位置・高さを行ごとにそろえた |
| v2.9 | カードのデザインを新しくした（`docs/ROADMAP.md` の 2.9）。左上に元素アイコン・名前・有効OP・セット、その下に立ち絵を丸ごと（横長）、左下に「秘境レベルの物差し」のグラフ（横＝秘境を回った期間・対数、縦＝有効RV、平均的な人の手持ちの最高の曲線を5部位で積み上げ、あなたの点と横軸の札、ONE MORE YEAR の拡大の窓）。右上に全体の★（カード型の金属のバッジ）と MONTHS、右に5部位の行（聖遺物のアイコン・バッジ・MONTHS・棒・サブOPと回数の箱）、右下に「1か月で更新できる見込み」と「有効OPごとの伸び（付いた／伸びた／1回の伸び）」。+20未満の部位は+20での見込み（透けたバッジ・赤い注意書き）、★4の聖遺物は表示だけ（秘境レベルの対象外）。百年級・有史以来の文字は届いたときだけ。動画・UIDの取り込みで1個ごとのセットと★4を残す。保存する画像に立ち絵と聖遺物のアイコンを埋め込む。OGP 画像を作り直し |
| v2.10 | 物差しの名前を「秘境レベル」から「希少ランク」に（`build_card.py` の `RANK_NAME` だけ直せば変えられる）。カード右下の左の段を「1か月で更新できる見込み」から「聖遺物のパラメータの割合」の円に（5部位のメイン＋サブを、8種類＝HP%・攻撃%・防御%・熟知・チャージ・元素ダメ・会心率・会心ダメについてサブOP何回分に直し、有効OP＋そのキャラの元素ダメの割合を出す。UID は要らない。理想の割合 `c.idealRoll` があれば金の星で重ねる仕組みあり。理想はまだどのキャラにもない。経緯は `docs/ROADMAP.md` の 2.10、`docs/HANDOFF_BALANCE.md`）。UID の取り込みでキャラ全体の値・基礎の値・武器・凸数を `uidStat` に残す。期間の表記を MONTHS から年月に（1か月未満は「0.9か月」、1か月以上は「3か月」、1年以上は「1年4か月」。目盛り・段の境目は「1年」「100年」と短く。行では「か月」の右端と「年」の位置をそろえる＝`#card2` の詰め4。入口は `build_card.py` の `fmtMonths`／`ymShort` と、カードの `YM3`。グラフの左端は「秘境を巡る年月」。ラボ本体（`/lab/`）は前の表記のまま）。OGP 画像を作り直し |
| v2.11 | 有効OPを表（`src/eff_draft.csv`）だけで決めるように。使い方が2つ以上ある46人には、使い方を選ぶボタン（UIDのカードを開いた画面・一覧のふき出し・編集・ラボの見直しの表・シアターの詳細）。支援のチャージ・会心率は聖遺物から自動で決め、「数えたOP」に書く。カードの絵は変えていない

## 6. 残っている宿題

進める順番とアイデアは **[docs/ROADMAP.md](docs/ROADMAP.md)**。

- 立ち絵を集めて登録する（`docs/PORTRAITS.md`）
- 縦長の動画（Shorts・X 用）の書き出し（演出と同じ描き方 `rvDraw` でコマを作る。作り手だけが使う入口にする）
- 前回からの伸びを見せる（取り直したときの変化）、友達のUIDと比べる

- ラボとカードの共通部分の切り出し（コードの二重持ちの解消）。ラボ本体に残っている「空の部位がメインOPつきで保存される」不具合も、そのときに直す
- 立ち絵を「データの引っ越し」に含める
- ビデオスキャナーの名前データ（`src/scanner/data.js`）を作り直す手順をリポジトリに入れる
- 中継に呼び出し回数の制限を入れる（必要になったら。Cloudflare をリポジトリとつなぐ方式への切り替えが要る）
