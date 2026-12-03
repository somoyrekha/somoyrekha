#!/usr/bin/env python3
"""খসড়া → টেলিগ্রামে রিভিউ → এক চাপে প্রকাশ।

GitHub Actions প্রতি ৫ মিনিটে (এবং drafts/ ফোল্ডারে নতুন ফাইল এলে সাথে সাথে) এটা চালায়:
  ১. drafts/-এ নতুন খসড়া থাকলে টেলিগ্রামে পাঠায়, সাথে তিনটা বোতাম:
       ✅ প্রকাশ   🔴 ব্রেকিং হিসেবে প্রকাশ   ❌ বাতিল
     (ইমেইল সেটিং দেওয়া থাকলে একই খসড়া ইমেইলেও যায়।)
  ২. বোতামে চাপ পড়লে: খসড়া content/articles/-এ যায়, id আর প্রকাশের সময় বসে, শেয়ার-ছবি তৈরি হয়।
  ৩. খসড়ার বার্তায় রিপ্লাই দিয়ে বদলানো যায় (মোবাইল থেকেই):
       ছবি পাঠান          → খবরের ছবি বদলাবে (নারীর মুখ নিজে ঝাপসা হবে; ছবির ক্যাপশন = ছবির বর্ণনা)
       ভিডিও পাঠান        → খবরের ওপরে ভিডিও বসবে (২০ MB পর্যন্ত)
       পুরোনো লেখা => নতুন লেখা   → শুধু ওই অংশটুকু বদলাবে (একাধিক লাইনে একাধিক)
       শিরোনাম: …  সারাংশ: …  বিভাগ: sports  ট্যাগ: ক, খ  স্থান: …
       লেখা: …            → পুরো লেখা বদলাবে
       অন্য যেকোনো কথা    → AI সেই নির্দেশমতো ঠিক করবে (যেমন "দ্বিতীয় অনুচ্ছেদ বাদ দাও", "শিরোনাম ছোট করো")
  ৬. নিজের বা প্রতিবেদকের খবর: বটকে খবরটা পাঠান — প্রথম লাইনে শিরোনাম, নিচে বিস্তারিত।
     ছবি থাকলে ছবির নিচে (ক্যাপশনে) লিখুন। প্রতিবেদক অন্য কোথাও পাঠালে সেটা বটকে ফরোয়ার্ড করুন।
     বট গুছিয়ে খসড়া বানাবে (কিছু বাদ দেয় না, নতুন কিছু যোগ করে না) → ✅ চাপলে প্রকাশ।
  ৫. কোম্পানির বিজ্ঞাপন (মোবাইল থেকে): বটকে ছবি/GIF/ভিডিও পাঠান, ক্যাপশনে লিখুন
       বিজ্ঞাপন কোম্পানির নাম https://তাদের-লিংক ৩০ দিন
     মাপ দেখে বট নিজেই জায়গা বাছে (চওড়া ব্যানার → ওপরে/নিচে, বর্গাকার → পাশে, লম্বা → পাশের বড় জায়গা)।
     /ads → চলমান বিজ্ঞাপনের তালিকা   /adoff ২ → ২ নম্বর বিজ্ঞাপন বন্ধ
  ৪. টেলিগ্রামে লিখুন:  /breaking কোনো লেখা   → টিকারে ৩ ঘণ্টার জন্য ব্রেকিং লাইন
                          /clear               → টিকার খালি

দরকারি সিক্রেট (GitHub → Settings → Secrets → Actions):
  TELEGRAM_BOT_TOKEN   BotFather থেকে পাওয়া টোকেন
  TELEGRAM_CHAT_ID     আপনার চ্যাট আইডি (শুধু এই চ্যাট থেকে আসা চাপ মানা হবে)
ঐচ্ছিক (ইমেইলে রিভিউ কপি): SMTP_HOST SMTP_PORT SMTP_USER SMTP_PASS REVIEW_EMAIL
"""
import os, re, json, glob, html, time, smtplib, ssl, pathlib, datetime as dt, urllib.request, urllib.parse
from email.message import EmailMessage
import yaml, io, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

ROOT = pathlib.Path(__file__).resolve().parent.parent
TZ = dt.timezone(dt.timedelta(hours=6))
NOW = dt.datetime.now(TZ)
TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '').strip()
CHAT = str(os.environ.get('TELEGRAM_CHAT_ID', '')).strip()
STATE_F = ROOT / 'state' / 'telegram.json'
SITE = json.loads((ROOT / 'data' / 'site.json').read_text(encoding='utf-8'))
CATS = {c['slug']: c['name'] for c in json.loads((ROOT / 'data' / 'categories.json').read_text(encoding='utf-8'))}
changed = False
POLL = int(os.environ.get('TG_POLL', '0') or 0)  # লিসেনারে ৫০ সেকেন্ড অপেক্ষা করে চাপের জন্য

def api(method, **params):
    data = urllib.parse.urlencode({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in params.items()}).encode()
    with urllib.request.urlopen(f'https://api.telegram.org/bot{TOKEN}/{method}', data, timeout=30 + POLL) as r:
        j = json.load(r)
    if not j.get('ok'): raise RuntimeError(j)
    return j['result']

def soft(method, **params):
    try: return api(method, **params)
    except Exception as e: print(method, 'হয়নি:', e)

def read_md(p):
    t = pathlib.Path(p).read_text(encoding='utf-8')
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n?(.*)$', t, re.S)
    return (yaml.safe_load(m.group(1)) or {}, m.group(2)) if m else ({}, t)
