#!/usr/bin/env python3
"""খসড়া → টেলিগ্রামে রিভিউ → এক চাপে প্রকাশ।

GitHub Actions প্রতি ৫ মিনিটে (এবং drafts/ ফোল্ডারে নতুন ফাইল এলে সাথে সাথে) এটা চালায়:
  ১. drafts/-এ নতুন খসড়া থাকলে টেলিগ্রামে পাঠায়, সাথে তিনটা বোতাম:
       ✅ প্রকাশ   🔴 ব্রেকিং হিসেবে প্রকাশ   ❌ বাতিল
     (ইমেইল সেটিং দেওয়া থাকলে একই খসড়া ইমেইলেও যায়।)
  ২. বোতামে চাপ পড়লে: খসড়া content/articles/-এ যায়, id আর প্রকাশের সময় বসে, শেয়ার-ছবি তৈরি হয়।
  ৩. খসড়ার বার্তায় রিপ্লাই দিয়ে বদলানো যায়:
       শিরোনাম: নতুন শিরোনাম
       সারাংশ: নতুন সারাংশ
       বিভাগ: sports
  ৪. টেলিগ্রামে লিখুন:  /breaking কোনো লেখা   → টিকারে ৩ ঘণ্টার জন্য ব্রেকিং লাইন
                          /clear               → টিকার খালি

দরকারি সিক্রেট (GitHub → Settings → Secrets → Actions):
  TELEGRAM_BOT_TOKEN   BotFather থেকে পাওয়া টোকেন
  TELEGRAM_CHAT_ID     আপনার চ্যাট আইডি (শুধু এই চ্যাট থেকে আসা চাপ মানা হবে)
ঐচ্ছিক (ইমেইলে রিভিউ কপি): SMTP_HOST SMTP_PORT SMTP_USER SMTP_PASS REVIEW_EMAIL
"""
import os, re, json, glob, html, smtplib, ssl, pathlib, datetime as dt, urllib.request, urllib.parse
from email.message import EmailMessage
import yaml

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
            + (f"\n\n<b>সূত্র:</b>{src}" if src else '') + f"\n\n<code>{e(name)}</code>")[:4000]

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

def next_id():
    ids = [int(re.sub(r'\D', '', pathlib.Path(f).stem) or 0) for f in glob.glob(str(ROOT / 'content/articles/*.md'))]
    return max(ids + [1000]) + 1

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
            api('sendMessage', chat_id=CHAT, text=note, reply_to_message_id=cq['message']['message_id'], disable_web_page_preview=False)
            continue
        msg = up.get('message') or {}
        if str(msg.get('chat', {}).get('id')) != CHAT: continue
        text = (msg.get('text') or '').strip()
        if text.startswith('/breaking '):
            br = json.loads((ROOT / 'data/breaking.json').read_text(encoding='utf-8'))
            br.setdefault('items', []).insert(0, {'text': text[10:].strip(), 'until': (NOW + dt.timedelta(hours=3)).isoformat(timespec='minutes')})
            (ROOT / 'data/breaking.json').write_text(json.dumps(br, ensure_ascii=False, indent=2), encoding='utf-8'); changed = True
            api('sendMessage', chat_id=CHAT, text='🔴 টিকারে যোগ হলো (৩ ঘণ্টা)।'); continue
        if text == '/clear':
            br = json.loads((ROOT / 'data/breaking.json').read_text(encoding='utf-8')); br['items'] = []
            (ROOT / 'data/breaking.json').write_text(json.dumps(br, ensure_ascii=False, indent=2), encoding='utf-8'); changed = True
            api('sendMessage', chat_id=CHAT, text='টিকার খালি করা হলো।'); continue
        rep = msg.get('reply_to_message')
        if rep:
            name = next((n for n, mid in sent.items() if mid == rep['message_id']), None)
            p = ROOT / 'drafts' / name if name else None
            if p and p.exists():
                meta, body = read_md(p); done = []
                for line in text.splitlines():
                    k, _, v = line.partition(':'); k = k.strip(); v = v.strip()
                    key = {'শিরোনাম': 'title', 'সারাংশ': 'summary', 'বিভাগ': 'category', 'ট্যাগ': 'tags', 'স্থান': 'location'}.get(k)
                    if key and v:
                        meta[key] = [t.strip() for t in v.split(',')] if key == 'tags' else v; done.append(k)
                if done:
                    write_md(p, meta, body); changed = True
                    new = api('sendMessage', chat_id=CHAT, text=preview(meta, body, name), parse_mode='HTML', reply_markup=buttons(name))
                    sent[name] = new['message_id']
    # ২. নতুন খসড়া পাঠানো
    for f in sorted(glob.glob(str(ROOT / 'drafts' / '*.md'))):
        name = pathlib.Path(f).name
        if name in sent: continue
        meta, body = read_md(f)
        m = api('sendMessage', chat_id=CHAT, text=preview(meta, body, name), parse_mode='HTML', reply_markup=buttons(name), disable_web_page_preview=True)
        sent[name] = m['message_id']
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
    STATE_F.parent.mkdir(exist_ok=True)
    STATE_F.write_text(json.dumps(st, ensure_ascii=False, indent=1))
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        with open(out, 'a') as fh: fh.write(f'changed={"true" if changed else "false"}\n')
    print('changed =', changed)

if __name__ == '__main__':
    main()
