"""সময়রেখা — স্বয়ংক্রিয় খবরের খসড়া (GitHub Actions-এ চলে; কম্পিউটার লাগে না)

কী করে:
1. ডেইলি স্টার ও bdnews24-এর সর্বশেষ খবরের পাতা থেকে নতুন খবরের লিংক তোলে।
2. Gemini (গুগলের AI, ফ্রি স্তর) দিয়ে গুরুত্বপূর্ণ ২-৪টা বাছাই করে, মূল প্রতিবেদন পড়ে নিজের ভাষায় বাংলা খসড়া লেখে।
3. উইকিমিডিয়া কমন্স থেকে বৈধ লাইসেন্সের ছবি আনে; ছবিতে নারীর মুখ থাকলে ঝাপসা করে; ১৬০০×৯০০ বানায়।
4. drafts/-এ খসড়া রাখে। টেলিগ্রাম বট সম্পাদককে পাঠায়; ✅ চাপলে প্রকাশ।

দরকার: GitHub Secret GEMINI_API_KEY (aistudio.google.com থেকে ফ্রি)।
"""
import base64, datetime as dt, html, io, json, os, re, sys, time, urllib.parse, urllib.request
import pathlib, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE_F = ROOT / 'state' / 'auto_news.json'
BD = dt.timezone(dt.timedelta(hours=6))
NOW = dt.datetime.now(BD)
KEY = os.environ.get('GEMINI_API_KEY', '').strip()
UA = 'Mozilla/5.0 (compatible; SomoyrekhaNewsBot/1.0; +https://somoyrekhabd.com)'
CATS = ['national', 'politics', 'economy', 'country', 'international', 'sports', 'entertainment', 'technology',
        'education', 'health', 'law', 'environment', 'probash', 'religion', 'lifestyle', 'jobs', 'feature']
LISTS = ['https://www.thedailystar.net/news/bangladesh', 'https://www.thedailystar.net/business',
         'https://www.thedailystar.net/sports', 'https://www.thedailystar.net/news/world', 'https://bdnews24.com/',
         'https://www.aljazeera.com/news/', 'https://www.bbc.com/news/world']
INTL_NAMES = {'aljazeera.com': 'আল জাজিরা', 'bbc.com': 'বিবিসি', 'bbc.co.uk': 'বিবিসি', 'cnn.com': 'সিএনএন', 'reuters.com': 'রয়টার্স'}
FALLBACK_IMG = {'national': 'Dhaka city skyline', 'politics': 'Jatiya Sangsad Bhaban', 'economy': 'Bangladesh Bank building',
                'sports': 'Sher-e-Bangla National Cricket Stadium', 'international': 'United Nations headquarters', 'country': 'Bangladesh village',
                'technology': 'smartphone', 'education': 'University of Dhaka', 'health': 'hospital Bangladesh', 'law': 'Supreme Court of Bangladesh',
                'environment': 'Sundarbans', 'entertainment': 'cinema hall', 'probash': 'Hazrat Shahjalal International Airport'}
MAX_DRAFTS = int(os.environ.get('AUTO_NEWS_MAX', '3'))
START = time.time()
CHECKED = False   # শেষ ছবিটা AI দেখতে পেরেছে কি না (মুখ ঝাপসার জন্য)
BUDGET = 14 * 60   # এর বেশি সময় লাগলে যা হয়েছে তা রেখে থামে
def late(): return time.time() - START > BUDGET


def get(url, binary=False, tries=2):
    for i in range(tries):
        if late(): return None
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'en,bn'})
            with urllib.request.urlopen(req, timeout=20) as r:
                b = r.read()
                return b if binary else b.decode('utf-8', 'replace')
        except Exception as e:
            if i == tries - 1: print('আনা যায়নি:', url, e)
            time.sleep(2)
    return None