def write_md(p, meta, body):
    pathlib.Path(p).write_text('---\n' + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + '---\n' + body.strip() + '\n', encoding='utf-8')

def preview(meta, body, name):
    e = html.escape
    txt = re.sub(r'[#>*_`]', '', body).strip()
    if len(txt) > 1500: txt = txt[:1500].rsplit(' ', 1)[0] + ' …'
    flags = (' 🔴 ব্রেকিং' if meta.get('breaking') else '')
    src = ''.join(f"\n• {e(s.get('title',''))} {e(s.get('url',''))}" for s in meta.get('sources') or [])
    return (f"📝 <b>নতুন খসড়া</b>{flags}\n<i>{e(CATS.get(meta.get('category'), meta.get('category','')))}</i>\n\n"
            f"<b>{e(meta.get('title',''))}</b>\n\n{e(meta.get('summary',''))}\n\n{e(txt)}"
            + (f"\n\n<b>সূত্র (শুধু আপনার জন্য; দেশি সূত্র সাইটে দেখাবে না):</b>{src}" if src else '')
            + ('\n🖼 ছবি আছে' if meta.get('image') else '\n🖼 ছবি নেই') + (' · 🎬 ভিডিও আছে' if meta.get('video') else '')
            + "\n\n<i>বদলাতে এই বার্তায় উত্তর দিন — ছোট জায়গা: পুরোনো লেখা => নতুন লেখা · ছবি পাঠালে ছবি বদলাবে</i>"
            + f"\n<code>{e(name)}</code>")[:4000]

def buttons(name):
    return {'inline_keyboard': [[{'text': '✅ প্রকাশ', 'callback_data': f'p|{name}'[:64]},
                                 {'text': '🔴 ব্রেকিং', 'callback_data': f'b|{name}'[:64]}],
                                [{'text': '❌ বাতিল', 'callback_data': f'x|{name}'[:64]}]]}

def send_email(subject, body_html):
    h = os.environ.get('SMTP_HOST'); to = os.environ.get('REVIEW_EMAIL')
    if not (h and to): return
    msg = EmailMessage(); msg['Subject'] = subject; msg['From'] = os.environ.get('SMTP_USER'); msg['To'] = to
    msg.set_content('HTML ইমেইল'); msg.add_alternative(body_html, subtype='html')
    with smtplib.SMTP(h, int(os.environ.get('SMTP_PORT', 587)), timeout=30) as s:
        s.starttls(context=ssl.create_default_context()); s.login(os.environ['SMTP_USER'], os.environ['SMTP_PASS']); s.send_message(msg)

def tg_file(file_id):
    f = api('getFile', file_id=file_id)
    with urllib.request.urlopen(f'https://api.telegram.org/file/bot{TOKEN}/{f["file_path"]}', timeout=180) as r:
        return r.read()

def set_photo(meta, stem, data, caption=''):
    """ফেরত দেয় সতর্কবার্তা (না থাকলে খালি)"""
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    out = None; warn = '⚠️ AI এখন ব্যস্ত — ছবিতে নারীর মুখ ঝাপসা করা যায়নি। দরকার হলে এডিটরে ঝাপসা করে আবার পাঠান।'
    try:
        import auto_news as AN
        if AN.KEY:
            out = AN.polish(im, meta.get('title', ''), strict=False)
            if AN.CHECKED: warn = ''
    except Exception as e:
        print('ছবি যাচাই হয়নি:', e)
    if out is None:   # AI না থাকলে শুধু কেটে নেওয়া
        im = im.convert('RGB'); W, H = im.size; tw, th = W, round(W * 9 / 16)
        if th > H: th, tw = H, round(H * 16 / 9)
        x, y = (W - tw) // 2, (H - th) // 2
        out = im.crop((x, y, x + tw, y + th)).resize((1600, 900), Image.LANCZOS)
    (ROOT / 'media' / 'news').mkdir(parents=True, exist_ok=True)
    fn = f'{stem}-{NOW:%H%M%S}.jpg'
    out.save(ROOT / 'media' / 'news' / fn, 'JPEG', quality=84, optimize=True, progressive=True)
    meta['image'] = '/media/news/' + fn
    meta['image_credit'] = 'সময়রেখা'
    if caption: meta['image_caption'] = caption; meta['image_alt'] = caption
    elif meta.get('image_caption', '').endswith('(প্রতীকী ছবি)।') or 'কমন্স' in str(meta.get('image_credit', '')): meta['image_caption'] = ''
    return warn

def ai_edit(meta, body, instruction):
    try:
        import auto_news as AN
        if not AN.KEY: return None
        r = AN.gemini([{'text': AN.SYSTEM + f'''

সম্পাদক নিচের খসড়ায় এই নির্দেশ দিয়েছেন: "{instruction}"
শুধু নির্দেশমতো বদলাও; বাকি সব (তথ্য, সূত্র, প্রতিটি অনুচ্ছেদ) অপরিবর্তিত রাখো, নতুন তথ্য বানাবে না। নির্দেশে ছোট করতে বা বাদ দিতে না বললে কিছু ছোট করবে না। পুরোটা বাংলা অক্ষরে।
শিরোনাম: {meta.get('title','')}
সারাংশ: {meta.get('summary','')}
লেখা:
{body}

JSON দাও: {{"title": "...", "summary": "...", "body": "মার্কডাউনে পুরো লেখা"}}'''}])
        if not (r and r.get('body')): return None
        if len(r['body']) < len(body) * 0.7 and not re.search(r'ছোট|বাদ|মুছ|কম', instruction):
            print('AI অকারণে লেখা ছোট করেছে — বাতিল'); return None
        return r
    except Exception as e:
        print('AI সম্পাদনা হয়নি:', e); return None

