#!/usr/bin/env python3
"""_site থেকে আপেক্ষিক লিংকের একটা কপি (_preview) বানায় — ডোমেইন ছাড়া কোথাও খুলে দেখার জন্য।"""
import os, re, shutil, pathlib
R = pathlib.Path(__file__).resolve().parent.parent; S = R / '_site'; P = R / '_preview'
if P.exists(): shutil.rmtree(P)
shutil.copytree(S, P)
def fix(m, pre):
    attr, q, path = m.group(1), m.group(2), m.group(3)
    base, _, rest = path.partition('?')
    tgt = base.lstrip('/')
    if tgt == '' or tgt.endswith('/'): tgt += 'index.html'
    return f'{attr}={q}{pre}{tgt}{"?" + rest if rest else ""}'
for f in P.rglob('*.html'):
    d = len(f.relative_to(P).parts) - 1; pre = '../' * d
    s = f.read_text(encoding='utf-8')
    s = re.sub(r'\b(href|src|action|srcset)=(["\']?)(/(?!/)[^"\'\s>]*)', lambda m: fix(m, pre), s)
    s = s.replace('<meta charset="utf-8">', f'<meta charset="utf-8"><meta name="sr-root" content="{pre or "./"}">', 1)
    f.write_text(s, encoding='utf-8')
print('ok', P)