# ---------- Gemini ----------
_MODELS = None
def models():
    """ব্যবহারযোগ্য Flash মডেলগুলো, পছন্দের ক্রমে (একটা ব্যস্ত থাকলে পরেরটা)"""
    global _MODELS
    if _MODELS: return _MODELS
    want = [m.strip() for m in os.environ.get('GEMINI_MODEL', '').split(',') if m.strip()]
    names = []
    try:
        req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200', headers={'x-goog-api-key': KEY})
        names = [m['name'].split('/')[-1] for m in json.load(urllib.request.urlopen(req, timeout=30)).get('models', [])
                 if 'generateContent' in m.get('supportedGenerationMethods', [])]
    except Exception as e:
        print('মডেলের তালিকা পাওয়া গেল না:', e)
    # সবচেয়ে নতুনটায় ভিড় বেশি থাকে, তাই স্থিরগুলো আগে
    pref = ['gemini-2.5-flash', 'gemini-3.5-flash', 'gemini-3.6-flash', 'gemini-3.8-flash', 'gemini-3.5-flash-lite', 'gemini-2.5-flash-lite']
    flash = [n for n in names if 'flash' in n and not any(x in n for x in ('image', 'tts', 'live', 'audio', 'preview', 'exp'))]
    order = want + [p for p in pref if p in names] + [n for n in flash if n not in pref]
    _MODELS = list(dict.fromkeys(order)) or ['gemini-2.5-flash']
    print('মডেল:', ', '.join(_MODELS[:6]), flush=True)
    return _MODELS


DEAD = {}   # এই রানে ব্যর্থ মডেল → কত বার
BAD_SCRIPT = re.compile(r'[\u0900-\u0963\u0966-\u097F\u0A00-\u0DFF]')   # দেবনাগরী, গুরুমুখী, ওড়িয়া, তামিল… (দাঁড়ি ।॥ বাদে)

def bad_output(o):
    """অন্য লিপি ঢুকেছে বা লেখা মাঝপথে কাটা — তাহলে অন্য মডেলে আবার"""
    vals = []
    def walk(x):
        if isinstance(x, str): vals.append(x)
        elif isinstance(x, dict): [walk(v) for k, v in x.items() if not str(k).startswith('image_query')]
        elif isinstance(x, list): [walk(v) for v in x]
    walk(o)
    txt = ' '.join(vals)
    if BAD_SCRIPT.search(txt): return 'অন্য লিপির অক্ষর'
    body = o.get('body') if isinstance(o, dict) else None
    if isinstance(body, str) and len(body) > 200 and not re.search(r'[।?!.”"\')\]]\s*$', body.strip()): return 'লেখা মাঝপথে কাটা'
    return ''


