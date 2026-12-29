#!/usr/bin/env python3
# 有効OPの下書き（src/eff_draft.csv。全キャラ×役割・型）を、見比べるための1ページにする。まだどのアプリにもつないでいない（docs/EFF_ALL.md）
#   使い方：python3 tools/build_eff.py <出力先.html>
import csv, html, sys
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent / 'src'
R = list(csv.DictReader(open(SRC / 'eff_draft.csv', encoding='utf-8'))); e = html.escape
SH = {'会心率': '会心率', '会心ダメージ': '会心ダメ', '攻撃力%': '攻撃力', 'HP%': 'HP', '防御力%': '防御力', '元素熟知': '熟知', '元素チャージ効率': 'チャージ', '攻撃力': '攻撃力（固定値）'}
by = {}
for r in R: by.setdefault(r['キャラ'], []).append(r)
def kind(n, L):
  now = set(L[0]['いまの有効OP'].split('・')); s = [set(r['有効OPの案'].split('・')) for r in L]; u = {frozenset(x) for x in s}
  if u == {frozenset(now)}: return '同じ'
  if now in s or now - {'元素チャージ効率'} in s and len(u) > 1: return '組が増える'
  return 'チャージを外すだけ' if u == {frozenset(now - {'元素チャージ効率'})} else 'いまの表が合わない'
K = ['いまの表が合わない', '組が増える', 'チャージを外すだけ', '同じ']; cnt = dict.fromkeys(K, 0); out = []
for n, L in by.items():
  k = kind(n, L); cnt[k] += 1; now = L[0]['いまの有効OP'].split('・'); allnew = {x for r in L for x in r['有効OPの案'].split('・')}; q = any(r['根拠'] == '要計算' for r in L)
  nowh = ''.join(f'<i class="{"" if x in allnew else "x"}">{SH[x]}</i>' for x in now)
  g = ''.join(f'<div class="t"><b class="r{"攻支守".index({"本人の火力": "攻", "味方を強くする": "支"}.get(r["役割"], "守"))}">{e(r["役割"])}</b><span class="n">{e(r["型"])}</span><span class="o">' +
              ''.join(f'<i class="{"" if x in now else "p"}">{SH[x]}</i>' for x in r['有効OPの案'].split('・')) +
              f'</span><span class="q">{e(r["KQMの優先順"]) or "—"}{" <u>要計算</u>" if r["根拠"] == "要計算" else ""}{" <s>式</s>" if r["根拠"] == "式" else ""}</span></div>' for r in L)
  sl = L[0]['ガイド']; a = f'<a href="https://keqingmains.com/q/{sl}-quickguide/" target="_blank" rel="noopener">KQM</a>' if sl else 'ガイドなし'
  out.append(f'<section data-k="{K.index(k)}" data-q="{int(q)}" data-r="{"".join(sorted({r["役割"][0] for r in L}))}"><h2>{e(n)}<small>{k}　{a}</small></h2><div class="now"><span>いま</span>{nowh}</div>{g}</section>')
P = '''<!DOCTYPE html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>有効OPの下書き（全キャラ）</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#0b0d17;color:#ece7da;font:14px/1.6 "Hiragino Sans","Noto Sans JP",system-ui,sans-serif}main{max-width:1080px;margin:auto;padding:20px 16px 60px}
h1{font-size:21px;margin:0 0 6px}p{margin:0 0 8px;color:#a9adbd}nav{position:sticky;top:0;background:#0b0d17;padding:10px 0;display:flex;flex-wrap:wrap;gap:6px;border-bottom:1px solid #262a3a;z-index:2}
button{font:inherit;color:#d9d5c8;background:#151827;border:1px solid #303650;border-radius:99px;padding:4px 13px;cursor:pointer}button.on{background:#e9d39a;color:#1b1608;border-color:#e9d39a;font-weight:700}button:focus-visible,a:focus-visible{outline:2px solid #e9d39a;outline-offset:2px}
section{border-bottom:1px solid #1f2333;padding:12px 0}h2{font-size:16px;margin:0 0 4px}h2 small{font-weight:400;font-size:12px;color:#8f94a8;margin-left:10px}a{color:#9cc4ff}
i{font-style:normal;display:inline-block;padding:0 8px;margin:2px 4px 2px 0;border-radius:4px;background:#23273a;font-size:13px}i.p{background:#1f4d37;color:#c5f5d9}i.p:before{content:"＋"}i.x{background:none;color:#e59a8f;text-decoration:line-through;box-shadow:inset 0 0 0 1px #6b3a35}
.now{color:#8f94a8;font-size:13px}.now span{display:inline-block;width:44px}.t{display:grid;grid-template-columns:112px 150px 1fr 1fr;gap:4px 10px;align-items:center;padding:3px 0}.t b{font-size:12px;font-weight:700}.r0{color:#f0b48a}.r1{color:#e9d39a}.r2{color:#9be0b5}.n{font-size:13px;color:#c4c7d4}.q{font-size:12px;color:#8f94a8}
u{text-decoration:none;color:#ffcf6b;border:1px solid #7a6330;border-radius:4px;padding:0 5px}s{text-decoration:none;color:#9cc4ff;border:1px solid #35507a;border-radius:4px;padding:0 5px}@media(max-width:720px){.t{grid-template-columns:104px 1fr}.o,.q{grid-column:1/-1}}
</style><main><h1>有効OPの下書き（全キャラ）</h1><p>検討用。どのアプリにもつないでいません。<i class="p">足す</i><i class="x">外す</i>は、いまの表との違い。<s>式</s>はダメージの式で確かめたもの、<u>要計算</u>はまだ決めきれないもの。</p>
<p>優先順は KeqingMains（KQM）のガイドから写した非公式の訳です。正しくは各キャラのリンク先を見てください。チャージの必要量・西風武器のための会心率・固定値は省いています。</p><nav>__NAV__</nav>__ROWS__</main>
<script>const B=[...document.querySelectorAll('nav button')],S=[...document.querySelectorAll('section')];B.forEach(b=>b.onclick=()=>{B.forEach(x=>{x.classList.toggle('on',x===b);x.setAttribute('aria-pressed',x===b)});const f=b.dataset.f;S.forEach(s=>s.hidden=!(f==='all'||(f==='q'?s.dataset.q==='1':f.startsWith('r')?s.dataset.r.includes(f[1]):s.dataset.k===f)));scrollTo(0,0)});B[0].click()</script></html>'''
nav = [('all', f'全員 {len(by)}')] + [(str(i), f'{k} {cnt[k]}') for i, k in enumerate(K)] + [('q', f'要計算 {sum(any(r["根拠"] == "要計算" for r in L) for L in by.values())}'), ('r味', '味方を強くする'), ('r回', '回復・シールド')]
Path(sys.argv[1]).write_text(P.replace('__NAV__', ''.join(f'<button data-f="{f}">{t}</button>' for f, t in nav)).replace('__ROWS__', '\n'.join(out)), encoding='utf-8', newline='\n'); print(sys.argv[1], cnt)
