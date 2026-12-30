// 幻想シアターの「秘境〇日ぶん」の表 src/theater/farm.json を作る。
//   使い方：python3 tools/build_pages.py のあとに node tools/make_farm.mjs （playwright が要る。全部で3分ほど）
//   node tools/make_farm.mjs --new … 式と前提が前と同じ型は、いまの farm.json の値を残し、増えた型・変わった型だけ作る（判定の計算を変えたときは使わない）
//   型ごとに「秘境を N 日回った人の、いちばん良い組み合わせ」を乱数で作り、KQM標準のお手本（src/types.csv）の何%になるかの中央値を書く。必要チャージのある型は、それを満たす装備で比べる（足りないと大きく引く）。サポートは、バフや回復の元になる値の%（100%で頭打ち）。
//   1日9周・1周の★5は平均1.065個・狙いのセットは半分・初期4OPは20%（ラボと同じ前提）。型の式や前提（tools/types_def.py）、判定の計算を変えたら作り直す
import { createRequire } from 'node:module'; import { execFileSync } from 'node:child_process'; import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs'; import { tmpdir } from 'node:os'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const require = createRequire(import.meta.url), { chromium } = require('playwright');
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url))), html = path.join(mkdtempSync(path.join(tmpdir(), 'farm-')), 'index.html');
execFileSync('python3', [path.join(ROOT, 'tools/build_theater.py'), path.join(ROOT, '_site/index.html'), html, '--no-farm']);
const DAYS = [7, 14, 30, 60, 120, 240], NEW = process.argv.includes('--new'), OLD = NEW ? JSON.parse(readFileSync(path.join(ROOT, 'src/theater/farm.json'), 'utf8')).types : {}, TRIALS = +process.argv.slice(2).find(x => x > 0) || 160, N = 4, b = await chromium.launch();
const run = K => (async () => { const p = await b.newPage(); await p.goto(pathToFileURL(html).href); return p.evaluate(([K, N, DAYS, TRIALS, OLD]) => {
  const W = { HP: 6, ATK: 6, DEF: 6, 'HP%': 4, 'ATK%': 4, 'DEF%': 4, EM: 4, ER: 4, CR: 3, CD: 3 }, EL = Object.keys(ELF);
  const MW = [{ HP: 1 }, { ATK: 1 }, { 'HP%': 26.68, 'ATK%': 26.66, 'DEF%': 26.66, ER: 10, EM: 10 }, Object.assign({ 'HP%': 19.25, 'ATK%': 19.25, 'DEF%': 19, EM: 2.5, PHYS: 5 }, Object.fromEntries(EL.map(e => ['DMG_' + e, 5]))), { 'HP%': 22, 'ATK%': 22, 'DEF%': 22, CR: 10, CD: 10, HEAL: 10, EM: 4 }];
  const out = {}; let turn = 0; Object.entries(TYPES).flatMap(([n, a]) => a.map(t => [n, t])).forEach(([n, t], idx) => { const o = OLD[n + '｜' + t.name]; if (o && o.key === t.key) { out[n + '｜' + t.name] = o; return; } if (turn++ % N !== K) return;
    let s = 12345 + idx * 7919; const rnd = () => (s = s * 48271 % 2147483647) / 2147483647, q = () => .7 + .1 * Math.floor(rnd() * 4);
    const pw = o => { let r = 0; for (const k in o) r += o[k]; r *= rnd(); for (const k in o) if ((r -= o[k]) <= 0) return k; return Object.keys(o)[0]; }, sets = t.set.filter(x => x !== 'どれでも');
    const drop = () => { const i = Math.floor(rnd() * 5), main = pw(MW[i]), o = { ...W }, L = [], set = rnd() < .5 ? sets[Math.floor(rnd() * sets.length)] : 'ほか'; delete o[main]; for (let j = 0; j < 4; j++) { const k = pw(o); delete o[k]; L.push([k, q()]); }
      for (let j = rnd() < .2 ? 5 : 4; j--;) L[Math.floor(rnd() * 4)][1] += q(); return { slot: SLOTS[i], set, loc: '', p: { main, subs: L.map(([k, v]) => ({ s: k, v: String(RVMAX[k] * v) })) } }; };
    const R = DAYS.map(() => []); for (let x = 0; x < TRIALS; x++) { const A = []; DAYS.forEach((d, i) => { while (A.length < d * 9 * 1.065) A.push(drop()); const f = fit(n, t, {}, A, () => true, 0); if (f) R[i].push(f.r); }); }
    // 中央値。セットが揃った回だけで見る（揃うのが1割に満たない日数は空欄）。上限のある型で100%を超えて見えないよう、端数は切り捨て
    out[n + '｜' + t.name] = { key: t.key, pct: R.map(v => v.length < TRIALS * .1 ? null : Math.floor(v.sort((a, b) => a - b)[v.length >> 1] * 10 + 1e-6) / 10) }; }); return out; }, [K, N, DAYS, TRIALS, OLD]); })();
const all = Object.assign({}, ...await Promise.all([...Array(N).keys()].map(run))); await b.close();
const keys = Object.keys(all).sort(); writeFileSync(path.join(ROOT, 'src/theater/farm.json'), `{"days":${JSON.stringify(DAYS)},"types":{\n${keys.map(k => `${JSON.stringify(k)}:${JSON.stringify(all[k])}`).join(',\n')}\n}}\n`);
console.log('wrote src/theater/farm.json', keys.length + '型');
