// 検算のページ（/theater/check/）の計算を、別に書いた計算と突き合わせる。ページや src/check/ の表は読まず、数字をここに直接書いて総当たりで解く。
//   使い方：python3 tools/build_pages.py のあとに node tools/verify_check.mjs （playwright が要る。1分ほど）
//   数字は genshin-db 5.2.17 と KQM と gcsim（出どころのURLは tools/build_check.py の SOURCES）から。表を直したら、ここも同じ意味になるように別に直す
import http from 'http'; import fs from 'fs'; import path from 'path'; import { createRequire } from 'module'; import { fileURLToPath } from 'url';
const { chromium } = createRequire(import.meta.url)('playwright'), SITE = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '_site');
/* 当たりの組 [倍率の合計, その組だけに効くダメージバフ]。o＝前提（w 武器・c 凸・need 必要チャージ・x キャラごとの前提） */
const AY = { 霧切の廻光: [674.33, 0, .441, 0, .12], 波乱月白経津: [608.07, .331, 0, 0, .12], 天目影打: [454.36, 0, 0, .551, 0] };
const SK = { 蒼耀: [674.33, .221, .40, .48, 0, 0], 霧切の廻光: [674.33, 0, .441, 0, .12, .28], 波乱月白経津: [608.07, .331, 0, 0, .12, .40] };
const IT = { 赤角石塵滅砕: { b: 541.83, cd: .882, d: .28, add: .40 }, 螭龍の剣: { b: 509.61, cr: .276, x: .30 }, 白影の剣: { b: 509.61, d: .517, d2: .24, a2: .24 } };
const N5 = [[2.810935, 3.366945], [2.535296, 3.036784], [2 * 1.60251, 2 * 1.91949], [2 * 1.70443, 2 * 2.04157], [4.161121, 4.984199]];
const crit = (cr, cd) => 1 + Math.min(1, cr) * cd;
/* 戦闘の外の値（キャラ画面）s＝{atk,def,cr,cd,er,ele} → 全段ヒットの合計 */
const total = {
  ayaka(o, s) { const w = AY[o.w], foe = { 凍結: .4, 氷付着: .2, 氷なし: 0 }[o.x.foe], pat = o.w === '霧切の廻光' ? { 3: .28, 1: .08 }[o.x.pat] : 0, L = o.c >= 3 ? [2.386375, 3.579562] : [2.0214, 3.0321];
    return s.atk * (1 + s.ele + .18 + pat) * crit(s.cr + foe, s.cd) * (L[0] + (18 * L[0] + L[1]) * (o.c >= 4 ? 390 / 330 : 1)) * (o.c >= 2 ? 1.4 : 1); },
  skirk(o, s) { const w = SK[o.w], B = 358.77 + w[0], q = o.x.q, t = o.c >= 5 ? 1 : 0, atk = s.atk + B * (w[3] + (o.c >= 4 ? .4 : 0)), up = o.c >= 2 && q ? .7 * B : 0, all = o.w === '霧切の廻光' ? w[5] : 0, na = .60 + (o.w === '波乱月白経津' ? w[5] : 0);
    const str = N5.reduce((a, r) => a + r[t], 0), n = 1.7 * (4 * str + N5[0][t] + N5[1][t]), first10 = 1.7 * (str + N5[0][t] + N5[1][t] + N5[2][t] / 2), r = q ? 5 : 2; // 5段×4回＋2段。特殊な元素爆発のバフは10発分
    let v = n * (1 + s.ele + all + na) + (q ? first10 * (o.c >= 3 ? .23 : .20) : 0); if (o.c >= 1) v += 5 * r * (1 + s.ele + all); if (o.c >= 6) v += 1.7 * 5.4 * r * (1 + s.ele + all + na);
    const pre = 1.7 * (N5[0][t] + N5[1][t]) * (1 + s.ele + all + na) + 15 * (1 + s.ele + all); // 2凸の攻撃力が効かない分：爆発の前の2発と、爆発で出る晶刃3発
    return (atk * v + up * (v - pre)) * crit(s.cr, s.cd + w[2] * (o.w === '蒼耀')); },
  itto(o, s) { const w = IT[o.w], B = 227.22 + w.b, st = .06 * o.x.st, d = s.def + 959.16 * (st + (w.d2 || 0)), a = s.atk + B * (w.a2 || 0) + d * (o.c >= 5 ? 1.224 : 1.0368), n = o.c >= 6 ? 17 : o.c >= 1 ? 10 : 8;
    let v = 0; for (let i = 0; i < n + 3; i++) v += a * (i < n ? 1.802 : 3.774) + d * (.35 + (w.add || 0));
    return v * (1 + s.ele + st + (w.x || 0)) * crit(s.cr, s.cd + (o.c >= 6 ? .7 : 0)); } };
