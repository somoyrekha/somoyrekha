# প্রিন্টের PDF (যেগুলোতে নাম/ফোন/ইমেইল/ঠিকানা আছে) — সাইটের তথ্য থেকে
import asyncio, os, sys
from playwright.async_api import async_playwright
from brand import *
import config
def logo(fs,sc='primary'):
    col=SCHEMES[sc]['text']
    inner=clock_svg(100,sc).replace('width="100" height="100"','width="100%" height="100%"')
    return f'<div style="display:flex;align-items:center;font:700 {fs}mm/1 UNB;color:{col};white-space:nowrap"><span>সময়</span><span style="margin:0 {fs*.12}mm;display:inline-block;width:{fs*.76}mm;height:{fs*.76}mm">{inner}</span><span>রেখা</span></div>'
def mark(mm,sc='primary'):
    inner=clock_svg(100,sc).replace('width="100" height="100"','width="100%" height="100%"')
    return f'<span style="display:inline-block;width:{mm}mm;height:{mm}mm">{inner}</span>'
def doc(Wmm,Hmm,pages):
    css=f"{config.FONT_CSS}@page{{size:{Wmm}mm {Hmm}mm;margin:0}}*{{box-sizing:border-box}}html,body{{margin:0;font-family:UNB}}\n.fit{{white-space:nowrap}}.pg{{width:{Wmm}mm;height:{Hmm}mm;position:relative;overflow:hidden;page-break-after:always}}"
    return f'<!doctype html><html><head><meta charset=utf-8><style>{css}</style></head><body>'+''.join(f'<div class=pg>{p}</div>' for p in pages)+FIT+'</body></html>'
