"""সাইটের তথ্য (data/site.json) বদলালে ব্র্যান্ড কিটের যোগাযোগ-সংক্রান্ত ফাইলগুলো নতুন করে বানায়।

python kitgen/regen.py --kit <কিটের ফোল্ডার> --state <কিটের .kit-state.json> [--static static] [--force]

যা বদলায়: ভিজিটিং কার্ড, লেটারহেড, খাম, প্রেস আইডি (PDF + আউটলাইন করা AI), মাস্টার AI,
Illustrator-এর SVG, প্রিন্ট আর সাইনবোর্ডের পাতা, এডিটরের আগে-থেকে-বসানো নাম-ফোন,
QR (ইমেইল, ফোন, কন্টাক্ট কার্ড), ইমেইল সিগনেচার (ছবি + HTML), সোশ্যাল প্রোফাইলের লেখা, পড়ুন-ফাইল।
"""
import argparse, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, substitute, print_pdf, qr, ai, signature

def main():
    a = argparse.ArgumentParser()
    a.add_argument('--kit', required=True); a.add_argument('--state', required=True)
    a.add_argument('--site', default=os.path.join(config.ROOT, 'data', 'site.json'))
    a.add_argument('--static'); a.add_argument('--force', action='store_true')
    o = a.parse_args()
    new = config.load_site(o.site)
    old = json.load(open(o.state, encoding='utf-8')) if os.path.exists(o.state) else new
    changed = o.force or old != new
    out = os.environ.get('GITHUB_OUTPUT')
    if not changed:
        print('সাইটের তথ্যে কিটের কোনো বদল নেই।')
        if out: open(out, 'a').write('changed=false\n')
        return
    for k in new:
        if old.get(k) != new[k]: print(f'  {k}: {old.get(k)!r} → {new[k]!r}')
    files = substitute.run(old, new, o.kit)
    print('লেখা বদলানো ফাইল:', len(files))
    with tempfile.TemporaryDirectory() as tmp:
        pdfs = print_pdf.run(new, o.kit, tmp)
        qrs = qr.run(new, o.kit, tmp)
        ai.run(pdfs, qrs, o.kit, tmp)
        signature.run(new, o.kit, tmp, o.static)
    json.dump(new, open(o.state, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('কিট হালনাগাদ হয়েছে।')
    if out: open(out, 'a').write('changed=true\n')

if __name__ == '__main__':
    main()