/* サブOPの強化 n（はじめの2回も含む）と冠 → キャラ画面の値 */
const sheet = {
  ayaka(o, m, n) { const w = AY[o.w]; return { atk: (342.03 + w[0]) * (1.466 + w[3] + n.a * .0496) + 311 + 33.08, cr: .05 + w[1] + n.r * .0331 + (m === 'r' ? .311 : 0), cd: .884 + w[2] + n.d * .0662 + (m === 'd' ? .622 : 0), er: 100 + n.e * 5.51, ele: .466 + .15 + w[4] }; },
  skirk(o, m, n) { const w = SK[o.w]; return { atk: (358.77 + w[0]) * (1.466 + n.a * .0496) + 311 + 33.08, cr: .05 + w[1] + n.r * .0331 + (m === 'r' ? .311 : 0), cd: .884 + (o.w === '蒼耀' ? 0 : w[2]) + n.d * .0662 + (m === 'd' ? .622 : 0), er: 100, ele: .466 + .15 + w[4] }; },
  itto(o, m, n) { const w = IT[o.w]; return { atk: (227.22 + w.b) * (1 + n.a * .0496) + 311 + 33.08, def: 959.16 * (1.3 + (w.d || 0) + .583 + n.f * .062) + 39.36, cr: .242 + (w.cr || 0) + n.r * .0331 + (m === 'r' ? .311 : 0), cd: .5 + (w.cd || 0) + n.d * .0662 + (m === 'd' ? .622 : 0), er: 100 + n.e * 5.51, ele: .466 }; } };
function best(c, o) { const need = !o.need ? 0 : o.need * (c === 'itto' && o.c >= 2 ? 1 - 12 / 70 : 1); let e = 0, B = { v: 0 }; while (need && 100 + (e + 2) * 5.51 < need - 1e-9) e++;
  for (const m of ['r', 'd']) for (let r = 0; r <= (m === 'r' ? 8 : 10); r++) for (let d = 0; d <= (m === 'd' ? 8 : 10); d++) for (let f = 0; f <= (c === 'itto' ? 8 : 0); f++) { const a = 20 - e - r - d - f; if (a < 0 || a > (c === 'itto' ? 10 : 8)) continue;
    const n = { r: r + 2, d: d + 2, f: f + 2, a: a + 2, e: e + 2 }, v = total[c](o, sheet[c](o, m, n)); if (v > B.v) B = { v, m, n }; } return B; }