def gemini(parts, tries=2):
    body = {'contents': [{'parts': parts}], 'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.4, 'maxOutputTokens': 16384}}
    for mdl in sorted(models()[:6], key=lambda m: DEAD.get(m, 0)):
        if DEAD.get(mdl, 0) >= 3: continue
        if late(): print('সময় শেষ — Gemini ডাকা থামল'); return None
        url = f'https://generativelanguage.googleapis.com/v1beta/models/{mdl}:generateContent'
        for i in range(tries):
            try:
                req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', 'x-goog-api-key': KEY})
                with urllib.request.urlopen(req, timeout=60) as r:
                    j = json.load(r)
                cand = j['candidates'][0]
                if cand.get('finishReason') == 'MAX_TOKENS':
                    print('Gemini', mdl, 'লেখা শেষ হওয়ার আগেই থেমেছে — অন্য মডেলে'); DEAD[mdl] = DEAD.get(mdl, 0) + 1; break
                txt = ''.join(p.get('text', '') for p in cand['content']['parts'])
                txt = re.sub(r'^```(?:json)?\s*|\s*```$', '', txt.strip())
                out = json.loads(txt)
                why = bad_output(out)
                if why:
                    print('Gemini', mdl, 'বাতিল:', why); DEAD[mdl] = DEAD.get(mdl, 0) + 1; break
                print('  ✓', mdl, flush=True); return out
            except urllib.error.HTTPError as e:
                print('Gemini', mdl, e.code, e.read().decode('utf-8', 'replace')[:160].replace('\n', ' '))
                DEAD[mdl] = DEAD.get(mdl, 0) + (3 if e.code in (400, 403, 404, 429) else 1)   # কোটা শেষ হলে এই রানে আর নয়
                if e.code in (500, 503) and i + 1 < tries: time.sleep(5); continue
                break
            except Exception as e:
                print('Gemini', mdl, 'ভুল:', e); DEAD[mdl] = DEAD.get(mdl, 0) + 1; break
    return None


# ---------- খবরের লিংক ও লেখা ----------
def links():
    per = []
    for u in LISTS:
        h = get(u) or ''; out = []
        if 'thedailystar' in u:
            out = ['https://www.thedailystar.net' + x for x in re.findall(r'href="(/(?:news|business|sports|tech-startup|environment|health|entertainment)[^"#?]*?-\d{6,})"', h)]
        elif 'aljazeera' in u:
            out = ['https://www.aljazeera.com' + x for x in re.findall(r'href="(/news/20\d\d/\d{1,2}/\d{1,2}/[a-z0-9\-]+)"', h)]
        elif 'bbc.com' in u:
            out = ['https://www.bbc.com' + x for x in re.findall(r'href="(/news/articles/c[a-z0-9]{8,14})"', h)]
        else:
            for x in re.findall(r'href="((?:https://bdnews24\.com)?/(?!topic|tag|author|media)[a-z\-]+(?:/[a-z\-]+)?/[a-z0-9]{8,12})"', h):
                out.append(('https://bdnews24.com' if x.startswith('/') else '') + x)
        per.append(list(dict.fromkeys(out))[:12])
    res = []   # সব সাইট থেকে পালা করে
    for i in range(12):
        for lst in per:
            if i < len(lst) and lst[i] not in res: res.append(lst[i])
    return res[:60]


def meta(h, prop):
    m = re.search(r'<meta[^>]+(?:property|name)="%s"[^>]+content="([^"]*)"' % re.escape(prop), h) or \
        re.search(r'<meta[^>]+content="([^"]*)"[^>]+(?:property|name)="%s"' % re.escape(prop), h)
    return html.unescape(m.group(1)).strip() if m else ''


def article(url):
    h = get(url)
    if not h: return None
    title = meta(h, 'og:title') or (re.search(r'<title>(.*?)</title>', h, re.S) or [None, ''])[1]
    pub = meta(h, 'article:published_time') or meta(h, 'publish-date') or ''
    paras = [html.unescape(re.sub(r'<[^>]+>', '', p)).strip() for p in re.findall(r'<p[^>]*>(.*?)</p>', h, re.S)]
    paras = [p for p in paras if len(p) > 60 and 'cookie' not in p.lower()]
    text = '\n'.join(paras)[:14000]
    when = None
    try: when = dt.datetime.fromisoformat(pub.replace('Z', '+00:00')) if pub else None
    except ValueError: pass
    return {'url': url, 'title': title.strip(), 'desc': meta(h, 'og:description'), 'text': text, 'when': when,
            'source': 'দ্য ডেইলি স্টার' if 'thedailystar' in url else 'bdnews24.com'}


# ---------- ছবি ----------
OK_LIC = ('public domain', 'cc0', 'cc by', 'cc by-sa', 'pdm')
def commons(query):
    q = urllib.parse.quote(query + ' filetype:bitmap')
    u = ('https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrlimit=12'
         f'&gsrsearch={q}&prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=1600&format=json')
    try: pages = json.loads(get(u) or '{}').get('query', {}).get('pages', {})
    except Exception: return []
    res = []
    for p in sorted(pages.values(), key=lambda p: p.get('index', 99)):
        ii = (p.get('imageinfo') or [{}])[0]; m = ii.get('extmetadata', {})
        lic = (m.get('LicenseShortName', {}).get('value') or '').strip()
        ll = lic.lower()
        if not ll.startswith(OK_LIC) or '-nc' in ll or '-nd' in ll: continue
        if ii.get('width', 0) < 900 or ii.get('width', 0) < ii.get('height', 1) * 0.9: continue   # ছোট বা খাড়া ছবি নয়
        artist = re.sub(r'<[^>]+>', '', m.get('Artist', {}).get('value') or '').strip()
        res.append({'title': p['title'], 'thumb': ii.get('thumburl'), 'license': lic, 'artist': artist[:80] or 'অজ্ঞাত',
                    'desc': re.sub(r'<[^>]+>', '', m.get('ImageDescription', {}).get('value') or '')[:200]})
    return res


def blur_face(im, X0, Y0, X1, Y1):
    """মুখের ওপর নরম কিনারার ডিম্বাকার ঝাপসা (চারপাশ কালচে হয় না)"""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = im.size; fw, fh = X1 - X0, Y1 - Y0
    px, py = fw * .18, fh * .18
    a0, b0, a1, b1 = X0 - px, Y0 - py, X1 + px, Y1 + py          # ঝাপসার জায়গা
    m = max(fw, fh)                                                # চারপাশে বাড়তি অংশ, যাতে কিনারায় কালো না ঢোকে
    c0, d0, c1, d1 = int(max(0, a0 - m)), int(max(0, b0 - m)), int(min(W, a1 + m)), int(min(H, b1 + m))
    if c1 - c0 < 4 or d1 - d0 < 4: return
    reg = im.crop((c0, d0, c1, d1))
    bl = reg.filter(ImageFilter.GaussianBlur(max(6, fw / 5)))
    mask = Image.new('L', reg.size, 0)
    ImageDraw.Draw(mask).ellipse((a0 - c0, b0 - d0, a1 - c0, b1 - d0), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(max(2, fw / 14)))
    reg.paste(bl, (0, 0), mask)
    im.paste(reg, (c0, d0))


def polish(im, title, strict=True):
    """ছবি যাচাই, নারীর মুখ ঝাপসা, ১৬:৯ কাটা (১৬০০×৯০০)। strict=False হলে (সম্পাদকের পাঠানো ছবি) বাতিল করে না।"""
    from PIL import Image, ImageFilter
    im = im.convert('RGB')
    small = im.copy(); small.thumbnail((900, 900)); buf = io.BytesIO(); small.save(buf, 'JPEG', quality=80)
    chk = gemini([{'text': (
        'এই ছবিটা একটা বাংলা খবরের প্রধান ছবি হিসেবে ব্যবহার হবে। খবরের শিরোনাম: "%s"।\n'
        'JSON দাও: {"suitable": true/false (খবরের সঙ্গে মানানসই, রক্তাক্ত/অশালীন/ভয়ের নয়, লেখা-ভরা পোস্টার নয়), '
        '"women_faces": [[ymin,xmin,ymax,xmax], ...] (ছবিতে নারী বা মেয়েদের চেনা যায় এমন প্রতিটি মুখের বাক্স, ০-১০০০ মাপে; না থাকলে খালি), '
        '"focus_y": 0-1000 (ছবির মূল বিষয়ের উল্লম্ব কেন্দ্র)}' % title)},
        {'inline_data': {'mime_type': 'image/jpeg', 'data': base64.b64encode(buf.getvalue()).decode()}}])
    global CHECKED; CHECKED = chk is not None; chk = chk or {}
    if strict and not chk.get('suitable'): return None
    W, H = im.size
    boxes = []
    for box in chk.get('women_faces') or []:
        try:
            y0, x0, y1, x1 = sorted([float(box[0]), float(box[2])])[0] / 1000, sorted([float(box[1]), float(box[3])])[0] / 1000, \
                             sorted([float(box[0]), float(box[2])])[1] / 1000, sorted([float(box[1]), float(box[3])])[1] / 1000
            if x1 - x0 > 0.003 and y1 - y0 > 0.003: boxes.append((x0, y0, x1, y1))
        except Exception: pass
    if strict and (len(boxes) > 5 or any(x1 - x0 > 0.2 or y1 - y0 > 0.3 for x0, y0, x1, y1 in boxes)):
        return None   # কাছ থেকে তোলা নারীর ছবি বা অনেক মুখ — ঝাপসা করলে বিশ্রী দেখায়, অন্য ছবি নেব
    for x0, y0, x1, y1 in boxes:
        blur_face(im, x0 * W, y0 * H, x1 * W, y1 * H)
    tw, th = W, round(W * 9 / 16)
    if th > H: th, tw = H, round(H * 16 / 9)
    fy = float(chk.get('focus_y') or 450) / 1000
    x = (W - tw) // 2; y = min(max(0, int(fy * H - th / 2)), H - th)
    return im.crop((x, y, x + tw, y + th)).resize((1600, 900), Image.LANCZOS)


def save_image(im, slug):
    name = f'{NOW:%Y%m%d}-{slug}.jpg'
    (ROOT / 'media' / 'news').mkdir(parents=True, exist_ok=True)
    im.save(ROOT / 'media' / 'news' / name, 'JPEG', quality=84, optimize=True, progressive=True)
    return '/media/news/' + name


def make_image(cands, story, slug):
    from PIL import Image
    for c in cands[:4]:
        b = get(c['thumb'], binary=True)
        if not b: continue
        try: im = Image.open(io.BytesIO(b))
        except Exception: continue
        out = polish(im, story['title'])
        if out is not None: return save_image(out, slug), c
    return None, None


# ---------- মূল কাজ ----------
SYSTEM = '''তুমি "সময়রেখা" (somoyrekhabd.com) নামের বাংলাদেশি অনলাইন সংবাদপত্রের অভিজ্ঞ ডেস্ক রিপোর্টার।
নিয়ম: শুধু দেওয়া প্রতিবেদনের তথ্য ব্যবহার করবে, নিজে কিছু বানাবে না। প্রতিবেদনের বাক্য হুবহু অনুবাদ বা নকল করবে না — সম্পূর্ণ নিজের গঠনে, প্রমিত ও সহজ বাংলায় লিখবে।
নিরপেক্ষ থাকবে; কোনো দলের পক্ষে-বিপক্ষে বিশেষণ নয়। কারো দাবি হলে "বলেছেন/দাবি করেছেন" লিখবে। সংখ্যা বাংলা অঙ্কে। উদ্ধৃতি থাকলে ছোট (১০-১২ শব্দের কম)।
শিশু ভুক্তভোগী বা যৌন সহিংসতার শিকারের নাম-পরিচয় দেবে না।'''


def write_story(a, existing):
    prompt = SYSTEM + f'''

সূত্র: {a['source']} — {a['url']}
শিরোনাম (ইংরেজি/মূল): {a['title']}
প্রতিবেদন:
{a['text']}

আগে থেকে সাইটে আছে এমন শিরোনাম (একই খবর হলে "skip": true দাও): {json.dumps(existing[:50], ensure_ascii=False)}

JSON দাও:
{{"skip": false,
 "title": "বাংলা শিরোনাম (৬০-৮০ অক্ষর, আকর্ষণীয় কিন্তু সত্য, ক্লিকবেট নয়)",
 "summary": "দুই বাক্যের সারাংশ",
 "category": "{'|'.join(CATS)} এর একটি",
 "tags": ["৩-৫টি বাংলা ট্যাগ"],
 "location": "ঘটনার স্থান (যেমন ঢাকা) বা খালি",
 "body": "পূর্ণাঙ্গ বিস্তারিত খবর, মার্কডাউনে — সারাংশ নয়। প্রতিবেদনের প্রতিটি তথ্য, সংখ্যা, নাম, প্রতিক্রিয়া, পটভূমি ও প্রেক্ষাপট রাখবে, কিছু বাদ দেবে না। সাধারণত ৪৫০-৯০০ শব্দ; প্রতিবেদন ছোট হলে বানিয়ে লম্বা করবে না। ৩-৫টা '## উপশিরোনাম'; প্রথম অনুচ্ছেদে কে-কী-কোথায়-কখন; প্রতিটি অনুচ্ছেদ ২-৪ বাক্যের; শেষ বাক্য পূর্ণ করবে। পুরোটা শুধু বাংলা অক্ষরে — হিন্দি/দেবনাগরী অক্ষর একটিও নয়",
 "image_query": "উইকিমিডিয়া কমন্সে খোঁজার ইংরেজি শব্দ (৩-৬ শব্দ) — ঘটনাস্থল, ভবন, প্রতিষ্ঠান, বস্তু বা প্রতীক; সম্ভব হলে মানুষের মুখ নয়; বাংলাদেশের খবরে 'Bangladesh' যোগ করো; পরিচিত ব্যক্তির খবরে ব্যক্তির নাম দিতে পারো",
 "image_query_2": "আরেকটা, আরও সাধারণ ইংরেজি খোঁজার শব্দ (যেমন শহর বা প্রতিষ্ঠানের নাম)",
 "image_caption": "ছবির বাংলা ক্যাপশন (প্রতীকী/পুরোনো হলে '(ফাইল ছবি)' বা '(প্রতীকী ছবি)' যোগ করো)",
 "image_alt": "ছবির সংক্ষিপ্ত বর্ণনা"}}'''
    return gemini([{'text': prompt}])


def existing_titles():
    t = []
    for f in sorted((ROOT / 'content' / 'articles').glob('*.md'), key=lambda p: p.stat().st_mtime, reverse=True)[:60] + list((ROOT / 'drafts').glob('*.md')):
        m = re.search(r'^title:\s*(.+)$', f.read_text(encoding='utf-8'), re.M)
        if m: t.append(m.group(1).strip().strip('"\''))
    return t


def main():
    if not KEY:
        print('GEMINI_API_KEY নেই — কিছু করা হলো না।'); return
    st = json.loads(STATE_F.read_text()) if STATE_F.exists() else {'seen': [], 'last_run': ''}
    seen = set(st.get('seen', []))
    cand = [u for u in links() if u not in seen]
    print('নতুন লিংক:', len(cand), flush=True)
    arts = []
    print('খবর পড়া হচ্ছে…', flush=True)
    for u in cand[:20]:
        if time.time() - START > 5 * 60: break
        a = article(u)
        if not a or len(a['text']) < 400 or (a['when'] and NOW - a['when'] > dt.timedelta(hours=10)):
            seen.add(u); continue   # কাজের নয় বা পুরোনো
        arts.append(a)
    existing = existing_titles()
    made = 0
    if arts:
        listing = '\n'.join(f'{i}. {a["title"]} — {a["desc"][:160]}' for i, a in enumerate(arts))
        ask = (SYSTEM + '\n\nনিচের খবরগুলো থেকে বাংলাদেশের পাঠকের জন্য সবচেয়ে গুরুত্বপূর্ণ, যাচাইযোগ্য ও আলাদা আলাদা বিষয়ের '
               f'সর্বোচ্চ {MAX_DRAFTS}টা বাছো। জাতীয়, অর্থনীতি, খেলা, আন্তর্জাতিক মিশিয়ে। মতামত/বিজ্ঞাপন/লাইফস্টাইল টিপস নয়। '
               f'আগে সাইটে থাকা খবর বাদ: {json.dumps(existing[:50], ensure_ascii=False)}\n\n{listing}\n\n'
               'JSON দাও: {"pick": [সূচক নম্বর]}')
        pick = gemini([{'text': ask}])
        if pick is None:
            print('Gemini এখন সাড়া দিচ্ছে না — পরে আবার চেষ্টা হবে।'); return
        for a in arts: seen.add(a['url'])   # বাছাই হয়ে গেছে; না-বাছাইগুলো আর দেখা হবে না
        if isinstance(pick, list): pick = {'pick': pick}
        print('খবর:', len(arts), '| বাছাই:', pick.get('pick'), flush=True)
        for i in [int(x) for x in pick.get('pick', []) if str(x).isdigit() and int(x) < len(arts)][:MAX_DRAFTS]:
            if late(): print('সময় শেষ — বাকি খবর পরের বার'); break
            a = arts[i]
            s = write_story(a, existing)
            if s and s.get('body') and len(s['body'].split()) < 300 and len(a['text']) > 3000 and not late():
                print('লেখা ছোট হয়েছে, আবার বিস্তারিত লেখানো হচ্ছে')
                a2 = dict(a, text=a['text'] + '\n\n[নির্দেশ: আগের লেখা খুব ছোট ছিল। প্রতিবেদনের সব তথ্য রেখে পূর্ণাঙ্গ বিস্তারিত খবর লেখো।]')
                s2 = write_story(a2, existing)
                if s2 and s2.get('body') and len(s2['body']) > len(s['body']): s = s2
            if not s or s.get('skip') or not s.get('title') or not s.get('body'):
                print('লেখা হলো না:', a['title'][:60], '|', 'AI সাড়া নেই' if not s else ('বাদ: ' + str(s.get('skip'))[:80])); continue
            cat = s.get('category') if s.get('category') in CATS else 'national'
            slug = f'{cat}-{made+1}-{NOW:%H%M}'
            img, c = None, None
            for q in [s.get('image_query'), s.get('image_query_2'), FALLBACK_IMG.get(cat), 'Bangladesh']:
                if q and not img and not late(): img, c = make_image(commons(q), s, slug)
            if not img:
                print('ছবি পাওয়া গেল না, খসড়া বাদ:', s['title']); continue
            m = {'title': s['title'].strip(), 'summary': s.get('summary', '').strip(), 'category': cat,
                 'tags': [t for t in s.get('tags', []) if isinstance(t, str)][:5], 'author': 'desk'}
            if s.get('location'): m['location'] = s['location']
            m.update({'ai_assisted': True, 'created': NOW.isoformat(timespec='minutes')})
            if img:
                m.update({'image': img, 'image_alt': s.get('image_alt', ''), 'image_caption': s.get('image_caption', ''),
                          'image_credit': f"{c['artist']} / উইকিমিডিয়া কমন্স ({c['license']})"})
            host = re.sub(r'^www\.', '', urllib.parse.urlparse(a['url']).netloc)
            m['sources'] = [{'title': INTL_NAMES.get(host, a['source']), 'url': a['url']} | ({'credit': True} if host in INTL_NAMES else {})]
            name = f'{NOW:%Y%m%d-%H%M}{made:02d}-{cat}.md'
            (ROOT / 'drafts').mkdir(exist_ok=True)
            (ROOT / 'drafts' / name).write_text('---\n' + yaml.safe_dump(m, allow_unicode=True, sort_keys=False, width=1000) + '---\n' + s['body'].strip() + '\n', encoding='utf-8')
            existing.insert(0, m['title']); made += 1
            print('খসড়া:', name, '|', m['title'], '| ছবি:', 'আছে' if img else 'নেই')
    st['seen'] = list(seen)[-800:]
    st['last_try'] = NOW.isoformat(timespec='minutes')
    if made: st['last_run'] = NOW.isoformat(timespec='minutes')   # কিছু না পেলে লিসেনার ২০ মিনিট পর আবার চালাবে
    STATE_F.parent.mkdir(exist_ok=True)
    STATE_F.write_text(json.dumps(st, ensure_ascii=False, indent=1))
    print('মোট নতুন খসড়া:', made)


if __name__ == '__main__':
    main()
