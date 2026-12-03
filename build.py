#!/usr/bin/env python3
"""সময়রেখা পোর্টাল — স্ট্যাটিক সাইট বানানোর স্ক্রিপ্ট।
চালান:  python3 build.py        → _site/ ফোল্ডারে পুরো সাইট তৈরি হবে
লাগে:   pip install pyyaml markdown
"""
import os, re, json, shutil, math, html, datetime as dt
from email.utils import format_datetime
from urllib.parse import quote
import yaml, markdown

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, '_site')
TZ = dt.timezone(dt.timedelta(hours=6))
NOW = dt.datetime.now(TZ)

def rd(p): return open(os.path.join(ROOT, p), encoding='utf-8').read()
def rj(p, d=None):
    try: return json.loads(rd(p))
    except FileNotFoundError: return d
SITE = rj('data/site.json')
CATS = rj('data/categories.json')
CAT = {c['slug']: c for c in CATS}
AUTH = {a['slug']: a for a in rj('data/authors.json')}
BASE = SITE['url'].rstrip('/')
PER_PAGE = 20

# ---------- বাংলা তারিখ ----------
BN = str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')
def bn(x): return str(x).translate(BN)
MON = 'জানুয়ারি ফেব্রুয়ারি মার্চ এপ্রিল মে জুন জুলাই আগস্ট সেপ্টেম্বর অক্টোবর নভেম্বর ডিসেম্বর'.split()
DAY = 'সোমবার মঙ্গলবার বুধবার বৃহস্পতিবার শুক্রবার শনিবার রবিবার'.split()
BMON = 'বৈশাখ জ্যৈষ্ঠ আষাঢ় শ্রাবণ ভাদ্র আশ্বিন কার্তিক অগ্রহায়ণ পৌষ মাঘ ফাল্গুন চৈত্র'.split()
def period(h):
    return 'রাত' if h < 4 or h >= 20 else 'ভোর' if h < 6 else 'সকাল' if h < 12 else 'দুপুর' if h < 15 else 'বিকেল' if h < 18 else 'সন্ধ্যা'
def bn_time(d):
    h = d.hour % 12 or 12
    return f'{period(d.hour)} {bn(h)}:{bn(f"{d.minute:02d}")}'
def bn_date(d): return f'{bn(d.day)} {MON[d.month-1]} {bn(d.year)}'
def bn_full(d): return f'{bn_date(d)}, {bn_time(d)}'
def bangabda(d):
    """বাংলাদেশের সংশোধিত বাংলা পঞ্জিকা (২০১৯): ১ বৈশাখ = ১৪ এপ্রিল"""
    d = d.date() if isinstance(d, dt.datetime) else d
    y = d.year if (d.month, d.day) >= (4, 14) else d.year - 1
    start = dt.date(y, 4, 14); n = (d - start).days
    leap = (y + 1) % 4 == 0 and ((y + 1) % 100 != 0 or (y + 1) % 400 == 0)
    lens = [31]*6 + [30, 30, 30, 30, 30 if leap else 29, 30]
    for i, L in enumerate(lens):
        if n < L: return f'{bn(n+1)} {BMON[i]} {bn(y-593)}'
        n -= L

# ---------- খবর পড়া ----------
def esc(s): return html.escape(str(s or ''), quote=True)
def parse_md(path):
    t = open(path, encoding='utf-8').read()
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n?(.*)$', t, re.S)
    meta = yaml.safe_load(m.group(1)) if m else {}
    return meta or {}, (m.group(2) if m else t)
def to_dt(v):
    if isinstance(v, dt.datetime): return v if v.tzinfo else v.replace(tzinfo=TZ)
    if isinstance(v, dt.date): return dt.datetime(v.year, v.month, v.day, tzinfo=TZ)
    d = dt.datetime.fromisoformat(str(v).strip().replace('Z', '+00:00'))
    return (d if d.tzinfo else d.replace(tzinfo=TZ)).astimezone(TZ)

def smartq(t):
    """সোজা উদ্ধৃতিচিহ্ন (" ') বাঁকা করে দেয়। সাইটের বাংলা ফন্টে সোজা চিহ্ন দুটোই খোলার চিহ্নের মতো দেখায়।"""
    if not isinstance(t, str): return t
    t = re.sub(r'(^|[\s(\[{\u2014\-])"', '\\1\u201c', t); t = t.replace('"', '\u201d')
    t = re.sub(r"(^|[\s(\[{\u2014\-])'", '\\1\u2018', t); t = t.replace("'", '\u2019')
    return t

def load_articles():
    arts = []
    d = os.path.join(ROOT, 'content/articles'); os.makedirs(d, exist_ok=True)
    for f in sorted(os.listdir(d)):
        if not f.endswith('.md'): continue
        meta, body = parse_md(os.path.join(d, f))
        if meta.get('draft'): continue
        if meta.get('sample') and not SITE.get('show_samples', False): continue
        a = dict(meta)
        for k in ('title', 'summary', 'image_caption', 'image_alt'):
            if a.get(k): a[k] = smartq(a[k])
        a['id'] = int(a.get('id') or re.sub(r'\D', '', f) or 0)
        a['published'] = to_dt(a['published'])
        a['updated'] = to_dt(a['updated']) if a.get('updated') else None
        if a['published'] > NOW + dt.timedelta(minutes=2): continue   # ভবিষ্যতের সময় দেওয়া খবর এখনো নয়
        a['category'] = a.get('category') if a.get('category') in CAT else 'national'
        a['tags'] = a.get('tags') or []
        a['author'] = a.get('author') if a.get('author') in AUTH else 'desk'
        a['body_html'] = markdown.markdown(body, extensions=['extra', 'sane_lists', 'smarty'], extension_configs={'smarty': {'smart_dashes': False, 'smart_ellipses': False, 'smart_angled_quotes': False}})
        a['body_html'] = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)"(?: title="([^"]*)")? ?/?></p>',
            lambda m: f'<figure><img src="{m.group(2)}" alt="{m.group(1)}" loading="lazy">' + (f'<figcaption>{m.group(3)}</figcaption>' if m.group(3) else '') + '</figure>', a['body_html'])
        words = len(re.sub(r'<[^>]+>', ' ', a['body_html']).split())
        a['read'] = max(1, round(words / 180))
        a['url'] = f"/{a['category']}/{a['id']}/"
        a['img'] = a.get('image') or f"/assets/img/placeholder-{a['category']}.svg"
        card_f = f"/media/cards/{a['id']}-share.jpg"
        a['share_img'] = a.get('share_image') or (card_f if os.path.exists(os.path.join(ROOT, card_f.lstrip('/'))) else None) or a.get('image') or '/assets/img/share-default.png'
        arts.append(a)
    arts.sort(key=lambda a: a['published'], reverse=True)
    return arts