BN = str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789')
SLOT_PX = {'leaderboard': (728, 90), 'billboard': (970, 250), 'rect': (300, 250), 'half': (300, 600)}
SLOT_BN = {'leaderboard': 'চওড়া ব্যানার (খবরের মাঝে/নিচে)', 'billboard': 'বড় ব্যানার (প্রথম পাতা)', 'rect': 'পাশের বর্গ', 'half': 'পাশের লম্বা'}

def ads_load():
    f = ROOT / 'data' / 'ads.json'
    return json.loads(f.read_text(encoding='utf-8')) if f.exists() else {'items': []}

def ads_save(d):
    (ROOT / 'data' / 'ads.json').write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')

def pick_slot(w, h, text):
    for k in SLOT_PX:
        if k in text: return k
    r = w / max(h, 1)
    return 'leaderboard' if r >= 5 else 'billboard' if r >= 2.2 else 'rect' if r >= 0.75 else 'half'

def add_ad(msg, text):
    """ক্যাপশনে 'বিজ্ঞাপন' লেখা ছবি/ভিডিও → data/ads.json"""
    t = text.translate(BN)
    link = (re.search(r'https?://\S+', t) or [None])[0] or ''
    if not link:
        w = re.search(r'(?:wa|হোয়াটসঅ্যাপ|ফোন)\D*(01\d{9})', t)
        if w: link = 'https://wa.me/880' + w.group(1)[1:]
    days = int((re.search(r'(\d+)\s*(?:দিন|day)', t) or [0, 30])[1])
    name = re.sub(r'https?://\S+|\d+\s*(?:দিন|day)s?|বিজ্ঞাপন|/ad\b|leaderboard|billboard|rect|half|হোয়াটসঅ্যাপ|ফোন|\bwa\b|\+?(?:88)?01\d{9}', ' ', t)
    name = re.sub(r'\s{2,}', ' ', name).strip(' \n:-|,') or 'বিজ্ঞাপন'
    doc = msg.get('document') or {}
    anim = msg.get('animation') or msg.get('video') or (doc if str(doc.get('mime_type', '')).startswith('video/') else None)
    photo = None if anim else ((msg.get('photo') or [None])[-1] or (doc if str(doc.get('mime_type', '')).startswith('image/') else None))
    if not (anim or photo): return 'ছবি বা ভিডিও পাওয়া যায়নি। বিজ্ঞাপনের ছবিটা পাঠিয়ে ক্যাপশনে "বিজ্ঞাপন …" লিখুন।'
    (ROOT / 'media' / 'ads').mkdir(parents=True, exist_ok=True)
    stem = f'{NOW:%Y%m%d-%H%M%S}-{msg["message_id"]}'
    if anim:
        if int(anim.get('file_size') or 0) > 20 * 1024 * 1024: return '⚠️ ফাইলটা ২০ MB-এর বেশি। ছোট করে পাঠান।'
        w, h = anim.get('width') or 300, anim.get('height') or 250
        slot = pick_slot(w, h, t)
        fn = f'{stem}.mp4'; (ROOT / 'media' / 'ads' / fn).write_bytes(tg_file(anim['file_id']))
    else:
        from PIL import Image, ImageOps
        im = Image.open(io.BytesIO(tg_file(photo['file_id']))); w, h = im.size
        if getattr(im, 'is_animated', False):   # GIF ফাইল হিসেবে পাঠালে যেমন আছে তেমন রাখি
            slot = pick_slot(w, h, t); fn = f'{stem}.gif'
            (ROOT / 'media' / 'ads' / fn).write_bytes(tg_file(photo['file_id']))
        else:
            slot = pick_slot(w, h, t); sw, sh = SLOT_PX[slot]
            out = ImageOps.fit(im.convert('RGB'), (sw * 2, sh * 2), Image.LANCZOS)
            fn = f'{stem}.jpg'; out.save(ROOT / 'media' / 'ads' / fn, 'JPEG', quality=88, optimize=True)
    until = (NOW + dt.timedelta(days=days)).date().isoformat()
    d = ads_load()
    d['items'].append({'name': name[:60], 'slot': slot, 'file': f'/media/ads/{fn}', 'link': link, 'until': until, 'added': NOW.date().isoformat()})
    ads_save(d)
    return (f'📢 বিজ্ঞাপন বসানো হলো — কয়েক মিনিটে সাইটে দেখাবে।\nনাম: {name[:60]}\nজায়গা: {SLOT_BN[slot]}\n'
            f'লিংক: {link or "নেই (ক্যাপশনে https://… দিন)"}\nচলবে: {until} পর্যন্ত ({days} দিন)\n'
            f'সেরা মাপ: ব্যানার ৭২৮×৯০, বড় ব্যানার ৯৭০×২৫০, বর্গ ৩০০×২৫০, লম্বা ৩০০×৬০০। বন্ধ করতে /ads দেখে /adoff নম্বর।')

