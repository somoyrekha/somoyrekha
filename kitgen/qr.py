# QR কোড: ইমেইল, ফোন, কন্টাক্ট কার্ড (ওয়েবসাইটেরটা বদলায় না)
import os, subprocess
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderSVG, renderPDF
from reportlab.lib import colors
NAVY = colors.HexColor('#0b2a4a')

def vcard(C):
    en = C['name_en'].split()
    n = f"{en[-1]};{' '.join(en[:-1])};;;" if en else ';;;;'
    adr = C['address_en']
    # "Kha-81/4, Talertek, Khilkhet, Dhaka-1229" → রাস্তা; শহর; পোস্টকোড
    parts = [p.strip() for p in adr.split(',')] if adr else []
    city, post = '', ''
    if parts:
        last = parts[-1]
        if '-' in last: city, post = [x.strip() for x in last.rsplit('-', 1)]
        else: city = last
        street = ', '.join(parts[:-1])
    else: street = ''
    lines = ['BEGIN:VCARD', 'VERSION:3.0', f'N:{n}', f"FN:{C['name_en'] or C['name']}", 'ORG:Somoyrekha',
             f"TITLE:{C['title_en']}", f"TEL;TYPE=CELL:{C['phone_intl']}", f"EMAIL:{C['email']}", f"URL:{C['url']}"]
    if adr: lines.append(f'ADR;TYPE=WORK:;;{street};{city};;{post};Bangladesh')
    lines.append('END:VCARD')
    return '\n'.join(lines)

def run(C, kit, tmpdir=None):
    import config
    D = config.kdir(kit, '13-'); out = []
    items = [('email', f"mailto:{C['email']}"), ('phone', f"tel:{C['phone_intl']}"), ('contact-card-vcard', vcard(C))]
    for name, data in items:
        for col, suf in [(NAVY, 'navy'), (colors.black, 'black')]:
            w = QrCodeWidget(data, barLevel='M', barBorder=4); w.barFillColor = col; w.barStrokeColor = col
            b = w.getBounds(); s = 200
            d = Drawing(s, s, transform=[s/(b[2]-b[0]), 0, 0, s/(b[3]-b[1]), 0, 0]); d.add(w)
            base = f'{D}/qr-{name}-{suf}'
            renderSVG.drawToFile(d, base + '.svg'); renderPDF.drawToFile(d, base + '.pdf')
            subprocess.run(['rsvg-convert', '-w', '1200', '-h', '1200', '-b', 'white', '-o', base + '.png', base + '.svg'], check=True)
            out.append(base + '.pdf')
    return out