# ---------- HTML টুকরো ----------
def u(p): return BASE + p
def time_tag(d, cls='t'):
    return f'<time class="{cls}" datetime="{d.isoformat()}" data-rel>{bn_full(d)}</time>'
def catlink(a):
    c = CAT[a['category']]; return f'<a class="kicker" href="/{c["slug"]}/">{esc(c["name"])}</a>'
def img(a, sizes='', cls=''):
    return f'<img class="{cls}" src="{esc(a["img"])}" alt="{esc(a.get("image_alt") or a["title"])}" loading="lazy" decoding="async">'
def card(a, kind='list', summary=False, image=True):
    s = f'<p class="sum">{esc(a.get("summary",""))}</p>' if summary and a.get('summary') else ''
    br = '<span class="flag">ব্রেকিং</span>' if a.get('breaking') else ''
    pic = f'<a class="pic" href="{a["url"]}" tabindex="-1" aria-hidden="true">{img(a)}</a>' if image else ''
    return f'''<article class="c c-{kind}">{pic}<div class="tx">{br}<h3><a href="{a["url"]}">{esc(a["title"])}</a></h3>{s}{time_tag(a["published"])}</div></article>'''
def rail(items, title='সর্বশেষ', more='/latest/'):
    li = ''.join(f'<li><time datetime="{a["published"].isoformat()}" data-rel data-short>{bn_time(a["published"])}</time><a href="{a["url"]}">{esc(a["title"])}</a></li>' for a in items)
    return f'<ol class="rail">{li}</ol><a class="more" href="{more}">আরও {title} খবর</a>'
def tabs(latest, popular):
    return f'''<section class="box tabsbox" data-tabs><div class="tabbar" role="tablist">
<button role="tab" aria-selected="true" data-tab="0">সর্বশেষ</button><button role="tab" aria-selected="false" data-tab="1">জনপ্রিয়</button></div>
<div class="tabpane" data-pane="0">{rail(latest)}</div><div class="tabpane" data-pane="1" hidden>{rail(popular, "জনপ্রিয়", "/popular/")}</div></section>'''
ADS = rj('data/ads.json', {'items': []}).get('items', [])   # টেলিগ্রাম/CMS থেকে দেওয়া কোম্পানির বিজ্ঞাপন
from ah_ads import ah_ad, house_ad   # AH Marketing-এর বিজ্ঞাপন (ah_ads.py)
def ad(slot):
    sizes = {'leaderboard': ('728x90', 'house-ad-leaderboard-728x90.png', 'house-ad-mobile-banner-320x100.png'),
             'billboard': ('970x250', 'house-ad-billboard-970x250.png', 'house-ad-medium-rectangle-300x250.png'),
             'rect': ('300x250', 'house-ad-medium-rectangle-300x250.png', None),
             'half': ('300x600', 'house-ad-half-page-300x600.png', None)}
    sz, big, small = sizes[slot]; w, h = sz.split('x')
    if not SITE.get('ads', True): return ''
    pic = f'<picture>{f"<source media=(max-width:760px) srcset=/assets/ads/{small}>" if small else ""}<img src="/assets/ads/{big}" width="{w}" height="{h}" alt="সময়রেখা-য় বিজ্ঞাপন দিন" loading="lazy"></picture>'
    house = house_ad(slot)   # সময়রেখার নিজের বিজ্ঞাপন (SVG)
    paid = ''
    for x in ADS:
        if x.get('slot') not in (slot, 'all') or not x.get('file'): continue
        if str(x.get('until', '9999')) < NOW.date().isoformat(): continue
        src = esc(x['file']); href = esc(x.get('link') or '#')
        media = (f'<video src="{src}" autoplay muted loop playsinline width="{w}" height="{h}"></video>' if src.endswith('.mp4')
                 else f'<img src="{src}" width="{w}" height="{h}" alt="{esc(x.get("name") or "বিজ্ঞাপন")}" loading="lazy">')
        paid += f'<a class="ad-paid" href="{href}" target="_blank" rel="sponsored noopener" data-until="{esc(x.get("until",""))}" hidden>{media}</a>'
    house += paid
    # একই জায়গায় AH Marketing আর সময়রেখার নিজের বিজ্ঞাপন পালা করে (main.js বাছে; জাভাস্ক্রিপ্ট না থাকলে AH)
    return f'<aside class="ad ad-{slot}" aria-label="বিজ্ঞাপন" data-rotate><span>বিজ্ঞাপন</span>{ah_ad(slot)}{house}</aside>'
def newsletter_box():
    act = SITE.get('newsletter_action')
    if not act: return ''   # ইমেইল সেবা যুক্ত না হওয়া পর্যন্ত ফর্ম দেখানো হবে না
    return f'''<section class="box nl"><h2>প্রতিদিন সকালে বাছাই খবর</h2><p>দিনের গুরুত্বপূর্ণ খবরগুলো এক ইমেইলে। যেকোনো সময় বন্ধ করতে পারবেন।</p>
<form action="{esc(act)}" method="post" target="_blank" data-nl><label class="sr" for="nle">ইমেইল</label><input id="nle" type="email" name="email" required placeholder="আপনার ইমেইল"><button>সাবস্ক্রাইব</button></form></section>'''
def widgets():
    return '''<section class="box w-prayer" data-prayer><h2>নামাজের সময়</h2><select aria-label="শহর" data-city></select><table></table><p class="fine">হিসাব করা আনুমানিক সময়। স্থানীয় মসজিদের সময় মিলিয়ে নিন।</p></section>
<section class="box w-fx" data-fx hidden><h2>মুদ্রার দাম</h2><table></table><p class="fine"></p></section>''' + gold_box()
def gold_box():
    g = rj('data/gold.json', None)
    if not g or not g.get('rows') or not any(r.get('price') for r in g['rows']): return ''
    rows = ''.join(f'<tr><th>{esc(r["name"])}</th><td>৳ {bn(f"{r["price"]:,}")}</td></tr>' for r in g['rows'])
    return f'<section class="box w-gold"><h2>স্বর্ণ ও রুপার দাম</h2><table>{rows}</table><p class="fine">প্রতি ভরি · {esc(g.get("source",""))} · {esc(g.get("date",""))}</p></section>'