B=3 # bleed mm
# লম্বা নাম/পদবি হলে জায়গায় না ধরলে লেখা একটু ছোট হয়ে যায়
FIT='<script>document.fonts.ready.then(()=>{for(const e of document.querySelectorAll(".fit")){let f=parseFloat(getComputedStyle(e).fontSize);while(e.scrollWidth>e.clientWidth+0.5&&f>4){f-=0.25;e.style.fontSize=f+"px"}}document.body.dataset.fit=1})</script>'
def build(C):
    PH=C['phone_bn']; EM=C['email']; WEB=C['web']; AD=C['address']
    items={}
    # ভিজিটিং কার্ড 89x51mm (+3mm bleed)
    W,H=89+2*B,51+2*B
    items['business-card-89x51mm-with-3mm-bleed']=(W,H,[
     f'<div style="position:absolute;inset:0;background:{NAVY};display:grid;place-items:center">{logo(10.5,"reverse")}</div><div style="position:absolute;left:0;right:0;bottom:0;height:{B+2.5}mm;background:{RED}"></div>',
     f'''<div style="position:absolute;inset:0;background:#fff"></div><div style="position:absolute;left:{B+6}mm;top:{B+6}mm">{logo(5.2)}</div>
    <div class=fit style="position:absolute;left:{B+6}mm;right:{B+9}mm;top:{B+19}mm;font:700 4.2mm UNB;color:{NAVY}">{C["name"]}</div>
    <div class=fit style="position:absolute;left:{B+6}mm;right:{B+9}mm;top:{B+24.5}mm;font:400 2.8mm UNB;color:{GREY}">{C["title"]}</div>
    <div style="position:absolute;left:{B+6}mm;top:{B+31}mm;font:400 2.6mm/1.55 UNB;color:{INK}">{PH}<br>{EM}<br>{WEB}</div>
    <div style="position:absolute;right:0;top:0;bottom:0;width:{B+2.5}mm;background:{NAVY}"></div>'''])
    # লেটারহেড A4
    items['letterhead-A4-with-3mm-bleed']=(210+2*B,297+2*B,[f'''<div style="position:absolute;left:{B+18}mm;top:{B+14}mm">{logo(11)}</div>
    <div style="position:absolute;right:{B+18}mm;top:{B+17}mm;text-align:right;font:400 3.2mm/1.6 UNB;color:{GREY}">{PH}<br>{EM}<br>{WEB}</div>
    <div style="position:absolute;left:{B+18}mm;right:{B+18}mm;top:{B+36}mm;height:.6mm;background:{NAVY}"></div>
    <div style="position:absolute;left:0;right:0;bottom:0;height:{B+12}mm;background:{NAVY};color:#c5d0e3;font:400 3mm UNB;display:flex;align-items:center;justify-content:center;padding-bottom:{B}mm">{AD}</div>
    <div style="position:absolute;left:0;right:0;bottom:{B+12}mm;height:1.6mm;background:{RED}"></div>'''])
    # খাম DL 220x110
    items['envelope-DL-220x110mm-with-3mm-bleed']=(220+2*B,110+2*B,[f'''<div style="position:absolute;left:{B+12}mm;top:{B+10}mm">{logo(8)}</div>
    <div style="position:absolute;left:{B+12}mm;top:{B+24}mm;font:400 3mm/1.6 UNB;color:{GREY}">{AD}<br>{WEB}</div>
    <div style="position:absolute;left:0;right:0;bottom:0;height:{B+4}mm;background:{NAVY}"></div>'''])
    # পরিচয়পত্র CR80 54x85.6 (খাড়া)
    W,H=54+2*B,85.6+2*B
    items['press-id-card-54x86mm-front-back-with-3mm-bleed']=(W,H,[
     f'''<div style="position:absolute;left:0;right:0;top:0;height:{B+22}mm;background:{NAVY};display:grid;place-items:center;padding-top:{B}mm">{logo(6.4,"reverse")}</div>
    <div style="position:absolute;left:50%;top:{B+27}mm;transform:translateX(-50%);width:24mm;height:28mm;border:.5mm solid {NAVY};border-radius:2mm;display:grid;place-items:center;font:400 2.6mm UNB;color:{GREY}">ছবি</div>
    <div class=fit style="position:absolute;left:{B+3}mm;right:{B+3}mm;top:{B+58}mm;text-align:center;font:700 3.8mm UNB;color:{NAVY}">{C["name"]}</div>
    <div class=fit style="position:absolute;left:{B+3}mm;right:{B+3}mm;top:{B+63.5}mm;text-align:center;font:400 2.7mm UNB;color:{GREY}">{C["title"]}</div>
    <div style="position:absolute;left:0;right:0;bottom:0;height:{B+10}mm;background:{RED};color:#fff;font:700 3.2mm UNB;display:grid;place-items:center;padding-bottom:{B}mm">পরিচয়পত্র নং: [  ]</div>''',
     f'''<div style="position:absolute;inset:0;background:#fff;padding:{B+7}mm {B+6}mm;font:400 2.6mm/1.6 UNB;color:{INK}">
    <div style="text-align:center;margin-bottom:4mm">{mark(14)}</div>
    এই কার্ডের বাহক সময়রেখা-র একজন কর্মী। কার্ডটি পাওয়া গেলে নিচের ঠিকানায় ফেরত দেওয়ার অনুরোধ রইল।<br><br>
    রক্তের গ্রুপ: [  ]<br>মেয়াদ: [  ]<br><br>{AD}<br>{PH}<br>{WEB}
    <div style="position:absolute;left:{B+6}mm;right:{B+6}mm;bottom:{B+8}mm;border-top:.3mm solid {GREY};text-align:center;padding-top:1mm;color:{GREY}">কর্তৃপক্ষের স্বাক্ষর</div></div>'''])
    return items
async def render(items, outdir, tmp):
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=config.CHROME)
        pg=await b.new_page()
        for n,(W,H,pages) in items.items():
            open(tmp,'w',encoding='utf-8').write(doc(W,H,pages))
            await pg.goto('file://'+tmp); await pg.wait_for_selector('body[data-fit]',state='attached'); await pg.wait_for_timeout(200)
            await pg.pdf(path=f'{outdir}/{n}.pdf',width=f'{W}mm',height=f'{H}mm',print_background=True,margin={'top':'0','bottom':'0','left':'0','right':'0'},prefer_css_page_size=True)
        await b.close()
def run(C, kit, tmpdir):
    items=build(C); out=os.path.join(kit,'06-প্রিন্ট')
    asyncio.run(render(items,out,os.path.join(tmpdir,'_print.html')))
    return [os.path.join(out,n+'.pdf') for n in items]
