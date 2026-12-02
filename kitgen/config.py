# সাইটের তথ্য (data/site.json) থেকে কিটের যোগাযোগের তথ্য বের করা
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONT_DIR = os.path.join(ROOT, 'tools', 'card-template')
FONT_BOLD = os.path.join(FONT_DIR, 'UNBangla-Bold.ttf')
FONT_REG = os.path.join(FONT_DIR, 'UNBangla-Regular.ttf')
FONT_CSS = (f"@font-face{{font-family:UNB;src:url(file://{FONT_BOLD});font-weight:700}}"
            f"@font-face{{font-family:UNB;src:url(file://{FONT_REG});font-weight:400}}")
CHROME = os.environ.get('CHROME') or None  # None হলে Playwright-এর নিজের Chromium

BN = '০১২৩৪৫৬৭৮৯'
def to_bn(s): return ''.join(BN[int(c)] if c.isdigit() and c.isascii() else c for c in s)
def to_en(s): return ''.join(str(BN.index(c)) if c in BN else c for c in s)

def info(site):
    """site.json → কিটে যে তথ্যগুলো বসে"""
    ph_local = to_en(site['phone']).replace(' ', '')            # 01760-657025
    digits = re.sub(r'\D', '', ph_local)                          # 01760657025
    if digits.startswith('880'): digits = digits[2:]
    if not digits.startswith('0'): digits = '0' + digits
    intl = '+880' + digits[1:]                                    # +8801760657025
    pretty_en = f'+880 {digits[1:5]}-{digits[5:]}'                # +880 1760-657025
    local_en = f'{digits[:5]}-{digits[5:]}'                       # 01760-657025
    addr = site['address'].strip()
    parts = [p.strip() for p in addr.split(',')]
    short = ', '.join(re.sub(r'\s*-\s*[০-৯0-9]+$', '', p) for p in parts[-2:])  # খিলক্ষেত, ঢাকা
    return {
        'name': site['editor'].strip(),
        'title': site.get('editor_title', 'সম্পাদক ও প্রকাশক').strip(),
        'name_en': site.get('editor_en', '').strip(),
        'title_en': site.get('editor_title_en', 'Editor & Publisher').strip(),
        'phone_bn': to_bn(local_en),
        'phone_en': pretty_en,
        'phone_local_en': local_en,
        'phone_intl': intl,
        'email': site['email'].strip(),
        'address': addr,
        'address_short': short,
        'address_en': site.get('address_en', '').strip(),
        'web': 'www.' + site['domain'],
        'url': site['url'].rstrip('/'),
    }

def load_site(path=None):
    path = path or os.path.join(ROOT, 'data', 'site.json')
    return info(json.load(open(path, encoding='utf-8')))

import glob as _glob
def kdir(kit, prefix, sub=None):
    """বাংলা নামের ফোল্ডার নম্বর দিয়ে খোঁজা (ইউনিকোডের লেখার ধরন আলাদা হলেও মেলে)"""
    m = sorted(_glob.glob(os.path.join(kit, prefix + '*')))
    if not m: raise FileNotFoundError(prefix)
    d = m[0]
    if sub:
        m = sorted(_glob.glob(os.path.join(d, sub + '*')))
        if not m: raise FileNotFoundError(prefix + '/' + sub)
        d = m[0]
    return d