def share(a):
    t = quote(a['title']); l = quote(u(a['url']))
    return f'''<div class="share" data-share data-url="{u(a['url'])}" data-title="{esc(a['title'])}">
<a class="s-wa" href="https://wa.me/?text={t}%20{l}" target="_blank" rel="noopener">হোয়াটসঅ্যাপ</a>
<a class="s-fb" href="https://www.facebook.com/sharer/sharer.php?u={l}" target="_blank" rel="noopener">ফেসবুক</a>
<a class="s-ms" href="fb-messenger://share/?link={l}" data-messenger>মেসেঞ্জার</a>
<a class="s-x" href="https://twitter.com/intent/tweet?text={t}&url={l}" target="_blank" rel="noopener">এক্স</a>
<a class="s-tg" href="https://t.me/share/url?url={l}&text={t}" target="_blank" rel="noopener">টেলিগ্রাম</a>
<button class="s-copy" data-copy>লিংক কপি</button><button class="s-more" data-native hidden>আরও</button><button class="s-print" data-print>প্রিন্ট</button></div>'''

NAV_MAIN = [c for c in CATS if c.get('nav')]
NAV_MORE = [c for c in CATS if not c.get('nav')]
def header(active=''):
    nav = ''.join(f'<li><a href="/{c["slug"]}/"{" aria-current=page" if c["slug"]==active else ""}>{esc(c["name"])}</a></li>' for c in NAV_MAIN)
    more = ''.join(f'<li><a href="/{c["slug"]}/">{esc(c["name"])}</a></li>' for c in NAV_MORE)
    soc = ''.join(f'<a href="{esc(v)}" target="_blank" rel="noopener">{esc(k)}</a>' for k, v in (SITE.get('social') or {}).items() if v)
    sample = '<div class="samplebar">নমুনা সংস্করণ: এখানের সব খবর ডিজাইন দেখানোর জন্য বানানো উদাহরণ, আসল খবর নয়।</div>' if SITE.get('show_samples') else ''
    return f'''{sample}<a class="skip" href="#main">মূল লেখায় যান</a>
<div class="topbar"><div class="wrap"><span data-today>{DAY[NOW.weekday()]}, {bn_date(NOW)} · {bangabda(NOW)}</span><span class="clock" data-clock></span><span class="soc">{soc}</span></div></div>
<div class="hdr" data-hdr><header class="mast"><div class="wrap">
<button class="burger" aria-label="মেনু" aria-expanded="false" data-burger><i></i><i></i><i></i></button>
<a class="logo" href="/" aria-label="সময়রেখা — প্রথম পাতা"><img src="/assets/logo-animated.svg" alt="সময়রেখা" width="280" height="69"></a>
<form class="hsearch" action="/search/" role="search"><input name="q" type="search" placeholder="খবর খুঁজুন" aria-label="খবর খুঁজুন"><button aria-label="খুঁজুন">খুঁজুন</button></form>
{'<a class="hbtn" href="/newsletter/">নিউজলেটার</a>' if SITE.get('newsletter_action') else ''}<a class="hbtn" href="/send-news/">খবর পাঠান</a><a class="msearch" href="/search/" aria-label="খবর খুঁজুন"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2.4"/><path d="M15.5 15.5l5 5" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></a></div></header>
<nav class="nav" aria-label="বিভাগ"><div class="wrap"><ul><li><a href="/"{" aria-current=page" if active=="home" else ""}>প্রথম পাতা</a></li>{nav}<li class="morenav"><button aria-expanded="false" data-more>আরও</button><ul>{more}<li><a href="/latest/">সর্বশেষ</a></li><li><a href="/archive/">আর্কাইভ</a></li></ul></li></ul></div></nav></div>
<div class="ticker" data-ticker hidden><div class="wrap"><b>ব্রেকিং</b><div class="tk"><div class="tkin"></div></div></div></div>'''
TRUST = [('about', 'আমাদের সম্পর্কে'), ('team', 'সম্পাদকীয় দল'), ('contact', 'যোগাযোগ'), ('send-news', 'খবর পাঠান'), ('ethics', 'সম্পাদকীয় ও নৈতিকতা নীতি'),
         ('corrections', 'সংশোধনী'), ('fact-check', 'তথ্য যাচাই নীতি'),
         ('ownership', 'মালিকানা ও আয়'), ('advertise', 'বিজ্ঞাপন'), ('privacy', 'গোপনীয়তা নীতি'), ('terms', 'ব্যবহারের শর্ত')]
def footer():
    cats = ''.join(f'<li><a href="/{c["slug"]}/">{esc(c["name"])}</a></li>' for c in CATS)
    tr = ''.join(f'<li><a href="/{k}/">{v}</a></li>' for k, v in TRUST)
    info = [(SITE.get('editor_title') or 'সম্পাদক ও প্রকাশক', SITE.get('editor')), ('ঠিকানা', SITE.get('address')), ('ফোন', SITE.get('phone')),
            ('ইমেইল', SITE.get('email')), ('নিবন্ধন', SITE.get('registration'))]
    inf = ''.join(f'<p><b>{k}:</b> {esc(v)}</p>' for k, v in info if v)
    return f'''<footer class="foot"><div class="wrap">
<div class="f1"><img src="/assets/logo-dark-static.svg" alt="সময়রেখা" width="230" height="57"><p class="tag">সময়ের খবর, সময়মতো</p>{inf}</div>
<div><h2>বিভাগ</h2><ul class="cols">{cats}</ul></div><div><h2>আমাদের নিয়ে</h2><ul>{tr}</ul></div>
<div><h2>খবর পান</h2><ul>{'<li><a href="/newsletter/">ইমেইল নিউজলেটার</a></li>' if SITE.get('newsletter_action') else ''}<li><a href="/rss.xml">RSS ফিড</a></li><li><a href="/archive/">আর্কাইভ</a></li><li><a href="/search/">খুঁজুন</a></li></ul></div>
</div><div class="wrap fine2">© {bn(NOW.year)} সময়রেখা। সব স্বত্ব সংরক্ষিত। অনুমতি ছাড়া এই সাইটের লেখা, ছবি বা ভিডিও অন্য কোথাও প্রকাশ করা যাবে না।</div></footer>'''

