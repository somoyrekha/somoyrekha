#!/usr/bin/env python3
"""নতুন খসড়া বানানো (AI অটোমেশন বা হাতে)।
ব্যবহার: python3 tools/new_draft.py --title "শিরোনাম" --summary "সারাংশ" --category national --body-file লেখা.txt [--breaking]
অটোমেশন অ্যাপ চাইলে সরাসরি GitHub-এ drafts/ ফোল্ডারে একই রকম .md ফাইল লিখতে পারে — নিচের ফরম্যাট দেখুন।"""
import argparse, datetime as dt, yaml, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument('--title', required=True); ap.add_argument('--summary', default=''); ap.add_argument('--category', default='national')
ap.add_argument('--tags', default=''); ap.add_argument('--author', default='desk'); ap.add_argument('--location', default='')
ap.add_argument('--image', default=''); ap.add_argument('--image-credit', default=''); ap.add_argument('--source', action='append', default=[])
ap.add_argument('--body-file'); ap.add_argument('--body', default=''); ap.add_argument('--breaking', action='store_true')
a = ap.parse_args()
body = open(a.body_file, encoding='utf-8').read() if a.body_file else a.body
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=6)))
m = {'title': a.title, 'summary': a.summary, 'category': a.category, 'tags': [t.strip() for t in a.tags.split(',') if t.strip()],
     'author': a.author, 'ai_assisted': True, 'created': now.isoformat(timespec='minutes')}
if a.location: m['location'] = a.location
if a.image: m['image'] = a.image; m['image_credit'] = a.image_credit
if a.source: m['sources'] = [{'title': s.split('|')[0], 'url': (s.split('|') + [''])[1]} for s in a.source]
if a.breaking: m['breaking'] = True
name = now.strftime('%Y%m%d-%H%M%S') + '-' + re.sub(r'[^a-z0-9]+', '-', a.category) + '.md'
p = ROOT / 'drafts' / name; p.parent.mkdir(exist_ok=True)
p.write_text('---\n' + yaml.safe_dump(m, allow_unicode=True, sort_keys=False) + '---\n' + body.strip() + '\n', encoding='utf-8')
print(p)
