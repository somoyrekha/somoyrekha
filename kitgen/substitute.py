# কিটের লেখা-ভিত্তিক ফাইলে (HTML, SVG, TXT) পুরোনো তথ্যের জায়গায় নতুন তথ্য বসানো
import os, unicodedata
EXT = ('.html', '.svg', '.txt', '.md', '.json', '.vcf')
KEYS = ['name', 'title', 'name_en', 'title_en', 'phone_bn', 'phone_en', 'phone_local_en', 'phone_intl',
        'email', 'address', 'address_short', 'address_en']

def pairs(old, new):
    p = []
    for k in KEYS:
        if old.get(k) and new.get(k) and old[k] != new[k]:
            for form in {old[k], unicodedata.normalize('NFC', old[k]), unicodedata.normalize('NFD', old[k])}:
                p.append((form, new[k]))
    p.sort(key=lambda x: -len(x[0]))   # লম্বা আগে (পুরো ঠিকানা, তারপর ছোট ঠিকানা)
    return p

def apply(text, p):
    # দুই ধাপে: আগে টোকেন, পরে নতুন মান — যাতে একটার বদল আরেকটাকে না ধরে
    for i, (a, _) in enumerate(p): text = text.replace(a, f'\x00{i}\x00')
    for i, (_, b) in enumerate(p): text = text.replace(f'\x00{i}\x00', b)
    return text

def run(old, new, kit):
    p = pairs(old, new); changed = []
    if not p: return changed
    for dp, _, fs in os.walk(kit):
        for f in fs:
            if not f.lower().endswith(EXT): continue
            fp = os.path.join(dp, f)
            try: s = open(fp, encoding='utf-8').read()
            except UnicodeDecodeError: continue
            t = apply(s, p)
            if t != s:
                open(fp, 'w', encoding='utf-8').write(t); changed.append(os.path.relpath(fp, kit))
    return changed