def page(title, body, desc='', path='/', active='', og_img=None, jsonld=None, og_type='website', extra_head='', robots=''):
    full = title if title == SITE['name'] else f'{title} | {SITE["name"]}'
    ogi = u(og_img or '/assets/img/share-default.png') if not str(og_img or '').startswith('http') else og_img
    ld = ''.join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in (jsonld or []))
    push = f'<script src="https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.page.js" defer></script><script>window.OneSignalDeferred=window.OneSignalDeferred||[];OneSignalDeferred.push(async o=>{{await o.init({{appId:"{esc(SITE["onesignal_app_id"])}"}})}})</script>' if SITE.get('onesignal_app_id') else ''
    ga = f'<script async src="https://www.googletagmanager.com/gtag/js?id={esc(SITE["ga_id"])}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{esc(SITE["ga_id"])}")</script>' if SITE.get('ga_id') else ''
    return f'''<!doctype html><html lang="bn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full)}</title><meta name="description" content="{esc(desc or SITE['description'])}">{f'<meta name="robots" content="{robots}">' if robots else ''}
<link rel="canonical" href="{u(path)}"><meta property="og:site_name" content="{esc(SITE['name'])}"><meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc or SITE['description'])}"><meta property="og:url" content="{u(path)}">
<meta property="og:image" content="{esc(ogi)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:locale" content="bn_BD">
<meta name="twitter:card" content="summary_large_image">{f'<meta property="fb:app_id" content="{esc(SITE["fb_app_id"])}">' if SITE.get('fb_app_id') else ''}
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest"><meta name="theme-color" content="#0b2a4a">
<link rel="alternate" type="application/rss+xml" title="সময়রেখা" href="/rss.xml">
<link rel="preload" href="/assets/fonts/unb-bold.woff" as="font" type="font/woff" crossorigin><link rel="stylesheet" href="/assets/style.css?v={VER}">
{ld}{extra_head}{ga}{push}</head><body>{header(active)}<main id="main">{body}</main>{footer()}<script src="/assets/main.js?v={VER}" defer></script></body></html>'''

def write(path, s):
    from urllib.parse import unquote
    path = unquote(path)
    p = os.path.join(OUT, path.strip('/'), 'index.html') if not os.path.splitext(path)[1] else os.path.join(OUT, path.strip('/'))
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(s)

def org_ld():
    return {'@context': 'https://schema.org', '@type': 'NewsMediaOrganization', 'name': SITE['name'], 'alternateName': 'Somoyrekha', 'url': BASE + '/',
            'logo': {'@type': 'ImageObject', 'url': u('/assets/img/logo-600x60.png'), 'width': 600, 'height': 60},
            'sameAs': [v for v in (SITE.get('social') or {}).values() if v],
            'publishingPrinciples': u('/ethics/'), 'correctionsPolicy': u('/corrections/'), 'verificationFactCheckingPolicy': u('/fact-check/'),
            'ownershipFundingInfo': u('/ownership/'), 'masthead': u('/team/'), 'actionableFeedbackPolicy': u('/contact/'),
            'ethicsPolicy': u('/ethics/'), 'diversityPolicy': u('/ethics/')}

# ---------- পাতাগুলো ----------
# ---------- ইউটিউব চ্যানেলের ভিডিও (প্রতিবার সাইট বানানোর সময় নতুনগুলো আনে) ----------
YT_CHANNEL = 'UCyTBZSRxC2d4bfYn6yJNVPw'
def fetch_youtube():
    import urllib.request
    try:
        x = urllib.request.urlopen(f'https://www.youtube.com/feeds/videos.xml?channel_id={YT_CHANNEL}', timeout=20).read().decode('utf-8', 'replace')
    except Exception as e:
        print('ইউটিউব ভিডিও আনা গেল না:', e); return []
    out = []
    for m in re.finditer(r'<entry>(.*?)</entry>', x, re.S):
        e = m.group(1)
        vid = re.search(r'<yt:videoId>([\w-]+)</yt:videoId>', e); t = re.search(r'<title>(.*?)</title>', e, re.S)
        d = re.search(r'<published>(.*?)</published>', e)
        if vid and t: out.append({'id': vid.group(1), 'title': html.unescape(t.group(1)).strip(), 'date': d.group(1) if d else ''})
    return out
YT = []
def yt_cards(items):
    return ''.join(f'<figure class="ytv" data-yt="{v["id"]}"><button type="button" aria-label="ভিডিও চালান: {esc(v["title"])}">'
                   f'<img src="https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360"><span class="play"></span></button>'
                   f'<figcaption>{esc(v["title"])}</figcaption></figure>' for v in items)
def yt_block(n=4):
    if not YT: return ''
    yt_link = SITE.get('social', {}).get('ইউটিউব', '')
    return (f'<section class="wrap ytblock"><header class="sech"><h2><a href="/video/">ভিডিও</a></h2>'
            f'<a class="all" href="{esc(yt_link) or "/video/"}" target="_blank" rel="noopener">ইউটিউবে সব ভিডিও</a></header>'
            f'<div class="ytgrid">{yt_cards(YT[:n])}</div></section>')

