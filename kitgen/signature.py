# ইমেইল সিগনেচার: ছবি (লোগো | নাম, পদবি) + HTML (ফোন, ইমেইল, ওয়েবসাইট ক্লিকযোগ্য লেখা)
import asyncio, html, os
from playwright.async_api import async_playwright
from brand import NAVY, RED, GREY, horizontal
import config

def card_html(C):
    _, _, logo = horizontal('primary')
    logo = logo.replace('font-family="UNB"', 'font-family="UNB"', 1)
    return f'''<!doctype html><html><head><meta charset=utf-8><style>{config.FONT_CSS}
html,body{{margin:0;background:transparent}}
#c{{display:inline-flex;align-items:center;padding:0 8px 0 4px;font-family:UNB;min-width:696px;height:112px;box-sizing:border-box}}
#c svg{{width:288px;height:auto;display:block}}
.bar{{width:5px;height:98px;background:{RED};margin:0 34px 0 40px;border-radius:1px}}
.n{{font:700 38px/1.15 UNB;color:{NAVY};white-space:nowrap}}
.t{{font:400 27px/1.2 UNB;color:{GREY};white-space:nowrap;margin-top:6px}}
</style></head><body><div id=c>{logo}<div class=bar></div><div><div class=n>{html.escape(C['name'])}</div><div class=t>{html.escape(C['title'])}, সময়রেখা</div></div></div></body></html>'''

async def _shot(C, png, tmp):
    open(tmp, 'w', encoding='utf-8').write(card_html(C))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=config.CHROME)
        pg = await b.new_page(viewport={'width': 1400, 'height': 300})
        await pg.goto('file://' + tmp); await pg.evaluate('document.fonts.ready'); await pg.wait_for_timeout(300)
        el = await pg.query_selector('#c')
        await el.screenshot(path=png, omit_background=True)
        box = await el.bounding_box()
        await b.close()
    return round(box['width']/2), round(box['height']/2)

def sig_html(C, w, h):
    e = html.escape
    return f'''<!doctype html><meta charset="utf-8"><title>সময়রেখা — ইমেইল সিগনেচার</title>
<!-- ব্যবহার: এই ফাইলটা Chrome-এ খুলুন → Ctrl+A → Ctrl+C → Zoho Mail > Settings > Signatures > সিগনেচারের ঘরে আগের লেখা মুছে Ctrl+V → Update।
     নাম আর পদবি ছবিতে UN Bangla ফন্টে লেখা (ছবিটা somoyrekhabd.com থেকে আসে), তাই সবার কাছে একই রকম দেখাবে।
     ফোন, ইমেইল, ওয়েবসাইট সাধারণ লেখা, যাতে ক্লিক করা যায়। -->
<table cellpadding="0" cellspacing="0" style="font-family:Arial,sans-serif;font-size:13px;color:#5a6577">
<tr><td><img src="{C['url']}/brand/email-signature-card.png" alt="সময়রেখা — {e(C['name'])}, {e(C['title'])}" width="{w}" height="{h}" style="display:block;border:0"></td></tr>
<tr><td style="padding-top:8px;line-height:1.6">
<a href="tel:{C['phone_intl']}" style="color:#0b2a4a;text-decoration:none">{C['phone_en']}</a> &nbsp;|&nbsp;
<a href="mailto:{e(C['email'])}" style="color:#0b2a4a;text-decoration:none">{e(C['email'])}</a> &nbsp;|&nbsp;
<a href="{C['url']}" style="color:#e63946;text-decoration:none">{C['url'].split('//')[1]}</a>
</td></tr></table>
'''

def run(C, kit, tmpdir, site_static=None):
    d = config.kdir(kit, '07-'); png = os.path.join(d, 'email-signature-card.png')
    W, H = asyncio.run(_shot(C, png, os.path.join(tmpdir, '_sig.html')))
    open(os.path.join(d, 'email-signature.html'), 'w', encoding='utf-8').write(sig_html(C, W, H))
    if site_static:  # ওয়েবসাইটের কপিও (সিগনেচারের ছবি ওখান থেকেই আসে)
        import shutil; shutil.copyfile(png, os.path.join(site_static, 'brand', 'email-signature-card.png'))
    return png