def own_news(msg, raw):
    """সম্পাদকের নিজের খবর → খসড়া"""
    txt = re.sub(r'^\s*/?খবর\s*[:：]?\s*', '', raw).strip()
    if len(txt) < 20: return None, 'খবরটা আরেকটু লিখুন: প্রথম লাইনে শিরোনাম, তারপর বিস্তারিত।'
    lines = [l.strip() for l in txt.splitlines() if l.strip()]
    first = lines[0]
    if len(first) > 120 or len(lines) == 1:   # এক টানা লেখা হলে প্রথম বাক্যই শিরোনাম
        first = re.split(r'(?<=[।?!])\s+', lines[0])[0][:120]
        body = '\n\n'.join(lines)
    else:
        body = '\n\n'.join(lines[1:])
    meta = {'title': first.rstrip('।'), 'summary': '', 'category': 'national', 'tags': [], 'author': 'desk'}
    try:
        import auto_news as AN
        if AN.KEY:
            r = AN.gemini([{'text': AN.SYSTEM + f"""

সম্পাদক নিজে এই খবরটা পাঠিয়েছেন। একে পেশাদার বাংলা সংবাদের ধাঁচে গুছিয়ে লেখো।
কঠোর নিয়ম: সম্পাদকের দেওয়া তথ্যের বাইরে কোনো তথ্য, সংখ্যা, নাম, উক্তি যোগ করবে না; অনুমান করবে না। **ছোট করবে না, কোনো বাক্য বা তথ্য বাদ দেবে না** — শুধু বানান, বাক্য ও বিরামচিহ্ন ঠিক করো, অনুচ্ছেদে সাজাও, দরকার হলে ২-৪টা '## উপশিরোনাম' দাও। লেখার দৈর্ঘ্য মূলের সমান বা বেশি থাকবে। পুরোটা বাংলা অক্ষরে।
বিভাগ এর একটা: {', '.join(CATS)}

সম্পাদকের লেখা:
{txt}

JSON দাও: {{"title": "...", "summary": "এক-দুই বাক্য", "category": "...", "tags": ["..."], "location": "জানা থাকলে, না হলে খালি", "body": "মার্কডাউনে পুরো খবর"}}"""}])
            if r and r.get('body') and len(r['body']) < len(body) * 0.85:
                print('AI লেখা ছোট করেছে — সম্পাদকের লেখাই রাখা হলো'); r['body'] = None
            if r and r.get('title'):
                meta.update({'title': r['title'].strip(), 'summary': (r.get('summary') or '').strip(),
                             'category': r.get('category') if r.get('category') in CATS else 'national',
                             'tags': [t for t in (r.get('tags') or []) if isinstance(t, str)][:5]})
                if r.get('location'): meta['location'] = r['location']
                if r.get('body'): body = r['body']
    except Exception as e:
        print('AI গোছানো হয়নি:', e)
    meta['created'] = NOW.isoformat(timespec='minutes')
    name = f'{NOW:%Y%m%d-%H%M%S}-{msg["message_id"]}-own.md'
    (ROOT / 'drafts').mkdir(exist_ok=True)
    stem = pathlib.Path(name).stem; warn = ''
    doc = msg.get('document') or {}
    photo = (msg.get('photo') or [None])[-1] or (doc if str(doc.get('mime_type', '')).startswith('image/') else None)
    if photo:
        warn = set_photo(meta, stem, tg_file(photo['file_id'])) or ''
    write_md(ROOT / 'drafts' / name, meta, body)
    return name, warn

BN2 = str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')

def swap(meta, body, text):
    """'পুরোনো => নতুন' লাইন: শুধু ওই অংশটুকু বদলায়। ফেরত: (body, বদল হলো কয়টা, না-পাওয়া)"""
    n, miss = 0, []
    for line in text.splitlines():
        m = re.split(r'\s*(?:=>|→|=>)\s*', line.strip(), maxsplit=1)
        if len(m) != 2 or not m[0]: continue
        old, new = m[0].strip().strip('"“”\''), m[1].strip().strip('"“”\'')
        hit = False
        for k in ('title', 'summary', 'image_caption'):
            if isinstance(meta.get(k), str) and old in meta[k]: meta[k] = meta[k].replace(old, new); hit = True
        if old in body: body = body.replace(old, new); hit = True
        if hit: n += 1
        else: miss.append(old[:40])
    return body, n, miss

def edit_published(msg, aid, text):
    """প্রকাশিত খবরে রিপ্লাই: ছবি বদল বা শিরোনাম/সারাংশ/ক্যাপশন বদল"""
    global changed
    p = ROOT / 'content' / 'articles' / f'{aid}.md'
    if not p.exists():
        soft('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'], text='খবরটা খুঁজে পাওয়া গেল না।'); return
    meta, body = read_md(p); done = []; warn = ''
    doc = msg.get('document') or {}
    photo = (msg.get('photo') or [None])[-1] or (doc if str(doc.get('mime_type', '')).startswith('image/') else None)
    try:
        if photo:
            warn = set_photo(meta, f'{aid}', tg_file(photo['file_id']), (msg.get('caption') or '').strip()); done.append('ছবি')
        elif re.search(r'=>|→', text):
            body, n, miss = swap(meta, body, text)
            if n: done.append(str(n).translate(BN2) + 'টি জায়গা')
            if miss: soft('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'],
                          text='এই লেখা খবরে হুবহু পাওয়া গেল না (বানান/স্পেস মিলিয়ে দিন): ' + ' | '.join(miss))
        else:
            for line in text.splitlines():
                k, _, v = line.partition(':'); k = k.strip(); v = v.strip()
                key = {'শিরোনাম': 'title', 'সারাংশ': 'summary', 'ক্যাপশন': 'image_caption', 'স্থান': 'location'}.get(k)
                if key and v: meta[key] = v; done.append(k)
            if text.startswith('লেখা:'): body = text[len('লেখা:'):].strip(); done.append('লেখা')
    except Exception as e:
        soft('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'], text=f'⚠️ বদলানো গেল না: {e}'); return
    if not done:
        soft('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'],
             text='প্রকাশিত খবরে বদলাতে: ছবি পাঠান, অথবা লিখুন "পুরোনো লেখা => নতুন লেখা", "শিরোনাম: …", "লেখা: …"'); return
    if 'ছবি' not in done: meta['updated'] = NOW.isoformat(timespec='minutes')
    write_md(p, meta, body); changed = True
    for c in (ROOT / 'media' / 'cards').glob(f'{aid}-*.jpg'): c.unlink()   # শেয়ার-ছবি নতুন করে হবে
    soft('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'],
         text='✏️ প্রকাশিত খবরে বদলানো হয়েছে: ' + ', '.join(done) + '। কয়েক মিনিটে সাইটে দেখাবে।' + (f'\n{warn}' if warn else ''))