def build_home(arts, popular):
    if not arts:
        body = f'''<h1 class="sr">সময়রেখা — সময়ের খবর, সময়মতো</h1><div class="wrap soon"><div class="soon-main"><h2>শিগগিরই প্রথম খবর আসছে</h2><p>সময়রেখা বাংলাদেশ ও বিশ্বের খবর দেবে সময়মতো, যাচাই করে। প্রথম খবর প্রকাশ হলেই এখানে দেখতে পাবেন।</p><p class="soon-links"><a class="btn" href="/about/">আমাদের সম্পর্কে</a> <a class="btn ghost" href="/contact/">যোগাযোগ</a></p></div><aside class="side">{newsletter_box()}{widgets()}</aside></div>'''
        return write('/', page(SITE['name'], body, active='home', jsonld=[org_ld()]))
    leads = [a for a in arts if a.get('lead')][:1] or arts[:1]
    lead = leads[0]; rest = [a for a in arts if a is not lead]
    sec = rest[:2]; row = rest[2:6]
    top = f'''<div class="wrap home-top">
<div class="lead">{card(lead, "lead", True)}</div>
<div class="seconds">{''.join(card(a, "second", True) for a in sec)}</div>
<aside class="side">{tabs(arts[:10], popular[:10])}</aside></div>
<div class="wrap row4">{''.join(card(a, "small") for a in row)}</div><div class="wrap">{ad("billboard")}</div>'''
    blocks = []; used = {lead['id']} | {a['id'] for a in sec + row}
    order = [c for c in CATS if c.get('home')]
    for i, c in enumerate(order):
        items = [a for a in arts if a['category'] == c['slug'] and a['id'] not in used][:5] or [a for a in arts if a['category'] == c['slug']][:5]
        if not items: continue
        big, lst = items[0], items[1:]
        side = ''
        if i == 0: side = f'<aside class="side">{widgets()}</aside>'
        elif i == 1: side = f'<aside class="side">{newsletter_box()}{ad("rect")}</aside>'
        blocks.append(f'''<section class="wrap catblock{" has-side" if side else ""}"><header class="sech"><h2><a href="/{c["slug"]}/">{esc(c["name"])}</a></h2><a class="all" href="/{c["slug"]}/">সব খবর</a></header>
<div class="cb"><div class="cb-main">{card(big, "feature", True)}<div class="cb-list">{"".join(card(a, "mini") for a in lst)}</div></div>{side}</div></section>''')
        if i == 2: blocks.append(f'<div class="wrap">{ad("leaderboard")}</div>')
    ld = [org_ld(), {'@context': 'https://schema.org', '@type': 'WebSite', 'name': SITE['name'], 'url': BASE + '/',
          'potentialAction': {'@type': 'SearchAction', 'target': BASE + '/search/?q={q}', 'query-input': 'required name=q'}}]
    if YT: blocks.insert(min(2, len(blocks)), yt_block(4))
    write('/', page(SITE['name'], f'<h1 class="sr">সময়রেখা — সময়ের খবর, সময়মতো</h1>{top}{"".join(blocks)}', active='home', jsonld=ld))

