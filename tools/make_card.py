#!/usr/bin/env python3
"""খবরের শেয়ার-ছবি (১২০০×৬৩০) আর ফেসবুক/ইনস্টাগ্রামের বর্গ কার্ড বানায়।
ব্যবহার: python3 tools/make_card.py content/articles/1001.md   (বা --missing: যেসব খবরের কার্ড নেই সবগুলোর)
লাগে: pip install playwright pyyaml && playwright install chromium"""
import sys, os, re, html, asyncio, datetime as dt, yaml, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from build import parse_md, to_dt, bn_date, CAT, smartq
async def make(path):
    from playwright.async_api import async_playwright
    meta, _ = parse_md(path); aid = meta['id']
    out = ROOT / 'media' / 'cards'; out.mkdir(parents=True, exist_ok=True)
    img = meta.get('image') or f"/assets/img/placeholder-{meta.get('category','national')}.svg"
    photo = (ROOT / img.lstrip('/')).as_uri() if not img.startswith('http') else img
    if img.startswith('/') and not (ROOT / img.lstrip('/')).exists():
        photo = (ROOT / 'assets' / img.lstrip('/').split('assets/', 1)[-1]).as_uri()
    rep = {'{PHOTO_URL}': photo, '{CATEGORY}': html.escape(CAT.get(meta.get('category'), {'name': ''})['name']),
           '{HEADLINE}': html.escape(smartq(meta['title'])), '{DATE}': bn_date(to_dt(meta['published']))}
    tpl_dir = ROOT / 'tools' / 'card-template'
    jobs = [('article-share-image.html', f'{aid}-share.jpg', 1200, 630), ('news-card-square.html', f'{aid}-square.jpg', 1080, 1080)]
    if meta.get('breaking'): jobs.append(('breaking-card.html', f'{aid}-breaking.jpg', 1080, 1080))
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        for tpl, name, w, h in jobs:
            s = (tpl_dir / tpl).read_text(encoding='utf-8')
            for k, v in rep.items(): s = s.replace(k, v)
            tmp = tpl_dir / f'_tmp_{name}.html'; tmp.write_text(s, encoding='utf-8')
            await pg.set_viewport_size({'width': w, 'height': h}); await pg.goto(tmp.as_uri())
            await pg.evaluate('document.fonts.ready'); await pg.wait_for_timeout(300)
            await pg.screenshot(path=str(out / name), type='jpeg', quality=86); tmp.unlink()
        await b.close()
    return [str(out / j[1]) for j in jobs]
def missing():
    import glob
    for f in sorted(glob.glob(str(ROOT / 'content/articles/*.md'))):
        aid = parse_md(f)[0].get('id') or pathlib.Path(f).stem
        if not (ROOT / 'media' / 'cards' / f'{aid}-share.jpg').exists():
            print(asyncio.run(make(f)))
if __name__ == '__main__':
    if sys.argv[1:] == ['--missing']: missing()
    else:
        for f in sys.argv[1:]: print(asyncio.run(make(f)))