def next_id():
    ids = [int(re.sub(r'\D', '', pathlib.Path(f).stem) or 0) for f in glob.glob(str(ROOT / 'content/articles/*.md'))]
    return max(ids + [1000]) + 1

CHANNEL = os.environ.get('TELEGRAM_CHANNEL', '').strip() or '@somoyrekha_official'
YT_CHANNEL = 'UCyTBZSRxC2d4bfYn6yJNVPw'

def api_photo(chat, path, caption):
    """ছবি ফাইলসহ বার্তা (সাইট তখনো আপডেট না হলেও ছবি যায়)"""
    import uuid
    b = '----sr' + uuid.uuid4().hex
    parts = []
    for k, v in (('chat_id', chat), ('caption', caption), ('parse_mode', 'HTML')):
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="photo"; filename="p.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode()
                 + pathlib.Path(path).read_bytes() + f'\r\n--{b}--\r\n'.encode())
    req = urllib.request.Request(f'https://api.telegram.org/bot{TOKEN}/sendPhoto', data=b''.join(parts),
                                 headers={'Content-Type': f'multipart/form-data; boundary={b}'})
    with urllib.request.urlopen(req, timeout=60) as r:
        j = json.load(r)
    if not j.get('ok'): raise RuntimeError(j)

def channel_post(aid):
    """প্রকাশিত খবর চ্যানেলে: ছবি + শিরোনাম + সারাংশ + লিংক"""
    p = ROOT / 'content' / 'articles' / f'{aid}.md'
    if not p.exists(): return
    meta, _ = read_md(p)
    url = f"{SITE['url'].rstrip('/')}/{meta.get('category', 'national')}/{aid}/"
    e = html.escape
    cap = (('🔴 <b>ব্রেকিং</b>\n' if meta.get('breaking') else '') + f"<b>{e(meta.get('title', ''))}</b>"
           + (f"\n\n{e(meta.get('summary', ''))}" if meta.get('summary') else '') + f"\n\nবিস্তারিত: {url}")[:1000]
    img = ROOT / str(meta.get('image', '')).lstrip('/') if meta.get('image') else None
    if img and img.exists() and img.stat().st_size < 9_000_000:
        api_photo(CHANNEL, img, cap)
    else:
        api('sendMessage', chat_id=CHANNEL, text=cap, parse_mode='HTML')
    try:   # সার্চ ইঞ্জিনকে (Bing ইত্যাদি) সাথে সাথে জানানো
        urllib.request.urlopen('https://api.indexnow.org/indexnow?key=f224013932e175c49be9b0466528f99d&url=' + urllib.parse.quote(url, safe=''), timeout=20)
    except Exception as ex: print('IndexNow:', ex)

def youtube_new(st):
    """ইউটিউব চ্যানেলের নতুন ভিডিও (১৫ মিনিটে একবার দেখে)"""
    if time.time() - st.get('yt_last', 0) < 900: return []
    st['yt_last'] = time.time()
    try:
        x = urllib.request.urlopen(f'https://www.youtube.com/feeds/videos.xml?channel_id={YT_CHANNEL}', timeout=20).read().decode('utf-8', 'replace')
    except Exception as ex:
        print('ইউটিউব দেখা গেল না:', ex); return []
    vids = re.findall(r'<yt:videoId>([\w-]+)</yt:videoId>.*?<title>(.*?)</title>', x, re.S)
    seen = st.setdefault('yt_seen', None)
    if seen is None:                       # প্রথমবার: পুরোনোগুলো আর পাঠাব না
        st['yt_seen'] = [v for v, _ in vids]; return []
    new = [(v, html.unescape(t)) for v, t in vids if v not in seen]
    st['yt_seen'] = (seen + [v for v, _ in new])[-200:]
    return new[::-1]

def publish(name, breaking=False):
    global changed
    src = ROOT / 'drafts' / name
    if not src.exists(): return None
    meta, body = read_md(src)
    aid = next_id()
    meta = {'id': aid, **{k: v for k, v in meta.items() if k not in ('id', 'created')}}
    meta['published'] = NOW.isoformat(timespec='minutes')
    if breaking: meta['breaking'] = True
    dst = ROOT / 'content' / 'articles' / f'{aid}.md'
    write_md(dst, meta, body); src.unlink(); changed = True
    return f"{SITE['url'].rstrip('/')}/{meta.get('category','national')}/{aid}/"