def listing(title, items, path, active='', intro='', crumbs=None, extra=''):
    pages = max(1, math.ceil(len(items) / PER_PAGE))
    for p in range(1, pages + 1):
        chunk = items[(p-1)*PER_PAGE:p*PER_PAGE]
        pp = path if p == 1 else f'{path}page/{p}/'
        pag = ''
        if pages > 1:
            pag = '<nav class="pager" aria-label="পাতা">' + (f'<a href="{path if p==2 else f"{path}page/{p-1}/"}">← আগের</a>' if p > 1 else '') + f'<span>পাতা {bn(p)} / {bn(pages)}</span>' + (f'<a href="{path}page/{p+1}/">পরের →</a>' if p < pages else '') + '</nav>'
        first = card(chunk[0], 'feature', True) if chunk and p == 1 else ''
        rest = chunk[1:] if p == 1 else chunk
        body = f'''<div class="wrap listing"><header class="lh"><h1>{esc(title)}</h1>{f"<p>{intro}</p>" if intro else ""}</header>{extra if p == 1 else ""}
<div class="lgrid"><div>{first}<div class="list">{"".join(card(a, "row", True) for a in rest) or "<p class=empty>এখানে এখনো কোনো খবর নেই।</p>"}</div>{pag}</div>
<aside class="side">{ad("rect")}{newsletter_box()}</aside></div></div>'''
        ld = [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': title, 'url': u(pp)}]
        write(pp, page(title if p == 1 else f'{title} — পাতা {bn(p)}', body, desc=intro or f'{title}: সময়রেখা-র সব খবর', path=pp, active=active, jsonld=ld))

def related(a, arts):
    same = [x for x in arts if x['category'] == a['category'] and x['id'] != a['id']]
    tagged = [x for x in arts if x['id'] != a['id'] and set(x['tags']) & set(a['tags'])]
    seen, out = set(), []
    for x in tagged + same:
        if x['id'] not in seen: seen.add(x['id']); out.append(x)
    return out[:6]

# শুধু আন্তর্জাতিক সংবাদমাধ্যমের নাম পাতায় দেখানো হয় (দেশি সূত্র সম্পাদকের জন্য ফাইলে থাকে)
INTL = re.compile(r'cnn|al ?jazeera|আল জাজিরা|bbc|বিবিসি|reuters|রয়টার্স|\bap\b|associated press|এপি|afp|এএফপি|guardian|গার্ডিয়ান|new york times|nytimes|নিউইয়র্ক টাইমস|washington post|bloomberg|ব্লুমবার্গ|dw\.com|ডয়চে ভেলে|anadolu|আনাদোলু|xinhua|সিনহুয়া|times of india|ndtv|the hindu|dawn\.com|সিএনএন', re.I)

def build_article(a, arts, popular):
    c = CAT[a['category']]; au = AUTH[a['author']]
    upd = f' <span class="upd">· হালনাগাদ: {time_tag(a["updated"])}</span>' if a.get('updated') and a['updated'] > a['published'] + dt.timedelta(minutes=5) else ''
    hero = ''
    if a.get('image') or True:
        cap = ' '.join(x for x in [esc(a.get('image_caption', '')), f'<span class="credit">ছবি: {esc(a["image_credit"])}</span>' if a.get('image_credit') else ''] if x)
        hero = f'<figure class="hero"><img src="{esc(a["img"])}" alt="{esc(a.get("image_alt") or a["title"])}" fetchpriority="high">{f"<figcaption>{cap}</figcaption>" if cap else ""}</figure>'
        if a.get('video'):   # টেলিগ্রাম থেকে পাঠানো ভিডিও
            hero = (f'<figure class="hero"><video controls playsinline preload="metadata" poster="{esc(a["img"])}" src="{esc(a["video"])}" '
                    f'style="width:100%;height:auto;display:block;background:#000;aspect-ratio:16/9"></video>{f"<figcaption>{cap}</figcaption>" if cap else ""}</figure>')
    live = ''
    if a.get('updates'):
        ups = sorted(a['updates'], key=lambda x: to_dt(x['time']), reverse=True)
        live = '<section class="live"><h2>ঘটনার সময়রেখা</h2><ol class="rail big">' + ''.join(f'<li><time datetime="{to_dt(x["time"]).isoformat()}">{bn_time(to_dt(x["time"]))}</time><p>{esc(x["text"])}</p></li>' for x in ups) + '</ol></section>'
    corr = ''
    if a.get('corrections'):
        corr = '<aside class="correction"><h2>সংশোধনী</h2>' + ''.join(f'<p><time>{bn_full(to_dt(x["time"]))}</time> — {esc(x["text"])}</p>' for x in a['corrections']) + '<p class="fine">ভুল চোখে পড়লে <a href="/contact/#correction">জানান</a>।</p></aside>'
    src = ''
    intl = [s for s in (a.get('sources') or []) if s.get('credit') or INTL.search(f"{s.get('title','')} {s.get('url','')}")]
    if intl:
        src = '<aside class="sources"><h2>তথ্যসূত্র</h2><ul>' + ''.join(f'<li>{f"<a href={esc(s.get("url"))} rel=nofollow target=_blank>" if s.get("url") else ""}{esc(s.get("title", s.get("url","")))}{"</a>" if s.get("url") else ""}</li>' for s in intl) + '</ul></aside>'
    ai = ''  # মালিকের সিদ্ধান্ত: পাতায় AI-চিহ্ন দেখানো হবে না
    tags = ''.join(f'<a href="/tag/{quote(t)}/">{esc(t)}</a>' for t in a['tags'])
    rel = related(a, arts)
    more = [x for x in arts if x['id'] != a['id'] and x not in rel][:8]
    loc = f'<b class="loc">{esc(a["location"])}:</b> ' if a.get('location') else ''
    body_html = a['body_html'].replace('<p>', f'<p>{loc}', 1) if loc else a['body_html']
    if len(rel) >= 3:   # লেখার মাঝে "আরও পড়ুন" — শুধু ওপরের স্তরের অনুচ্ছেদের পরে, উক্তি/তালিকার ভেতরে নয়
        depth, count, pos = 0, 0, None
        for m in re.finditer(r'<(/?)(blockquote|ul|ol|figure|table)\b|</p>', body_html):
            if m.group(0) == '</p>':
                if depth == 0:
                    count += 1
                    if count == 2: pos = m.end(); break
            else:
                depth += -1 if m.group(1) else 1
        if pos and body_html.count('</p>') > 4:
            body_html = body_html[:pos] + f'<aside class="inread"><b>আরও পড়ুন</b><a href="{rel[0]["url"]}">{esc(rel[0]["title"])}</a></aside>' + body_html[pos:]
    body = f'''<div class="wrap art-wrap"><article class="art" data-art="{a["id"]}">
<nav class="crumbs" aria-label="অবস্থান"><a href="/">প্রথম পাতা</a> › <a href="/{c["slug"]}/">{esc(c["name"])}</a></nav>
<header class="ah">{'<span class="flag">ব্রেকিং</span>' if a.get('breaking') else ''}<h1>{esc(a["title"])}</h1>{f'<p class="dek">{esc(a["summary"])}</p>' if a.get('summary') else ''}
<div class="byline"><a class="who" href="/author/{au["slug"]}/"><img src="{esc(au.get("photo") or "/assets/img/author-default.svg")}" alt="" width="44" height="44"><span><b>{esc(au["name"])}</b><small>{esc(au.get("role",""))}</small></span></a>
<span class="when">প্রকাশ: {time_tag(a["published"])}{upd}</span></div>
<div class="tools">{share(a)}<div class="fs" aria-label="লেখার আকার"><button data-fs="-1" aria-label="লেখা ছোট">অ−</button><button data-fs="1" aria-label="লেখা বড়">অ+</button></div></div></header>
{hero}{live}<div class="body">{body_html}</div>{corr}{src}{ai}
{f'<div class="tags">{tags}</div>' if tags else ''}<div class="endshare"><b>খবরটি শেয়ার করুন</b>{share(a)}</div>
{f'<section class="rel"><h2>আরও খবর</h2><div class="relgrid">{"".join(card(x, "small") for x in rel)}</div></section>' if rel else ''}
{ad("leaderboard")}
<section class="more"><h2>এই সময়ের অন্য খবর</h2><div class="list">{"".join(card(x, "row", True) for x in more)}</div></section>
</article><aside class="side">{tabs(arts[:10], popular[:10])}{ad("rect")}{newsletter_box()}{ad("half")}</aside></div>'''
    ld = [{'@context': 'https://schema.org', '@type': 'NewsArticle', 'mainEntityOfPage': u(a['url']), 'headline': a['title'][:110],
           'description': a.get('summary', ''), 'image': [u(a['share_img']) if not a['share_img'].startswith('http') else a['share_img']],
           'datePublished': a['published'].isoformat(), 'dateModified': (a.get('updated') or a['published']).isoformat(),
           'author': [{'@type': 'Person' if au.get('person') else 'Organization', 'name': au['name'], 'url': u(f'/author/{au["slug"]}/')}],
           'publisher': {'@type': 'NewsMediaOrganization', 'name': SITE['name'], 'logo': {'@type': 'ImageObject', 'url': u('/assets/img/logo-600x60.png')}},
           'articleSection': c['name'], 'keywords': ', '.join(a['tags']), 'inLanguage': 'bn'},
          {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
              {'@type': 'ListItem', 'position': 1, 'name': 'প্রথম পাতা', 'item': BASE + '/'},
              {'@type': 'ListItem', 'position': 2, 'name': c['name'], 'item': u(f'/{c["slug"]}/')},
              {'@type': 'ListItem', 'position': 3, 'name': a['title']}]}]
    head = f'<meta property="article:published_time" content="{a["published"].isoformat()}"><meta property="article:modified_time" content="{(a.get("updated") or a["published"]).isoformat()}"><meta property="article:section" content="{esc(c["name"])}">' + ''.join(f'<meta property="article:tag" content="{esc(t)}">' for t in a['tags'])
    write(a['url'], page(a['title'], body, desc=a.get('summary', ''), path=a['url'], active=c['slug'], og_img=a['share_img'], jsonld=ld, og_type='article', extra_head=head))