/* 突き合わせる組 */
const MY = { ayaka: { cr: 60, cd: 180, atk: 2000, def: 0, er: 125, ele: 73.6 }, skirk: { cr: 72, cd: 190, atk: 2100, def: 0, er: 100, ele: 61.6 }, itto: { cr: 70, cd: 200, atk: 1200, def: 2400, er: 128, ele: 46.6 } }, CASES = [];
for (const w in AY) for (const foe of ['凍結', '氷付着', '氷なし']) for (const need of [120, 130, 140, 150]) for (const pat of w === '霧切の廻光' ? [3, 1] : [3]) CASES.push(['ayaka', { w, need, x: { foe, pat } }, { 武器: w, '敵・編成': foe, 必要チャージ: need + '%', 霧切の巴紋: pat + '層' }]);
for (const w in SK) for (const q of [true, false]) CASES.push(['skirk', { w, x: { q } }, { 武器: w, 特殊な元素爆発: q ? '撃つ' : '撃たない' }]);
for (const w in IT) for (const st of [4, 2]) for (const need of [120, 130, 140, 150]) CASES.push(['itto', { w, need, x: { st } }, { 武器: w, 華館の問答: st + '層', 必要チャージ: need + '%' }]);
const srv = http.createServer((q, r) => { let f = path.join(SITE, decodeURIComponent(q.url.split('?')[0])); if (f.endsWith('/')) f += 'index.html'; fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': f.endsWith('.html') ? 'text/html' : 'application/octet-stream' }); r.end(b); }); }).listen(0);
const U = `http://localhost:${srv.address().port}/theater/check/`, b = await chromium.launch(), names = new Set(); let bad = 0, done = 0;
async function run(slug) { const p = await (await b.newContext({ viewport: { width: 390, height: 844 } })).newPage(); p.on('pageerror', e => { bad++; console.log('ページのエラー', slug, e.message); }); await p.route(/fonts\.g/, r => r.abort()); await p.goto(U + '#' + slug);
  for (const [, o, pre] of CASES.filter(c => c[0] === slug)) { const my = { ...MY[slug] }, w = pre.武器; if (slug === 'ayaka') my.ele = 61.6 + 100 * AY[w][4]; if (slug === 'skirk') my.ele = 61.6 + 100 * SK[w][4];
    await p.evaluate(([s, S]) => localStorage.setItem('lab:check:' + s, JSON.stringify(S)), [slug, { p: pre, v: my }]); await p.reload();
    const R = await p.evaluate(() => { const T = t => [...document.querySelectorAll(t)]; T('details').forEach(d => d.open = true); return { name: document.querySelector('#name').textContent, wide: document.documentElement.scrollWidth - innerWidth, pct: parseInt(document.querySelector('#pct').textContent), er: document.querySelector('#er').hidden ? '' : document.querySelector('#er').className + document.querySelector('#er').textContent, alloc: document.querySelector('#alloc').rows[1].cells[0].innerText, totu: T('#totu tbody tr').map(r => [parseFloat(r.cells[1].textContent.slice(1)), parseInt(r.cells[2].textContent)]) }; }); names.add(slug + R.name);
    const S = { atk: my.atk, def: my.def, cr: my.cr / 100, cd: my.cd / 100, er: my.er, ele: my.ele / 100 }, b0 = best(slug, { ...o, c: 0 }), err = [];
    for (let c = 0; c <= 6; c++) { const q = { ...o, c }, m = best(slug, q), pct = 100 * total[slug](q, S) / m.v, x = m.v / b0.v; if (Math.abs(R.totu[c][0] - x) > .0051 || Math.floor(pct + 1e-6) !== R.totu[c][1]) err.push(`${c}凸：ページ ×${R.totu[c].join('・')}%／別計算 ×${x.toFixed(3)}・${pct.toFixed(2)}%`); done++; }
    const n = b0.n, al = [b0.m === 'r' ? '冠は会心率。' : '冠は会心ダメージ。', `会心率${n.r}回`, `会心ダメージ${n.d}回`, `攻撃力%${n.a}回`, ...slug === 'itto' ? [`防御力%${n.f}回`] : [], ...o.need ? [`チャージ${n.e}回`] : []]; if (!al.every(t => R.alloc.includes(t))) err.push('配り方：' + R.alloc + '／' + al.join('・'));
    const low = o.need && my.er < o.need; if (o.need ? !(R.er.includes(my.er + '%') && R.er.includes('目安' + (low ? 'は' : '') + o.need + '%') && R.er.startsWith('low') === low) : R.er) err.push('チャージのお知らせ：' + R.er);
    if (R.pct !== R.totu[0][1]) err.push('上の%と凸の表が違う'); if (R.wide > 0) err.push('横にはみ出す'); if (err.length) { bad += err.length; console.log('不一致', R.name, err.join(' | ')); } } }
await Promise.all(['ayaka', 'skirk', 'itto'].map(run)); await b.close(); srv.close();
for (const [s, o] of [['ayaka', { w: '霧切の廻光', need: 140, x: { foe: '氷付着', pat: 3 } }], ['skirk', { w: '蒼耀', x: { q: true } }], ['itto', { w: '赤角石塵滅砕', need: 130, x: { st: 4 } }]]) { const b0 = best(s, { ...o, c: 0 }).v; console.log(s, [0, 1, 2, 3, 4, 5, 6].map(c => c + '凸×' + (best(s, { ...o, c }).v / b0).toFixed(3)).join(' ')); }
console.log(`${CASES.length}通りの前提×無凸〜6凸＝${done}件、型の名前${names.size}種類、不一致 ${bad}`); process.exit(bad ? 1 : 0);