def main():
    global changed
    if not TOKEN or not CHAT:
        print('TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID সেট করা নেই — কিছু করা হলো না।'); return
    st = json.loads(STATE_F.read_text()) if STATE_F.exists() else {'offset': 0, 'sent': {}}
    sent = st.setdefault('sent', {})
    pub = st.setdefault('pub', {})   # প্রকাশের বার্তা → খবরের নম্বর (প্রকাশের পরেও রিপ্লাই দিয়ে বদলানো যায়)
    ids = st.setdefault('ids', {})   # খসড়ার সব পুরোনো বার্তা → খসড়া (পুরোনো বার্তায় রিপ্লাই দিলেও কাজ করবে)
    for n_, m_ in sent.items(): ids.setdefault(str(m_), n_)
    # ১. চাপ আর রিপ্লাই পড়া
    ups = api('getUpdates', offset=st.get('offset', 0), timeout=POLL, allowed_updates=['callback_query', 'message'])
    if ups: print('আপডেট পাওয়া গেল:', len(ups), [('চাপ' if u.get('callback_query') else 'বার্তা') for u in ups])
    done_now = set()
    for up in ups:
        st['offset'] = up['update_id'] + 1
        cq = up.get('callback_query')
        if cq:
            if str(cq['message']['chat']['id']) != CHAT: continue
            act, _, key = cq['data'].partition('|')
            name = next((n for n in sent if n.startswith(key)), key)
            if name in done_now or (name not in sent and not (ROOT / 'drafts' / name).exists()):
                soft('answerCallbackQuery', callback_query_id=cq['id'], text='আগেই করা হয়েছে')
                continue
            done_now.add(name)
            url = None
            if act in ('p', 'b'):
                url = publish(name, act == 'b')
                note = f'✅ প্রকাশিত{" (ব্রেকিং)" if act=="b" else ""}\n{url}' if url else '⚠️ খসড়াটি আর নেই (আগেই প্রকাশ/বাতিল হয়েছে)'
            else:
                p = ROOT / 'drafts' / name
                if p.exists():
                    (ROOT / 'drafts' / 'rejected').mkdir(exist_ok=True); p.rename(ROOT / 'drafts' / 'rejected' / name); changed = True
                note = '❌ বাতিল করা হয়েছে'
            sent.pop(name, None)
            soft('answerCallbackQuery', callback_query_id=cq['id'], text=note.split('\n')[0])   # পুরোনো চাপে টেলিগ্রাম ভুল দেয় — তাতে কাজ থামবে না
            soft('editMessageReplyMarkup', chat_id=CHAT, message_id=cq['message']['message_id'], reply_markup={'inline_keyboard': []})
            nm = api('sendMessage', chat_id=CHAT, text=note + ('\n\n(ছবি বা শিরোনাম বদলাতে এই বার্তায় রিপ্লাই দিন)' if url else ''), reply_to_message_id=cq['message']['message_id'], disable_web_page_preview=False)
            if act in ('p', 'b') and url:
                aid = url.rstrip('/').rsplit('/', 1)[-1]
                pub[str(nm['message_id'])] = aid; pub[str(cq['message']['message_id'])] = aid
                st.setdefault('chq', []).append({'aid': aid, 'at': time.time() + 240})   # সাইট আপডেট হলে চ্যানেলে
            continue
        msg = up.get('message') or {}
        if str(msg.get('chat', {}).get('id')) != CHAT: continue
        text = (msg.get('text') or '').strip()
        cap = (msg.get('caption') or '').strip()
        raw = cap or text
        fwd = bool(msg.get('forward_origin') or msg.get('forward_from') or msg.get('forward_sender_name') or msg.get('forward_from_chat'))
        is_news = (not msg.get('reply_to_message') and not raw.startswith(('/', 'বিজ্ঞাপন'))
                   and (re.match(r'^\s*খবর', raw) or ((fwd or msg.get('photo') or msg.get('video')) and len(raw) >= 30) or len(raw) >= 80))
        if not msg.get('reply_to_message') and not raw and (msg.get('photo') or msg.get('video')) and not msg.get('media_group_id'):
            soft('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'],
                 text='ছবিটা দিয়ে খবর বানাতে ছবির নিচে (ক্যাপশনে) খবরটা লিখে আবার পাঠান। কোনো খসড়ার ছবি বদলাতে চাইলে সেই খসড়ার বার্তায় উত্তর দিয়ে ছবি পাঠান।'); continue
        if is_news:
            try:
                name, note = own_news(msg, cap or text)
                if name:
                    changed = True
                    api('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'],
                        text='📝 খসড়া তৈরি হলো, নিচে আসছে। দেখে ✅ চাপুন। কিছু বদলাতে খসড়ার বার্তায় উত্তর দিন।' + (f'\n{note}' if note else '')
                             + ('' if (msg.get('photo') or msg.get('document')) else '\n🖼 ছবি দিতে খসড়ার বার্তায় রিপ্লাই দিয়ে ছবি পাঠান।'))
                else:
                    api('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'], text=note)
            except Exception as e:
                api('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'], text=f'⚠️ খসড়া বানানো গেল না: {e}')
            continue
        if not msg.get('reply_to_message') and (cap or text).lstrip('/').startswith(('বিজ্ঞাপন', 'ad ', 'ad\n')) and (msg.get('photo') or msg.get('video') or msg.get('animation') or msg.get('document')):
            try: note = add_ad(msg, cap or text); changed = changed or note.startswith('📢')
            except Exception as e: note = f'⚠️ বিজ্ঞাপন বসানো গেল না: {e}'
            api('sendMessage', chat_id=CHAT, text=note, reply_to_message_id=msg['message_id'], disable_web_page_preview=True); continue
        if text == '/ads':
            items = ads_load()['items']
            api('sendMessage', chat_id=CHAT, disable_web_page_preview=True, text='\n'.join(
                f"{i+1}. {x['name']} — {SLOT_BN.get(x['slot'], x['slot'])} — {x['until']} পর্যন্ত{' (শেষ)' if x['until'] < NOW.date().isoformat() else ''}"
                for i, x in enumerate(items)) or 'কোনো কোম্পানির বিজ্ঞাপন নেই। এখন AH Marketing আর সময়রেখার নিজের বিজ্ঞাপন চলছে।'); continue
        if text.startswith('/adoff'):
            d = ads_load(); n = re.sub(r'\D', '', text.translate(BN))
            if n and 0 < int(n) <= len(d['items']):
                x = d['items'].pop(int(n) - 1); ads_save(d); changed = True
                api('sendMessage', chat_id=CHAT, text=f"বন্ধ হলো: {x['name']}। কয়েক মিনিটে সাইট থেকে সরে যাবে।")
            else:
                api('sendMessage', chat_id=CHAT, text='নম্বর মেলেনি। আগে /ads দিয়ে তালিকা দেখুন, তারপর যেমন: /adoff 1')
            continue
        if text.startswith('/breaking '):
            br = json.loads((ROOT / 'data/breaking.json').read_text(encoding='utf-8'))
            br.setdefault('items', []).insert(0, {'text': text[10:].strip(), 'until': (NOW + dt.timedelta(hours=3)).isoformat(timespec='minutes')})
            (ROOT / 'data/breaking.json').write_text(json.dumps(br, ensure_ascii=False, indent=2), encoding='utf-8'); changed = True
            api('sendMessage', chat_id=CHAT, text='🔴 টিকারে যোগ হলো — ৩ ঘণ্টা চলবে, তারপর নিজে সরে যাবে। আগের লাইনগুলোও পাশাপাশি চলবে। সব সরাতে /clear'); continue
        if text == '/clear':
            br = json.loads((ROOT / 'data/breaking.json').read_text(encoding='utf-8')); br['items'] = []; br['cleared'] = NOW.isoformat(timespec='minutes')
            (ROOT / 'data/breaking.json').write_text(json.dumps(br, ensure_ascii=False, indent=2), encoding='utf-8'); changed = True
            api('sendMessage', chat_id=CHAT, text='টিকার খালি করা হলো (লেখা লাইন আর 🔴 খবর — দুটোই)। কয়েক মিনিটে সাইটে দেখাবে।'); continue
        rep = msg.get('reply_to_message')
        if rep and pub.get(str(rep['message_id'])):
            edit_published(msg, pub[str(rep['message_id'])], text); continue
        if rep:
            name = next((n for n, mid in sent.items() if mid == rep['message_id']), None) or ids.get(str(rep['message_id']))
            p = ROOT / 'drafts' / name if name else None
            if p and p.exists():
                meta, body = read_md(p); done = []; stem = pathlib.Path(name).stem
                doc = msg.get('document') or {}
                photo = (msg.get('photo') or [None])[-1] or (doc if str(doc.get('mime_type', '')).startswith('image/') else None)
                video = msg.get('video') or (doc if str(doc.get('mime_type', '')).startswith('video/') else None)
                cap = (msg.get('caption') or '').strip()
                try:
                    if photo:
                        w = set_photo(meta, stem, tg_file(photo['file_id']), cap); done.append('ছবি')
                        if w: soft('sendMessage', chat_id=CHAT, text=w, reply_to_message_id=msg['message_id'])
                    elif video:
                        if int(video.get('file_size') or 0) > 20 * 1024 * 1024:
                            api('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'],
                                text='⚠️ ভিডিওটা ২০ MB-এর বেশি। টেলিগ্রাম বট এর বেশি নিতে পারে না — ছোট করে (কম রেজোলিউশনে) পাঠান।'); continue
                        ext = '.mov' if 'quicktime' in str(video.get('mime_type', '')) else '.mp4'
                        (ROOT / 'media' / 'videos').mkdir(parents=True, exist_ok=True)
                        (ROOT / 'media' / 'videos' / f'{stem}{ext}').write_bytes(tg_file(video['file_id']))
                        meta['video'] = f'/media/videos/{stem}{ext}'
                        th = video.get('thumbnail') or video.get('thumb')
                        if th and not meta.get('image'): set_photo(meta, stem, tg_file(th['file_id']), cap)
                        elif cap: meta['image_caption'] = cap
                        done.append('ভিডিও')
                except Exception as e:
                    api('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'], text=f'⚠️ ফাইলটা নেওয়া গেল না: {e}'); continue
                if text and not done and re.search(r'=>|→', text):
                    body, n, miss = swap(meta, body, text)
                    if n: done.append(str(n).translate(BN2) + 'টি জায়গা')
                    if miss: soft('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'],
                                  text='এই লেখা খসড়ায় হুবহু পাওয়া গেল না (বানান/স্পেস মিলিয়ে দিন): ' + ' | '.join(miss))
                    if not n: continue
                if text and not done:
                    if text.startswith('লেখা:'):
                        body = text[len('লেখা:'):].strip(); done.append('লেখা')
                    else:
                        for line in text.splitlines():
                            k, _, v = line.partition(':'); k = k.strip(); v = v.strip()
                            key = {'শিরোনাম': 'title', 'সারাংশ': 'summary', 'বিভাগ': 'category', 'ট্যাগ': 'tags', 'স্থান': 'location', 'ক্যাপশন': 'image_caption'}.get(k)
                            if key and v:
                                meta[key] = [t.strip() for t in v.split(',')] if key == 'tags' else v; done.append(k)
                        if not done:
                            r = ai_edit(meta, body, text)
                            if r:
                                meta['title'] = r.get('title') or meta.get('title'); meta['summary'] = r.get('summary') or meta.get('summary')
                                body = r['body']; done.append('AI সম্পাদনা')
                            else:
                                api('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'],
                                    text='বুঝতে পারিনি। ছোট জায়গা বদলাতে লিখুন "পুরোনো লেখা => নতুন লেখা"; শিরোনাম বদলাতে "শিরোনাম: …"; পুরো লেখা বদলাতে "লেখা: …"।'); continue
                if done:
                    write_md(p, meta, body); changed = True
                    soft('editMessageReplyMarkup', chat_id=CHAT, message_id=sent[name], reply_markup={'inline_keyboard': []})
                    note = '✏️ বদলানো হয়েছে: ' + ', '.join(done) + ('\n(ভিডিওতে মুখ নিজে ঝাপসা হয় না — দরকার হলে এডিটরের রিলে ঝাপসা করে পাঠান।)' if 'ভিডিও' in done else '')
                    soft('sendMessage', chat_id=CHAT, text=note, reply_to_message_id=msg['message_id'])
                    new = api('sendMessage', chat_id=CHAT, text=preview(meta, body, name), parse_mode='HTML', reply_markup=buttons(name))
                    sent[name] = new['message_id']; ids[str(new['message_id'])] = name
            elif rep:
                soft('sendMessage', chat_id=CHAT, reply_to_message_id=msg['message_id'], text='এই খসড়াটা আর নেই (প্রকাশ বা বাতিল হয়ে গেছে)।')
        elif text in ('/help', '/start', 'সাহায্য'):
            soft('sendMessage', chat_id=CHAT, text=__doc__.split('দরকারি সিক্রেট')[0][:3500])
    # চ্যানেলে পাঠানো (প্রকাশের ৪ মিনিট পর) আর নতুন ইউটিউব ভিডিও
    keep = []
    for q in st.get('chq', []):
        if q['at'] > time.time(): keep.append(q); continue
        try: channel_post(q['aid']); print('চ্যানেলে গেল:', q['aid'])
        except Exception as ex:
            print('চ্যানেলে যায়নি:', q['aid'], ex)
            if q.get('tries', 0) < 3: keep.append(dict(q, tries=q.get('tries', 0) + 1, at=time.time() + 300))
    st['chq'] = keep
    for vid, title in youtube_new(st):
        try:
            api('sendMessage', chat_id=CHANNEL, text=f"🎬 <b>{html.escape(title)}</b>\n\nভিডিও দেখুন: https://youtu.be/{vid}", parse_mode='HTML')
            changed = True   # সাইটের ভিডিও অংশও নতুন করে হবে
        except Exception as ex: print('ভিডিও চ্যানেলে যায়নি:', ex)
    # ২. নতুন খসড়া পাঠানো
    for f in sorted(glob.glob(str(ROOT / 'drafts' / '*.md'))):
        name = pathlib.Path(f).name
        if name in sent: continue
        meta, body = read_md(f)
        m = api('sendMessage', chat_id=CHAT, text=preview(meta, body, name), parse_mode='HTML', reply_markup=buttons(name), disable_web_page_preview=True)
        sent[name] = m['message_id']; ids[str(m['message_id'])] = name
        try:
            send_email(f"রিভিউ: {meta.get('title','')}", f"<h2>{html.escape(meta.get('title',''))}</h2><p><b>{html.escape(meta.get('summary',''))}</b></p>"
                       + ''.join(f'<p>{html.escape(x)}</p>' for x in body.split('\n\n')) + '<p>প্রকাশ বা বাতিল করতে টেলিগ্রামে বোতাম চাপুন।</p>')
        except Exception as e:
            print('ইমেইল যায়নি:', e)
    # নির্ধারিত সময়ের খবর: সময় হলে সাইট নতুন করে বানাতে হবে
    last = st.get('last_build') or ''
    for f in glob.glob(str(ROOT / 'content/articles/*.md')):
        p = str(read_md(f)[0].get('published', ''))
        try:
            t = dt.datetime.fromisoformat(p)
            if last and dt.datetime.fromisoformat(last) < t <= NOW: changed = True
        except ValueError: pass
    if changed or not last: st['last_build'] = NOW.isoformat(timespec='minutes')
    live = {pathlib.Path(f).name for f in glob.glob(str(ROOT / 'drafts' / '*.md'))}
    st['ids'] = {k: v for k, v in ids.items() if v in live}
    st['pub'] = dict(list(pub.items())[-300:])
    STATE_F.parent.mkdir(exist_ok=True)
    STATE_F.write_text(json.dumps(st, ensure_ascii=False, indent=1))
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        with open(out, 'a') as fh: fh.write(f'changed={"true" if changed else "false"}\n')
    print('changed =', changed)

if __name__ == '__main__':
    main()