def build_static_pages(arts):
    import glob
    for f in sorted(glob.glob(os.path.join(ROOT, 'pages', '*.md'))):
        meta, body = parse_md(f); slug = os.path.basename(f)[:-3]
        for k, v in SITE.items():
            if isinstance(v, str): body = body.replace('{{' + k + '}}', f'<span class="ph">{esc(v)}</span>' if (not v or v.startswith('[')) else esc(v))
        h = markdown.markdown(body, extensions=['extra', 'toc', 'smarty'], extension_configs={'smarty': {'smart_dashes': False, 'smart_ellipses': False, 'smart_angled_quotes': False}})
        extra = ''
        if slug == 'team':
            extra = '<div class="people">' + ''.join(f'<div class="person"><img src="{esc(x.get("photo") or "/assets/img/author-default.svg")}" alt="" width="96" height="96"><div><h3><a href="/author/{x["slug"]}/">{esc(x["name"])}</a></h3><p class="role">{esc(x.get("role",""))}</p><p>{esc(x.get("bio",""))}</p></div></div>' for x in AUTH.values()) + '</div>'
        if slug == 'corrections':
            log = [(to_dt(c['time']), a, c) for a in arts for c in a.get('corrections') or []]
            log.sort(key=lambda x: x[0], reverse=True)
            extra = '<h2 id="log">সংশোধনের তালিকা</h2>' + ('<ul class="corrlog">' + ''.join(f'<li><time>{bn_full(t)}</time><a href="{a["url"]}">{esc(a["title"])}</a><p>{esc(c["text"])}</p></li>' for t, a, c in log) + '</ul>' if log else '<p>এখন পর্যন্ত কোনো সংশোধন নেই।</p>')
        if slug == 'newsletter':
            extra = newsletter_box()
        upd = f'<p class="fine">সর্বশেষ হালনাগাদ: {esc(meta.get("updated",""))}</p>' if meta.get('updated') else ''
        body_html = f'<div class="wrap prose-wrap"><article class="prose"><h1>{esc(meta.get("title", slug))}</h1>{upd}{h}{extra}</article><aside class="side"><nav class="box trustnav"><h2>আমাদের নিয়ে</h2><ul>' + ''.join(f'<li><a href="/{k}/"{" aria-current=page" if k==slug else ""}>{v}</a></li>' for k, v in TRUST) + '</ul></nav></aside></div>'
        write(f'/{slug}/', page(meta.get('title', slug), body_html, desc=meta.get('description', ''), path=f'/{slug}/', jsonld=[org_ld()] if slug == 'about' else None))

def build_search(arts):
    idx = [{'t': a['title'], 's': a.get('summary', ''), 'c': CAT[a['category']]['name'], 'u': a['url'], 'd': a['published'].isoformat(), 'g': a['tags'], 'i': a['img']} for a in arts[:3000]]
    write('/search.json', json.dumps(idx, ensure_ascii=False, separators=(',', ':')))
    body = '''<div class="wrap listing"><header class="lh"><h1>খুঁজুন</h1></header><form class="bigsearch" data-search role="search"><input name="q" type="search" placeholder="যেমন: বাজেট, নির্বাচন, ক্রিকেট" aria-label="খবর খুঁজুন" autofocus><button>খুঁজুন</button></form><p class="fine" data-count></p><div class="list" data-results></div></div>'''
    write('/search/', page('খুঁজুন', body, path='/search/', robots='noindex,follow'))

def build_archive(arts):
    days = {}
    for a in arts: days.setdefault(a['published'].date(), []).append(a)
    for d, items in days.items():
        p = f'/archive/{d.year}/{d.month:02d}/{d.day:02d}/'
        listing(f'{bn_date(d)}-এর খবর', items, p, intro=f'{DAY[d.weekday()]}, {bangabda(d)}')
    months = {}
    for d in sorted(days, reverse=True): months.setdefault((d.year, d.month), []).append(d)
    body = '<div class="wrap listing"><header class="lh"><h1>আর্কাইভ</h1><p>তারিখ বেছে সেদিনের সব খবর দেখুন।</p></header>' + ''.join(
        f'<section class="arch"><h2>{MON[m-1]} {bn(y)}</h2><div class="days">' + ''.join(f'<a href="/archive/{d.year}/{d.month:02d}/{d.day:02d}/">{bn(d.day)}<small>{bn(len(days[d]))} খবর</small></a>' for d in ds) + '</div></section>' for (y, m), ds in months.items()) + '</div>'
    write('/archive/', page('আর্কাইভ', body, path='/archive/'))

def xml(s): return html.escape(str(s), quote=True)
def build_feeds(arts):
    urls = [('/', NOW, 'hourly', '1.0')] + [(f'/{c["slug"]}/', NOW, 'hourly', '0.8') for c in CATS] + [(f'/{k}/', NOW, 'monthly', '0.3') for k, _ in TRUST]
    urls += [(a['url'], a.get('updated') or a['published'], 'weekly', '0.7') for a in arts]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{xml(u(p))}</loc><lastmod>{d.isoformat()}</lastmod><changefreq>{f}</changefreq><priority>{pr}</priority></url>' for p, d, f, pr in urls) + '</urlset>'
    write('/sitemap.xml', sm)
    recent = [a for a in arts if a['published'] > NOW - dt.timedelta(hours=48)][:1000]
    ns = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">' + ''.join(
        f'<url><loc>{xml(u(a["url"]))}</loc><news:news><news:publication><news:name>{xml(SITE["name"])}</news:name><news:language>bn</news:language></news:publication><news:publication_date>{a["published"].isoformat()}</news:publication_date><news:title>{xml(a["title"])}</news:title></news:news></url>' for a in recent) + '</urlset>'
    write('/news-sitemap.xml', ns)
    def rss(items, title, link, path):
        it = ''.join(f'<item><title>{xml(a["title"])}</title><link>{xml(u(a["url"]))}</link><guid isPermaLink="true">{xml(u(a["url"]))}</guid><pubDate>{format_datetime(a["published"])}</pubDate><category>{xml(CAT[a["category"]]["name"])}</category><description>{xml(a.get("summary",""))}</description><enclosure url="{xml(u(a["share_img"]) if not a["share_img"].startswith("http") else a["share_img"])}" type="image/{"png" if a["share_img"].endswith("png") else "jpeg"}" length="0"/></item>' for a in items[:50])
        write(path, f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>{xml(title)}</title><link>{xml(u(link))}</link><description>{xml(SITE["description"])}</description><language>bn</language><atom:link href="{xml(u(path))}" rel="self" type="application/rss+xml"/>{it}</channel></rss>')
    rss(arts, SITE['name'], '/', '/rss.xml')
    for c in CATS: rss([a for a in arts if a['category'] == c['slug']], f'{c["name"]} | {SITE["name"]}', f'/{c["slug"]}/', f'/{c["slug"]}/rss.xml')
    write('/robots.txt', f'User-agent: *\nAllow: /\nDisallow: /search/\n\nSitemap: {u("/sitemap.xml")}\nSitemap: {u("/news-sitemap.xml")}\n')
    # টিকার ও অ্যাপের জন্য JSON (পাতা ক্যাশে থাকলেও সর্বশেষ দেখায়)
    br = rj('data/breaking.json', {'items': []})
    items = [x for x in br.get('items', []) if not x.get('until') or to_dt(x['until']) > NOW]
    cleared = to_dt(br['cleared']) if br.get('cleared') else None   # টেলিগ্রামে /clear দিলে আগের 🔴 খবরও টিকার থেকে সরে
    bh = dt.timedelta(hours=int(SITE.get('breaking_hours', 6)))
    items += [{'text': a['title'], 'url': a['url'], 'until': (a['published'] + bh).isoformat()} for a in arts
              if a.get('breaking') and a['published'] > NOW - bh and not (cleared and a['published'] <= cleared)]
    write('/data/breaking.json', json.dumps({'items': items, 'built': NOW.isoformat()}, ensure_ascii=False))
    write('/data/latest.json', json.dumps([{'t': a['title'], 'u': a['url'], 'd': a['published'].isoformat()} for a in arts[:20]], ensure_ascii=False))

def build_newsletter_email(arts):
    """আজকের ইমেইল নিউজলেটারের HTML — যেকোনো ইমেইল সার্ভিসে পেস্ট করা যায়, RSS-to-email-ও চলে"""
    today = [a for a in arts if a['published'] > NOW - dt.timedelta(hours=24)][:10] or arts[:10]
    rows = ''.join(f'''<tr><td style="padding:14px 0;border-bottom:1px solid #dde3ec"><div style="font-size:13px;color:#e63946;font-weight:bold">{esc(CAT[a["category"]]["name"])}</div>
<a href="{u(a["url"])}?utm_source=newsletter" style="font-size:19px;line-height:1.45;color:#0b2a4a;font-weight:bold;text-decoration:none">{esc(a["title"])}</a>
<div style="font-size:15px;line-height:1.6;color:#374151;margin-top:4px">{esc(a.get("summary",""))}</div></td></tr>''' for a in today)
    em = f'''<!doctype html><html lang="bn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>সময়রেখা — আজকের বাছাই</title></head>
<body style="margin:0;background:#f3f5f9;font-family:'UN Bangla','Noto Sans Bengali',Vrinda,Arial,sans-serif"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:20px 10px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#fff"><tr><td style="background:#0b2a4a;padding:22px 26px"><img src="{u("/assets/img/logo-email-white.png")}" width="220" alt="সময়রেখা" style="display:block"></td></tr>
<tr><td style="padding:18px 26px 4px;font-size:15px;color:#5a6577">{DAY[NOW.weekday()]}, {bn_date(NOW)} · আজকের বাছাই খবর</td></tr>
<tr><td style="padding:0 26px"><table role="presentation" width="100%">{rows}</table></td></tr>
<tr><td style="padding:22px 26px;font-size:13px;color:#5a6577;line-height:1.6">আপনি সময়রেখা-র নিউজলেটারে সাবস্ক্রাইব করেছেন বলে এই ইমেইল পাচ্ছেন। <a href="{{{{unsubscribe_url}}}}" style="color:#0b2a4a">সাবস্ক্রিপশন বন্ধ করুন</a></td></tr></table></td></tr></table></body></html>'''
    write('/newsletter/today.html', em)

def copy_assets():
    shutil.copytree(os.path.join(ROOT, 'assets'), os.path.join(OUT, 'assets'), dirs_exist_ok=True)
    for f in os.listdir(os.path.join(ROOT, 'static')):
        s = os.path.join(ROOT, 'static', f)
        (shutil.copytree if os.path.isdir(s) else shutil.copy)(s, os.path.join(OUT, f))
    if os.path.isdir(os.path.join(ROOT, 'media')): shutil.copytree(os.path.join(ROOT, 'media'), os.path.join(OUT, 'media'), dirs_exist_ok=True)
    if SITE.get('domain'): open(os.path.join(OUT, 'CNAME'), 'w').write(SITE['domain'])
    open(os.path.join(OUT, '.nojekyll'), 'w').close()

VER = NOW.strftime('%Y%m%d%H%M')
def main():
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    arts = load_articles()
    pid = rj('data/popular.json', {'ids': []}).get('ids', [])
    byid = {a['id']: a for a in arts}
    popular = [byid[i] for i in pid if i in byid]
    if len(popular) < 10:   # পরিসংখ্যান না থাকলে: গত ৩ দিনের লিড/ব্রেকিং আগে, তারপর সাম্প্রতিক
        rec = [a for a in arts if a['published'] > NOW - dt.timedelta(days=3)] or arts
        popular += [a for a in sorted(rec, key=lambda a: (bool(a.get('lead')) + bool(a.get('breaking')), a['published']), reverse=True) if a not in popular]
    popular = popular[:10]
    global YT
    YT = fetch_youtube()
    copy_assets()
    build_home(arts, popular)
    for a in arts: build_article(a, arts, popular)
    for c in CATS: listing(c['name'], [a for a in arts if a['category'] == c['slug']], f'/{c["slug"]}/', active=c['slug'], intro=c.get('desc', ''),
                           extra=f'<div class="ytgrid big">{yt_cards(YT[:12])}</div>' if c['slug'] == 'video' and YT else '')
    listing('সর্বশেষ খবর', arts, '/latest/', intro='সব বিভাগের খবর, নতুনগুলো আগে।')
    listing('জনপ্রিয় খবর', popular, '/popular/')
    for s, au in AUTH.items():
        listing(au['name'], [a for a in arts if a['author'] == s], f'/author/{s}/', intro=esc(au.get('bio', '')))
    tags = {}
    for a in arts:
        for t in a['tags']: tags.setdefault(t, []).append(a)
    for t, items in tags.items(): listing(t, items, f'/tag/{quote(t)}/')
    build_static_pages(arts); build_search(arts); build_archive(arts); build_feeds(arts); build_newsletter_email(arts)
    write('/404.html', page('পাতাটি পাওয়া যায়নি', '<div class="wrap empty"><h1>পাতাটি পাওয়া যায়নি</h1><p>লিংকটা হয়তো বদলে গেছে বা খবরটি সরানো হয়েছে।</p><p><a class="btn" href="/">প্রথম পাতায় যান</a> <a class="btn ghost" href="/search/">খবর খুঁজুন</a></p></div>', path='/404.html', robots='noindex'))
    print(f'তৈরি হয়েছে: {len(arts)}টি খবর, {len(CATS)}টি বিভাগ, {len(tags)}টি ট্যাগ → {OUT}')

if __name__ == '__main__':
    main()
